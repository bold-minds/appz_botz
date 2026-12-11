"""Unit test: brief.py's inputs gate and the brief it writes; post-findings.py posts the findings as one review (a
line comment for a finding on a line of the diff, every other a line of the body, each marked), as the App when one is
configured, never twice, and refuses, writing nothing to GitHub, a pull request no longer a draft, an answer on an
old head or out of form. No model, no network: the fake gh and write-pr's fake App.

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
         "PR: https://github.com/acme/tally/pull/40", "Head: 4f1caf70364cc7fea61e6efdcebcb2f77e6a41a7"]


class Staff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp(prefix="staff-review-post-")
        cls.e = setup.case(os.path.join(cls.base, "t"))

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
        self.assertEqual(self.run_("brief.py"), SHOWN)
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
        self.assertIn("# Findings: M1 T2, pull request #40, on 4f1caf70364cc7fea61e6efdcebcb2f77e6a41a7", text)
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

    # ---- post-findings.py ----
    def test_posts_one_review_as_the_app_and_never_twice(self):
        app = setup.fake_app.FakeApp(self.dir)
        self.addCleanup(app.close)
        setup.answer(self.dir)
        out = self.run_("post-findings.py", app=app)
        self.assertEqual(out, ["Review: 500 by acme-bot[bot], 4 findings: 1 on their lines, 3 in the body",
                               "FAILS: 0"])
        self.assertEqual({c["token"] for c in self.writes()}, {setup.fake_app.TOKEN})
        s = setup.state(self.dir)
        (v,) = s["reviews"]
        self.assertEqual(v["commit_id"], "4f1caf70364cc7fea61e6efdcebcb2f77e6a41a7")
        body = v["body"].splitlines()
        self.assertEqual(body[-1], "<!-- staff-review: review -->")
        self.assertIn("- `go.mod:1`: The module path has no host, so go install can't fetch the command from "
                      "anywhere but a clone. <!-- staff-review: 3 -->", body)  # a line outside the diff
        self.assertIn("- `commands/commands.go`: The usage words are a string in the code, where the app's other "
                      "words would be content it reads. <!-- staff-review: 2 -->", body)
        (c,) = s["review_comments"]
        self.assertEqual((c["path"], c["line"], c["pull_request_review_id"]), ("commands/commands.go", 16, 500))
        self.assertTrue(c["body"].endswith("\n\n<!-- staff-review: 1 -->"))
        before = len(self.writes())
        out = self.run_("post-findings.py", app=app)
        self.assertEqual(out[0], "Review: 500 by acme-bot[bot], 4 findings: 1 on their lines, 3 in the body, "
                                 "there already")
        self.assertEqual(len(self.writes()), before)

    def test_nothing_found_is_a_review_that_says_so(self):
        setup.answer(self.dir, "# Findings: M1 T2, pull request #40, on {sha}\n\nNothing.\n")
        self.assertEqual(self.run_("post-findings.py"), [
            "Review: 500 by dana, 0 findings: 0 on their lines, 0 in the body", "FAILS: 0"])
        (v,) = setup.state(self.dir)["reviews"]
        self.assertTrue(v["body"].startswith("Nothing a Staff Software Engineer"))
        self.assertTrue(v["body"].endswith("<!-- staff-review: review -->"))

    def test_refuses_writing_nothing(self):
        for how, do, line in [
            ("ready already", lambda: self.gh(lambda s: s["pulls"][0].update(draft=False)),
             "FAIL refuse: pull request #40 is ready for review already"),
            ("an old head", lambda: setup.answer(self.dir, setup.read(os.path.join(setup.FIX, "findings.md"))
                                                 .replace("{sha}", "0" * 40)),
             "FAIL refuse: findings.md is on 000000000000"),
            ("out of form", lambda: setup.answer(self.dir, "# Findings: M1 T2, pull request #40, on {sha}\n\nfine\n"),
             "FAIL refuse: findings: a line not"),
            ("another pull request", lambda: setup.answer(self.dir, "# Findings: M1 T2, pull request #41, on {sha}\n\n"
                                                                    "Nothing.\n"),
             "FAIL refuse: findings.md is for M1 T2 #41"),
        ]:
            with self.subTest(how):
                setup.answer(self.dir)
                self.gh(lambda s: s["pulls"][0].update(draft=True))
                do()
                out = self.run_("post-findings.py")
                self.assertTrue(out[0].startswith(line), out)
                self.assertEqual(out[-1], "FAILS: 1")
                self.assertEqual(self.writes(), [])


if __name__ == "__main__":
    unittest.main()
