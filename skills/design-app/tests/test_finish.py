"""Unit test: scripts/finish.py builds the decision page and the board, runs check-design.py, and prints the reply's
fixed lines, what failed first. One table test on copies of the cases' frozen rounds, each changed one way; the
command run as the skill runs it, from the folder above the design. No model; well under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
CASES = os.path.join(HERE, "cases")

spec = importlib.util.spec_from_file_location(
    "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

R = "case/design/round-1"
HEAD = [f"Round: {R}/", f"Board: {R}/board-writes.json", f"Decision page: {R}/decide.html"]
P1 = "P1: Taking an item off the board asks you to confirm first. Pick: accept"
P2 = "P2: Each item shows how many days it has been in the box. Pick: accept"
Q1 = "Q1: Where are the items and photos kept? Pick: On a small server the office already has"
OK = "check-design.py: FAILS: 0"
URL = "https://example.org/decide"
# check-design.py --approved's line
NO = 'Approved: no: no "Approved: all" line in said.md'
YES = 'Approved: yes: "Approved: all" in said.md, nothing after it'
CARRIED = "Approved: yes: carried over from round-1/; nothing drawn changed since"
REDRAWN = "Approved: no: round-2/ redraws round-1/ (screens/list.html changed); the owner approves it again"
R2 = "case/design/round-2"
HEAD2 = [f"Round: {R2}/", f"Board: {R2}/board-writes.json", f"Decision page: {R2}/decide.html"]
APPROVAL = '- (design board, December 7th, 2026, owner) "Approved: all"\n'
Q1_PICKED = '- (decision page, December 7th, 2026, owner, Q1 picked) "On a small server the office already has"\n'


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def swap(path, old, new):
    text = read(path)
    assert old in text, old
    write(path, text.replace(old, new, 1))


def change(rnd, how):
    """Change the copied round one way before finish.py runs."""
    if how == "unbuilt":
        os.remove(os.path.join(rnd, "decide.html"))
        os.remove(os.path.join(rnd, "board-writes.json"))
    if how == "board edited":
        swap(os.path.join(rnd, "board.md"), "newest first: what it is", "newest on top: what it is")
    if how == "decisions edited":
        swap(os.path.join(rnd, "decisions.md"), "Why: You'd see what has waited longest.", "Why: You'd see the oldest.")
    if how == "decided":
        d = dec.parse(read(os.path.join(rnd, "decisions.md")))
        dec.apply(d, "P1: reject\nQ1: pick", "December 7th, 2026")
        write(os.path.join(rnd, "decisions.md"), dec.render(d))
    if how == "no title":
        swap(os.path.join(rnd, "board.md"), "# Board: Found It\n", "")
    if how == "no decisions":
        os.remove(os.path.join(rnd, "decisions.md"))
    said = os.path.join(os.path.dirname(rnd), "said.md")
    if how == "approved":
        write(said, read(said) + APPROVAL)
    if how in ("carried", "redrawn"):
        # round 1 approved, then a revision from one call that draws nothing new (or, redrawn, changes a screen)
        write(said, read(said) + APPROVAL + Q1_PICKED)
        r2 = os.path.join(os.path.dirname(rnd), "round-2")
        shutil.copytree(rnd, r2)
        write(os.path.join(r2, "calls.md"), "Q1: pick\n")
        d = dec.parse(read(os.path.join(r2, "decisions.md")))
        dec.apply(d, "Q1: pick", "December 7th, 2026")
        write(os.path.join(r2, "decisions.md"), dec.render(d))
        swap(os.path.join(r2, "stands.md"), "## Wants\n", '## Wants\n- Kept on a small server: "On a small server the '
             'office already has" (decision page, December 7th, 2026, owner, Q1 picked)\n')
        if how == "redrawn":
            swap(os.path.join(r2, "screens", "list.html"), "</body>", "<p>On the small server</p></body>")


# (row, case, how the round is changed, extra args, exit code, the lines printed)
ROWS = [
    ("a round that passes: the fixed lines, open items in file order", "revise-found-it", None, [], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("the round given with a trailing slash: printed once, with it", "revise-found-it", "slash", [], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("decide.html and board-writes.json missing: built, then checked", "revise-found-it", "unbuilt", [], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("board.md changed after board-writes.json: rebuilt, then checked", "revise-found-it", "board edited", [], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("decisions.md changed after decide.html: rebuilt, then checked", "revise-found-it", "decisions edited", [], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("the decisions link given: passed to board.py", "revise-found-it", None, ["--decisions-link", URL], 0,
     HEAD + [P1, P2, Q1, NO, OK]),
    ("decided items aren't open: only P2 is listed", "revise-found-it", "decided", [], 0, HEAD + [P2, NO, OK]),
    ("a round with leftovers: check-design.py's FAILs first, then its last line", "clean-residuals", None, [], 1,
     ['FAIL check-design.py: row 3 rests on words listed under ## Replaced: "When someone picks it up, delete it."',
      "FAIL check-design.py: screens/list-desktop.html shows a Ruled out term: sign in",
      "FAIL check-design.py: screens/list.html shows a Ruled out term: sign in"]
     + HEAD + ["P1: Each item shows how many days it has been in the box. Pick: accept",
               'Q2: Does "Whoever finds something adds it: what it is, where they found it, and a photo if they can."'
               ' still stand after "On the list, show each photo small, to the left of what it is."? Pick: Yes, it still stands',
               NO, "check-design.py: FAILS: 3"]),
    ("board.md that doesn't parse: board.py's FAIL and check-design.py's", "revise-found-it", "no title", [], 1,
     ["FAIL board.py: board.md has no `# Board: <app>` title",
      "FAIL check-design.py: board.md has no `# Board: <app>` title"] + HEAD + [P1, P2, Q1, NO, "check-design.py: FAILS: 1"]),
    ("no decisions.md: no items, and the check fails", "revise-found-it", "no decisions", [], 1,
     ["FAIL check-design.py: no decisions.md"] + HEAD + [NO, "check-design.py: FAILS: 1"]),
    ("approved, nothing after it: approved", "revise-found-it", "approved", [], 0, HEAD + [P1, P2, Q1, YES, OK]),
    ("a revision after the approval that draws nothing new: the approval carries over", "revise-found-it", "carried",
     [], 0, HEAD2 + [P1, P2, CARRIED, OK]),
    ("a revision after the approval that changes a screen: approved again", "revise-found-it", "redrawn", [], 0,
     HEAD2 + [P1, P2, REDRAWN, OK]),
]


class TestFinish(unittest.TestCase):
    def test_rows(self):
        for name, case, how, args, code, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                shutil.copytree(os.path.join(CASES, case, "case"), os.path.join(root, "case"))
                change(os.path.join(root, R), how)
                at = R2 if how in ("carried", "redrawn") else R
                rnd = os.path.join(root, at)
                p = subprocess.run([sys.executable, FINISH, at + ("/" if how == "slash" else "")] + args,
                                   cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(p.stdout.splitlines(), want)
                if code == 0:
                    # what finish.py built is what the scripts build from the round as it is now
                    built = os.path.join(root, "built.html")
                    dec.page(dec.parse(read(os.path.join(rnd, "decisions.md"))), built)
                    self.assertEqual(read(built), read(os.path.join(rnd, "decide.html")))
                    self.assertEqual(URL in read(os.path.join(rnd, "board-writes.json")), bool(args))

    def test_usage(self):
        for args in ([], ["a", "b"], ["--decisions-link"], ["--x", "a"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, FINISH] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
