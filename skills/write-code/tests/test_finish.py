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

# T2's behavior tests, named in plain words as tasks.md names them
ADD, SHOW = "Adding a thing counts one more of it", "Show lists the most counted first"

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

    def test_a_scenario_task_built_right(self):
        e = setup.right(os.path.join(CASES, "scenario-foundation-merged"), self.dir, validate=False)
        ids = setup.commit_ids(os.path.join(self.dir, "case", "repo"), "task/m1-t2")
        base, head = ids["base"], ids["head"]
        n = setup.source_lines(os.path.join(self.dir, "case", "repo"), "task/m1-t2")
        (code_added, code_removed), (test_added, test_removed) = (n["files"]["counts/counts.go"],
                                                                  n["files"]["counts/counts_test.go"])
        code, lines = self.finish(e)
        wt = os.path.join(self.dir, "case", "repo-m1-t2")
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines, [
            "Report: case/tasks/T2/report.md",
            f"Branch: task/m1-t2 in {wt}, from milestone/m1 at {base[:12]}",
            f"Commit: {head[:12]} M1 T2: 01-1, 01-2: add a thing and show the counts",
            "Pushed: no",
            f"Tests: 2: {ADD}, {SHOW}",
            "Units: 3: counts/, commands/, cmd/tally/",
            f"Lines: {n['lines']} changed in source, estimate about 250",
            f"Standard checks: passed on {head[:12]}",
            "check-code.py: FAILS: 0",
            "Ready: yes"])
        report = read(os.path.join(self.dir, "case", "tasks", "T2", "report.md"))
        self.assertIn(f"\n## Built\nBranch: `task/m1-t2` from `milestone/m1` at `{base[:7]}", report)
        self.assertIn(f"- `counts/counts.go`: +{code_added} -{code_removed}\n"
                      f"- `counts/counts_test.go`: +{test_added} -{test_removed}\n", report)
        self.assertIn(f"Lines: {n['lines']} changed in source (+{n['added']} -{n['removed']}), less tests, test data "
                      "and mocks, the standard's own files and README.md; estimate about 250\n", report)
        code, again = self.finish(e)
        self.assertEqual(again, lines)
        self.assertEqual(read(os.path.join(self.dir, "case", "tasks", "T2", "report.md")), report,
                         "run twice, the same report")

    def test_a_revise(self):
        e = setup.right(os.path.join(CASES, "scenario-foundation-merged"), self.dir, validate=False)
        lines = setup.revise(self.dir, e).splitlines()
        pushed = setup.commit_ids(os.path.join(self.dir, "case", "repo"), "task/m1-t2")["before"]
        n = setup.source_lines(os.path.join(self.dir, "case", "repo"), "task/m1-t2")["lines"]
        self.assertEqual(lines[3:], [
            "Pushed: yes", f"Tests: 2: {ADD}, {SHOW}", "Units: 3: counts/, commands/, cmd/tally/",
            f"Lines: {n} changed in source, estimate about 250", f"Standard checks: passed on {lines[2].split()[1]}",
            f"Fixes: 2: line-101, chat-1, on {pushed[:12]}", "check-code.py: FAILS: 0", "Ready: yes"])

    def test_the_foundation_leaves_out_the_standards_files(self):
        e = setup.right(os.path.join(CASES, "foundation-empty-repo"), self.dir, validate=False)
        # source only: go.mod, go.sum, .gitignore and the code; README.md's 2 lines and the tests aren't counted
        files = setup.source_lines(os.path.join(self.dir, "case", "repo"), "task/m1-t1")["files"]
        source = sum(sum(files[p]) for p in ["go.mod", "go.sum", ".gitignore", *(c for u in e["units"]
                                                                                 for c in u["code"])])
        code, lines = self.finish(e)
        self.assertEqual(code, 0, lines)
        self.assertIn(f"Lines: {source} changed in source, estimate about 180", lines)
        self.assertIn("Tests: 1: Tally runs show without an error", lines)
        self.assertIn("Units: 2: commands/, cmd/tally/", lines)

    def test_a_note_and_a_fail_first(self):
        e = setup.right(os.path.join(CASES, "scenario-foundation-merged"), self.dir, validate=False)
        n = setup.source_lines(os.path.join(self.dir, "case", "repo"), "task/m1-t2")["lines"]
        p = os.path.join(self.dir, "case", "tasks", "T2", "report.md")
        write(p, read(p).replace("\n## Built", "\n## Note\nThe order needs a tie-break.\n\n## Built", 1)
              .replace("Red: FAIL\ttally/features [build failed]",
                       "Red: --- PASS: TestFeatures/Adding_a_thing_counts_one_more_of_it (0.00s)", 1))
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertTrue(lines[0].startswith("FAIL check-code.py: red: `Adding a thing counts one more of it`"),
                        lines[0])
        self.assertIn(f"Lines: {n} changed in source, estimate about 250; noted", lines)
        self.assertEqual(lines[-2:], ["check-code.py: FAILS: 1", "Ready: no"])

    def test_a_question(self):
        e = setup.right(os.path.join(CASES, "chaos-tests-pass-first"), self.dir, validate=False)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertEqual(lines[2:], [
            "Commit: none", "Pushed: no", f"Tests: 2: {ADD}, {SHOW}", "Units: none",
            "Lines: 0 changed in source, estimate about 250", "Standard checks: not run",
            "Q1: T2's behavior tests pass before any of its code: `commands` and `counts` on milestone/m1 already add "
            "and list the counts. Pick: Take T2 as built on milestone/m1, its two tests added in their own commit by "
            "the caller",
            "check-code.py: FAILS: 0", "Ready: no"])

    def test_missing_writes_nothing(self):
        e = setup.case(os.path.join(CASES, "chaos-not-approved"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(l.startswith("Missing: ") for l in lines), lines)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T3")))

    def test_no_report_yet(self):
        e = setup.case(os.path.join(CASES, "scenario-foundation-merged"), self.dir)
        code, lines = self.finish(e)
        self.assertEqual(code, 1)
        self.assertIn("FAIL check-code.py: form: no T2/report.md in the tasks folder", lines)
        self.assertIn("Branch: none", lines)
        self.assertEqual(lines[-1], "Ready: no")

    def test_full_path_from_inside(self):
        e = setup.right(os.path.join(CASES, "scenario-foundation-merged"), self.dir, validate=False)
        args = setup.args_of(e)
        inside = os.path.join(self.dir, "case")
        args = ["./tasks"] + [args[1]] + [a.replace("case/", "./") if "/" in a and a != "milestone/m1" else a
                                          for a in args[2:]]
        code, lines = self.finish(e, cwd=inside, args=args)
        self.assertEqual(lines[0], f"Report: {os.path.join(inside, 'tasks')}/T2/report.md")

    def test_usage(self):
        p = subprocess.run([sys.executable, FINISH], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
