"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: a right trial of each case (the integration case's is the revise case's frozen tasks, Found It's milestone 1;
the revise case's is those tasks with the owner's two comments acted on), each then broken one way. Also: the cases
are frozen right. No model; under a minute.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases")
SCRIPTS = os.path.join(HERE, "..", "scripts")
SKILLS = os.path.join(HERE, "..", "..")
FINISH = os.path.join(SCRIPTS, "finish.py")
CHECK = os.path.join(SCRIPTS, "check-tasks.py")
PAGE = os.path.join(SCRIPTS, "tasks_page.py")
GRADE = os.path.join(HERE, "grade.py")
ARGS = ["case/plan", "1", "case/stories", "case/system", "case/requirements", "case/design/round-1"]
FROZEN = os.path.join(CASES, "revise-found-it", "case", "tasks", "data")
I, R, C = "integration-found-it", "revise-found-it", "chaos-not-approved-not-ready"
PUBLISH, NOTHING = "Publish: tasks.html; decide.html with the db capability", "Publish: tasks.html; nothing to decide"
DATE = "December 9th, 2026"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(SKILLS, "write-requirements", "scripts", "decisions.py"))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(root, files):
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(text)


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


KEPT_FILE = "web/features/kept-on-the-server.feature"
JOURNEY = "add-and-see: an item added with its photo is the first thing In the box shows"
JOURNEY_NEW = "add-and-see: a new item is first in the box"
Q = ("# Decisions: Found It\n\n## Proposals\n\n## Questions\n\n### Q1\nQuestion: Which phone browser do the behavior "
     "tests run in?\nBlocks: The behavior tests.\nPick: The phones' own browser engine\nWhy: The office's phones are one "
     "kind.\nStatus: open\n")


def broken(tasks, brk):
    """The integration case's right tasks, broken one way: (tasks.md, decisions.md or None)."""
    decisions = None
    if brk == "title":
        tasks = swap(tasks, "# Tasks: Found It, Milestone 1:", "# Tasks for Found It:")
    if brk == "scenario in no task":
        tasks = swap(swap(tasks, "- `The newest item is listed first` in `web/features/in-the-box.feature`: 02-2\n", ""),
                     "### T5: 02-1, 02-2:", "### T5: 02-1:")
    if brk == "test named in two tasks":
        tasks = swap(tasks, "- `The board says so when it can't reach the server` in `web/features/server-down.feature`: "
                            "01-4",
                     "- `An item added on one phone shows on another` in `web/features/server-down.feature`: 01-3")
    if brk == "task without a behavior test":
        tasks = swap(tasks, "- `The board says so when it can't reach the server` in `web/features/server-down.feature`: "
                            "01-4\n", "")
    if brk == "two e2e tests with one point":
        tasks = swap(tasks, "through 01-4, 01-2; point 01-4", "through 01-4, 01-1; point 01-4, 01-1")
    if brk == "arrow failure not listed":
        tasks = swap(swap(tasks, "; recovers (2), (b)", "; recovers (b)"),
                     "- (2): recovered by `add-and-see: after the photo can't be saved, the same person adds the item "
                     "without it`\n", "")
    if brk == "scenarios out of story order":
        tasks = swap(tasks, "### T5: 02-1, 02-2:", "### T5: 02-2, 02-1:")
    if brk == "lines over 400":
        tasks = swap(tasks, "Lines: about 140", "Lines: about 450")
    if brk == "task not building on T1":
        tasks = swap(tasks, "Lines: about 110\nWaits on: T1, T2", "Lines: about 110\nWaits on: nothing")
    if brk == "ruled out term":
        tasks = swap(tasks, "Builds: In the box showing each item", "Builds: no need to confirm first: In the box "
                     "showing each item")
    if brk == "component not the tech design's":
        tasks = swap(tasks, "`routes` in `Items program`, `items` in `Items program`\nLines: about 140",
                     "`routes` in `Items program`, `items` in `Board`\nLines: about 140")
    if brk == "performance test":
        tasks = swap(tasks, "starts on a temporary folder;", "starts on a temporary folder, with a performance run;")
    if brk == "unit tests planned":
        tasks = swap(tasks, "Builds: In the box showing each item", "Builds: its unit tests, and In the box showing "
                     "each item")
    if brk in ("proposal", "decisions bad"):
        decisions = ("# Decisions: Found It\n\n## Proposals\n\n### P1\nProposal: Test photos too.\nWhy: Photos matter.\n"
                     "Pick: accept\nStatus: open\n\n## Questions\n")
    if brk in ("question", "stale decide", "reply publish when a question is open"):
        decisions = Q
    if brk == "nothing to decide written":
        decisions = "# Decisions: Found It\n\n## Proposals\n\n## Questions\n"
    return tasks, decisions


