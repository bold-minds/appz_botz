"""Unit test: scripts/finish.py runs check-story.py, trace.py scenarios, decisions.py check and decisions.py page in
order, and prints the reply's fixed lines, what failed first. One table test on copies of the revise case's frozen
folder, each changed one way; the command run as the skill runs it, from the folder above the case. No model; about a
second.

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
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")

spec = importlib.util.spec_from_file_location(
    "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

ARGS = ["case/stories", "case/plan", "1", "case/requirements", "case/design/round-1"]
FILES = "Files: case/stories/"
PUBLISH = "Publish: stories.html; decide.html with the db capability"
NOTHING = "Publish: stories.html; nothing to decide"
STORIES = ["01: Add a found item — 3 scenarios", "02: See what's in the box — 2 scenarios",
           "03: Mark an item claimed — 2 scenarios"]
P1 = ("P1: When the board can't reach the office's server, the item isn't added and the board says so, so they can add "
      "it again. Pick: accept")
Q1 = "Q1: What does In the box show once an item is marked claimed? Pick: The item leaves In the box"
TRACE, CHECK = "trace.py scenarios: GAPS: 0", "check-story.py: FAILS: 0"
OPEN = [FILES, PUBLISH] + STORIES + [P1, Q1, TRACE, CHECK, "Ready: no"]
DONE = [FILES, NOTHING] + STORIES + [TRACE, CHECK, "Ready: yes"]
S2 = "02-see-whats-in-the-box.md"
NEWEST = 'Then "Grey wool scarf" is listed above "Blue umbrella" (A1)'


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


def change(folder, how):
    """Change the copied stories folder one way before finish.py runs."""
    decisions = os.path.join(folder, "decisions.md")
    if how == "decide unbuilt":
        os.remove(os.path.join(folder, "decide.html"))
    if how == "decided":
        d = dec.parse(read(decisions))
        dec.apply(d, "P1: accept\nQ1: pick", "December 9th, 2026")
        write(decisions, dec.render(d))
    if how == "only P1 open":
        d = dec.parse(read(decisions))
        dec.apply(d, "Q1: pick", "December 9th, 2026")
        write(decisions, dec.render(d))
    if how == "nothing to decide":
        write(decisions, "# Decisions: Found It\n\n## Proposals\n\n## Questions\n")
    if how == "ruled-out term":
        swap(os.path.join(folder, S2), NEWEST, NEWEST.replace(" (A1)", ", confirm first (A1)"))
    if how == "id unnamed":
        swap(os.path.join(folder, "01-add-a-found-item.md"), "kept on the office's server (A1, A5)",
             "kept on the office's server (A1)")
        swap(os.path.join(folder, "03-mark-an-item-claimed.md"), "Then the board keeps it as claimed (A4, A5)",
             "Then the board keeps it as claimed (A4)")
    if how == "decisions bad":
        swap(decisions, "Why: In the box shows what is still waiting there.\n", "")
    if how == "no decisions":
        os.remove(decisions)
    if how == "plan changed since approved":
        swap(os.path.join(folder, "..", "plan", "data", "milestones.md"), "- `claim-an-item`: Open an item",
             "- `claim-an-item`: Find an item")
    if how == "scenario added":
        swap(os.path.join(folder, S2), NEWEST + "\n",
             NEWEST + '\n3. Given "Blue umbrella" has waited 3 days, When anyone opens the board, Then it says 3 days '
                      '(A2)\n')


# (row, how the folder is changed, exit code, the lines printed)
ROWS = [
    ("right: a proposal and a question open", None, 0, OPEN),
    ("decided", "decided", 0, DONE),
    ("only a proposal open: still something to decide", "only P1 open", 0,
     [FILES, PUBLISH] + STORIES + [P1, TRACE, CHECK, "Ready: no"]),
    ("nothing to decide", "nothing to decide", 0, DONE),
    ("decide.html not built yet: built", "decide unbuilt", 0, OPEN),
    ("a scenario added: its count", "scenario added", 0,
     [FILES, PUBLISH, STORIES[0], "02: See what's in the box — 3 scenarios", STORIES[2], P1, Q1, TRACE, CHECK,
      "Ready: no"]),
    ("a story failing check-story.py", "ruled-out term", 1,
     ["FAIL check-story.py: term: 02-see-whats-in-the-box.md line 13 uses a Ruled out term: confirm first",
      FILES, PUBLISH] + STORIES + [P1, Q1, TRACE, "check-story.py: FAILS: 1", "Ready: no"]),
    ("an id of the milestone named by no scenario", "id unnamed", 1,
     ["FAIL trace.py scenarios: GAP scenarios: requirement A5 is named by no scenario nor by the `## Shown by the whole "
      "milestone` list", FILES, PUBLISH] + STORIES
     + [P1, Q1, "trace.py scenarios: GAPS: 1", CHECK, "Ready: no"]),
    # the plan's approval as plan-milestones' `check-milestones.py --approved` judges it, not approved.md alone
    ("the plan changed since the owner approved it", "plan changed since approved", 1,
     ["FAIL check-milestones.py --approved: Approved: no: \"- `claim-an-item`: Find an item from In the box and tap "
      "Mark claimed w\" isn't as the owner approved it; the owner approves the plan again", FILES, PUBLISH] + STORIES
     + [P1, Q1, TRACE, CHECK, "Ready: no"]),
    ("decisions.md not in its form", "decisions bad", 1,
     ["FAIL decisions.py check: Q1 has no `Why:` line", FILES, PUBLISH] + STORIES + [P1, Q1, TRACE, CHECK,
                                                                                     "Ready: no"]),
]


class TestFinish(unittest.TestCase):
    def run_finish(self, how, cwd=None, args=ARGS):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copytree(CASE, os.path.join(tmp, "case"))
        change(os.path.join(tmp, "case", "stories"), how)
        p = subprocess.run([sys.executable, FINISH] + args, cwd=cwd or tmp, capture_output=True, text=True)
        return tmp, p

    def test_rows(self):
        for name, how, code, want in ROWS:
            with self.subTest(name):
                tmp, p = self.run_finish(how)
                self.assertEqual(p.stdout.splitlines(), want, p.stdout + p.stderr)
                self.assertEqual(p.returncode, code)
                stories = os.path.join(tmp, "case", "stories")
                page = os.path.join(tmp, "page.html")
                dec.page(dec.parse(read(os.path.join(stories, "decisions.md"))), page)
                self.assertEqual(read(os.path.join(stories, "decide.html")), read(page), "decide.html rebuilt")
                self.assertIn("The stories for Found It, Milestone 1", read(os.path.join(stories, "stories.html")))

    def test_no_decisions(self):
        _, p = self.run_finish("no decisions")
        lines = p.stdout.splitlines()
        self.assertEqual(p.returncode, 1)
        self.assertTrue(lines[0].startswith("FAIL decisions.py check: FileNotFoundError"), p.stdout)
        self.assertEqual(lines[-1], "Ready: no")
        self.assertIn(NOTHING, lines)

    def test_run_from_inside_the_folder(self):
        tmp, p = self.run_finish(None, cwd=None, args=ARGS)
        inside = subprocess.run([sys.executable, FINISH, ".", "../plan", "1", "../requirements", "../design/round-1"],
                                cwd=os.path.join(tmp, "case", "stories"), capture_output=True, text=True)
        self.assertEqual(inside.stdout.splitlines()[0], f"Files: {os.path.join(tmp, 'case', 'stories')}/")
        self.assertEqual(inside.stdout.splitlines()[1:], OPEN[1:])

    def test_usage(self):
        p = subprocess.run([sys.executable, FINISH, "a", "b", "x", "c", "d"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
