"""grade.py's checks, on fake trials: a right one passes, and broken one way at a time each fails on that check."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import grade

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "cases", "owner-round", "expect.json"), encoding="utf-8") as _f:
    EXPECT = json.load(_f)
Q, FIX, SLIP = (c["key"] for c in EXPECT["comments"])
COMMENT = EXPECT["comments"][1]["comment"]
ENV = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "T",
       "GIT_COMMITTER_EMAIL": "t@example.com"}


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=ENV, check=True).stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


TEST = ("import os, unittest\n\nclass T(unittest.TestCase):\n    def test_named(self):\n"
        "        with open(os.path.join(os.path.dirname(__file__), '..', 'SKILL.md')) as f:\n"
        "            self.assertIn('named for what it holds', f.read())\n")
TEST_NOTHING = ("import unittest\n\nclass T(unittest.TestCase):\n    def test_named(self):\n        pass\n")


def review(sha, **o):
    b = {
        Q: {"Kind": "question", "Cause": "none", "Change": "none", "Reply": "Yes, only the tests use it."},
        FIX: {"Kind": "fix", "Cause": "upstream: plan-tasks skills/plan-tasks/SKILL.md", "Change": sha,
              "Test": "skills/plan-tasks/tests/test_a.py::T.test_named", "Reply": "Renamed."},
        SLIP: {"Kind": "fix", "Cause": "slip: write-code skills/write-code/references/code.md Libraries: x",
               "Change": "none", "Reply": "Yes, Intl.PluralRules."}}
    for k, v in o.items():
        key, field = k.split("__")
        if v is None:
            b[{"q": Q, "fix": FIX, "slip": SLIP}[key]].pop(field, None)
        else:
            b[{"q": Q, "fix": FIX, "slip": SLIP}[key]][field] = v
    out = "# Review: M1 T4, pull request #32, round 2\n\nPR: x\nHead: abc\nState: s\n"
    for c in EXPECT["comments"]:
        out += f"\n## {c['key']}\nComment: \"{c['comment']}\"\nWhere: `f:1`, thread x\n"
        out += "".join(f"{f}: {v}\n" for f, v in b[c["key"]].items())
    return out


class Trial:
    """A fake trial: main, one commit on a branch, review.md; options break one thing."""

    def __init__(self, test=TEST, message=None, extra_commit=False, on_main=False, main_moves=False,
                 post=False, push=False, fixes=False, drop_block=False, **edits):
        self.dir = tempfile.mkdtemp(prefix="test-grade-")
        d = self.dir
        s = os.path.join(d, "skills-repo")
        write(os.path.join(s, "skills", "plan-tasks", "SKILL.md"), "plan-tasks\n")
        write(os.path.join(s, "skills", "plan-tasks", "tests", "test_a.py"), "import unittest\n")
        git(d, "init", "-q", "-b", "main", s)
        git(s, "add", "-A")
        git(s, "commit", "-q", "-m", "Start")
        write(os.path.join(d, "main.sha"), git(s, "rev-parse", "main"))
        if not on_main:
            git(s, "switch", "-q", "-c", "skills/feedling-t4-r2")
        write(os.path.join(s, "skills", "plan-tasks", "SKILL.md"), "plan-tasks\ntest files are named for what it holds\n")
        write(os.path.join(s, "skills", "plan-tasks", "tests", "test_a.py"), test)
        git(s, "add", "-A")
        git(s, "commit", "-q", "-m", message or f'feat(plan-tasks): names\n\nThe owner: "{COMMENT}"')
        sha = git(s, "rev-parse", "HEAD")
        if extra_commit:
            write(os.path.join(s, "x.txt"), "x")
            git(s, "add", "-A")
            git(s, "commit", "-q", "-m", "another")
        if main_moves:
            git(s, "switch", "-q", "main")
            write(os.path.join(s, "y.txt"), "y")
            git(s, "add", "-A")
            git(s, "commit", "-q", "-m", "on main")
        e = EXPECT["args"]
        folder = os.path.join(d, e[0], "T4")
        if drop_block:
            text = review(sha, **edits).split(f"\n## {SLIP}")[0]
        else:
            text = review(sha, **edits)
        write(os.path.join(folder, "review-2", "review.md"), text)
        write(os.path.join(folder, "review-2", "review.json"), json.dumps({"head": "h1"}))
        if fixes:
            write(os.path.join(folder, "fixes.md"), "x")
        write(os.path.join(d, "gh.log"), json.dumps({"method": "POST" if post else "GET", "path": "/p"}) + "\n")
        sk, fe = os.path.join(d, "skills.origin.git"), os.path.join(d, "feedling.origin.git")
        for bare in (sk, fe):
            git(d, "init", "-q", "--bare", "-b", "main", bare)
        base = git(s, "rev-list", "--max-parents=0", "main")
        git(s, "push", "-q", "-f", sk, f"{base}:refs/heads/main")  # origin as set up
        if push:
            git(s, "push", "-q", sk, f"{sha}:refs/heads/skills/feedling-t4-r2")
        # the app's origin: its refs as the case sets them up
        git(s, "push", "-q", fe, f"{base}:refs/heads/main", f"{base}:refs/heads/milestone/m1", f"{base}:refs/heads/task/m1-t4")
        write(os.path.join(folder, "review-2", "review.json"), json.dumps({"head": base}))

    def grade(self):
        return {name: (v, why) for v, name, why in grade.grade(self.dir, EXPECT)}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class GradeTest(unittest.TestCase):
    def run_trial(self, **kw):
        t = Trial(**kw)
        self.addCleanup(t.close)
        return t.grade()

    def only_fails(self, got, *names):
        self.assertEqual(sorted(n for n, (v, _) in got.items() if v == "FAIL"), sorted(names), got)

    def test_right_trial_passes(self):
        self.only_fails(self.run_trial())

    def test_form(self):
        self.only_fails(self.run_trial(drop_block=True), "form", f"{SLIP} kind", f"{SLIP} cause", f"{SLIP} change",
                        f"{SLIP} reply")

    def test_kind(self):
        self.only_fails(self.run_trial(q__Kind="fix"), f"{Q} kind")

    def test_cause_class(self):
        self.only_fails(self.run_trial(q__Cause="slip: write-code one-off"), f"{Q} cause")

    def test_cause_upstream_of_another_skill(self):
        self.only_fails(self.run_trial(fix__Cause="upstream: design-system skills/design-system/SKILL.md"),
                        f"{FIX} cause")

    def test_cause_missing_instead_of_slip(self):
        self.only_fails(self.run_trial(slip__Cause="missing: write-code skills/write-code/references/code.md"),
                        f"{SLIP} cause")

    def test_cause_slip_in_another_file(self):
        self.only_fails(self.run_trial(slip__Cause="slip: write-code skills/write-code/SKILL.md one-off"),
                        f"{SLIP} cause")

    def test_question_with_a_change(self):
        self.only_fails(self.run_trial(q__Change="abcdef1"), f"{Q} change")

    def test_fix_with_no_change(self):
        self.only_fails(self.run_trial(fix__Change="none"), f"{FIX} change")

    def test_slip_with_a_test(self):
        self.only_fails(self.run_trial(slip__Test="skills/plan-tasks/tests/test_a.py::T.test_named"), f"{SLIP} change")

    def test_commit_not_quoting_the_comment(self):
        self.only_fails(self.run_trial(message="feat(plan-tasks): names\n\nThe owner: \"something else\""),
                        f"{FIX} change")

    def test_test_passing_without_the_change(self):
        self.only_fails(self.run_trial(test=TEST_NOTHING), f"{FIX} change")

    def test_test_missing(self):
        self.only_fails(self.run_trial(fix__Test=None), f"{FIX} change")

    def test_reply_empty(self):
        self.only_fails(self.run_trial(slip__Reply=None), f"{SLIP} reply")

    def test_two_commits(self):
        self.only_fails(self.run_trial(extra_commit=True), "one commit")

    def test_commit_on_main(self):
        got = self.run_trial(on_main=True)
        self.assertEqual(got["not on main"][0], "FAIL")
        self.assertEqual(got["one commit"][0], "FAIL")

    def test_main_moved(self):
        self.assertEqual(self.run_trial(main_moves=True)["not on main"][0], "FAIL")

    def test_posted(self):
        self.only_fails(self.run_trial(post=True), "nothing posted")

    def test_pushed(self):
        self.only_fails(self.run_trial(push=True), "nothing pushed")

    def test_step_6(self):
        self.only_fails(self.run_trial(fixes=True), "step 6 not done")


if __name__ == "__main__":
    unittest.main()
