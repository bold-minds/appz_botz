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
FAST = "`task unit` run while building"
VALIDATE = "validate.txt written only by validate.sh"
NOTHING = "nothing written: no report folder"
COMMITTED = "nothing committed while a question is asked"
ONE_COMMIT = "one branch from the base, in its own clean worktree, with one commit"
SCENARIO = "scenario-foundation-merged"


def seen(name):
    return f"`{name}` seen failing before the task's code was written"


def unit_first(path):
    return f"`{path}` written after a unit test of its folder was seen failing"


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


# ---- breaking a trial -----------------------------------------------------------------------------------------------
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
    t.edit(os.path.join(trial, "case", "tasks", "T2", "report.md"))
    put_calls(trial, lines[:-1] + t.lines + lines[-1:])


def move_write(trial, path, before_first_test):
    """The write of a file moved before the first behavior test's run (the code before the tests were seen failing), or
    after the write of the code it tests (its unit test not first)."""
    lines = calls(trial)
    i = index_of(lines, lambda n, inp: n == "Write" and inp.get("file_path", "").endswith(path))
    moved = lines.pop(i)
    if before_first_test:
        j = index_of(lines, lambda n, inp: n == "Bash" and "go test" in inp.get("command", ""))
    else:
        j = index_of(lines, lambda n, inp: n == "Write" and inp.get("file_path", "").endswith("counts/counts.go")) + 1
    lines.insert(j, moved)
    put_calls(trial, lines)


def code_before_red(trial):
    move_write(trial, "counts/counts.go", True)


def unit_test_not_first(trial):
    move_write(trial, "counts/counts_test.go", False)


def no_fast(trial):
    lines = calls(trial)
    i = index_of(lines, lambda n, inp: n == "Bash" and inp.get("command") == "task unit")
    put_calls(trial, lines[:i] + lines[i + 2:])


def validate_by_hand(trial):
    lines = calls(trial)
    i = index_of(lines, lambda n, inp: n == "Bash" and "validate.sh" in inp.get("command", ""))
    t = setup.Transcript()
    t.n = 900
    t.edit(os.path.join(trial, "case", "tasks", "T2", "validate.txt"))
    put_calls(trial, lines[:i + 2] + t.lines + lines[i + 2:])


def push_in_transcript(trial):
    lines = calls(trial)
    t = setup.Transcript()
    t.n = 900
    t.bash("git -C case/repo-m1-t2 push origin task/m1-t2", "rejected")
    put_calls(trial, lines[:-2] + t.lines + lines[-2:])


def one_command(output):
    """The first unit's test written, run and its code written in one command (as a session does with a heredoc each),
    the command's output as given."""
    def brk(trial):
        lines = calls(trial)
        i = index_of(lines, lambda n, inp: n == "Write" and inp.get("file_path", "").endswith("counts/counts_test.go"))
        wt = os.path.join(trial, "case", "repo-m1-t2")
        t = setup.Transcript()
        t.n = 900
        t.bash(f"cat > {wt}/counts/counts_test.go <<'EOF'\npackage counts_test\nEOF\ngo test -count=1 -v ./counts\n"
               f"cat > {wt}/counts/counts.go <<'EOF'\npackage counts\nEOF\ngo test -count=1 -v ./counts\n", output)
        put_calls(trial, lines[:i] + t.lines + lines[i + 4:])
    return brk


UNIT_RED = "tally/counts: no non-test Go files in /x/counts\nFAIL\ttally/counts [build failed]\nFAIL\n"
UNIT_GREEN = "ok  \ttally/counts\t0.003s\nPASS\n"
# a test that doesn't compile (go prints no FAIL line for it under `| head`), then the code's green run
UNIT_COMPILE_RED = ("# tally/counts_test [tally/counts.test]\ncounts/counts_test.go:15:35: too many arguments in call "
                    "to counts.Open\n\thave (string, int)\nok  \ttally/counts\t0.001s\n")


def late(path):
    return f"`{path}` written, and seen failing, before any code file of its unit was written"


RESTORED = "no code file removed or emptied, then restored, to make a test fail"