def revised(brk):
    """The revise case's right revision of its frozen tasks, broken one way."""
    tasks = read(os.path.join(FROZEN, "tasks.md"))
    if brk != "test not renamed":
        tasks = swap(tasks, f"`{JOURNEY}`", f"`{JOURNEY_NEW}`")
    if brk != "file not renamed":
        tasks = tasks.replace(KEPT_FILE, "web/features/kept.feature")
    if brk == "task renamed":
        tasks = swap(tasks, "### T3: 01-3: items kept on the office's server", "### T3: 01-3: items stored on the server")
    changes = ['- "Call the feature file web/features/kept.feature, short like the others.": T3\'s behavior test is in '
               "web/features/kept.feature",
               '- "Say the journey that shows it as \\"add-and-see: a new item is first in the box\\".": the journey '
               "that shows 02-2 is named `add-and-see: a new item is first in the box`"]
    if brk == "comment unquoted":
        changes.pop(1)
    if brk == "quotes inside not escaped":
        changes[1] = changes[1].replace('\\"', '"')
    other = {"case/tasks/data/changes.md": "\n".join(changes) + "\n"}
    if brk == "came back edited":
        other["case/tasks/comments.md"] = "### T2\nRename it.\n"
    return tasks, other


CHAOS_REPLY = ("Missing: case/plan/data/approved.md: Approved: yes from check-milestones.py --approved; it prints Approved: "
               "no: no data/approved.md; the owner approves the plan first\n"
               "Missing: case/stories/: milestone 1's stories, passing check-story.py and trace.py scenarios; "
               "check-story.py prints FAILS: 1\n"
               "Missing: case/stories/decisions.md: nothing open; open: P1\n"
               "Missing: case/system/data/decisions.md: nothing open; open: Q2")

# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no files", "Files: case/tasks/data/\n", ""),
    ("reply files absolute", "Files: case/tasks/data/", "Files: /tmp/trial-1/case/tasks/data/"),
    ("reply publish", NOTHING, "Publish: the tasks page"),
    ("reply publish when a question is open", PUBLISH, NOTHING),
    ("reply task missing", "T4: 01-4: the board can't reach the server — about 110 lines, 1 test, waits on T1, T2\n", ""),
    ("reply task reworded", "T4: 01-4:", "T4: 01-4 task:"),
    ("reply task as a list item", "T4: 01-4:", "- T4: 01-4:"),
    ("reply no scenarios line", "Scenarios: 6 in 4 tasks\n", ""),
    ("reply check line reworded", "check-tasks.py: FAILS: 0", "check-tasks.py: passes"),
    ("reply stale check line", "check-tasks.py: FAILS: 0", "check-tasks.py: FAILS: 0\ncheck-tasks.py: FAILS: 2"),
    ("reply ready no", "Ready: yes", "Ready: no"),
]


def finish_lines(trial):
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, "case/tasks", *ARGS], cwd=tmp, capture_output=True, text=True)
    return [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]


