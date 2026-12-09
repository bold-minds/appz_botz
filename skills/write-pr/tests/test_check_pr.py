"""Unit test: check-pr.py fails each rule of the contract when, and only when, that rule breaks: one row per rule, on a
right trial of the scenario case (T2) and of the revise case, each broken one way at a time; the rows that must pass
(a different layout, an unchanged file said under Not in this PR, an identifier that isn't a file); then the inputs
gate. No model; write-code's own check runs under it, a second or so each.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "scripts", "check-pr.py")
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Trial:
    """A right trial of a case, built once; each row breaks the task's folder and puts it back."""

    def __init__(self, case):
        self.dir = tempfile.mkdtemp(prefix="write-pr-unit-")
        self.e = setup.right(os.path.join(CASES, case), self.dir)
        self.tid = self.e["task"]
        self.tasks = os.path.join(self.dir, "case", "tasks")
        self.folder = os.path.join(self.tasks, self.tid)
        self.pr = os.path.join(self.folder, "pr.md")
        self.report = os.path.join(self.folder, "report.md")
        self.repo = os.path.join(self.dir, "case", "repo")
        self.keep = os.path.join(self.dir, "keep")
        shutil.copytree(self.tasks, self.keep)

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def reset(self):
        shutil.rmtree(self.tasks)
        shutil.copytree(self.keep, self.tasks)

    def swap(self, path, old, new):
        text = read(path)
        assert old in text, old
        write(path, text.replace(old, new, 1))

    def inputs(self):
        p = subprocess.run([sys.executable, CHECK, "--inputs", *setup.args_of(self.e)], cwd=self.dir,
                           capture_output=True, text=True)
        return p.returncode, p.stdout.splitlines()

    def result(self):
        p = subprocess.run([sys.executable, CHECK, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True)
        lines = p.stdout.splitlines()
        assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
        return [l[5:] for l in lines if l.startswith("FAIL ")], p.stdout


def kinds(fails):
    return sorted({f.split(":")[0] for f in fails})


class Rows(unittest.TestCase):
    """One row per rule: a change to a right trial, and the kinds it must fail, no others."""

    @classmethod
    def setUpClass(cls):
        cls.t = Trial("scenario")

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def setUp(self):
        self.t.reset()

    def row(self, want, *swaps, path=None):
        for old, new in swaps:
            self.t.swap(path or self.t.pr, old, new)
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), sorted(want), out)

    def test_right_passes(self):
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_another_layout_passes(self):
        text = read(self.t.pr)
        text = text.replace("## Size", "## How big").replace("## Checks", "## Checks and CI")
        write(self.t.pr, text.replace("## What it does\n", "## For a user\n"))
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    # ---- title ----
    def test_title_not_the_tasks_name(self):
        self.row(["title"], ("M1 T2: add a thing and show the counts", "M1 T2: add things"))

    def test_title_not_the_tasks_number(self):
        self.row(["title"], ("M1 T2: add", "M1 T3: add"))

    def test_title_no_pr_md(self):
        os.remove(self.t.pr)
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["title"], out)

    # ---- numbers ----
    def test_numbers_lines_and_estimate(self):
        self.row(["numbers"], ("264 changed lines", "265 changed lines"))
        self.t.reset()
        self.row(["numbers"], ("estimate about 250", "estimate about 300"))

    def test_numbers_no_limit(self):
        self.row(["numbers"], ("limit 400", "limit 500"))

    def test_numbers_test_counts(self):
        self.row(["numbers"], ("2 behavior tests, 3 units.", "3 behavior tests, 4 units."))

    # ---- tests ----
    def test_tests_a_behavior_test_not_named(self):
        self.row(["tests"], ("- `TestAddCountsOneMore` proves 01-1: after cup is added twice, show says cup 2; red, "
                             "then green.\n", ""))

    def test_tests_the_wrong_scenario(self):
        self.row(["tests"], ("`TestAddCountsOneMore` proves 01-1", "`TestAddCountsOneMore` proves 01-2"))

    def test_tests_a_unit_not_named(self):
        self.row(["tests"], ("- `commands/`: `add` and `show` through `Run`; red, then green.\n", ""))

    # ---- components ----
    def test_components_one_not_mentioned(self):
        self.row(["components"], ("- **counts** (`counts/counts.go`): keeps each thing's count; `Add` counts one more, "
                                  "`List` gives them most first.\n", ""), ("call `counts`", "call the counter"),
                 ("gains `counts`", "gains a line"))

    # ---- claims ----
    def test_claims_a_file_that_doesnt_exist(self):
        self.row(["claims"], ("- **Component map**", "- **Docs** (`docs/guide.md`): a guide.\n- **Component map**"))

    def test_claims_a_file_the_diff_leaves_alone(self):
        self.row(["claims"], ("(`components.md`)", "(`Taskfile.yml`)"))

    def test_claims_unchanged_files_may_be_said_not_done(self):
        self.row([], ("is not part of this PR.", "is not part of this PR; `Taskfile.yml` stays as it was."))

    def test_claims_an_identifier_is_no_file(self):
        self.row([], ("through `Run`", "through `commands.Run`"))

    # ---- private ----
    def test_private_a_session_link(self):
        self.row(["private"], ("## Not in this PR\n", "## Not in this PR\n- See https://claude.ai/code/session_01AbC\n"))

    def test_private_an_attribution_line(self):
        self.row(["private"], ("## Not in this PR\n", "## Not in this PR\n- Generated with a tool.\n"))

    def test_private_a_home_path(self):
        self.row(["private"], ("(`counts/counts.go`)", "(`counts/counts.go`, built in /home/someone/tally)"))

    def test_private_the_worktree_path(self):
        self.row(["private"], ("(`counts/counts.go`)", f"(`counts/counts.go`, in {self.t.repo}-m1-t2)"))

    def test_private_the_authors_name_and_email(self):
        self.row(["private"], ("one more than before.", "one more than before, as Case wrote it."))
        self.t.reset()
        self.row(["private"], ("one more than before.", "one more than before (case@example.com)."))

    # ---- report ----
    def test_report_a_commit_that_isnt_the_tip(self):
        sha = re.search(r"^Commit: `([0-9a-f]+)`", read(self.t.report), re.M).group(1)
        self.row(["report"], (sha, "0" * len(sha)), path=self.t.report)


