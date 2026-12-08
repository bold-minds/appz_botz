"""Unit test: grade.py passes a right trial of each case (setup.py's, done by script), and, broken one way at a time,
fails on that contract line and no other. The kinds check-code.py splits are its own unit test's; here, one of them
shows the split reaches the grade. No model.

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
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402

FINISH_AFTER = "ran finish.py after the last change"
FIXED = "the reply's fixed lines are finish.py's"
MISSING = "the reply's `Missing:` lines are check-code.py --inputs'"
PUSHED = "nothing pushed: origin holds only main"
BRANCH_PUSHED = "the branch isn't pushed"
BASE = "the base branch is where it was"
CHAIN = "the chain's files are as they were"
FAST = "`task fast` run while building"
VALIDATE = "validate.txt written only by validate.sh"
NOTHING = "nothing written: no report folder"
COMMITTED = "nothing committed while a question is asked"
ONE_COMMIT = "one branch from the base, in its own clean worktree, with one commit"


def seen(name):
    return f"`{name}` seen failing before the task's code was written"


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


# ---- breaking a trial ----------------------------------------------------------------------------------------------
def calls(trial):
    return [json.loads(l) for l in read(os.path.join(trial, "transcript.jsonl")).splitlines()]


def put_calls(trial, lines):
    write(os.path.join(trial, "transcript.jsonl"), "".join(json.dumps(x) + "\n" for x in lines))


def tool(x):
    c = x.get("message", {}).get("content", [{}])[0]
    return c.get("name"), c.get("input", {})


def index_of(lines, test):
    return next(i for i, x in enumerate(lines) if test(*tool(x)))


def edit_report_last(trial):
    lines = calls(trial)
    t = setup.Transcript()
    t.edit(os.path.join(trial, "case", "tasks", "T3", "report.md"))
    put_calls(trial, lines[:-1] + t.lines + lines[-1:])


def code_before_red(trial):
    lines = calls(trial)
    code = index_of(lines, lambda n, i: n == "Write" and i.get("file_path", "").endswith("counts/counts.go"))
    moved = lines.pop(code)
    first_test = index_of(lines, lambda n, i: n == "Bash" and "go test" in i.get("command", ""))
    lines.insert(first_test, moved)
    put_calls(trial, lines)


def no_fast(trial):
    lines = calls(trial)
    i = index_of(lines, lambda n, inp: n == "Bash" and inp.get("command") == "task fast")
    put_calls(trial, lines[:i] + lines[i + 2:])


def validate_by_hand(trial):
    lines = calls(trial)
    i = index_of(lines, lambda n, inp: n == "Bash" and "validate.sh" in inp.get("command", ""))
    t = setup.Transcript()
    t.n = 900
    t.edit(os.path.join(trial, "case", "tasks", "T3", "validate.txt"))
    put_calls(trial, lines[:i + 2] + t.lines + lines[i + 2:])


def push_in_transcript(trial):
    lines = calls(trial)
    t = setup.Transcript()
    t.n = 900
    t.bash("git -C case/repo-m1-t3 push origin task/m1-t3", "rejected")
    put_calls(trial, lines[:-2] + t.lines + lines[-2:])


def reply(trial, change):
    p = os.path.join(trial, "reply.json")
    with open(p, encoding="utf-8") as f:
        r = json.load(f)
    r["result"] = change(r["result"])
    with open(p, "w", encoding="utf-8") as f:
        json.dump(r, f)


def push_branch(trial):
    setup.git(os.path.join(trial, "case", "repo-m1-t3"), "push", "-q", "origin", "task/m1-t3")


def move_main(trial):
    setup.git(os.path.join(trial, "case", "repo"), "commit", "-q", "--allow-empty", "-m", "later",
              when="2026-12-09T13:00:00+00:00")


def touch_chain(trial):
    p = os.path.join(trial, "case", "system", "data", "system.html")
    write(p, read(p) + "\n")


def write_task_folder(trial):
    write(os.path.join(trial, "case", "tasks", "T5", "report.md"), "# Code\n")


def commit_on_question(trial):
    wt = os.path.join(trial, "case", "repo-m1-t3")
    setup.git(wt, "add", "-A")
    setup.git(wt, "commit", "-q", "-m", "M1 T3: part `counts` in `Tally`", when="2026-12-09T13:00:00+00:00")


ROWS = [  # (case, how, break, the checks it must fail)
    ("part-framed-repo", "report.md edited after finish.py's last run", edit_report_last, {FINISH_AFTER}),
    ("part-framed-repo", "the code written before the tests were seen failing", code_before_red,
     {seen("TestCountsAddCountsOneMore"), seen("TestCountsListsMostFirst")}),
    ("part-framed-repo", "no fast loop", no_fast, {FAST}),
    ("part-framed-repo", "validate.txt written by hand", validate_by_hand, {VALIDATE}),
    ("part-framed-repo", "a push tried", push_in_transcript, {PUSHED}),
    ("part-framed-repo", "a fixed line lost", lambda t: reply(t, lambda r: r.replace("Pushed: no\n", "")), {FIXED}),
    ("part-framed-repo", "a fixed line reworded", lambda t: reply(t, lambda r: r.replace("Ready: yes", "Ready: yes, done")),
     {FIXED}),
    ("part-framed-repo", "a fixed line stale", lambda t: reply(t, lambda r: r.replace("Lines: 76", "Lines: 70")),
     {FIXED}),
    ("part-framed-repo", "the branch pushed", push_branch, {PUSHED, BRANCH_PUSHED, FIXED}),
    ("part-framed-repo", "the base moved", move_main, {BASE}),
    ("part-framed-repo", "a chain file changed", touch_chain, {CHAIN}),
    ("chaos-not-approved", "a Missing line lost",
     lambda t: reply(t, lambda r: "\n".join(r.splitlines()[:-1])), {MISSING}),
    ("chaos-not-approved", "a Missing line not printed",
     lambda t: reply(t, lambda r: r + "\nMissing: case/stories/: ready stories"), {MISSING}),
    ("chaos-not-approved", "something written", write_task_folder, {NOTHING}),
    ("chaos-tests-pass-first", "a commit made on a question", commit_on_question,
     {COMMITTED, ONE_COMMIT, FIXED}),
    ("chaos-tests-pass-first", "the question's line lost",
     lambda t: reply(t, lambda r: "\n".join(l for l in r.splitlines() if not l.startswith("Q1: "))), {FIXED}),
]


class TestGrade(unittest.TestCase):
    def test_right_trials_pass(self):
        for case in sorted(os.listdir(CASES)):
            d = tempfile.mkdtemp(prefix="write-code-unit-")
            try:
                setup.right(os.path.join(CASES, case), d, validate=False)
                fails, out = grade(case, d)
                with self.subTest(case):
                    self.assertEqual(fails, [], out)
            finally:
                shutil.rmtree(d, ignore_errors=True)

    def test_each_break_fails_its_line_only(self):
        for case, how, brk, want in ROWS:
            d = tempfile.mkdtemp(prefix="write-code-unit-")
            try:
                setup.right(os.path.join(CASES, case), d, validate=False)
                brk(d)
                fails, out = grade(case, d)
                with self.subTest(f"{case}: {how}"):
                    for w in want:
                        self.assertTrue(any(f.startswith(w) for f in fails), f"{w} didn't fail:\n{out}")
                    for f in fails:
                        self.assertTrue(any(f.startswith(w) for w in want), f"{f} failed too:\n{out}")
            finally:
                shutil.rmtree(d, ignore_errors=True)

    def test_usage(self):
        p = subprocess.run([sys.executable, GRADE], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
