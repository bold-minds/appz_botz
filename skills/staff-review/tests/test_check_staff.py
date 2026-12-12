"""Unit test: check-staff.py passes a right trial, done as the App (setup.right with write-pr's fake App): nothing of
the staff review on the pull request but its description's staff line; and fails each fact it checks when, and only
when, that fact breaks, one row at a time, the trial put back after each. Among them, address-review's --staff round:
a finding never makes a skill change, and its fix is a slip or upstream. No model, no network.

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
        ids = setup.wc.commit_ids(self.repo, "task/m1-t2")
        self.pushed, self.head = ids["before"], ids["head"]  # the reviewed commit, and the revise's amend of it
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


def posted(where, body, login="acme-bot[bot]"):
    """A comment on the pull request: a line comment or a conversation comment, by the App unless said."""
    def do(s):
        c = {"id": 990, "body": body, "user": {"login": login, "type": "Bot"}}
        if where == "line":
            s["review_comments"].append({**c, "path": "commands/commands.go", "line": 16, "in_reply_to_id": None,
                                         "pull_request_review_id": 991})
        else:
            s["issue_comments"].append({**c, "issue": 40})
    return do


def breaks(t):
    """(how, what it does, the kinds it must fail, the start of a FAIL it must print or None)."""
    return [
        ("findings.md out of form", lambda: t.swap(t.findings, "\n- The behavior", "\n* The behavior"),
         {"findings", "round"}, "findings: a line not"),
        ("no findings.md", lambda: os.remove(t.findings), {"findings"}, "findings: no "),
        ("findings.md for another pull request", lambda: t.swap(t.findings, "pull request #40", "pull request #41"),
         {"findings", "round"}, "findings: findings.md is for M1 T2 #41"),
        ("a finding posted on the pull request", lambda: t.gh(posted("line", "Odd.\n\n<!-- staff-review: 1 -->")),
         {"off"}, "off: comment 990 holds a finding"),
        ("a staff review posted", lambda: t.gh(lambda s: s["reviews"].append({
            "id": 991, "state": "COMMENTED", "user": {"login": "acme-bot[bot]"}, "body": "<!-- staff-review: review -->"})),
         {"off"}, "off: review 991 carries staff-review's marks"),
        ("a finding's reply posted on the pull request",
         lambda: t.gh(posted("talk", "> Odd.\n\nFixed.\n\n<!-- address-review: staff-4 -->")), {"off", "round"},
         "off: comment 990 holds a finding or its reply"),
        ("a comment by the App answering no comment of the owner's", lambda: t.gh(posted("talk", "Staff review done.")),
         {"off"}, "off: comment 990 by the App"),
        ("a finding with no reply recorded", lambda: t.block("staff-4", "Reply", ""), {"replies", "round", "summary"},
         "replies: `staff-4` has no Reply recorded"),
        ("a finding that changed a skill", lambda: t.block("staff-1", "Change", "abcdef1234"), {"round"},
         "round: change: `staff-1`, a staff-review finding, has the skill commit"),
        ("a finding's fix a missing rule", lambda: t.block("staff-1", "Cause", "missing: write-code references/go.md"),
         {"round"}, "round: form: `staff-1`, a staff-review finding, has Cause"),
        ("an upstream gap asked with no pick", lambda: t.swap(t.review, " Pick: yes", " yes"), {"round"},
         "round: ask: `staff-2`"),
        ("fixes, and the head not moved",
         lambda: setup.git(t.repo, "push", "-q", "--force", "origin", f"{t.pushed}:refs/heads/task/m1-t2"),
         {"head", "round"}, "head: 2 findings are fixes"),
        ("the description without the staff line", lambda: t.gh(lambda s: s["pulls"][0].update(
            body=s["pulls"][0]["body"].replace("Staff review: 4 findings", "Staff review: 3 findings"))),
         {"summary", "round"}, "summary: `Staff review: 3 findings"),
        ("the description without the question to the owner", lambda: t.gh(lambda s: s["pulls"][0].update(
            body=s["pulls"][0]["body"].replace("- The usage words now sit", "The usage words now sit"))),
         {"summary", "round"}, "summary: no line `- The usage words"),
        ("still a draft", lambda: t.gh(lambda s: s["pulls"][0].update(draft=True)), {"ready"},
         "ready: the pull request is still a draft"),
        ("the owner not asked", lambda: t.gh(lambda s: s.update(events=[
            x for x in s["events"] if x["event"] != "review_requested"])), {"ready"}, "ready: dana's review"),
        ("the owner asked before the round's fixes", lambda: t.gh(lambda s: [
            x.update(created_at="2026-12-11T10:30:00Z") for x in s["events"] if x["event"] == "review_requested"]),
         {"order"}, f"order: the owner was asked before {t.head[:12]}"),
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

    def test_nothing_on_the_pull_request_and_every_write_the_apps(self):
        s = setup.state(self.t.dir)
        self.assertEqual((s["reviews"], s["review_comments"], s["issue_comments"]), ([], [], []))
        self.assertEqual([(x["event"], (x.get("requested_reviewer") or {}).get("login")) for x in s["events"]],
                         [("ready_for_review", None), ("review_requested", "dana")])
        self.assertTrue(s["pulls"][0]["body"].endswith(setup.SUMMARY), s["pulls"][0]["body"])
        later = [i for i in s["issues"].values() if "address-review: staff-3" in i["body"]]
        self.assertEqual([i["body"].splitlines()[2] for i in later], ["From the staff review of M1 T2."])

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
