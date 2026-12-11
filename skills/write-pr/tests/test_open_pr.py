"""Unit test: open-pr.py opens the task's pull request, or updates the open one, and sets its milestone, labels, project
and assignee, through `gh`; a second run changes nothing; it refuses, calling GitHub not at all, when check-pr.py fails
or the branch isn't on origin. A fake `gh` on PATH (fake_gh.py) holds state and records each call; no network. On a
right trial of the scenario case (T2, whose issue is #12), its task branch pushed to the trial's origin.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
OPEN = os.path.join(HERE, "..", "scripts", "open-pr.py")
FAKE = os.path.join(HERE, "fake_gh.py")
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402
import fake_app  # noqa: E402

BRANCH = "task/m1-t2"
URL = "https://github.com/acme/tally/pull/40"
PROJECT = "https://github.com/orgs/acme/projects/1"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class OpenPr(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="open-pr-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.e = setup.right(os.path.join(CASES, "scenario"), self.tmp)
        self.args = setup.args_of(self.e)
        self.pr = os.path.join(self.tmp, "case", "tasks", "T2", "pr.md")
        setup.git(os.path.join(self.tmp, "case", "repo"), "push", "-q", "origin", BRANCH)  # the caller's push
        bin_ = os.path.join(self.tmp, "bin")
        os.makedirs(bin_)
        gh = os.path.join(bin_, "gh")
        write(gh, f'#!/bin/sh\nexec {sys.executable} {FAKE} "$@"\n')
        os.chmod(gh, os.stat(gh).st_mode | stat.S_IXUSR)
        self.state_file = os.path.join(self.tmp, "state.json")
        self.log_file = os.path.join(self.tmp, "log")
        self.env = {**os.environ, "PATH": bin_ + os.pathsep + os.environ["PATH"], "FAKE_GH_STATE": self.state_file,
                    "FAKE_GH_LOG": self.log_file,
                    "APPZ_APP": os.path.join(self.tmp, "no-app.json")}  # no App, whatever this machine has
        self.save({"user": "dana", "next": 40, "pulls": [], "items": [],
                   "project": {"id": "PVT_1", "title": "Tally", "url": PROJECT},
                   "issues": {"12": {"number": 12, "labels": [{"name": "story 02: See the counts"}, {"name": "size: S"}],
                                     "milestone": {"number": 3, "title": "M1: Count things and see them"},
                                     "assignees": []}}})

    def save(self, s):
        write(self.state_file, json.dumps(s))

    def state(self):
        return json.loads(read(self.state_file))

    def run_open(self, branch=BRANCH, *flags):
        p = subprocess.run([sys.executable, OPEN, *self.args, "acme/tally", branch, *flags], cwd=self.tmp,
                           capture_output=True, text=True, env=self.env)
        return p.returncode, p.stdout.splitlines()

    def calls(self):
        try:
            return [json.loads(l) for l in read(self.log_file).splitlines()]
        except OSError:
            return []

    def writes(self):
        return [c for c in self.calls() if c["method"] != "GET" and c["path"] not in ("graphql:repository", "graphql:items")]

    def test_opens_when_none_is_open(self):
        code, out = self.run_open()
        self.assertEqual((code, out), (0, [
            f"PR: {URL}", "Author: dana (no App: the signed-in gh user)", "Milestone: M1: Count things and see them",
            "Labels: story 02: See the counts, size: S", "Project: Tally", "Assignee: dana", "Draft: yes",
            "Reviewer: none", "Closes: #12", "FAILS: 0"]))
        s = self.state()
        self.assertEqual(len(s["pulls"]), 1)
        pr = s["pulls"][0]
        self.assertTrue(pr["draft"])
        text = read(self.pr).splitlines()
        self.assertEqual((pr["title"], pr["head"]["ref"], pr["base"]["ref"]), (text[0], BRANCH, "milestone/m1"))
        self.assertEqual(pr["body"], "\n".join(text[2:]) + "\n")  # `tail -n +3`
        self.assertEqual([c["path"] for c in self.writes() if c["path"].endswith("/pulls")], ["/repos/acme/tally/pulls"])

    def test_updates_the_open_one_and_opens_no_second(self):
        s = self.state()
        s["pulls"] = [{"number": 77, "node_id": "PR_77", "html_url": "https://github.com/acme/tally/pull/77",
                       "state": "open", "title": "old title", "body": "old body", "head": {"ref": BRANCH},
                       "base": {"ref": "milestone/m1"}}]
        s["issues"]["77"] = {"number": 77, "milestone": None, "labels": [], "assignees": []}
        self.save(s)
        code, out = self.run_open()
        self.assertEqual((code, out[0], out[-1]), (0, "PR: https://github.com/acme/tally/pull/77", "FAILS: 0"))
        self.assertEqual([c for c in self.calls() if c["method"] == "POST" and c["path"].endswith("/pulls")], [])
        s = self.state()
        self.assertEqual(len(s["pulls"]), 1)
        self.assertEqual(s["pulls"][0]["title"], read(self.pr).splitlines()[0])
        self.assertEqual(s["issues"]["77"]["milestone"]["number"], 3)

    def test_milestone_and_labels_are_the_issues(self):
        self.run_open()
        issue = self.state()["issues"]["40"]
        self.assertEqual(issue["milestone"]["number"], 3)
        self.assertEqual(sorted(l["name"] for l in issue["labels"]), ["size: S", "story 02: See the counts"])

    def test_project_and_assignee(self):
        self.run_open()
        s = self.state()
        self.assertEqual(s["items"], ["PR_40"])
        self.assertEqual([u["login"] for u in s["issues"]["40"]["assignees"]], ["dana"])
        self.assertEqual([c for c in self.calls() if "reviewers" in c["path"]], [])  # none requested

    def test_a_second_run_changes_nothing(self):
        self.run_open()
        first, before = self.state(), len(self.calls())
        code, out = self.run_open()
        self.assertEqual((code, out[0], out[-1]), (0, f"PR: {URL}", "FAILS: 0"))
        self.assertEqual([c for c in self.calls()[before:] if c["method"] != "GET" and c["path"] != "graphql:items"
                          and c["path"] != "graphql:repository"], [])
        self.assertEqual(self.state(), first)

    def use_app(self, blind_project=False):
        app = fake_app.FakeApp(self.tmp)
        self.addCleanup(app.close)
        self.env.update(app.env())
        if blind_project:
            s = self.state()
            s["app_blind_project"] = True
            self.save(s)
        return app

    def test_with_an_app_every_gh_call_runs_on_its_token_and_a_draft_asks_no_one(self):
        app = self.use_app()
        code, out = self.run_open()
        self.assertEqual((code, out), (0, [
            f"PR: {URL}", "Author: acme-bot[bot]", "Milestone: M1: Count things and see them",
            "Labels: story 02: See the counts, size: S", "Project: Tally", "Assignee: dana", "Draft: yes",
            "Reviewer: none", "Closes: #12", "FAILS: 0"]))
        self.assertEqual([r["body"] for r in app.requests if r["method"] == "POST"], [{"repositories": ["tally"]}])
        by_user = [c["path"] for c in self.calls() if c["token"] is None]
        self.assertEqual(by_user, ["/user"])  # only the reviewer is looked up without the App's token
        self.assertTrue(all(c["token"] == fake_app.TOKEN for c in self.calls() if c["path"] != "/user"))
        self.assertEqual([c for c in self.calls() if "requested_reviewers" in c["path"]], [])
        s = self.state()
        self.assertEqual([u["login"] for u in s["issues"]["40"]["assignees"]], ["dana"])
        self.assertEqual(s["items"], ["PR_40"])

    def test_ready_marks_the_draft_ready_then_asks_the_owner_once(self):
        self.use_app()
        self.run_open()
        before = len(self.calls())
        code, out = self.run_open(BRANCH, "--ready")
        self.assertEqual((code, out[6:8], out[-1]), (0, ["Draft: no", "Reviewer: dana"], "FAILS: 0"))
        after = self.calls()[before:]
        kinds = [c["path"] for c in after if c["path"] in ("graphql:markPullRequestReadyForReview",)
                 or c["path"].endswith("/requested_reviewers")]
        self.assertEqual(kinds, ["graphql:markPullRequestReadyForReview", "/repos/acme/tally/pulls/40/requested_reviewers"])
        self.assertTrue(all(c["token"] == fake_app.TOKEN for c in after if c["path"] != "/user"))
        self.assertFalse(self.state()["pulls"][0]["draft"])
        before = len(self.calls())
        code, out = self.run_open(BRANCH, "--ready")  # a second run asks no one again
        self.assertEqual(out[6:8], ["Draft: no", "Reviewer: dana"])
        self.assertEqual([c for c in self.calls()[before:] if c["method"] != "GET" and c["path"] not in
                          ("graphql:items", "graphql:repository")], [])
        before = len(self.calls())
        code, out = self.run_open()  # a refresh leaves a ready pull request ready
        self.assertEqual(out[6], "Draft: no")
        self.assertEqual([c for c in self.calls()[before:] if "requested_reviewers" in c["path"]
                          or "ReadyForReview" in c["path"]], [])

    def test_ready_without_an_app_asks_no_one(self):
        self.run_open()
        code, out = self.run_open(BRANCH, "--ready")
        self.assertEqual((code, out[6:8]), (0, ["Draft: no", "Reviewer: none"]))
        self.assertEqual([c for c in self.calls() if "requested_reviewers" in c["path"]], [])

    def test_without_an_app_it_falls_back_and_says_so(self):
        code, out = self.run_open()
        self.assertEqual(out[1], "Author: dana (no App: the signed-in gh user)")
        self.assertTrue(all(c["token"] is None for c in self.calls()))
        self.assertEqual([c for c in self.calls() if "requested_reviewers" in c["path"]], [])

    def test_when_the_app_cannot_see_the_project_only_that_step_uses_the_users_token(self):
        self.use_app(blind_project=True)
        code, out = self.run_open()
        self.assertEqual((code, out[0], out[-1]), (0, f"PR: {URL}", "FAILS: 0"))
        self.assertIn("Project: Tally (the App cannot see it: added with your token)", out)
        self.assertIn("Author: acme-bot[bot]", out)
        gql = [c for c in self.calls() if c["path"].startswith("graphql:")]
        self.assertEqual([c["token"] is None for c in gql if c["path"] == "graphql:repository"], [False, True])  # tried the App first
        self.assertEqual({c["token"] for c in gql if c["path"] != "graphql:repository"}, {None})
        self.assertEqual(self.state()["items"], ["PR_40"])
        self.assertTrue(all(c["token"] == fake_app.TOKEN for c in self.calls() if not c["path"].startswith("graphql:")
                            and c["path"] != "/user"))

    def test_refuses_when_check_pr_fails(self):
        write(self.pr, read(self.pr).replace("M1 T2: add", "M1 T3: add", 1))
        code, out = self.run_open()
        self.assertEqual(code, 1)
        self.assertTrue(out[0].startswith("FAIL check-pr: title: "), out)
        self.assertEqual(out[-1], "FAILS: 1")
        self.assertEqual(self.calls(), [])

    def test_refuses_when_the_branch_isnt_on_origin(self):
        code, out = self.run_open("task/m1-t9")
        self.assertEqual((code, out), (1, ["FAIL branch: task/m1-t9 isn't on origin; push it first", "FAILS: 1"]))
        self.assertEqual(self.calls(), [])

    def test_ready_refuses_while_the_staff_review_is_unanswered(self):
        os.makedirs(os.path.join(self.tmp, "case", "tasks", "T2", "staff"))
        write(os.path.join(self.tmp, "case", "tasks", "T2", "staff", "findings.md"),
              f"# Findings: M1 T2, pull request #40, on {'a' * 40}\n\n- Odd.\n")
        code, out = self.run_open(BRANCH, "--ready")
        self.assertEqual((code, out[0]), (1, "FAIL staff: the staff review isn't answered yet: the owner is asked "
                                             "only once its line is in pr.md"))
        self.assertEqual(self.calls(), [])


if __name__ == "__main__":
    unittest.main()
