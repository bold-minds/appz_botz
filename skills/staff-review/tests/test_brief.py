"""Unit test: brief.py's inputs gate and the brief it writes, writing nothing to GitHub. No model, no network: the
fake gh.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import shutil
import tempfile
import unittest
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setup  # noqa: E402

SHOWN = ["Brief: case/tasks/T2/staff/brief.md", "Findings: case/tasks/T2/staff/findings.md",
         "PR: https://github.com/acme/tally/pull/40"]  # then the pull request's head, read from the trial


class Staff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp(prefix="staff-review-post-")
        cls.e = setup.case(os.path.join(cls.base, "t"))
        cls.head = setup.wc.commit_ids(os.path.join(cls.base, "t", "case", "repo"), "task/m1-t2")["head"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def setUp(self):
        # each test on its own copy: the trial's git worktrees name their paths, so copy the whole folder in place
        self.dir = os.path.join(self.base, "t")
        self.snap = os.path.join(self.base, "snap")
        shutil.copytree(self.dir, self.snap, symlinks=True)

    def tearDown(self):
        shutil.rmtree(self.dir)
        shutil.move(self.snap, self.dir)

    def run_(self, name, *flags, app=None):
        out = setup.script(self.dir, name, self.e, *flags, app=app, check=False)
        return out.splitlines()

    def calls(self):
        try:
            return [json.loads(l) for l in setup.read(os.path.join(self.dir, "gh.log")).splitlines()]
        except OSError:
            return []

    def writes(self):
        return [c for c in self.calls() if c["method"] != "GET" and not c["path"].startswith("graphql:")]

    def gh(self, change):
        s = setup.state(self.dir)
        change(s)
        setup.save(self.dir, s)

    # ---- brief.py ----
    def test_brief_inputs_ready(self):
        self.assertEqual(self.run_("brief.py", "--inputs"), ["Inputs: ready"])

    def test_brief_holds_the_one_question_the_task_and_the_diff(self):
        self.assertEqual(self.run_("brief.py"), SHOWN + [f"Head: {self.head}"])
        text = setup.read(os.path.join(self.dir, "case", "tasks", "T2", "staff", "brief.md"))
        q = "What would a Staff Software Engineer reviewing this PR find weird or wrong?"
        self.assertEqual(text.count(q), 1)
        self.assertIn("### T2: 01-1, 01-2: add a thing and show the counts\n", text)
        self.assertNotIn("### T3", text)
        self.assertIn('- 01-1 (Count a thing): Given "cup" has been counted once,', text)
        self.assertIn('- 01-2 (Count a thing): Given "cup" has been counted three times', text)
        self.assertNotIn("01-3 (", text)
        self.assertIn("# System: Tally", text)
        self.assertIn("+++ b/commands/commands.go", text)
        self.assertIn(f"# Findings: M1 T2, pull request #40, on {self.head}", text)
        self.assertEqual(self.writes(), [])

    def test_brief_missing_once_ready_or_asked(self):
        self.gh(lambda s: s["pulls"][0].update(draft=False))
        self.assertEqual(self.run_("brief.py", "--inputs"), [
            "Missing: acme/tally: pull request #40 as a draft: the staff review comes before the owner is asked"])
        self.gh(lambda s: (s["pulls"][0].update(draft=True), s["events"].append(
            {"issue": 40, "event": "review_requested", "created_at": "2026-12-11T11:00:00Z",
             "requested_reviewer": {"login": "dana"}})))
        self.assertEqual(self.run_("brief.py", "--inputs"),
                         ["Missing: acme/tally: pull request #40 with no review requested yet"])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T2", "staff")))

    # ---- address-review --staff reads the findings from findings.md, never from the pull request ----
    def test_the_round_reads_findings_md_and_posts_nothing(self):
        setup.answer(self.dir)
        out = setup.address(self.dir, "read-review.py", self.e).splitlines()
        self.assertEqual(out[-1], "Comments: 4: staff-1, staff-2, staff-3, staff-4")
        md = setup.read(os.path.join(self.dir, "case", "tasks", "T2", "review-1", "review.md"))
        self.assertIn('## staff-3\nComment: "`go.mod:1`: The module path has no host, so go install can\'t fetch the '
                      'command from anywhere but a clone."\nWhere: `go.mod:1`, in staff-review\'s findings\n', md)
        self.assertIn("Where: the change, in staff-review's findings\n", md)
        self.assertEqual(self.writes(), [])

    def test_the_round_refuses_findings_out_of_form_or_for_another_pull_request(self):
        for how, text, line in [
            ("out of form", "# Findings: M1 T2, pull request #40, on {sha}\n\nfine\n",
             "Missing: case/tasks/T2/staff/findings.md: staff-review's findings, in its form: a line not"),
            ("another pull request", "# Findings: M1 T2, pull request #41, on {sha}\n\nNothing.\n",
             "Missing: case/tasks/T2/staff/findings.md: findings on pull request #40, not #41"),
        ]:
            with self.subTest(how):
                setup.answer(self.dir, text)
                out = setup.address(self.dir, "read-review.py", self.e, check=False).splitlines()
                self.assertTrue(out and out[0].startswith(line), out)
                self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T2", "review-1")))


if __name__ == "__main__":
    unittest.main()