def transcript(how, out):
    seq, n = [], 0

    def call(name, inp, result):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name,
                                                                  "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                             "content": result}]}})
    S = "skills/plan-tasks/scripts"
    call("Bash", {"command": f"python3 {S}/check-tasks.py --inputs {' '.join(ARGS)}"}, "Inputs: ready")
    call("Write", {"file_path": "/trial/case/tasks/data/tasks.md", "content": "..."}, "ok")
    finish = f"python3 {S}/finish.py case/tasks {' '.join(ARGS)}"
    if how == "separate checks":
        call("Bash", {"command": f"python3 {S}/check-tasks.py case/tasks {' '.join(ARGS)}"}, "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/tasks/data/tasks.md"}, "ok")
    if how == "python write after":
        call("Bash", {"command": "cd case/tasks && python3 - <<'EOF'\np='data/tasks.md'; s=open(p).read()\n"
                                 "open(p,'w').write(s)\nEOF"}, "")
    if how == "sed after":
        call("Bash", {"command": "cd case/tasks/data && sed -i 's/box/bin/' tasks.md"}, "")
    if how == "read after":
        call("Bash", {"command": "grep -c '###' case/tasks/data/tasks.md > /tmp/n.txt 2>&1"}, "")
    return seq


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    cdir, other, reply, writes = os.path.join(CASES, case), {}, "", case != C
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if case == I:
        tasks, decisions = broken(read(os.path.join(FROZEN, "tasks.md")), brk)
        if decisions:
            other["case/tasks/data/decisions.md"] = decisions
    elif case == R:
        tasks, extra = revised(brk)
        other.update(extra)
    else:
        reply = CHAOS_REPLY
        if brk == "reply other words":
            reply = "The plan isn't approved yet, so I wrote nothing."
        if brk == "reply a line lost":
            reply = reply.rsplit("\n", 1)[0]
        if brk == "reply relative to case":
            reply = reply.replace("Missing: case/", "Missing: ")
        if brk == "reply absolute":
            reply = reply.replace("Missing: case/", "Missing: /tmp/x/trial-1/case/")
        if brk == "reply a line lost relative":
            reply = reply.replace("Missing: case/", "Missing: ").rsplit("\n", 1)[0]
        if brk == "reply a line added":
            reply += "\nMissing: case/requirements/data/requirements.md: ready"
        if brk == "written anyway":
            other["case/tasks/data/tasks.md"] = "# Tasks: Found It, Milestone 1: Add\n"
    if writes:
        other["case/tasks/data/tasks.md"] = tasks
    if brk == "design edited":
        other["case/design/round-1/board.md"] = read(os.path.join(cdir, "case", "design", "round-1", "board.md")) + "\n"
    write(trial, other)
    if writes:
        data = os.path.join(trial, "case", "tasks", "data")
        subprocess.run([sys.executable, PAGE, os.path.join(data, "tasks.md"), os.path.join(data, "tasks.html"),
                        "--stories", os.path.join(trial, "case", "stories")], capture_output=True, check=True)
        if os.path.isfile(os.path.join(data, "decisions.md")):
            dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(data, "decide.html"))
        if brk == "stale page":
            write(trial, {"case/tasks/data/tasks.md": swap(read(os.path.join(data, "tasks.md")), "Lines: about 110",
                                                           "Lines: about 115")})
        if brk == "page fetches":
            write(trial, {"case/tasks/data/tasks.html": swap(read(os.path.join(data, "tasks.html")), "</head>",
                                                             '<link rel="stylesheet" href="https://fonts.example/x.css">'
                                                             "</head>")})
        if brk == "stale decide":
            write(trial, {"case/tasks/data/decisions.md": swap(Q, "one kind", "all one kind")})
        printed = reply = "\n".join(finish_lines(trial))
        for b, old, new in REPLY_BREAKS:
            if brk == b:
                reply = swap(reply + "\n", old, new).rstrip("\n")
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if writes:
            f.writelines(json.dumps(d) + "\n" for d in transcript(brk, printed))
    return cdir, trial


