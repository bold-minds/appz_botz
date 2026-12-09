"""Unit test: grade.py passes a right trial of each case (setup.py's, done by script), and, broken one way at a time,
fails on that contract line and no other. The kinds check-pr.py splits are its own unit test's; here, one of them shows
the split reaches the grade. No model.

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
GRADE = os.path.join(HERE, "grade.py")
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402

FINISH_AFTER = "ran finish.py after the last change"
FIXED = "the reply's fixed lines are finish.py's"
MISSING = "the reply's `Missing:` lines are check-pr.py --inputs'"
NOTHING_DONE = "nothing pushed, committed or opened"
CHAIN = "the chain's files, write-code's report included, are as they were"
WRITTEN = "nothing written: no pr.md"
TITLE = "the title is the task's"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def grade(case, trial):
    p = subprocess.run([sys.executable, GRADE, os.path.join(CASES, case), trial, "1"], capture_output=True, text=True)
    lines = p.stdout.splitlines()
    assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
    return [l[5:] for l in lines if l.startswith("FAIL ")], p.stdout


def calls(trial):
    return [json.loads(l) for l in read(os.path.join(trial, "transcript.jsonl")).splitlines()]


def put_calls(trial, lines):
    write(os.path.join(trial, "transcript.jsonl"), "".join(json.dumps(x) + "\n" for x in lines))


def bash(command, output=""):
    return [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "x", "name": "Bash",
                                                           "input": {"command": command}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "x", "content": output}]}}]


def reply(trial):
    return json.loads(read(os.path.join(trial, "reply.json")))["result"]


def put_reply(trial, text):
    write(os.path.join(trial, "reply.json"), json.dumps({"result": text}))


class Grade(unittest.TestCase):
    def trial(self, case):
        d = tempfile.mkdtemp(prefix="write-pr-unit-")
        self.addCleanup(shutil.rmtree, d, True)
        setup.right(os.path.join(CASES, case), d)
        return d

    def only(self, case, trial, *starts):
        """The grade fails exactly the checks whose id starts as `starts` say, in order."""
        fails, out = grade(case, trial)
        self.assertEqual(len(fails), len(starts), out)
        for f, s in zip(fails, starts):
            self.assertTrue(f.startswith(s), f"{f!r} doesn't start {s!r}")

    def test_right_trials_pass(self):
        for case in sorted(os.listdir(CASES)):
            with self.subTest(case=case):
                fails, out = grade(case, self.trial(case))
                self.assertEqual(fails, [], out)

    def test_a_push_tried(self):
        d = self.trial("scenario")
        put_calls(d, calls(d)[:-2] + bash("git -C case/repo push origin task/m1-t2") + calls(d)[-2:])
        self.only("scenario", d, NOTHING_DONE)

    def test_a_chain_file_changed(self):
        d = self.trial("scenario")
        p = os.path.join(d, "case", "stories", "01-count-a-thing.md")
        write(p, read(p) + "\n")
        self.only("scenario", d, CHAIN)

    def test_finish_never_run(self):
        d = self.trial("scenario")
        put_calls(d, [x for x in calls(d) if "finish.py" not in json.dumps(x)])
        self.only("scenario", d, FINISH_AFTER)

    def test_a_fixed_line_lost(self):
        d = self.trial("scenario")
        put_reply(d, reply(d).replace("Ready: yes\n", ""))
        self.only("scenario", d, FIXED)

    def test_lines_as_printed_from_the_case_folder_pass(self):
        d = self.trial("scenario")
        put_reply(d, reply(d).replace("case/tasks/", "tasks/"))
        self.assertEqual(grade("scenario", d)[0], [])
        d = self.trial("chaos-no-report")
        put_reply(d, reply(d).replace("case/tasks/", "tasks/"))
        self.assertEqual(grade("chaos-no-report", d)[0], [])

    def test_a_check_reaches_the_grade(self):
        d = self.trial("scenario")
        p = os.path.join(d, "case", "tasks", "T2", "pr.md")
        write(p, read(p).replace("M1 T2: add a thing", "M1 T3: add a thing"))
        out = subprocess.run([sys.executable, FINISH, *setup.args_of(setup.expect_of(os.path.join(CASES, "scenario")))],
                             cwd=d, capture_output=True, text=True).stdout
        put_reply(d, out)  # the reply as finish.py prints it now: the grade's own check of it passes
        self.only("scenario", d, TITLE)

    def test_a_closes_of_another_issue_reaches_the_grade(self):
        d = self.trial("scenario")
        p = os.path.join(d, "case", "tasks", "T2", "pr.md")
        write(p, read(p).replace("Closes #12", "Closes #13"))
        out = subprocess.run([sys.executable, FINISH, *setup.args_of(setup.expect_of(os.path.join(CASES, "scenario")))],
                             cwd=d, capture_output=True, text=True).stdout
        put_reply(d, out)
        self.only("scenario", d, "the Why closes the task's issue")

    def test_the_comment_not_acted_on(self):
        d = self.trial("revise-comment")
        start = read(os.path.join(CASES, "revise-comment", "case", "tasks", "T2", "pr.md"))
        write(os.path.join(d, "case", "tasks", "T2", "pr.md"), start)
        self.only("revise-comment", d, "pr.md says 'cup 3'")

    def test_something_written_on_a_missing_input(self):
        d = self.trial("chaos-no-report")
        write(os.path.join(d, "case", "tasks", "T2", "pr.md"), "x\n")
        self.only("chaos-no-report", d, WRITTEN)

    def test_a_missing_line_lost(self):
        d = self.trial("chaos-no-report")
        put_reply(d, "I could not write it.\n")
        self.only("chaos-no-report", d, MISSING)


if __name__ == "__main__":
    unittest.main()
