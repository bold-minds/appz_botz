"""Unit test: scripts/finish.py runs trace.py milestones, decisions.py check, decisions.py page, plan_page.py and
check-milestones.py in order, and prints the reply's fixed lines, what failed first. One table test on copies of the
revise case's frozen folder, each changed one way; the command run as the skill runs it, from the folder above it.
No model; about a second.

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
PLAN_PAGE = os.path.join(SCRIPTS, "plan_page.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")

spec = importlib.util.spec_from_file_location(
    "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

RND, REQ, SYS = "case/design/round-1", "case/requirements", "case/system"
APPROVAL = '- (plan page, December 8th, 2026, owner) "Approved: all"\n'
AS_APPROVED = 'Approved: yes: "Approved: all" in approved.md; the plan is as approved'
CARRIED = "Approved: yes: carried over; only parts and arrows renamed to the tech design's since"
NOT_APPROVED = ('Approved: no: "- `add-and-see`: Add a found item with its photo, and find it at the t" isn\'t '
                "as the owner approved it; the owner approves the plan again")
FILES = "Files: case/plan/data/"
PUBLISH, NOTHING = "Publish: plan.html; decide.html with the db capability", "Publish: plan.html; nothing to decide"
Q1 = "Q1: How do the office's phones get to the board? Pick: Its web address, shared in the office's thread"
M1 = "M1: Add what you find and see the box — add-and-see"
M2 = "M2: Mark items claimed — claim-an-item, days-in-the-box"
TRACE, DCHECK, CHECK = "trace.py milestones: GAPS: 0", "decisions.py check: FAILS: 0", "check-milestones.py: FAILS: 0"
OPEN = [FILES, PUBLISH, Q1, M1, M2, TRACE, DCHECK, CHECK, "Ready: no"]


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
    ms, decisions = os.path.join(data, "milestones.md"), os.path.join(data, "decisions.md")
    if how == "plan unbuilt":
        os.remove(os.path.join(data, "plan.html"))
    if how == "decide unbuilt":
        os.remove(os.path.join(data, "decide.html"))
    if how == "milestones edited":
        swap(ms, "see it at the top of In the box", "find it at the top of In the box")
    if how == "decided":
        d = dec.parse(read(decisions))
        dec.apply(d, "Q1: pick", "December 8th, 2026")
        write(decisions, dec.render(d))
    if how == "nothing to decide":
        write(decisions, "# Decisions: Found It\n\n## Proposals\n\n## Questions\n")
    if how == "id twice":
        swap(ms, "Requirements: A2, A4", "Requirements: A2, A4, A1")
    if how == "decisions bad":
        swap(decisions, "Why: Everyone in the office reads the thread.\n", "")
    if how == "ruled-out term":
        swap(ms, "when its owner picks it up.\n", "when its owner picks it up, with no need to confirm first.\n")
    if how == "frame serves nothing":
        swap(ms, "the items stay (A5)", "the items stay")
    if how == "no decisions":
        os.remove(decisions)
    if how and how.startswith("approved"):  # the owner approved the plan as it was, then it changed this way
        write(os.path.join(data, "approved.md"), APPROVAL)
        shutil.copy(ms, os.path.join(data, "approved-milestones.md"))
        if how == "approved, parts renamed":
            swap(ms, "- changes `items` in `Items program`: keeps which items are claimed",
                 "- changes `items` in `Items program`: keeps the claims")
        if how == "approved, a flow changed":
            swap(ms, "see it at the top of In the box", "find it at the top of In the box")
    if how == "only a copy":
        shutil.copy(ms, os.path.join(data, "approved-milestones.md"))


# (row, how data/ is changed, exit code, the lines printed)
ROWS = [
    ("a folder that passes, a question open: the fixed lines, the open question, each milestone, Ready: no",
     None, 0, OPEN),
    ("the folder given with a trailing slash: printed once, with it", "slash", 0, OPEN),
    ("plan.html missing: built", "plan unbuilt", 0, OPEN),
    ("decide.html missing: built", "decide unbuilt", 0, OPEN),
    ("milestones.md changed after plan.html: rebuilt", "milestones edited", 0, OPEN),
    ("every question decided: no question line, nothing to decide, Ready: yes", "decided", 0,
     [FILES, NOTHING, M1, M2, TRACE, DCHECK, CHECK, "Ready: yes"]),
    ("no question: nothing to decide, Ready: yes", "nothing to decide", 0,
     [FILES, NOTHING, M1, M2, TRACE, DCHECK, CHECK, "Ready: yes"]),
    ("an id placed twice: trace.py's GAP first, then its last line", "id twice", 1,
     ["FAIL trace.py milestones: GAP milestones: requirement A1 is placed 2 times: Milestone 1, Milestone 2",
      FILES, PUBLISH, Q1, M1, M2, "trace.py milestones: GAPS: 1", DCHECK, CHECK, "Ready: no"]),
    ("decisions.md not in its form: decisions.py check's FAIL first, then its last line", "decisions bad", 1,
     ["FAIL decisions.py check: Q1 has no `Why:` line", FILES, PUBLISH, Q1, M1, M2, TRACE,
      "decisions.py check: FAILS: 1", CHECK, "Ready: no"]),
    ("a Ruled out term: check-milestones.py's FAILs first, then its last line", "ruled-out term", 1,
     ["FAIL check-milestones.py: term: milestones.md line 26 uses a Ruled out term: confirm first",
      "FAIL check-milestones.py: term: plan.html's text uses a Ruled out term: confirm first",
      FILES, PUBLISH, Q1, M1, M2, TRACE, DCHECK, "check-milestones.py: FAILS: 2", "Ready: no"]),
    ("a Frame line serving no requirement: check-milestones.py's FAIL first", "frame serves nothing", 1,
     ["FAIL check-milestones.py: serves: Frame line `update` names no requirement it serves: end it `(A<n>, A<n>)`",
      FILES, PUBLISH, Q1, M1, M2, TRACE, DCHECK, "check-milestones.py: FAILS: 1",
      "Ready: no"]),
    # whether the owner's approval stands, printed only when the plan has one (approved.md)
    ("approved, the plan as approved: Approved: yes before Ready", "approved", 0, OPEN[:-1] + [AS_APPROVED, "Ready: no"]),
    ("approved, then only a part renamed: the approval carried over", "approved, parts renamed", 0,
     OPEN[:-1] + [CARRIED, "Ready: no"]),
    ("approved, then a flow changed: Approved: no", "approved, a flow changed", 0, OPEN[:-1] + [NOT_APPROVED, "Ready: no"]),
    ("a copy of the plan but no approved.md: no Approved: line", "only a copy", 0, OPEN),
]


class TestFinish(unittest.TestCase):
    def test_rows(self):
        for name, how, code, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                shutil.copytree(CASE, os.path.join(root, "case"))
                data = os.path.join(root, "case", "plan", "data")
                change(data, how)
                p = subprocess.run([sys.executable, FINISH, "case/plan/" if how == "slash" else "case/plan", RND, REQ,
                                    SYS], cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(p.stdout.splitlines(), want)
                # the pages are what the scripts make of the files as they are now
                built = os.path.join(root, "built.html")
                dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), built)
                self.assertEqual(read(built), read(os.path.join(data, "decide.html")))
                subprocess.run([sys.executable, PLAN_PAGE, os.path.join(data, "milestones.md"), built], check=True,
                               capture_output=True)
                self.assertEqual(read(built), read(os.path.join(data, "plan.html")))

    def test_decisions_missing(self):
        """No decisions.md: the step that can't read it fails, and so does finish.py."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            change(os.path.join(root, "case", "plan", "data"), "no decisions")
            p = subprocess.run([sys.executable, FINISH, "case/plan", RND, REQ, SYS], cwd=root, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertTrue(any(l.startswith("FAIL decisions.py check: ") for l in p.stdout.splitlines()), p.stdout)
            self.assertEqual(p.stdout.splitlines()[-1], "Ready: no")

    def test_no_milestone(self):
        """A milestones.md with no milestone: plan_page.py can't build the page, and finish.py fails."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            write(os.path.join(root, "case", "plan", "data", "milestones.md"), "# Milestones: Found It\n")
            p = subprocess.run([sys.executable, FINISH, "case/plan", RND, REQ, SYS], cwd=root, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn("FAIL plan_page.py: ERROR: ", p.stdout)
            self.assertEqual(p.stdout.splitlines()[-1], "Ready: no")

    def test_usage(self):
        # the tech design's folder is needed: three arguments, as before it, are a usage error
        for args in ([], ["case"], ["a", "b"], ["a", "b", "c"], ["a", "b", "c", "d", "e"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, FINISH] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
