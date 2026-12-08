"""Unit test: finish.py writes report.md's `## Built` from git and validate.txt, runs check-code.py, and prints each FAIL,
then the reply's fixed lines; on a missing input, only the `Missing:` lines, and nothing written. No model.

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


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class TestFinish(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="write-code-unit-")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def finish(self, e, cwd=None, args=None):
        p = subprocess.run([sys.executable, FINISH, *(args or setup.args_of(e))], cwd=cwd or self.dir,
                           capture_output=True, text=True)
        return p.returncode, p.stdout.splitlines()

    def test_a_part_built_right(self):
        e = setup.right(os.path.join(CASES, "part-framed-repo"), self.dir, validate=False)
        code, lines = self.finish(e)
        wt = os.path.join(self.dir, "case", "repo-m1-t4")
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines, [
            "Report: case/tasks/T4/report.md",
            f"Branch: task/m1-t4 in {wt}, from main at 654ea12b5a26",
            "Commit: b803fa9c842a M1 T4: part `counts` in `Tally`",
            "Pushed: no",
            "Tests: 2: TestCountsAddCountsOneMore, TestCountsListsMostFirst",
            "Lines: 76 changed, estimate about 90",
            "Standard checks: passed on b803fa9c842a",
            "check-code.py: FAILS: 0",
            "Ready: yes"])
        report = read(os.path.join(self.dir, "case", "tasks", "T4", "report.md"))
        self.assertIn("\n## Built\nBranch: `task/m1-t4` from `main` at `654ea12", report)
        self.assertIn("- `counts/counts.go`: +17 -3\n- `counts/counts_test.go`: +56 -0\n", report)
        self.assertIn("Lines: 76 changed (+73 -3), less the standard's own files; estimate about 90\n", report)
        code, again = self.finish(e)
        self.assertEqual(again, lines)
        self.assertEqual(read(os.path.join(self.dir, "case", "tasks", "T4", "report.md")), report,
                         "run twice, the same report")

    def test_the_frame_leaves_out_the_standards_files(self):
        e = setup.right(os.path.join(CASES, "frame-empty-repo"), self.dir, validate=False)
        code, lines = self.finish(e)
        self.assertEqual(code, 0, lines)
        self.assertIn("Lines: 65 changed, estimate about 100", lines)
        self.assertIn("Tests: 1: TestAddAndShow", lines)

    def test_a_second_frame_task_with_no_test(self):
        e = setup.right(os.path.join(CASES, "frame-second-repo"), self.dir, validate=False)
        code, lines = self.finish(e)
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines[0], "Report: case/tasks/T2/report.md")
        self.assertIn("Tests: none", lines)
        self.assertIn("Lines: 29 changed, estimate about 30", lines)
        self.assertEqual(lines[-2:], ["check-code.py: FAILS: 0", "Ready: yes"])

    def test_a_note_and_a_fail_first(self):
        e = setup.right(os.path.join(CASES, "part-framed-repo"), self.dir, validate=False)
        p = os.path.join(self.dir, "case", "tasks", "T4", "report.md")
        write(p, read(p).replace("\n## Built", "\n## Note\nThe order needs a tie-break.\n\n## Built", 1)
              .replace("Red: --- FAIL: TestCountsListsMostFirst", "Red: --- PASS: TestCountsListsMostFirst", 1))
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertTrue(lines[0].startswith("FAIL check-code.py: red: `TestCountsListsMostFirst`"), lines[0])
        self.assertIn("Lines: 76 changed, estimate about 90; noted", lines)
        self.assertEqual(lines[-2:], ["check-code.py: FAILS: 1", "Ready: no"])

    def test_a_question(self):
        e = setup.right(os.path.join(CASES, "chaos-tests-pass-first"), self.dir, validate=False)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertEqual(lines[2:], [
            "Commit: none", "Pushed: no", "Tests: 2: TestCountsAddCountsOneMore, TestCountsListsMostFirst",
            "Lines: 0 changed, estimate about 90", "Standard checks: not run",
            "Q1: T4's tests pass before any of its code: `counts` on main already counts and lists most first. "
            "Pick: Take T4 as built on main, its two tests added in their own commit by the caller",
            "check-code.py: FAILS: 0", "Ready: no"])

    def test_missing_writes_nothing(self):
        e = setup.case(os.path.join(CASES, "chaos-not-approved"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 4)
        self.assertTrue(all(l.startswith("Missing: ") for l in lines), lines)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T6")))

    def test_no_report_yet(self):
        e = setup.case(os.path.join(CASES, "part-framed-repo"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertIn("FAIL check-code.py: form: no T4/report.md in the tasks folder", lines)
        self.assertIn("Branch: none", lines)
        self.assertEqual(lines[-1], "Ready: no")

    def test_full_path_from_inside(self):
        e = setup.right(os.path.join(CASES, "part-framed-repo"), self.dir, validate=False)
        args = setup.args_of(e)
        inside = os.path.join(self.dir, "case")
        args = ["./tasks"] + [args[1]] + [a.replace("case/", "./") if "/" in a else a for a in args[2:]]
        code, lines = self.finish(e, cwd=inside, args=args)
        self.assertEqual(lines[0], f"Report: {os.path.join(inside, 'tasks')}/T4/report.md")

    def test_usage(self):
        p = subprocess.run([sys.executable, FINISH], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