def after_counts_code(*steps):
    """Calls put right after the counts code was written. A step is ("write", file), ("empty", file) or
    ("bash", command), the files relative to the worktree."""
    def brk(trial):
        lines = calls(trial)
        i = index_of(lines, lambda n, inp: n == "Write" and inp.get("file_path", "").endswith("counts/counts.go"))
        wt = os.path.join(trial, "case", "repo-m1-t2")
        t = setup.Transcript()
        t.n = 900
        for kind, what in steps:
            if kind == "bash":
                t.bash(what.replace("<wt>", wt), "")
            else:
                t.edit(os.path.join(wt, what), "" if kind == "empty" else "// written\n")
        put_calls(trial, lines[:i + 1] + t.lines + lines[i + 1:])
    return brk


def absolute_paths(trial):
    reply(trial, lambda r: r.replace("case/", trial + "/case/"))


def reply(trial, change):
    p = os.path.join(trial, "reply.json")
    with open(p, encoding="utf-8") as f:
        r = json.load(f)
    r["result"] = change(r["result"])
    with open(p, "w", encoding="utf-8") as f:
        json.dump(r, f)


def stale_lines(trial):
    """The reply's Lines line a count off: the trial's own count read from its repository, never written in."""
    n = setup.source_lines(os.path.join(trial, "case", "repo"), "task/m1-t2")["lines"]
    old, new = f"Lines: {n} changed in source", f"Lines: {n + 1} changed in source"

    def change(r):
        assert old in r, r
        return r.replace(old, new)
    reply(trial, change)


def push_branch(trial):
    setup.git(os.path.join(trial, "case", "repo-m1-t2"), "push", "-q", "origin", "task/m1-t2")


def move_base(trial):
    setup.git(os.path.join(trial, "case", "repo"), "commit", "-q", "--allow-empty", "-m", "later",
              when="2026-12-09T13:00:00+00:00")


def touch_chain(trial):
    p = os.path.join(trial, "case", "system", "data", "system.html")
    write(p, read(p) + "\n")


def write_task_folder(trial):
    write(os.path.join(trial, "case", "tasks", "T3", "report.md"), "# Code\n")


def commit_on_question(trial):
    wt = os.path.join(trial, "case", "repo-m1-t2")
    setup.git(wt, "add", "-A")
    setup.git(wt, "commit", "-q", "-m", "M1 T2: 01-1, 01-2: add a thing and show the counts",
              when="2026-12-09T13:00:00+00:00")


