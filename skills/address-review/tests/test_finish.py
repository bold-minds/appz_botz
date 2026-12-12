"""Unit test: finish.py writes the round's lines in the log, runs check-review.py and prints the reply's fixed lines,
the same when run twice; a FAIL first and `Ready: no`; on a missing input only the `Missing:` lines, nothing written.
No model, no network.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setup  # noqa: E402


class Finish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="address-review-finish-")
        cls.e = setup.right(cls.dir)
        cls.chat = setup.chat_key(cls.dir)
        ids = setup.wc.commit_ids(os.path.join(cls.dir, "case", "repo"), "task/m1-t2")
        cls.pushed, cls.head = ids["before"], ids["head"]  # the reviewed commit, and the revise's amend of it
        skills = os.path.join(cls.dir, "skills")
        cls.change1, cls.change2 = (setup.git(skills, "rev-parse", f"{setup.SKILLS_BRANCH}{at}").strip()
                                    for at in ("~1", ""))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def finish(self):
        out = setup.script(self.dir, "finish.py", self.e, check=False)
        return out.splitlines()

    def test_the_fixed_lines_and_the_log(self):
        lines = self.finish()
        self.assertEqual(lines, [
            "Round: case/tasks/T2/review-1", "PR: https://github.com/acme/tally/pull/40",
            f"Head: {self.pushed[:12]} -> {self.head[:12]}",
            "Comments: 5: 2 fix, 1 question, 1 owner's call, 1 later",
            f"Skill changes: 2: {self.change1[:7]} feat(write-code): go R2, errors and the usage to the error stream; "
            f"{self.change2[:7]} feat(write-code): go R3, the app's content and data in data files, never Go literals",
            "Skills PR: https://github.com/acme/skills/pull/1", "Asked: 1: review-201", "Issues: #503", "Replies: 5 of 5", f"Checks: green on {self.head[:12]}",
            "Log: case/tasks/reviews.md: 5 lines for round 1", "check-review.py: FAILS: 0", "Ready: yes"])
        log = setup.read(os.path.join(self.dir, "case", "tasks", "reviews.md"))
        self.assertTrue(log.startswith("# Reviews: Tally, Milestone 1\n\n- T2 #40 r1 line-101: "), log)
        self.assertIn('- T2 #40 r1 line-101: "Errors go to stderr, not stdout." → fix → missing: write-code '
                      f"references/go.md → {self.change1[:7]} → head {self.head[:7]}, reply 500\n", log)
        self.assertIn(f'- T2 #40 r1 {self.chat}: "the usage words should not be going into a .go file in the code. '
                      f'should be json" → fix → missing: write-code references/go.md → {self.change2[:7]} → head '
                      f"{self.head[:7]}, reply 505\n", log)
        self.assertIn("→ later → none → none → issue #503, reply 504\n", log)
        self.assertEqual(self.finish(), lines)
        self.assertEqual(setup.read(os.path.join(self.dir, "case", "tasks", "reviews.md")), log, "run twice, one log")

    def test_a_fail_first(self):
        p = os.path.join(self.dir, "state.json")
        before = setup.read(p)
        try:
            s = json.loads(before)
            s["check_runs"][0]["status"] = "in_progress"
            setup.write(p, json.dumps(s))
            lines = self.finish()
            self.assertTrue(lines[0].startswith("FAIL check-review.py: checks: `checks` hasn't finished"), lines[0])
            self.assertIn(f"Checks: waiting on {self.head[:12]}", lines)
            self.assertEqual(lines[-2:], ["check-review.py: FAILS: 1", "Ready: no"])
        finally:
            setup.write(p, before)

    def test_missing_writes_nothing(self):
        log = os.path.join(self.dir, "case", "tasks", "reviews.md")
        before = setup.read(log)
        os.remove(os.path.join(self.dir, "case", "tasks", "data", "issues.md"))
        try:
            lines = self.finish()
            self.assertEqual(lines, ["Missing: case/tasks/data/issues.md: a line `- T2: #<number> <url>` for T2"])
            self.assertEqual(setup.read(log), before)
        finally:
            setup.write(os.path.join(self.dir, "case", "tasks", "data", "issues.md"),
                        setup.wp.issues_md(setup.read(os.path.join(self.dir, "case", "tasks", "data", "tasks.md"))))


if __name__ == "__main__":
    unittest.main()
