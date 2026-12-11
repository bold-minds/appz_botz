"""Unit test: check-staff.py passes a right trial, done as the App (setup.right with write-pr's fake App), and fails
each fact it checks when, and only when, that fact breaks, one row at a time, the trial put back after each. Among
them, address-review's --staff round: a finding never makes a skill change, and its fix is a slip or upstream. No
model, no network.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "scripts", "check-staff.py")
sys.path.insert(0, HERE)
import setup  # noqa: E402


class Trial:
    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="staff-review-unit-")
        self.app = setup.fake_app.FakeApp(self.dir)
        self.e = setup.right(self.dir, self.app)
        self.tasks = os.path.join(self.dir, "case", "tasks")
        self.t2 = os.path.join(self.tasks, "T2")
        self.review = os.path.join(self.t2, "review-1", "review.md")
        self.findings = os.path.join(self.t2, "staff", "findings.md")
        self.repo = os.path.join(self.dir, "case", "repo")
        self.saved = os.path.join(self.dir, "saved")
        shutil.copytree(self.tasks, os.path.join(self.saved, "tasks"))
        shutil.copy(os.path.join(self.dir, "state.json"), os.path.join(self.saved, "state.json"))

    def restore(self):
        shutil.rmtree(self.tasks)
        shutil.copytree(os.path.join(self.saved, "tasks"), self.tasks)
        shutil.copy(os.path.join(self.saved, "state.json"), os.path.join(self.dir, "state.json"))
        setup.git(self.repo, "push", "-q", "--force", "origin", "task/m1-t2")

    def close(self):
        self.app.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def swap(self, path, old, new):
        text = setup.read(path)
        assert old in text, old
        setup.write(path, text.replace(old, new, 1))

    def block(self, key, field, value):
        out, cur = [], None
        for l in setup.read(self.review).splitlines():
            if l.startswith("## "):
                cur = l[3:]
            if cur == key and l.startswith(f"{field}:"):
                l = f"{field}: {value}"
            out.append(l)
        setup.write(self.review, "\n".join(out) + "\n")

    def gh(self, change):
        s = setup.state(self.dir)
        change(s)
        setup.save(self.dir, s)

    def result(self):
        p = subprocess.run([sys.executable, CHECK, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True, env=setup.env(self.dir, self.app))
        lines = p.stdout.splitlines()
        assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
        fails = [l[5:] for l in lines if l.startswith("FAIL ")]
        return {f.split(":", 1)[0] for f in fails}, fails, p.stdout


def without_reply(key):
    def do(s):
        for name in ("review_comments", "issue_comments"):
            s[name] = [c for c in s[name] if f"address-review: {key} " not in c["body"]]
    return do


def breaks(t):
    """(how, what it does, the kinds it must fail, the start of a FAIL it must print or None)."""
    staff = lambda s: next(v for v in s["reviews"] if "staff-review: review" in v["body"])
    return [
        ("findings.md out of form", lambda: t.swap(t.findings, "\n- The behavior", "\n* The behavior"), {"findings"},
         "findings: a line not"),
        ("no findings.md", lambda: os.remove(t.findings), {"findings"}, "findings: no "),
        ("no staff review", lambda: t.gh(lambda s: s.update(reviews=[])), {"review"}, "review: 0 reviews"),
        ("the staff review not the App's", lambda: t.gh(lambda s: staff(s).update(user={"login": "dana"})),
         {"review"}, "review: the staff review is by dana"),
        ("a finding missing from GitHub", lambda: t.gh(lambda s: s.update(review_comments=[
            c for c in s["review_comments"] if "staff-review: 1 " not in c["body"]])), {"review"},
         "review: finding 1 is on the pull request as []"),
        ("a finding's words not findings.md's",
         lambda: t.swap(t.findings, "breaks both for one reason", "breaks both"), {"review"}, "review: finding 4"),
        ("the owner asked before the staff review", lambda: t.gh(lambda s: s["events"].insert(0, {
            "issue": 40, "event": "review_requested", "created_at": "2026-12-11T11:00:00Z",
            "requested_reviewer": {"login": "dana"}})), {"order"}, "order: the owner was asked"),
        ("a finding with no reply", lambda: t.gh(without_reply("staff-4")), {"replies", "round"},
         "replies: `staff-4` has 0 replies"),
        ("a finding that changed a skill", lambda: t.block("staff-1", "Change", "abcdef1234"), {"round"},
         "round: change: `staff-1`, a staff-review finding, has the skill commit"),
        ("a finding's fix a missing rule", lambda: t.block("staff-1", "Cause", "missing: write-code references/go.md"),
         {"round"}, "round: form: `staff-1`, a staff-review finding, has Cause"),
        ("an upstream gap asked with no pick", lambda: t.swap(t.review, " Pick: yes", " yes"), {"round"},
         "round: ask: `staff-2`"),
        ("fixes, and the head not moved",
         lambda: setup.git(t.repo, "push", "-q", "--force", "origin", "4f1caf70364c:refs/heads/task/m1-t2"),
         {"head", "round"}, "head: 2 findings are fixes"),
        ("still a draft", lambda: t.gh(lambda s: s["pulls"][0].update(draft=True)), {"ready"},
         "ready: the pull request is still a draft"),
        ("the owner not asked", lambda: t.gh(lambda s: s.update(events=[
            x for x in s["events"] if x["event"] != "review_requested"])), {"ready"}, "ready: dana's review"),
    ]


class TestCheckStaff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Trial()

    @classmethod
    def tearDownClass(cls):
        cls.t.close()

    def test_a_right_trial_passes(self):
        kinds, fails, out = self.t.result()
        self.assertEqual(fails, [], out)

    def test_every_write_was_the_apps(self):
        s = setup.state(self.t.dir)
        self.assertEqual({v["user"]["login"] for v in s["reviews"]}, {"acme-bot[bot]"})
        self.assertEqual({c["user"]["login"] for c in s["review_comments"] + s["issue_comments"]}, {"acme-bot[bot]"})
        self.assertEqual([(x["event"], (x.get("requested_reviewer") or {}).get("login")) for x in s["events"]],
                         [("ready_for_review", None), ("review_requested", "dana")])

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


if __name__ == "__main__":
    unittest.main()
