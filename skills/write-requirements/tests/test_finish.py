"""Unit test: scripts/finish.py runs trace.py requirements, decisions.py check, decisions.py page and
check-requirements.py in order, and prints the reply's fixed lines, what failed first. One table test on copies of
the revise case's frozen folder, each changed one way; the command run as the skill runs it, from the folder above
it. No model; well under a second.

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
SCRIPTS = os.path.join(HERE, "..", "scripts")
FINISH = os.path.join(SCRIPTS, "finish.py")
CASE = os.path.join(HERE, "cases", "e2e-revise-found-it", "case")

spec = importlib.util.spec_from_file_location("decisions", os.path.join(SCRIPTS, "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

RND = "case/design/round-1"
FILES, PUBLISH, NOTHING = "Files: case/data/", "Publish: decide.html with the db capability", "Publish: nothing to decide"
P1 = "P1: An item marked claimed by mistake can be put back on the board. Pick: accept"
P2 = "P2: Items left in the box for 30 days are listed for donation. Pick: reject"
Q1 = ("Q1: Does the board show who found each item? Pick: No, only what it is, where it was found and its days in "
      "the box")
TRACE, DCHECK, CHECK = "trace.py requirements: GAPS: 0", "decisions.py check: FAILS: 0", "check-requirements.py: FAILS: 0"
OPEN = [FILES, PUBLISH, P1, P2, Q1, TRACE, DCHECK, CHECK, "Ready: no"]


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


def change(data, how):
    """Change the copied data/ one way before finish.py runs."""
    req, decisions = os.path.join(data, "requirements.md"), os.path.join(data, "decisions.md")
    if how == "unbuilt":
        os.remove(os.path.join(data, "decide.html"))
    if how == "decisions edited":
        swap(decisions, "Why: The box fills up.", "Why: The box gets full.")
    if how == "decided":
        d = dec.parse(read(decisions))
        dec.apply(d, "P1: accept\nP2: reject\nQ1: pick", "December 8th, 2026")
        write(decisions, dec.render(d))
    if how == "nothing to decide":
        write(decisions, "# Decisions: Found It\n\n## Proposals\n\n## Questions\n")
    if how == "row unnamed":
        swap(req, "From: screens/report.html (2. Add a found item)\n", "")
    if how == "decisions bad":
        swap(decisions, "Why: The box fills up.\n", "")
    if how == "quote not in said":
        swap(req, "shows what's in the box.\" (msg 1", "shows everything in the box.\" (msg 1")
    if how == "no decisions":
        os.remove(decisions)


# (row, how data/ is changed, exit code, the lines printed)
ROWS = [
    ("a folder that passes, items open: the fixed lines, open items in file order, Ready: no", None, 0, OPEN),
    ("the folder given with a trailing slash: printed once, with it", "slash", 0, OPEN),
    ("decide.html missing: built", "unbuilt", 0, OPEN),
    ("decisions.md changed after decide.html: rebuilt", "decisions edited", 0, OPEN),
    ("every item decided: no item lines, the page still published, Ready: yes", "decided", 0,
     [FILES, PUBLISH, TRACE, DCHECK, CHECK, "Ready: yes"]),
    ("no proposal or question: nothing to decide, Ready: yes", "nothing to decide", 0,
     [FILES, NOTHING, TRACE, DCHECK, CHECK, "Ready: yes"]),
    ("a screen row named by no From: line: trace.py's GAP first, then its last line", "row unnamed", 1,
     ["FAIL trace.py requirements: GAP requirements: board row 2. Add a found item (`screens/report.html`) is named "
      "by no requirement's From: line", FILES, PUBLISH, P1, P2, Q1, "trace.py requirements: GAPS: 1", DCHECK, CHECK,
      "Ready: no"]),
    ("decisions.md not in its form: decisions.py check's FAIL first, then its last line", "decisions bad", 1,
     ["FAIL decisions.py check: P2 has no `Why:` line", FILES, PUBLISH, P1, P2, Q1, TRACE,
      "decisions.py check: FAILS: 1", CHECK, "Ready: no"]),
    ("a quote not in said.md: check-requirements.py's FAIL first, then its last line", "quote not in said", 1,
     ["FAIL check-requirements.py: A1 quotes 'I want a board on our phones that shows everything in the bo' "
      "(msg 1, office manager), which isn't word for word in said.md on that line",
      FILES, PUBLISH, P1, P2, Q1, TRACE, DCHECK, "check-requirements.py: FAILS: 1", "Ready: no"]),
]


class TestFinish(unittest.TestCase):
    def test_rows(self):
        for name, how, code, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                shutil.copytree(CASE, os.path.join(root, "case"))
                data = os.path.join(root, "case", "data")
                change(data, how)
                p = subprocess.run([sys.executable, FINISH, "case/" if how == "slash" else "case", RND],
                                   cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(p.stdout.splitlines(), want)
                # decide.html is what decisions.py page makes of decisions.md as it is now
                built = os.path.join(root, "built.html")
                dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), built)
                self.assertEqual(read(built), read(os.path.join(data, "decide.html")))

    def test_decisions_missing(self):
        """No decisions.md: the step that can't read it fails, and so does finish.py."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            change(os.path.join(root, "case", "data"), "no decisions")
            p = subprocess.run([sys.executable, FINISH, "case", RND], cwd=root, capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertTrue(any(l.startswith("FAIL decisions.py check: ") for l in p.stdout.splitlines()), p.stdout)

    def test_since(self):
        """--since <earlier round> goes to check-requirements.py: a round with the same stands.md passes, one with no
        stands.md fails it."""
        for since, code, last in (("case/design/round-1", 0, CHECK), ("case/design/round-0", 1,
                                                                        "check-requirements.py: FAILS: 1")):
            with self.subTest(since), tempfile.TemporaryDirectory() as root:
                shutil.copytree(CASE, os.path.join(root, "case"))
                os.makedirs(os.path.join(root, since), exist_ok=True)
                p = subprocess.run([sys.executable, FINISH, "case", RND, "--since", since], cwd=root,
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertIn(last, p.stdout.splitlines())

    def test_usage(self):
        for args in ([], ["case"], ["a", "b", "c"], ["a", "b", "--since"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, FINISH] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
