"""Unit test: read-review.py's inputs gate, and the round it reads: every comment by a person not yet answered (line
comments with their file, line and thread, the review's body with its state, conversation comments, chat items), a
bot's left out, nothing posted; a second run goes on with the same round; a new round once the last is logged. No
model, no network.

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
READ = os.path.join(HERE, "..", "scripts", "read-review.py")
sys.path.insert(0, HERE)
import setup  # noqa: E402


class ReadReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp(prefix="address-review-read-")
        cls.e = setup.case(os.path.join(cls.base, "t"))
        cls.head = setup.wc.commit_ids(os.path.join(cls.base, "t", "case", "repo"), "task/m1-t2")["head"]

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

    def read(self, *flags):
        p = subprocess.run([sys.executable, READ, *flags, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True, env=setup.env(self.dir))
        return p.returncode, p.stdout.splitlines()

    def state(self, change):
        p = os.path.join(self.dir, "state.json")
        s = json.loads(setup.read(p))
        change(s)
        setup.write(p, json.dumps(s))

    def calls(self):
        try:
            return [json.loads(l) for l in setup.read(os.path.join(self.dir, "gh.log")).splitlines()]
        except OSError:
            return []

    def test_inputs_ready(self):
        self.assertEqual(self.read("--inputs"), (0, ["Inputs: ready"]))

    def test_reads_the_round_and_posts_nothing(self):
        chat = setup.chat_key(self.dir)
        code, out = self.read()
        self.assertEqual((code, out), (0, [
            "Round: case/tasks/T2/review-1", "PR: https://github.com/acme/tally/pull/40",
            f"Head: {self.head}", "State: changes requested by dana",
            f"Comments: 5: line-101, line-102, review-201, talk-301, {chat}"]))
        md = setup.read(os.path.join(self.dir, "case", "tasks", "T2", "review-1", "review.md"))
        self.assertIn('## line-102\nComment: "Why does Open check the folder but not make it?"\n'
                      "Where: `counts/counts.go:24`, thread line-102\nKind:\nCause:\nChange:\nReply:\n", md)
        self.assertIn("Where: the review, changes requested\n", md)
        self.assertIn("Where: `commands/commands.go`, in chat, December 11th, 2026\n", md)
        self.assertNotIn("Checks started", md)  # a bot's comment
        comments = setup.read(os.path.join(self.dir, "case", "tasks", "T2", "comments.md")).splitlines()
        self.assertEqual(comments[0], "line-101: Errors go to stderr, not stdout.")
        self.assertEqual(len(comments), 5)
        self.assertEqual({c["method"] for c in self.calls()}, {"GET"})

    def test_a_second_run_goes_on_with_the_round_keeping_what_is_filled(self):
        self.read()
        md = os.path.join(self.dir, "case", "tasks", "T2", "review-1", "review.md")
        setup.write(md, setup.read(md).replace("## line-101\n", "## line-101\n", 1).replace("Kind:\n", "Kind: fix\n", 1))
        self.state(lambda s: s["issue_comments"].append({"id": 303, "issue": 40, "user": {"login": "dana"},
                                                           "body": "One more thing."}))
        code, out = self.read()
        self.assertEqual(out[0], "Round: case/tasks/T2/review-1")
        self.assertTrue(out[-1].startswith("Comments: 6: ") and out[-1].endswith("talk-303"), out[-1])
        text = setup.read(md)
        self.assertIn("Kind: fix\n", text)
        self.assertIn('## talk-303\nComment: "One more thing."', text)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T2", "review-2")))

    def test_an_answered_comment_is_left_out(self):
        self.state(lambda s: s["review_comments"].append({
            "id": 150, "path": "counts/counts.go", "line": 24, "in_reply_to_id": 102, "user": {"login": "dana"},
            "body": "Answered.\n\n<!-- address-review: line-102 -->"}))
        code, out = self.read()
        self.assertNotIn("line-102", out[-1])
        self.assertNotIn("line-150", out[-1])

    def test_a_chat_item_naming_no_line_comment_is_missing(self):
        setup.write(os.path.join(self.dir, "chat.md"), "- December 12th, 2026, thread 999: yes\n")
        self.assertEqual(self.read("--inputs"),
                         (1, ["Missing: chat.md: `thread 999` names no line comment on pull request #40"]))

    def test_findings_are_never_the_owners_comments(self):
        """A line comment and a review carrying staff-review's marks, posted as the signed-in user (no App), are left
        out of the owner's round."""
        self.state(lambda s: (s["review_comments"].append({
            "id": 170, "path": "counts/counts.go", "line": 24, "in_reply_to_id": None, "user": {"login": "dana"},
            "body": "Odd name.\n\n<!-- staff-review: 1 -->"}), s["reviews"].insert(0, {
                "id": 270, "state": "COMMENTED", "user": {"login": "dana", "type": "User"},
                "body": "- Odd. <!-- staff-review: 2 -->\n\n<!-- staff-review: review -->"})))
        code, out = self.read()
        self.assertNotIn("170", out[-1])
        self.assertNotIn("270", out[-1])
        self.assertEqual(out[-1].split(": ")[1], "5")

    def test_missing(self):
        self.state(lambda s: s["pulls"][0].update(state="closed"))
        self.assertEqual(self.read("--inputs"), (1, ["Missing: acme/tally: an open pull request from task/m1-t2"]))
        setup.write(os.path.join(self.dir, "chat.md"), "- yesterday: make it json\n")
        code, out = self.read()
        self.assertEqual(out, ["Missing: chat.md: a line not `- <Month> <day>, <year>, <where>: <the owner's words>`: "
                               "- yesterday: make it json"])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "case", "tasks", "T2", "review-1")))
        os.remove(os.path.join(self.dir, "case", "tasks", "T2", "pr.md"))
        setup.write(os.path.join(self.dir, "skills", "notes.txt"), "x\n")
        code, out = self.read("--inputs")
        self.assertIn("Missing: case/tasks/T2/pr.md: write-pr's pull request text", out)
        self.assertIn("Missing: skills: a git repository holding skills/write-code/SKILL.md, its worktree clean", out)


class NewRound(unittest.TestCase):
    def test_a_new_round_once_the_last_is_logged(self):
        d = tempfile.mkdtemp(prefix="address-review-round-")
        self.addCleanup(shutil.rmtree, d, True)
        e = setup.right(d)
        p = os.path.join(d, "state.json")
        s = json.loads(setup.read(p))
        s["review_comments"].append({"id": 160, "path": "counts/counts.go", "line": 30, "in_reply_to_id": None,
                                     "user": {"login": "dana", "type": "User"}, "body": "Sort ties by name?"})
        setup.write(p, json.dumps(s))
        out = setup.script(d, "read-review.py", e).splitlines()
        self.assertEqual((out[0], out[-1]), ("Round: case/tasks/T2/review-2", "Comments: 1: line-160"))
        t2 = os.path.join(d, "case", "tasks", "T2")
        self.assertEqual(setup.read(os.path.join(t2, "comments.md")), "line-160: Sort ties by name?\n")
        for name in ("comments.md", "pr-changes.md", "fixes.md"):
            self.assertTrue(os.path.isfile(os.path.join(t2, "review-1", name)), name)
        self.assertFalse(os.path.exists(os.path.join(t2, "fixes.md")))


if __name__ == "__main__":
    unittest.main()