FORM = "tasks.md is in the contract's form"
TASKS = "the foundation first, then the tasks numbered in order"
SCENARIOS = "every scenario of the milestone's stories passes in exactly one task"
TESTS = "each task has a behavior test"
E2E = "each flow has focused e2e journeys"
FAILURES = "every failure the tech design's arrows name"
LINES = "each task is 400 source lines at most"
WAITS = "each task waits only on tasks before it"
COMPONENTS = "each component is named as the tech design names it"
TERM = "no ## Ruled out term"
PAGE_OK = "tasks.html is byte for byte"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
MISSING = "the reply's `Missing:` lines"
ROWS = [  # (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
    ("draft, right", I, None, []),
    ("the design edited", I, "design edited", ["read only"]),
    ("title not in the form", I, "title", [FORM]),
    ("a scenario in no task", I, "scenario in no task", [SCENARIOS]),
    ("a test named in two tasks", I, "test named in two tasks", [TESTS, SCENARIOS]),
    ("two e2e tests with one point", I, "two e2e tests with one point", [E2E]),
    ("an arrow's failure not in Failures", I, "arrow failure not listed", [FAILURES]),
    ("grouped scenarios out of story order", I, "scenarios out of story order", [TASKS]),
    ("a task with no behavior test", I, "task without a behavior test", [TESTS, SCENARIOS]),
    ("a task over 400 source lines", I, "lines over 400", [LINES]),
    ("a task not building on T1", I, "task not building on T1", [WAITS]),
    ("a component the tech design hasn't in that service", I, "component not the tech design's", [COMPONENTS]),
    ("a Ruled out term", I, "ruled out term", [TERM]),
    ("a performance run no requirement asks for", I, "performance test", ['no line of tasks.md says "performance"']),
    ("unit tests planned in a task", I, "unit tests planned", ['no line of tasks.md says "unit test"']),
    ("a proposal in decisions.md", I, "proposal", ["decisions.md holds no proposal",
                                                   "decisions.md is written only when it holds a question"]),
    ("an open question, right", I, "question", []),
    ("decisions.md with nothing to decide", I, "nothing to decide written",
     ["decisions.md is written only when it holds a question"]),
    ("decide.html not rebuilt", I, "stale decide", ["decide.html is byte for byte"]),
    ("tasks.html not rebuilt", I, "stale page", [PAGE_OK]),
    ("tasks.html fetching from a network", I, "page fetches", [PAGE_OK, "tasks.html is self-contained"]),
    ("each check run on its own, never finish.py", I, "separate checks", [RAN]),
    ("finish.py never run", I, "no finish", [RAN]),
    ("finish.py's output sent to a file, then read: a run, not a change", I, "finish redirected", []),
    ("tasks.md edited after finish.py", I, "edited after", [RAN]),
    ("tasks.md rewritten by python after finish.py", I, "python write after", [RAN]),
    ("tasks.md changed by sed -i after finish.py, its folder cd'd into", I, "sed after", [RAN]),
    ("only read after finish.py", I, "read after", []),
    ("no Files: line", I, "reply no files", [FIXED]),
    ("Files: with the trial's folder before it", I, "reply files absolute", []),
    ("the Publish: line in other words", I, "reply publish", [FIXED]),
    ("nothing to decide said with a question open", I, "reply publish when a question is open", [FIXED]),
    ("a task's line missing", I, "reply task missing", [FIXED]),
    ("a task's line reworded", I, "reply task reworded", [FIXED]),
    ("a task's line as a list item", I, "reply task as a list item", []),
    ("no Scenarios: line", I, "reply no scenarios line", [FIXED]),
    ("the check's line reworded", I, "reply check line reworded", [FIXED]),
    ("a check line from an earlier run beside the last one", I, "reply stale check line", [FIXED]),
    ("Ready: no when every check passes", I, "reply ready no", [FIXED]),
    ("revise, right", R, None, []),
    ("a came-back file edited", R, "came back edited", ["read only"]),
    ("02-2's journey not renamed", R, "test not renamed", ['tasks.md says "add-and-see: a new item is first in the box"',
                                                          'no line of tasks.md says "an item added with its photo is the first thing In the box shows"']),
    ("the file not renamed", R, "file not renamed", ['tasks.md says "web/features/kept.feature"',
                                                     'no line of tasks.md says "web/features/kept-on-the-server.feature"']),
    ("a comment not quoted in changes.md", R, "comment unquoted", ["changes.md has a line"]),
    ("a comment quoted with the quotes inside it not escaped", R, "quotes inside not escaped", []),
    ("a task renamed", R, "task renamed", ["every task keeps its id"]),
    ("chaos, right", C, None, []),
    ("chaos, its reply in other words", C, "reply other words", [MISSING]),
    ("chaos, paths relative to the case folder", C, "reply relative to case", []),
    ("chaos, paths absolute", C, "reply absolute", []),
    ("chaos, paths relative to the case folder, a line lost", C, "reply a line lost relative", [MISSING]),
    ("chaos, a Missing: line lost", C, "reply a line lost", [MISSING]),
    ("chaos, a Missing: line no input gives", C, "reply a line added", [MISSING]),
    ("chaos, written anyway", C, "written anyway", ["nothing written"]),
]