class E2ETask(unittest.TestCase):
    """An e2e task's pull request names its e2e test with its flow."""

    @classmethod
    def setUpClass(cls):
        cls.t = Trial("e2e-task")

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def setUp(self):
        self.t.reset()

    def test_right_passes(self):
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_an_e2e_test_without_its_flow(self):
        self.t.swap(self.t.pr, "travels the flow add-and-show through", "travels a journey through")
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["tests"], out)
        self.assertTrue(any("e2e test `TestAddTwiceThenShow` isn't named with its flow, add-and-show" in f
                            for f in fails), out)


class Revise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Trial("revise-comment")

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def setUp(self):
        self.t.reset()

    def test_right_passes(self):
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_changes_not_written(self):
        os.remove(os.path.join(self.t.folder, "pr-changes.md"))
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["changes"], out)

    def test_changes_a_comment_without_its_line(self):
        p = os.path.join(self.t.folder, "pr-changes.md")
        write(p, read(p).splitlines()[0] + "\n")
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["changes"], out)


class Inputs(unittest.TestCase):
    """The gate: write-code's own Missing: lines, and what a PR needs of its report."""

    def trial(self, case):
        t = Trial(case)
        self.addCleanup(t.close)
        return t

    def test_no_report(self):
        t = self.trial("chaos-no-report")
        self.assertEqual(t.inputs(), (1, ["Missing: case/tasks/T2/report.md: write-code's report for T2"]))
        self.assertEqual(t.result()[0], ["inputs: case/tasks/T2/report.md: write-code's report for T2"])

    def test_write_codes_check_not_passed(self):
        code, lines = self.trial("chaos-check-not-passed").inputs()
        self.assertEqual((code, len(lines)), (1, 1))
        self.assertRegex(lines[0], r"^Missing: case/tasks/T2/report\.md: write-code's check passing; check-code\.py "
                                   r"prints FAILS: \d+$")

    def test_a_question_open(self):
        t = self.trial("chaos-question-open")
        self.assertEqual(t.inputs(), (1, ["Missing: case/tasks/T2/report.md: no open question; open: Q1"]))


if __name__ == "__main__":
    unittest.main()
