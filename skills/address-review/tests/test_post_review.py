"""Unit test: post-review.py refuses, writing nothing to GitHub, until the facts before posting hold (the fixed commit
pushed above all); posts one reply per comment, in its thread or quoting it, and opens a later's issue in the task
issue's milestone, on the Project; a second run posts nothing; with an App configured, every write runs on the App's
token and the replies are the bot's. No model, no network: a fake gh and a fake App API on localhost.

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
POST = os.path.join(HERE, "..", "scripts", "post-review.py")
CHECK = os.path.join(HERE, "..", "scripts", "check-review.py")
OPEN_SKILLS = os.path.join(HERE, "..", "scripts", "open-skills-pr.py")
sys.path.insert(0, HERE)
import setup  # noqa: E402

fake_app = setup.load("fake_app", os.path.join(setup.WRITE_PR, "tests", "fake_app.py"))


class PostReview(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="address-review-post-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def run_(self, script, extra_env=None):
        p = subprocess.run([sys.executable, script, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True, env={**setup.env(self.dir), **(extra_env or {})})
        return p.returncode, p.stdout.splitlines()

    def calls(self):
        try:
            return [json.loads(l) for l in setup.read(os.path.join(self.dir, "gh.log")).splitlines()]
        except OSError:
            return []

    def writes(self):
        return [c for c in self.calls() if c["method"] != "GET" and c["path"] not in ("graphql:repository",
                                                                                      "graphql:items")]

    def state(self):
        return json.loads(setup.read(os.path.join(self.dir, "state.json")))

    def test_refuses_before_the_fix_is_pushed(self):
        self.e = setup.case(self.dir)
        setup.script(self.dir, "read-review.py", self.e)
        code, out = self.run_(POST)
        self.assertEqual(code, 1)
        self.assertTrue(any(l.startswith("FAIL gate: form: `line-101`'s Kind") for l in out), out)
        self.assertEqual(self.writes(), [])

    def test_a_second_run_posts_nothing(self):
        self.e = setup.right(self.dir)
        before = self.state()
        os.remove(os.path.join(self.dir, "gh.log"))
        code, out = self.run_(POST)
        self.assertEqual((code, out), (0, ["Replies: 0 posted, 5 there already", "Issues: #503", "FAILS: 0"]))
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.state(), before)

    def test_replies_go_where_they_belong(self):
        self.e = setup.right(self.dir)
        s = self.state()
        line = next(c for c in s["review_comments"] if "address-review: line-101 " in c["body"])
        self.assertEqual(line["in_reply_to_id"], 101)
        talk = next(c for c in s["issue_comments"] if "address-review: talk-301 " in c["body"])
        self.assertTrue(talk["body"].startswith("> At some point"), talk["body"])
        self.assertIn("Tracked in #503.", talk["body"])
        issue = s["issues"]["503"]
        self.assertEqual((issue["milestone"]["number"], [l["name"] for l in issue["labels"]]),
                         (3, ["story 01: Count a thing", "size: S"]))
        self.assertIn("I_503", s["items"])
        chat = next(c for c in s["issue_comments"] if "address-review: chat-" in c["body"])
        self.assertTrue(chat["body"].startswith("> the usage words should not be going into a .go file"))

    def test_a_chat_item_naming_a_thread_is_answered_in_it(self):
        """The owner answers in chat a pick asked in a line comment's thread: the reply goes in that thread, and the
        check fails when it goes on the pull request instead."""
        self.e = setup.right(self.dir)
        chat = os.path.join(self.dir, "chat.md")
        setup.write(chat, setup.read(chat) + "- December 12th, 2026, thread 102: yes, leave it as it is\n")
        out = setup.script(self.dir, "read-review.py", self.e).splitlines()
        key = out[-1].split(": ")[-1]
        self.assertEqual((out[0], out[-1]), ("Round: case/tasks/T2/review-2", f"Comments: 1: {key}"))
        t2 = os.path.join(self.dir, "case", "tasks", "T2")
        md = os.path.join(t2, "review-2", "review.md")
        self.assertIn("Where: `thread 102`, in chat, December 12th, 2026, thread line-102\n", setup.read(md))
        setup.fill(md, {key: {"Kind": "question", "Cause": "none", "Change": "none",
                              "Reply": "Kept as it is: Open checks the folder and setup makes it."}})
        setup.write(os.path.join(t2, "pr-changes.md"),
                    f'- "{key}: yes, leave it as it is": nothing in the text changed; it answers a question\n')
        code, out = self.run_(POST)
        self.assertEqual((code, out[0]), (0, "Replies: 1 posted, 0 there already"))
        s = self.state()
        reply = next(c for c in s["review_comments"] if f"address-review: {key} " in c["body"])
        self.assertEqual(reply["in_reply_to_id"], 102)
        self.assertTrue(reply["body"].startswith("> yes, leave it as it is"), reply["body"])
        self.assertEqual([c for c in s["issue_comments"] if f"address-review: {key} " in c["body"]], [])
        code, out = self.run_(CHECK)
        self.assertEqual(out[-1], "FAILS: 1", out)  # the log only: finish.py writes it
        self.assertTrue(out[0].startswith("FAIL log: "), out)
        # the same reply, posted on the pull request instead of in the thread
        s["review_comments"].remove(reply)
        s["issue_comments"].append({"id": 990, "issue": 40, "user": reply["user"], "body": reply["body"]})
        setup.write(os.path.join(self.dir, "state.json"), json.dumps(s))
        code, out = self.run_(CHECK)
        self.assertIn(f"FAIL replies: `{key}`'s reply isn't in its thread", out)

    def test_as_the_app(self):
        self.e = setup.right(self.dir)
        s = self.state()  # take the replies and the issue away, so they are posted again, as the App
        s["review_comments"] = [c for c in s["review_comments"] if "address-review" not in c["body"]]
        s["issue_comments"] = [c for c in s["issue_comments"] if "address-review" not in c["body"]]
        s["issues"] = {k: v for k, v in s["issues"].items() if "address-review" not in v.get("body", "")}
        setup.write(os.path.join(self.dir, "state.json"), json.dumps(s))
        os.remove(os.path.join(self.dir, "gh.log"))
        app = fake_app.FakeApp(self.dir)
        self.addCleanup(app.close)
        # the skills pull request, opened with no App, now asks the owner to review it, as the App
        code, out = self.run_(OPEN_SKILLS, app.env())
        self.assertEqual(out, [f"Skills PR: {setup.SKILLS_PR}", "FAILS: 0"])
        self.assertIn(("POST", "/repos/acme/skills/pulls/1/requested_reviewers", fake_app.TOKEN),
                      [(c["method"], c["path"], c["token"]) for c in self.writes()])
        code, out = self.run_(POST, app.env())
        self.assertEqual(code, 0, out)
        self.assertEqual(out[0], "Replies: 5 posted, 0 there already")
        self.assertTrue(self.writes())
        self.assertEqual({c["token"] for c in self.writes()}, {fake_app.TOKEN})
        code, out = self.run_(CHECK, app.env())
        self.assertEqual(out[-1], "FAILS: 0", out)
        # a reply by anyone but the App fails once an App is configured
        s = self.state()
        next(c for c in s["issue_comments"] if "address-review: talk-301 " in c["body"])["user"] = {"login": "dana"}
        setup.write(os.path.join(self.dir, "state.json"), json.dumps(s))
        code, out = self.run_(CHECK, app.env())
        self.assertIn("FAIL replies: `talk-301`'s reply is by dana, not the App", out)


if __name__ == "__main__":
    unittest.main()