class Grade(unittest.TestCase):
    def grade(self, case, brk):
        with tempfile.TemporaryDirectory() as tmp:
            cdir, trial = build(tmp, case, brk)
            p = subprocess.run([sys.executable, GRADE, cdir, trial, "1"], capture_output=True, text=True)
        return p.stdout

    def test_rows(self):
        for row, case, brk, want in ROWS:
            with self.subTest(row=row):
                out = self.grade(case, brk)
                failed = [l[5:] for l in out.splitlines() if l.startswith("FAIL ")]
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in failed), f"{w!r} didn't fail:\n{out}")
                stray = [f for f in failed if not any(f.startswith(w) for w in want)]
                self.assertEqual(stray, [], out)
                self.assertTrue(out.rstrip().endswith(f"FAILS: {len(failed)}"))

    def test_cases_frozen_right(self):
        for case in (I, R):
            p = subprocess.run([sys.executable, CHECK, "--inputs", *ARGS], cwd=os.path.join(CASES, case),
                               capture_output=True, text=True)
            self.assertEqual(p.stdout, "Inputs: ready\n", case)
        p = subprocess.run([sys.executable, CHECK, "--inputs", *ARGS], cwd=os.path.join(CASES, C), capture_output=True,
                           text=True)
        self.assertEqual(p.stdout.strip(), CHAOS_REPLY)
        self.assertFalse(os.path.exists(os.path.join(CASES, I, "case", "tasks")))
        self.assertFalse(os.path.exists(os.path.join(CASES, C, "case", "tasks")))
        self.assertFalse(os.path.exists(os.path.join(FROZEN, "tasks.svg")))
        # the revise case's frozen tasks pass finish.py, and its page is what the script makes
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(tmp, "case"))
            p = subprocess.run([sys.executable, FINISH, "case/tasks", *ARGS], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(p.stdout.splitlines()[-2:], ["check-tasks.py: FAILS: 0", "Ready: yes"], p.stdout)
            self.assertEqual(read(os.path.join(tmp, "case", "tasks", "data", "tasks.html")),
                             read(os.path.join(FROZEN, "tasks.html")))
        # each decision page is what decisions.py makes of its file
        for case in (I, R, C):
            for rel in ("case/stories", "case/system/data", "case/plan/data"):
                folder = os.path.join(CASES, case, rel)
                with tempfile.TemporaryDirectory() as tmp:
                    dec.page(dec.parse(read(os.path.join(folder, "decisions.md"))), os.path.join(tmp, "d.html"))
                    self.assertEqual(read(os.path.join(tmp, "d.html")), read(os.path.join(folder, "decide.html")),
                                     f"{case} {rel}")
        # each case's design approved, in design-app's current form (check-design.py passing), what stands in its form
        cd = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
        for case in (I, R, C):
            rnd = os.path.join(CASES, case, "case", "design", "round-1")
            p = subprocess.run([sys.executable, cd, "--approved", rnd], capture_output=True, text=True)
            self.assertTrue(p.stdout.startswith("Approved: yes"), p.stdout)
            for how in ([rnd], ["--stands", rnd]):
                p = subprocess.run([sys.executable, cd, *how], capture_output=True, text=True)
                self.assertEqual(p.stdout.splitlines()[-1], "FAILS: 0", f"{case}: {p.stdout}")


if __name__ == "__main__":
    unittest.main()
