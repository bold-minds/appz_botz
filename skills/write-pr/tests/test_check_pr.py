"""Unit test: check-pr.py fails each rule of the contract when, and only when, that rule breaks: rows on a right trial of
the scenario case (T2) and of the revise case, each broken one way at a time; the rows that must pass (another wording,
twelve words, a library named); then the inputs gate. No model; write-code's own check runs under it, a second or so
each.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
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


LINE = "Adding a thing and showing the counts work, which the later tasks build on.\n"
MILESTONE = "Milestone: M1 — Count things and see them\n"
CLOSES = "Closes #12\n"
NOT_KEPT = "- The counts are not kept between runs yet.\n"
HOW = "## How to check\n"


class Rows(unittest.TestCase):
    """A change to a right trial, and the kinds it must fail, no others."""

    @classmethod
    def setUpClass(cls):
        cls.t = Trial("scenario")

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def setUp(self):
        self.t.reset()

    def row(self, want, *swaps, path=None):
        """Break the trial by the swaps, then check it fails the kinds `want` and no others; reset after."""
        try:
            for old, new in swaps:
                self.t.swap(path or self.t.pr, old, new)
            fails, out = self.t.result()
            self.assertEqual(kinds(fails), sorted(want), out)
            return fails
        finally:
            self.t.reset()

    def test_right_passes(self):
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_another_wording_passes(self):
        # twelve words is the most; a library may be named when it is the point; a different Why sentence
        self.row([], (NOT_KEPT, "- One two three four five six seven eight nine ten eleven twelve.\n"
                                "- Checks use godog and httptest, as the tests do.\n"),
                 (LINE, "Counting works from here on.\n"))

    # ---- title ----
    def test_title_not_the_tasks(self):
        self.row(["title"], ("M1 T2: add a thing and show the counts", "M1 T2: add things"))
        self.row(["title"], ("M1 T2: add", "M1 T3: add"))

    def test_title_no_pr_md(self):
        os.remove(self.t.pr)
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["title"], out)

    # ---- why ----
    def test_why_no_section_or_no_line_of_text(self):
        self.row(["why"], ("## Why\n", "## Because\n"))
        self.row(["why"], (LINE, ""))

    def test_why_the_milestone_line_missing_or_another(self):
        self.row(["why"], (MILESTONE, ""))
        self.row(["why"], (MILESTONE, "Milestone: M2 — Count things and see them\n"))
        self.row(["why"], (MILESTONE, "Milestone: M1 — Something else\n"))

    def test_why_no_checklist_of_tasks(self):
        self.row(["why"], (CLOSES, CLOSES + "\n- [x] T1: The tally program installs.\n- [ ] T3: Counts are kept.\n"))

    # ---- closes ----
    def test_closes_names_another_issue(self):
        fails = self.row(["closes"], (CLOSES, "Closes #13\n"))
        self.assertIn("T2's issue is #12", fails[0])

    def test_closes_missing_or_with_another_beside_it(self):
        self.row(["closes"], (CLOSES, ""))
        self.row(["closes"], (CLOSES, CLOSES + "Closes #13\n"))
        self.row(["closes"], (CLOSES, "Closes #12 and #13\n"))
        self.row(["closes"], (CLOSES, "Fixes #12\n"))

    # ---- what ----
    def test_what_a_bullet_past_twelve_words(self):
        fails = self.row(["what"], (NOT_KEPT, "- One two three four five six seven eight nine ten eleven twelve "
                                              "thirteen.\n"))
        self.assertIn("13 words", fails[0])

    def test_what_no_file_path_or_function_name(self):
        for bad in ("Adding calls `Add` to count.", "Adding is done in counts.go.", "Adding lives in commands/add.",
                    "Adding calls Run() first.", "Adding calls addThing first.", "Adding calls add_thing first.",
                    "Adding calls commands.Run first."):
            with self.subTest(bad=bad):
                self.row(["what"], (NOT_KEPT, f"- {bad}\n"))

    def test_what_no_bullet(self):
        self.row(["what"], ("- Adding a thing counts one more of it.\n- Showing lists each thing with its count, "
                            "most counted first.\n" + NOT_KEPT, ""))

    # ---- how ----
    def test_how_missing_or_empty(self):
        text = read(self.t.pr)
        body = text[text.index(HOW):]
        self.row(["how"], (body, ""))
        self.row(["how"], (body, HOW))

    # ---- private ----
    def test_private_a_link_an_attribution_a_path(self):
        for bad in ("See https://claude.ai/code/session_01AbC", "Generated with a tool.", "Built in /home/someone/tally.",
                    f"Built in {self.t.repo}-m1-t2."):
            with self.subTest(bad=bad):
                self.row(["private"], (HOW, f"{HOW}{bad}\n"))

    def test_private_the_authors_name_and_email(self):
        self.row(["private"], (HOW, f"{HOW}Case wrote it.\n"))
        self.row(["private"], (HOW, f"{HOW}Ask case@example.com.\n"))

    # ---- staff ----
    def staff_round(self, findings):
        """A staff review of T2: findings.md, and an answered round of address-review --staff."""
        write(os.path.join(self.t.folder, "staff", "findings.md"), f"# Findings: M1 T2, pull request #40, on {'a' * 40}"
                                                                    f"\n\n{findings}\n")
        write(os.path.join(self.t.folder, "review-1", "review.json"), '{"staff": true}')
        write(os.path.join(self.t.folder, "review-1", "review.md"),
              "# Review\n\n## staff-1\nKind: fix\nReply: Fixed.\n\n## staff-2\nKind: fix\n"
              "Reply: Fixed. Should the design say so? Pick: yes.\n\n## staff-3\nKind: question\nReply: It stays.\n")

    def test_staff_the_rounds_line_and_its_question(self):
        line = "Staff review: 3 findings, 2 fixed, 1 kept as is.\n- Fixed. Should the design say so? Pick: yes.\n"
        text = read(self.t.pr).rstrip("\n") + "\n\n"
        for want, body in (([], line), (["staff"], ""), (["staff"], line.replace("2 fixed", "3 fixed")),
                           (["staff"], line.splitlines()[0] + "\n")):
            with self.subTest(body=body):
                self.staff_round("- One.\n- Two.\n- Three.")
                write(self.t.pr, text + body)
                fails, out = self.t.result()
                self.assertEqual(kinds(fails), want, out)
        self.t.reset()

    def test_staff_nothing_found_and_no_staff_review(self):
        text = read(self.t.pr).rstrip("\n") + "\n\nStaff review: nothing found.\n"
        write(self.t.pr, text)
        fails, out = self.t.result()
        self.assertEqual(kinds(fails), ["staff"], out)  # no staff review behind it
        self.staff_round("Nothing.")
        fails, out = self.t.result()
        self.assertEqual(fails, [], out)
        self.t.reset()


class Revise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Trial("revise-comment")

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def setUp(self):
        self.t.reset()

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

    def test_a_pushed_branch_is_no_fault(self):
        """The caller pushes the branch to open the PR; writing or revising the PR after that is fine."""
        t = self.trial("scenario")
        wt = subprocess.run(["git", "-C", t.repo, "worktree", "list", "--porcelain"], capture_output=True,
                            text=True).stdout
        branch = [l.split("refs/heads/", 1)[1] for l in wt.splitlines() if l.startswith("branch refs/heads/task/")][0]
        subprocess.run(["git", "-C", t.repo, "push", "-q", "-u", "origin", branch], check=True, capture_output=True)
        self.assertEqual(t.inputs(), (0, ["Inputs: ready"]))

    def test_no_issues_md(self):
        t = self.trial("scenario")
        os.remove(os.path.join(t.tasks, "data", "issues.md"))
        want = "Missing: case/tasks/data/issues.md: the issue of each task, from plan-tasks' publish-issues.py"
        self.assertEqual(t.inputs(), (1, [want]))
        self.assertEqual(t.result()[0], [f"inputs: {want[len('Missing: '):]}"])

    def test_issues_md_without_the_tasks_line(self):
        t = self.trial("scenario")
        path = os.path.join(t.tasks, "data", "issues.md")
        write(path, "".join(l for l in read(path).splitlines(True) if not l.startswith("- T2:")))
        self.assertEqual(t.inputs(), (1, ["Missing: case/tasks/data/issues.md: a line `- T2: #<number> <url>` for T2"]))

    def test_a_question_open(self):
        t = self.trial("chaos-question-open")
        self.assertEqual(t.inputs(), (1, ["Missing: case/tasks/T2/report.md: no open question; open: Q1"]))


if __name__ == "__main__":
    unittest.main()