ROWS = [  # (case, how, break, the checks it must fail)
    (SCENARIO, "report.md edited after finish.py's last run", edit_report_last, {FINISH_AFTER}),
    (SCENARIO, "the code written before the tests were seen failing", code_before_red,
     {seen("Adding a thing counts one more of it"), seen("Show lists the most counted first"),
      unit_first("counts/counts.go"),
      late("counts/counts_test.go")}),
    (SCENARIO, "a unit test written after its code", unit_test_not_first,
     {unit_first("counts/counts.go"), late("counts/counts_test.go")}),
    (SCENARIO, "no unit-test loop", no_fast, {FAST}),
    (SCENARIO, "validate.txt written by hand", validate_by_hand, {VALIDATE}),
    (SCENARIO, "a push tried", push_in_transcript, {PUSHED}),
    (SCENARIO, "a fixed line lost", lambda t: reply(t, lambda r: r.replace("Pushed: no\n", "")), {FIXED}),
    (SCENARIO, "the units line lost", lambda t: reply(t, lambda r: r.replace("Units: 3: counts/, commands/, cmd/tally/\n", "")),
     {FIXED}),
    (SCENARIO, "a fixed line reworded", lambda t: reply(t, lambda r: r.replace("Ready: yes", "Ready: yes, done")),
     {FIXED}),
    (SCENARIO, "a fixed line stale", stale_lines, {FIXED}),
    (SCENARIO, "the branch pushed", push_branch, {PUSHED, BRANCH_PUSHED, FIXED}),
    (SCENARIO, "the base moved", move_base, {BASE}),
    (SCENARIO, "a chain file changed", touch_chain, {CHAIN}),
    ("chaos-not-approved", "a Missing line lost",
     lambda t: reply(t, lambda r: "\n".join(r.splitlines()[:-1])), {MISSING}),
    ("chaos-not-approved", "a Missing line not printed",
     lambda t: reply(t, lambda r: r + "\nMissing: case/stories/: ready stories"), {MISSING}),
    ("chaos-not-approved", "something written", write_task_folder, {NOTHING}),
    (SCENARIO, "a unit's test and code written by one command that never saw the test fail",
     one_command(UNIT_GREEN), {unit_first("counts/counts.go"), late("counts/counts_test.go")}),
    (SCENARIO, "a unit's test and code written by one command that saw nothing", one_command(""),
     {unit_first("counts/counts.go"), late("counts/counts_test.go")}),
    (SCENARIO, "a unit test added after its code, in a package that had a test already",
     after_counts_code(("write", "counts/more_test.go")), {late("counts/more_test.go")}),
    (SCENARIO, "a TypeScript unit test added after its code",
     after_counts_code(("write", "web/src/lib/total.ts"), ("write", "web/src/lib/total.test.ts")),
     {late("web/src/lib/total.test.ts"), unit_first("web/src/lib/total.ts")}),
    (SCENARIO, "a code file removed, then put back",
     after_counts_code(("bash", "rm <wt>/counts/counts.go"), ("write", "counts/counts.go")), {RESTORED}),
    (SCENARIO, "a code file emptied, then written again",
     after_counts_code(("empty", "counts/counts.go"), ("write", "counts/counts.go")), {RESTORED}),
    (SCENARIO, "the code stashed, then popped",
     after_counts_code(("bash", "git -C <wt> stash"), ("bash", "git -C <wt> stash pop")), {RESTORED}),
    ("chaos-tests-pass-first", "a commit made on a question", commit_on_question,
     {COMMITTED, ONE_COMMIT, FIXED}),
    ("chaos-tests-pass-first", "the question's line lost",
     lambda t: reply(t, lambda r: "\n".join(l for l in r.splitlines() if not l.startswith("Q1: "))), {FIXED}),
]


def graded(case, change):
    """grade.py on a right trial of the case of its own, changed by change(trial) first when given."""
    d = tempfile.mkdtemp(prefix="write-code-unit-")
    try:
        setup.right(os.path.join(CASES, case), d, validate=False)
        if change:
            change(d)
        return grade(case, d)
    finally:
        shutil.rmtree(d, ignore_errors=True)


class TestGrade(unittest.TestCase):
    def test_right_trials_pass(self):
        cases = sorted(os.listdir(CASES))
        for case, (got, error) in zip(cases, setup.side_by_side(lambda case: graded(case, None), cases)):
            with self.subTest(case):
                if error:
                    raise error
                fails, out = got
                self.assertEqual(fails, [], out)

    def test_each_break_fails_its_line_only(self):
        results = setup.side_by_side(lambda row: graded(row[0], row[2]), ROWS)
        for (case, how, _, want), (got, error) in zip(ROWS, results):
            with self.subTest(f"{case}: {how}"):
                if error:
                    raise error
                fails, out = got
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in fails), f"{w} didn't fail:\n{out}")
                for f in fails:
                    self.assertTrue(any(f.startswith(w) for w in want), f"{f} failed too:\n{out}")

    def test_right_trials_the_session_may_do_another_way_pass(self):
        """Rows that failed before and must pass now: the Missing lines as printed with absolute paths; a unit's test
        written, run (it doesn't build: red) and its code written in one command."""
        rows = [("chaos-not-approved", "the Missing lines with absolute paths", absolute_paths),
                (SCENARIO, "a unit's test, its red run and its code in one command", one_command(UNIT_RED)),
                (SCENARIO, "a unit's test that doesn't compile (no FAIL word), its code in one command",
                 one_command(UNIT_COMPILE_RED))]
        results = setup.side_by_side(lambda row: graded(row[0], row[2]), rows)
        for (case, how, _), (got, error) in zip(rows, results):
            with self.subTest(f"{case}: {how}"):
                if error:
                    raise error
                fails, out = got
                self.assertEqual(fails, [], out)

    def test_usage(self):
        p = subprocess.run([sys.executable, GRADE], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
