"""Unit test: finish.py prints the fixed lines of a right trial exactly, the same when run twice; a FAIL first and
`Ready: no`; a missing input only its `Missing:` line; and, when the reviewer finds nothing, no round and `Ready: yes`
once the pull request is ready. No model, no network.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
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
        cls.dir = tempfile.mkdtemp(prefix="staff-review-finish-")
        cls.e = setup.right(cls.dir)
        ids = setup.wc.commit_ids(os.path.join(cls.dir, "case", "repo"), "task/m1-t2")
        cls.pushed, cls.head = ids["before"], ids["head"]  # the reviewed commit, and the revise's amend of it

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def finish(self, trial=None, e=None):
        return setup.script(trial or self.dir, "finish.py", e or self.e, check=False).splitlines()

    def test_the_fixed_lines(self):
        lines = self.finish()
        self.assertEqual(lines, [
            "PR: https://github.com/acme/tally/pull/40",
            "Findings: case/tasks/T2/staff/findings.md: 4 findings",
            "Round: case/tasks/T2/review-1: 2 fix, 1 question, 0 owner's call, 1 later",
            "Replies: 4 of 4 recorded", "Summary: Staff review: 4 findings, 2 fixed, 1 kept as is, 1 later.",
            "Ask: staff-2: The usage words now sit in a JSON file the commands embed. Should the tech design say where "
            "an app's words live? Pick: yes, in data files the code reads.",
            f"Head: {self.pushed[:12]} -> {self.head[:12]}", "Draft: no", "Reviewer: none",
            "check-staff.py: FAILS: 0", "Ready: yes"])
        self.assertEqual(self.finish(), lines)

    def test_a_fail_first(self):
        s = setup.state(self.dir)
        try:
            s["pulls"][0]["draft"] = True
            setup.save(self.dir, s)
            lines = self.finish()
            self.assertTrue(lines[0].startswith("FAIL check-staff.py: ready: the pull request is still a draft"))
            self.assertIn("Draft: yes", lines)
            self.assertEqual(lines[-2:], ["check-staff.py: FAILS: 1", "Ready: no"])
        finally:
            s["pulls"][0]["draft"] = False
            setup.save(self.dir, s)

    def test_missing(self):
        pr = os.path.join(self.dir, "case", "tasks", "T2", "pr.md")
        text = setup.read(pr)
        os.remove(pr)
        try:
            self.assertEqual(self.finish(), ["Missing: case/tasks/T2/pr.md: write-pr's pull request text"])
        finally:
            setup.write(pr, text)

    def test_nothing_found(self):
        d = tempfile.mkdtemp(prefix="staff-review-nothing-")
        self.addCleanup(shutil.rmtree, d, True)
        e = setup.case(d)
        head = setup.wc.commit_ids(os.path.join(d, "case", "repo"), "task/m1-t2")["head"]
        setup.script(d, "brief.py", e)
        setup.answer(d, "# Findings: M1 T2, pull request #40, on {sha}\n\nNothing.\n")
        pr = os.path.join(d, "case", "tasks", "T2", "pr.md")  # write-pr's revise: the staff line
        setup.write(pr, setup.read(pr).rstrip("\n") + "\n\nStaff review: nothing found.\n")
        setup.run(d, sys.executable, os.path.join(setup.WRITE_PR, "scripts", "open-pr.py"), *setup.wc.args_of(e),
                  setup.REPO, "task/m1-t2", "--ready")
        self.assertEqual(self.finish(d, e), [
            "PR: https://github.com/acme/tally/pull/40", "Findings: case/tasks/T2/staff/findings.md: nothing found",
            "Round: none (nothing found)", "Replies: 0 of 0 recorded", "Summary: Staff review: nothing found.",
            "Ask: none", f"Head: {head[:12]}, unchanged", "Draft: no", "Reviewer: none", "check-staff.py: FAILS: 0",
            "Ready: yes"])


if __name__ == "__main__":
    unittest.main()
