"""Unit test: report.py makes a task's report.md ready to fill with the edit tool (a hook may refuse a whole-file write
to report.md): the title and empty sections when there is none; revising, `## Fixes` added before `## Built`; nothing
changed otherwise. No model.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, "..", "scripts", "report.py")
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestReport(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="write-code-report-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.tasks = os.path.join(self.dir, "case", "tasks")

    def report(self, tid="T2"):
        p = subprocess.run([sys.executable, REPORT, self.tasks, tid], capture_output=True, text=True)
        return p.returncode, p.stdout.strip()

    def test_writes_the_title_and_sections_when_there_is_none(self):
        setup.case(os.path.join(CASES, "scenario-foundation-merged"), self.dir)
        code, out = self.report()
        self.assertEqual((code, out), (0, f"Report: {self.tasks}/T2/report.md: written"))
        self.assertEqual(read(os.path.join(self.tasks, "T2", "report.md")),
                         "# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts\n\n"
                         "## Behavior tests\n\n## Unit tests\n")

    def test_an_e2e_task_gets_its_sections(self):
        setup.case(os.path.join(CASES, "e2e-task"), self.dir)
        self.report("T4")
        text = read(os.path.join(self.tasks, "T4", "report.md"))
        self.assertIn("## Behavior tests\nnone\n\n## E2E tests\n\n## Chaos tests\n\n## Unit tests\n", text)

    def test_revising_adds_fixes_before_built_once(self):
        e = setup.right(os.path.join(CASES, "scenario-foundation-merged"), self.dir, validate=False)
        path = os.path.join(self.tasks, "T2", "report.md")
        before = read(path)
        self.assertEqual(self.report()[1], f"Report: {self.tasks}/T2/report.md: unchanged")
        pushed = setup.commit_ids(os.path.join(self.dir, "case", "repo"), "task/m1-t2")["head"]
        with open(os.path.join(self.tasks, "T2", "fixes.md"), "w", encoding="utf-8") as f:
            f.write(f"# Fixes: M1 T2, on {pushed[:12]}\n\n- `line-101`: errors to the error stream\n")
        self.assertEqual(self.report()[1], f"Report: {self.tasks}/T2/report.md: ## Fixes added")
        self.assertEqual(read(path), before.replace("\n## Built", "\n## Fixes\n\n## Built", 1))
        self.assertEqual(self.report()[1], f"Report: {self.tasks}/T2/report.md: unchanged")
        self.assertEqual(e["task"], "T2")

    def test_no_such_task(self):
        setup.case(os.path.join(CASES, "scenario-foundation-merged"), self.dir)
        self.assertEqual(self.report("T9"), (1, "FAIL report: no ### T9: in tasks.md"))


if __name__ == "__main__":
    unittest.main()
