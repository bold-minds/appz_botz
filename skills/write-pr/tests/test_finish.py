"""Unit test: finish.py runs check-pr.py and prints the reply's fixed lines; on a missing input, only the `Missing:` lines.
No model.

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
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestFinish(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="write-pr-unit-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def finish(self, e):
        p = subprocess.run([sys.executable, FINISH, *setup.args_of(e)], cwd=self.dir, capture_output=True, text=True)
        return p.returncode, p.stdout.splitlines()

    def test_a_task_right(self):
        e = setup.right(os.path.join(CASES, "scenario"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines, ["File: case/tasks/T2/pr.md", "Title: M1 T2: add a thing and show the counts",
                                 "check-pr.py: FAILS: 0", "Ready: yes"])
        self.assertEqual(self.finish(e)[1], lines, "run twice, the same")

    def test_a_revise_names_its_changes(self):
        e = setup.right(os.path.join(CASES, "revise-comment"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines[2], "Changes: case/tasks/T2/pr-changes.md")

    def test_a_failure_comes_first_and_the_task_isnt_ready(self):
        e = setup.right(os.path.join(CASES, "scenario"), self.dir)
        pr = os.path.join(self.dir, "case", "tasks", "T2", "pr.md")
        text = read(pr).replace("M1 T2: add a thing", "M1 T3: add a thing")
        with open(pr, "w", encoding="utf-8") as f:
            f.write(text)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertTrue(lines[0].startswith("FAIL check-pr.py: title: "), lines)
        self.assertEqual(lines[-2:], ["check-pr.py: FAILS: 1", "Ready: no"])

    def test_a_missing_input_prints_only_its_lines(self):
        e = setup.right(os.path.join(CASES, "chaos-no-report"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual((code, lines), (1, ["Missing: case/tasks/T2/report.md: write-code's report for T2"]))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T2", "pr.md")))


if __name__ == "__main__":
    unittest.main()
