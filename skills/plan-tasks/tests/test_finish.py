"""Unit test: finish.py builds the pages, runs check-tasks.py on the folder as it is, and prints each FAIL, then the
reply's fixed lines. On a copy of the revise case's folder (Found It's milestone 1). No model; seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
REVISE = os.path.join(HERE, "cases", "revise-found-it")
ARGS = ["case/plan", "1", "case/stories", "case/system", "case/requirements", "case/design/round-1"]
TASKS = [
    "T1: frame — about 150 lines, 1 test, waits on nothing",
    "T2: part `screens` in `Board` — about 160 lines, 3 tests, waits on T1",
    "T3: part `items client` in `Board` — about 50 lines, 0 tests, waits on T1",
    "T4: part `routes` in `Items program` — about 90 lines, 0 tests, waits on T1",
    "T5: part `items` in `Items program` — about 120 lines, 1 test, waits on T1",
    "T6: attach (1) `Board` -> `Items program` — about 80 lines, 2 tests, waits on T1, T3, T4",
    "T7: attach (2) `Items program` -> `Item files` — about 70 lines, 2 tests, waits on T1, T5",
    "T8: attach (a) `screens` -> `items client` — about 60 lines, 2 tests, waits on T1, T2, T3",
    "T9: attach (b) `routes` -> `items` — about 60 lines, 2 tests, waits on T1, T4, T5",
    "Scenarios: 6: part 4, attach 1, flow 1",
]
Q = ("# Decisions: Found It\n\n## Proposals\n\n## Questions\n\n### Q1\nQuestion: Which phone browser do the flows run in?\n"
     "Blocks: The flow tests.\nPick: The phones' own browser engine\nWhy: The office's phones are one kind.\n"
     "Status: {status}\n")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Finish(unittest.TestCase):
    def run_finish(self, change=None, folder="case/tasks", cwd_in=None):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
            if change:
                change(os.path.join(tmp, "case", "tasks", "data"))
            cwd = os.path.join(tmp, cwd_in) if cwd_in else tmp
            args = ARGS if not cwd_in else [".." + a[4:] if a.startswith("case/") else a for a in ARGS]
            p = subprocess.run([sys.executable, FINISH, folder, *args], cwd=cwd, capture_output=True, text=True)
            data = os.path.join(tmp, "case", "tasks", "data")
            built = {n: os.path.isfile(os.path.join(data, n)) for n in ("tasks.html", "decide.html")}
            page = read(os.path.join(data, "tasks.html")) if built["tasks.html"] else ""
            return p.returncode, p.stdout.splitlines(), built, page, tmp

    def test_right(self):
        code, out, built, _, _ = self.run_finish()
        self.assertEqual(out, ["Files: case/tasks/data/", "Publish: tasks.html; nothing to decide"] + TASKS
                         + ["check-tasks.py: FAILS: 0", "Ready: yes"])
        self.assertEqual(code, 0)
        self.assertEqual(built, {"tasks.html": True, "decide.html": False})

    def test_approval_recorded(self):
        def approve(d, then=""):
            write(os.path.join(d, "approved.md"), '- (chat, December 8th, 2026, owner) "milestone 1 lgtm"\n')
            write(os.path.join(d, "approved-tasks.md"), read(os.path.join(d, "tasks.md")) + then)
        code, out, _, _, _ = self.run_finish(approve)
        self.assertEqual(out[-3:], ["check-tasks.py: FAILS: 0", 'Approved: yes: the owner\'s "milestone 1 lgtm" in '
                                    'approved.md; tasks.md is as approved', "Ready: yes"])
        self.assertEqual(code, 0)
        code, out, _, _, _ = self.run_finish(lambda d: approve(d, "\n"))
        self.assertEqual(out[-2], "Approved: no: tasks.md isn't approved-tasks.md, as the owner approved it; the "
                                  "owner approves the tasks again")
        _, out, _, _, _ = self.run_finish()
        self.assertFalse(any(l.startswith("Approved: ") for l in out))

    def test_open_question(self):
        code, out, built, _, _ = self.run_finish(lambda d: write(os.path.join(d, "decisions.md"),
                                                                 Q.format(status="open")))
        self.assertEqual(out[:3], ["Files: case/tasks/data/", "Publish: tasks.html; decide.html with the db capability",
                                   "Q1: Which phone browser do the flows run in? Pick: The phones' own browser engine"])
        self.assertEqual(out[-1], "Ready: no")
        self.assertEqual(code, 0)
        self.assertTrue(built["decide.html"])

    def test_answered_question(self):
        code, out, _, _, _ = self.run_finish(lambda d: write(os.path.join(d, "decisions.md"), Q.format(
            status="answered: The phones' own browser engine") + "Decided: December 9th, 2026\n"))
        self.assertEqual(out[1], "Publish: tasks.html; nothing to decide")
        self.assertFalse(any(l.startswith("Q1:") for l in out))
        self.assertEqual((code, out[-1]), (0, "Ready: yes"))

    def test_decisions_bad(self):
        code, out, _, _, _ = self.run_finish(lambda d: write(os.path.join(d, "decisions.md"), Q.format(
            status="open").replace("Why: The office's phones are one kind.\n", "")))
        self.assertTrue(out[0].startswith("FAIL decisions.py check: "))
        self.assertEqual((code, out[-1]), (1, "Ready: no"))

    def test_fail_first(self):
        def brk(d):
            write(os.path.join(d, "tasks.md"), read(os.path.join(d, "tasks.md")).replace("Lines: about 50",
                                                                                         "Lines: about 500"))
        code, out, _, _, _ = self.run_finish(brk)
        self.assertEqual(out[0], "FAIL check-tasks.py: lines: T3 is about 500 lines: each task is about 300 at most, "
                                 "tests included")
        self.assertIn("T3: part `items client` in `Board` — about 500 lines, 0 tests, waits on T1", out)
        self.assertEqual(out[-2:], ["check-tasks.py: FAILS: 1", "Ready: no"])
        self.assertEqual(code, 1)

    def test_page_rebuilt_from_the_file_as_it_is(self):
        def brk(d):
            write(os.path.join(d, "tasks.md"), read(os.path.join(d, "tasks.md")).replace(
                "list() and add(item, photo), each answer", "list() and add(item, photo) and nothing else, each answer"))
        _, _, _, page, _ = self.run_finish(brk)
        self.assertIn("and nothing else", page)

    def test_no_tasks(self):
        code, out, _, _, _ = self.run_finish(lambda d: os.remove(os.path.join(d, "tasks.md")))
        self.assertIn("FAIL check-tasks.py: form: no data/tasks.md", out)
        self.assertTrue(any(l.startswith("FAIL tasks_page.py: ") for l in out))
        self.assertEqual((code, out[-1]), (1, "Ready: no"))

    def test_from_inside_the_folder(self):
        code, out, _, _, tmp = self.run_finish(folder=".", cwd_in="case/tasks")
        self.assertEqual(out[0], f"Files: {os.path.join(tmp, 'case', 'tasks')}/data/")
        self.assertEqual((code, out[-1]), (0, "Ready: yes"))

    def test_usage(self):
        p = subprocess.run([sys.executable, FINISH, "x"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
