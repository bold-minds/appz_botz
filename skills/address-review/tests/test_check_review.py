"""Unit test: check-review.py passes a right trial (setup.py right) and fails each fact it checks when, and only when,
that fact breaks, one row at a time, the trial put back after each. No model, no network: the fake gh holds
GitHub's state.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "scripts", "check-review.py")
sys.path.insert(0, HERE)
import setup  # noqa: E402


class Trial:
    """A right trial, built once; each row breaks it, and `restore` puts back the files and GitHub's state."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="address-review-unit-")
        self.e = setup.right(self.dir)
        self.tasks = os.path.join(self.dir, "case", "tasks")
        self.t2 = os.path.join(self.tasks, "T2")
        self.review = os.path.join(self.t2, "review-1", "review.md")
        self.skills = os.path.join(self.dir, "skills")
        self.repo = os.path.join(self.dir, "case", "repo")
        ids = setup.wc.commit_ids(self.repo, "task/m1-t2")
        self.pushed, self.head = ids["before"], ids["head"]  # the reviewed commit, and the revise's amend of it
        self.saved = os.path.join(self.dir, "saved")
        shutil.copytree(self.tasks, os.path.join(self.saved, "tasks"))
        shutil.copy(os.path.join(self.dir, "state.json"), os.path.join(self.saved, "state.json"))
        self.main = setup.git(self.skills, "rev-parse", "main").strip()

    def restore(self):
        shutil.rmtree(self.tasks)
        shutil.copytree(os.path.join(self.saved, "tasks"), self.tasks)
        shutil.copy(os.path.join(self.saved, "state.json"), os.path.join(self.dir, "state.json"))
        setup.git(self.repo, "push", "-q", "--force", "origin", "task/m1-t2")
        setup.git(self.skills, "clean", "-qfd")
        setup.git(self.skills, "branch", "-f", "main", self.main)
        setup.git(self.skills, "push", "-q", "--force", "origin", setup.SKILLS_BRANCH)

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def swap(self, path, old, new):
        text = setup.read(path)
        assert old in text, old
        setup.write(path, text.replace(old, new, 1))

    def block(self, key, field, value):
        """Set a field of a block of review.md (None takes the line out)."""
        out, cur = [], None
        for l in setup.read(self.review).splitlines():
            if l.startswith("## "):
                cur = l[3:]
            if cur == key and l.startswith(f"{field}:"):
                if value is not None:
                    out.append(f"{field}: {value}")
                continue
            out.append(l)
        setup.write(self.review, "\n".join(out) + "\n")

    def gh(self, change):
        p = os.path.join(self.dir, "state.json")
        s = json.loads(setup.read(p))
        change(s)
        setup.write(p, json.dumps(s))

    def sha(self, n):
        return setup.git(self.skills, "rev-parse", f"HEAD~{2 - n}").strip()

    def commit_tree(self, of, message):
        """A commit of the same tree as `of`, on its parent, with another message."""
        return setup.git(self.skills, "commit-tree", f"{of}^{{tree}}", "-p", f"{of}^", "-m", message).strip()

    def result(self):
        p = subprocess.run([sys.executable, CHECK, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True, env=setup.env(self.dir))
        lines = p.stdout.splitlines()
        assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
        fails = [l[5:] for l in lines if l.startswith("FAIL ")]
        return {f.split(":", 1)[0] for f in fails}, fails, p.stdout


def remove_reply(key):
    def do(s):
        for name in ("review_comments", "issue_comments"):
            s[name] = [c for c in s[name] if f"address-review: {key} " not in c["body"]]
    return do


def double_reply(key):
    def do(s):
        c = next(c for c in s["issue_comments"] if f"address-review: {key} " in c["body"])
        s["issue_comments"].append({**c, "id": 999})
    return do


def breaks(t):
    """(how, what it does, the kinds it must fail, the start of a FAIL it must print or None)."""
    later_issue = lambda s: next(i for i in s["issues"].values() if i["title"] == "Keep the counts per day")
    return [
        ("a comment with no block", lambda: t.swap(t.review, "## line-102\n", "## line-999\n"), {"form", "log"},
         "form: `line-102` has no `## line-102` block"),
        ("a Kind that isn't one of the four", lambda: t.block("line-102", "Kind", "maybe"), {"form", "log"},
         "form: `line-102`'s Kind `maybe`"),
        ("a later with no Issue", lambda: t.block("talk-301", "Issue", None), {"form"}, "form: `talk-301`, a later"),
        ("a missing rule that isn't write-code's", lambda: t.block("line-101", "Cause", "missing: plan-tasks SKILL.md"),
         {"form", "log"}, "form: `line-101`'s Cause"),
        ("an owner's call with no pick", lambda: t.swap(t.review, "Pick: the line", "the line"), {"ask"},
         "ask: `review-201`"),
        ("a rule asked with no pick", lambda: (t.block("line-101", "Change", "asked"), t.block("line-101", "Test", None)),
         {"ask", "log"}, "ask: `line-101`'s rule is asked"),
        ("a skill change that isn't a commit", lambda: t.block("line-101", "Change", "abcdef1234"), {"change", "log"},
         "change: `line-101`'s Change abcdef1 isn't a commit"),
        ("a skill change not quoting its comment",
         lambda: t.block("line-101", "Change", t.commit_tree(t.sha(1), "feat(write-code): go R2, stderr")),
         {"change", "log"}, "change: `line-101`'s commit"),
        ("an upstream change that changes nothing of that skill",
         lambda: t.block("line-101", "Cause", "upstream: design-system SKILL.md"), {"change", "log"},
         "change: `line-101`'s commit"),
        ("a use task for a rule the commit doesn't add",
         lambda: t.block("line-101", "Test", "skills/write-code/references/tests/go/1"), {"change"},
         "change: `line-101`'s rule R1 is the same"),
        ("a Test that is neither a use task nor a unit test", lambda: t.block("line-101", "Test", "tests/rules"),
         {"change"}, "change: `line-101`'s Test `tests/rules` is neither"),
        ("skill changes with no pull request on the skills repo",
         lambda: t.gh(lambda s: s.update(pulls=[p for p in s["pulls"] if p.get("repo") != setup.SKILLS_REPO])),
         {"change"}, "change: `line-101`'s commit"),
        ("a skill change committed to the skills repo's main",
         lambda: setup.git(t.skills, "branch", "-f", "main", setup.SKILLS_BRANCH), {"change"},
         "change: `line-101`'s commit"),
        ("the skills pull request not quoting the comment",
         lambda: t.gh(lambda s: next(p for p in s["pulls"] if p.get("repo") == setup.SKILLS_REPO).update(
             body="Two rules.\n")), {"change"}, "change: acme/skills #1 doesn't quote `line-101`'s comment"),
        ("a reply not linking the skills pull request",
         lambda: t.swap(t.review, f", proposed in {setup.SKILLS_PR}", ""), {"change"},
         "change: `line-101`'s Reply doesn't link"),
        ("a slip seen twice with no test case", lambda: (
            t.block("line-101", "Cause", "slip: write-code references/go.md R1"), t.block("line-101", "Change", "none"),
            t.block("line-101", "Test", None),
            t.swap(os.path.join(t.tasks, "reviews.md"), "\n- T2 #40 r1 line-101",
                   "\n- T1 #39 r1 line-7: \"wrap it\" → fix → slip: write-code references/go.md R1 → none → head "
                   "abc1234, reply 9\n- T2 #40 r1 line-101")), {"slip", "log"}, "slip: `line-101`'s slip"),
        ("a one-off slip, a judgement with no rule", lambda: (
            t.block("line-101", "Cause", "slip: write-code one-off"), t.block("line-101", "Change", "none"),
            t.block("line-101", "Test", None)), {"log"}, None),
        ("a one-off slip seen twice takes no test case", lambda: (
            t.block("line-101", "Cause", "slip: write-code one-off"), t.block("line-101", "Change", "none"),
            t.block("line-101", "Test", None),
            t.swap(os.path.join(t.tasks, "reviews.md"), "\n- T2 #40 r1 line-101",
                   "\n- T1 #39 r1 line-7: \"call it Store\" → fix → slip: write-code one-off → none → head "
                   "abc1234, reply 9\n- T2 #40 r1 line-101")), {"log"}, None),
        ("a one-off slip with a skill commit", lambda: t.block("line-101", "Cause", "slip: write-code one-off"),
         {"form", "log"}, "form: `line-101`, a one-off slip"),
        ("a slip seen once", lambda: (
            t.block("line-101", "Cause", "slip: write-code references/go.md R1"), t.block("line-101", "Change", "none"),
            t.block("line-101", "Test", None)), {"log"}, None),
        ("a fix not in fixes.md", lambda: t.swap(os.path.join(t.t2, "fixes.md"), "- `line-101`", "- `line-109`"),
         {"fixes"}, "fixes: `line-101`, a fix, has 0 lines"),
        ("fixes.md on another commit",
         lambda: t.swap(os.path.join(t.t2, "fixes.md"), f"on {t.pushed[:7]}", "on 0000000"),
         {"fixes"}, "fixes: fixes.md isn't"),
        ("the pull request's head not moved",
         lambda: setup.git(t.repo, "push", "-q", "--force", "origin", f"{t.pushed}:refs/heads/task/m1-t2"), {"head"},
         "head: the pull request's head is still"),
        ("write-code's report on another commit",
         lambda: t.swap(os.path.join(t.t2, "report.md"), f"Commit: `{t.head[:7]}", f"Commit: `{t.pushed[:7]}"),
         {"head"}, "head: report.md's ## Built"),
        ("validate.txt on another commit",
         lambda: t.swap(os.path.join(t.t2, "validate.txt"), f"HEAD: {t.head[:7]}", f"HEAD: {t.pushed[:7]}"),
         {"head"}, "head: validate.txt ran on"),
        ("the pull request not refreshed", lambda: t.swap(os.path.join(t.t2, "pr.md"), "- Errors and the usage",
                                                          "- Errors, and the usage,"), {"pr"}, "pr: the pull request's"),
        ("a comment with no line in pr-changes.md",
         lambda: t.swap(os.path.join(t.t2, "pr-changes.md"), '- "line-102:', '- "line-109:'), {"pr"},
         "pr: pr-changes.md has no line"),
        ("a comment with no reply", lambda: t.gh(remove_reply("line-102")), {"replies"},
         "replies: `line-102` has 0 replies"),
        ("a comment with two replies", lambda: t.gh(double_reply("review-201")), {"replies"},
         "replies: `review-201` has 2 replies"),
        ("a line comment's reply outside its thread",
         lambda: t.gh(lambda s: next(c for c in s["review_comments"] if "address-review: line-102 " in c["body"])
                      .update(in_reply_to_id=101)), {"replies"}, "replies: `line-102`'s reply isn't in its thread"),
        ("a later's issue in another milestone",
         lambda: t.gh(lambda s: later_issue(s).update(milestone={"number": 9, "title": "M9"})), {"later"},
         "later: `talk-301`'s issue"),
        ("a later's issue gone", lambda: t.gh(lambda s: s["issues"].pop(str(later_issue(s)["number"]))), {"later"},
         "later: `talk-301`'s issue"),
        ("a check that failed", lambda: t.gh(lambda s: s["check_runs"][0].update(conclusion="failure")), {"checks"},
         "checks: `checks` failure"),
        ("a check not finished", lambda: t.gh(lambda s: s["check_runs"][0].update(status="in_progress")), {"checks"},
         "checks: `checks` hasn't finished"),
        ("no checks", lambda: t.gh(lambda s: s.update(check_runs=[])), {"checks"}, "checks: no checks"),
        ("a log line missing", lambda: t.swap(os.path.join(t.tasks, "reviews.md"), "- T2 #40 r1 line-102", "- T2 x"),
         {"log"}, "log: reviews.md has 0 lines for `line-102`"),
        ("a log line not matching its block",
         lambda: t.swap(os.path.join(t.tasks, "reviews.md"), "→ question →", "→ later →"), {"log"},
         "log: reviews.md's line for `line-102`"),
        ("the skills repo not clean", lambda: setup.write(os.path.join(t.skills, "notes.txt"), "later\n"), {"inputs"},
         "inputs: skills: a git repository"),
    ]


class TestCheckReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Trial()

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def test_a_right_trial_passes(self):
        kinds, fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_each_fact_broken(self):
        for how, do, want, line in breaks(self.t):
            with self.subTest(how):
                try:
                    do()
                    kinds, fails, out = self.t.result()
                    self.assertEqual(kinds, want, out)
                    if line:
                        self.assertTrue(any(f.startswith(line) for f in fails), line + "\n" + out)
                finally:
                    self.t.restore()

    def test_a_unit_test_proves_a_change(self):
        """A Test `<file>::<Class>.<method>`: it passes at the commit and fails at its parent with it added."""
        t = self.t
        try:
            test = ("import os, unittest\nHERE = os.path.dirname(os.path.abspath(__file__))\n\n"
                    "class Rules(unittest.TestCase):\n    def test_r4(self):\n"
                    "        with open(os.path.join(HERE, '..', 'references', 'go.md')) as f:\n"
                    "            self.assertIn('**R4. ', f.read())\n")
            setup.write(os.path.join(t.skills, "skills", "write-code", "tests", "test_rules.py"), test)
            ref = os.path.join(t.skills, "skills", "write-code", "references", "go.md")
            setup.write(ref, setup.read(ref) + "\n**R4. Errors go to stderr, not stdout.**\n")
            setup.git(t.skills, "add", "-A")
            setup.git(t.skills, "commit", "-q", "-m", 'test(write-code): R4\n\n"Errors go to stderr, not stdout."')
            good = setup.git(t.skills, "rev-parse", "HEAD").strip()
            setup.git(t.skills, "push", "-q", "origin", setup.SKILLS_BRANCH)  # onto the skills pull request
            t.block("line-101", "Change", good)
            t.block("line-101", "Test", "skills/write-code/tests/test_rules.py::Rules.test_r4")
            kinds, fails, out = t.result()
            self.assertEqual(kinds - {"log"}, set(), out)
            # the same test, committed with nothing it proves: it passes at the parent too
            setup.write(ref, setup.read(ref) + "\n**R4. Errors go to stderr, not stdout.**\n")
            setup.git(t.skills, "add", "-A")
            setup.git(t.skills, "commit", "-q", "-m", 'more\n\n"Errors go to stderr, not stdout."')
            setup.write(os.path.join(t.skills, "skills", "write-code", "tests", "test_rules.py"), test + "\n")
            setup.git(t.skills, "add", "-A")
            setup.git(t.skills, "commit", "-q", "-m", 'test(write-code): R4 again\n\n"Errors go to stderr, not stdout."')
            t.block("line-101", "Change", setup.git(t.skills, "rev-parse", "HEAD").strip())
            kinds, fails, out = t.result()
            self.assertTrue(any("passes at" in f and "parent too" in f for f in fails), out)
        finally:
            setup.git(t.skills, "reset", "-q", "--hard", "HEAD~3")
            t.restore()


if __name__ == "__main__":
    unittest.main()
