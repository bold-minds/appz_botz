"""Unit test: publish-issues.py makes the milestone, the story labels, an issue per task and the project through `gh`,
and a second run updates by marker and creates nothing. A fake `gh` on PATH (fake_gh.py) holds state and records each
call; no network. On a copy of the revise case's folder (Found It's milestone 1, six tasks), approved.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLISH = os.path.join(HERE, "..", "scripts", "publish-issues.py")
FAKE = os.path.join(HERE, "fake_gh.py")
REVISE = os.path.join(HERE, "cases", "revise-found-it")
ARGS = ["case/tasks", "case/plan", "1", "case/stories", "acme/found-it"]
REPO = "https://github.com/acme/found-it"

spec = importlib.util.spec_from_file_location("check_tasks", os.path.join(HERE, "..", "scripts", "check-tasks.py"))
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="publish-issues-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(REVISE, "case"), os.path.join(self.tmp, "case"))
        self.data = os.path.join(self.tmp, "case", "tasks", "data")
        self.approve()
        bin_ = os.path.join(self.tmp, "bin")
        os.makedirs(bin_)
        gh = os.path.join(bin_, "gh")
        write(gh, f'#!/bin/sh\nexec {sys.executable} {FAKE} "$@"\n')
        os.chmod(gh, os.stat(gh).st_mode | stat.S_IXUSR)
        self.env = {**os.environ, "PATH": bin_ + os.pathsep + os.environ["PATH"],
                    "FAKE_GH_STATE": os.path.join(self.tmp, "state.json"), "FAKE_GH_LOG": os.path.join(self.tmp, "log"),
                    "FAKE_GH_TYPES": "Task,Bug"}

    def approve(self):
        write(os.path.join(self.data, "approved.md"), '- (chat, December 9th, 2026, owner) "milestone 1 lgtm"\n')
        write(os.path.join(self.data, "approved-tasks.md"), read(os.path.join(self.data, "tasks.md")))

    def run_publish(self, **env):
        p = subprocess.run([sys.executable, PUBLISH, *ARGS], cwd=self.tmp, capture_output=True, text=True,
                           env={**self.env, **env})
        return p.returncode, p.stdout.splitlines()

    def calls(self):
        try:
            return [json.loads(l) for l in read(self.env["FAKE_GH_LOG"]).splitlines()]
        except OSError:
            return []

    def state(self):
        return json.loads(read(self.env["FAKE_GH_STATE"]))

    def made(self, method, path):
        return [c for c in self.calls() if c["method"] == method and c["path"] == path]

    def test_first_run_creates_everything(self):
        code, out = self.run_publish()
        self.assertEqual((code, out), (0, [
            f"Milestone: {REPO}/milestone/1",
            "Project: https://github.com/users/acme/projects/1 (turn on its built-in workflows, closed -> Done and "
            "pull request merged -> Done, in its settings: the API can't)",
            "Issues: 6 created, 0 updated", "File: case/tasks/data/issues.md", "FAILS: 0"]))
        s = self.state()
        self.assertEqual([m["title"] for m in s["milestones"]], ["M1: Add what you find and see the box"])
        self.assertTrue(s["milestones"][0]["description"].startswith("After it, the office can: add a found item"))
        self.assertEqual(sorted(l["name"] for l in s["labels"]),
                         ["story 01: Add a found item", "story 02: See what's in the box"])
        self.assertEqual(len({l["color"] for l in s["labels"]}), 1)
        by = {i["title"].split(":")[0]: i for i in s["issues"]}
        self.assertEqual(list(by), ["T1", "T2", "T3", "T4", "T5", "T6"])
        t2 = by["T2"]
        self.assertEqual((t2["title"], t2["type"], t2["milestone"], t2["labels"]),
                         ("T2: 01-1, 01-2: add a found item", "Task", 1, ["story 01: Add a found item"]))
        for part in ("Add a found item taking what it is", "01-1: Given someone found \"Blue umbrella\"",
                     "Behavior tests:\n- `An item added with a photo shows on the board` in "
                     "`web/features/add-a-found-item.feature`: 01-1\n- `An item added without a photo is still added` "
                     "in `web/features/add-a-found-item.feature`: 01-2", "`items` in `Items program`", "about 290 source lines, tests not counted",
                     f"Waits on: #{by['T1']['number']}", "<!-- appz: m1 T2 -->"):
            self.assertIn(part, t2["body"])
        self.assertIn("Scenarios:\n- 01-1: ", t2["body"])  # a grouped task lists each scenario
        self.assertIn("\n- 01-2: ", t2["body"])
        self.assertNotIn("Shares", t2["body"])
        # what each task waits on, read from tasks.md by check-tasks' parser, never written in
        waits = {x["id"]: x["waits"] for x in ct.parse(read(os.path.join(self.data, "tasks.md")))[0]["tasks"]}
        t6_waits = ", ".join(f"#{by[w]['number']}" for w in waits["T6"])
        self.assertIn("E2E tests:", by["T6"]["body"])
        self.assertIn(f"Waits on: {t6_waits}\n", by["T6"]["body"])
        self.assertIn("Waits on: nothing", by["T1"]["body"])
        # GitHub's own "blocked by" for each Waits on
        self.assertEqual(len(self.made("POST", f"/repos/acme/found-it/issues/{by['T6']['number']}/dependencies/"
                                               "blocked_by")), len(waits["T6"]))
        self.assertEqual(sum(len(v) for v in s["deps"].values()), sum(len(w) for w in waits.values()))
        self.assertEqual(len(s["projects"]), 1)
        self.assertEqual(sorted(s["projects"][0]["items"]), sorted(i["node_id"] for i in s["issues"]))
        self.assertEqual(s["projects"][0]["title"], "Found It")
        self.assertEqual(read(os.path.join(self.data, "issues.md")),
                         "# Issues: Found It, Milestone 1\n\n"
                         f"Milestone: {REPO}/milestone/1\nProject: https://github.com/users/acme/projects/1\n\n"
                         + "".join(f"- T{k}: #{k} {REPO}/issues/{k}\n" for k in range(1, 7)))

    def test_limit_line_is_in_the_issue_body(self):
        tasks = read(os.path.join(self.data, "tasks.md"))
        write(os.path.join(self.data, "tasks.md"), tasks.replace(
            "Lines: about 290\n", 'Lines: about 800\nLimit: 900 lines (chat, December 10th, 2026, owner) "go"\n', 1))
        self.approve()
        self.assertEqual(self.run_publish()[0], 0)
        by = {i["title"].split(":")[0]: i for i in self.state()["issues"]}
        self.assertIn('Line limit: 900 lines for this task, lifted by the owner\'s words: (chat, December 10th, 2026, '
                      'owner) "go"', by["T2"]["body"])
        self.assertNotIn("Line limit", by["T3"]["body"])

    def test_second_run_updates_by_marker_and_creates_nothing(self):
        self.run_publish()
        first = self.state()
        issues_md = read(os.path.join(self.data, "issues.md"))
        before = len(self.calls())
        code, out = self.run_publish()
        self.assertEqual((code, out[2], out[-1]), (0, "Issues: 0 created, 6 updated", "FAILS: 0"))
        again = self.calls()[before:]
        for c in again:
            self.assertNotIn(c["method"] + c["path"].rsplit("/", 1)[-1],
                             ("POSTissues", "POSTmilestones", "POSTlabels", "POSTgraphql:createProjectV2",
                              "POSTgraphql:addProjectV2ItemById", "POSTblocked_by"), c)
        s = self.state()
        self.assertEqual((len(s["issues"]), len(s["milestones"]), len(s["labels"]), len(s["projects"])),
                         (6, 1, 2, 1))
        self.assertEqual(s["deps"], first["deps"])
        self.assertEqual(read(os.path.join(self.data, "issues.md")), issues_md)

    def test_a_removed_task_is_closed_as_not_planned(self):
        self.run_publish()
        tasks = read(os.path.join(self.data, "tasks.md"))
        cut = tasks.index("### T6: e2e")
        write(os.path.join(self.data, "tasks.md"), tasks[:cut].rstrip() + "\n")
        self.approve()
        code, out = self.run_publish()
        self.assertEqual((code, out[2:4], out[-1]), (0, ["Issues: 0 created, 5 updated", "Gone: #6"], "FAILS: 0"))
        gone = next(i for i in self.state()["issues"] if i["number"] == 6)
        self.assertEqual((gone["state"], gone["state_reason"]), ("closed", "not_planned"))
        self.assertNotIn("T6", read(os.path.join(self.data, "issues.md")))
        # and a closed one is not reported again
        self.approve()
        self.assertNotIn("Gone: #6", self.run_publish()[1])

    def test_not_approved_refuses_and_calls_nothing(self):
        os.remove(os.path.join(self.data, "approved.md"))
        code, out = self.run_publish()
        self.assertEqual((code, out[-1]), (1, "FAILS: 1"))
        self.assertTrue(out[0].startswith("FAIL approved: Approved: no: no data/approved.md"), out)
        self.assertEqual(self.calls(), [])
        self.assertFalse(os.path.exists(os.path.join(self.data, "issues.md")))

    def test_tasks_changed_since_approval_refuses(self):
        write(os.path.join(self.data, "tasks.md"), read(os.path.join(self.data, "tasks.md")) + "\n")
        code, out = self.run_publish()
        self.assertEqual((code, out[-1]), (1, "FAILS: 1"))
        self.assertIn("tasks.md isn't approved-tasks.md", out[0])
        self.assertEqual(self.calls(), [])

    def test_no_issue_types_no_type(self):
        code, out = self.run_publish(FAKE_GH_TYPES="")
        self.assertEqual((code, out[-1]), (0, "FAILS: 0"))
        self.assertTrue(all("type" not in i for i in self.state()["issues"]))

    def test_blocked_by_refused_keeps_waits_on_and_says_so(self):
        code, out = self.run_publish(FAKE_GH_REFUSE="blocked_by")
        self.assertEqual((code, out[-1]), (0, "FAILS: 0"))
        self.assertTrue(any(l.startswith("Blocked by: GitHub refused the links (gh: Forbidden (HTTP 403))") for l in out),
                        out)
        s = self.state()
        self.assertEqual(s["deps"].get("2"), [])
        self.assertIn("Waits on: #1", next(i for i in s["issues"] if i["number"] == 2)["body"])
        self.assertEqual(len(s["projects"][0]["items"]), 6)  # the rest went on

    def test_usage(self):
        p = subprocess.run([sys.executable, PUBLISH, "case/tasks", "case/plan", "1", "case/stories", "no-slash"],
                           cwd=self.tmp, capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
