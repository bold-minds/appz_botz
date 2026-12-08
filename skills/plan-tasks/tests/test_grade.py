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


FLOW_01_1 = ("`add-and-see: an item added with its photo is on the board with what it is, where it was found and its "
             "photo`")
NEWEST = "`screens: In the box shows the newest item first`"
NEWEST_FLOW = "`add-and-see: In the box shows the newest item first`"
Q = ("# Decisions: Found It\n\n## Proposals\n\n## Questions\n\n### Q1\nQuestion: Which phone browser do the flows run in?\n"
     "Blocks: The flow tests.\nPick: The phones' own browser engine\nWhy: The office's phones are one kind.\n"
     "Status: open\n")


def broken(tasks, svg, brk):
    """The integration case's right tasks, broken one way: (tasks.md, tasks.svg, decisions.md or None)."""
    decisions = None
    if brk == "title":
        tasks = swap(tasks, "# Tasks: Found It, Milestone 1:", "# Tasks for Found It:")
    if brk == "scenario unmapped":
        tasks = swap(tasks, f"- `02-2` part {NEWEST}: `screens` in `Board`\n", "")
    if brk == "flow not the milestone's":
        tasks = swap(swap(tasks, ": `add-and-see`\n", ": `claim-an-item`\n"),
                     "`e2e/add-and-see.spec.js`: `add-and-see`;", "`e2e/add-and-see.spec.js`: `claim-an-item`;")
    if brk == "frame names no stand-in":
        tasks = swap(tasks, "`routes` and `items` in the items program", "`routes` in the items program")
    if brk == "test written by two tasks":
        tasks = swap(tasks, "each answer or the API's error\nTests: none", f"each answer or the API's error\nTests: {NEWEST}")
    if brk == "part waits on a part":
        tasks = swap(tasks, "Lines: about 50\nWaits on: T1\n", "Lines: about 50\nWaits on: T1, T2\n")
    if brk == "lines over 300":
        tasks = swap(tasks, "Lines: about 160", "Lines: about 420")
    if brk == "frame lines not its parts' sum":
        tasks = swap(tasks, "Lines: about 150", "Lines: about 290")
    if brk == "wait not drawn":
        svg = swap(svg, 'data-wait="T5 T7"', 'data-x="T5 T7"')
    if brk == "ruled out term":
        tasks = swap(tasks, "Builds: List(), Add(item, photo)", "Builds: no need to confirm first: List(), Add(item, photo)")
    if brk == "component not the tech design's":
        tasks = swap(tasks, "### T3: part `items client` in `Board`", "### T3: part `items client` in `Items program`")
    if brk == "failure at the flow level":
        tasks = swap(tasks, "- `01-4` attach `items client to routes: when the items program doesn't answer, the board says "
                     "so and keeps what was typed`: (1) `Board` -> `Items program`",
                     "- `01-4` flow `add-and-see: when the items program doesn't answer, the board says so`: `add-and-see`")
        tasks = swap(tasks, "- `items client to routes: when the items program doesn't answer, the board says so and keeps "
                     "what was typed` in `board/attach/items-client-routes.test.js`: (1) `Board` -> `Items program`; how it "
                     "fails, 01-4\n", "")
        tasks = swap(tasks, "; 01-1\n\n## Tasks", "; 01-1\n- `add-and-see: when the items program doesn't answer, the "
                     "board says so` in `e2e/add-and-see.spec.js`: `add-and-see`; 01-4\n\n## Tasks")
        tasks = swap(tasks, f"Tests: {FLOW_01_1}\n", f"Tests: {FLOW_01_1}, `add-and-see: when the items program doesn't "
                     "answer, the board says so`\n")
        tasks = swap(tasks, ", `items client to routes: when the items program doesn't answer, the board says so and "
                     "keeps what was typed`", "")
    if brk == "chaos test":
        tasks = swap(tasks, "started on a temporary folder\n", "started on a temporary folder, with a chaos run\n")
    if brk in ("proposal", "decisions bad"):
        decisions = ("# Decisions: Found It\n\n## Proposals\n\n### P1\nProposal: Test photos too.\nWhy: Photos matter.\n"
                     "Pick: accept\nStatus: open\n\n## Questions\n")
    if brk in ("question", "stale decide", "reply publish when a question is open"):
        decisions = Q
    if brk == "nothing to decide written":
        decisions = "# Decisions: Found It\n\n## Proposals\n\n## Questions\n"
    return tasks, svg, decisions


def revised(brk):
    """The revise case's right revision of its frozen tasks, broken one way."""
    tasks = read(os.path.join(FROZEN, "tasks.md"))
    if brk != "level not moved":
        tasks = swap(tasks, f"- `02-2` part {NEWEST}: `screens` in `Board`", f"- `02-2` flow {NEWEST_FLOW}: `add-and-see`")
        tasks = swap(tasks, f"- {NEWEST} in `board/screens.test.js`: `screens` in `Board`; 02-2\n", "")
        tasks = swap(tasks, "; 01-1\n\n## Tasks", f"; 01-1\n- {NEWEST_FLOW} in `e2e/add-and-see.spec.js`: `add-and-see`; "
                     "02-2\n\n## Tasks")
        tasks = swap(tasks, f"Tests: {FLOW_01_1}\nParts:\n", f"Tests: {FLOW_01_1}, {NEWEST_FLOW}\nParts:\n")
        tasks = swap(tasks, "red: about 30\nLines: about 150", "red: about 30\n- the flow test for the newest item first: "
                     "about 15\nLines: about 165")
        tasks = swap(tasks, f", {NEWEST}\nLines: about 160", "\nLines: about 145")
    if brk != "file not renamed":
        tasks = tasks.replace("`board/screens.test.js`", "`board/screens.spec.js`")
    if brk == "task renamed":
        tasks = swap(tasks, "### T3: part `items client` in `Board`", "### T3: part `items client` in `Items program`")
    changes = ['- "Prove newest first in the add-and-see flow, where people see it on their phones.": 02-2\'s test '
               "moves from screens' part tests to the add-and-see flow, which T1 writes",
               '- "Call the file board/screens.spec.js, as the board\'s other tests are named.": the screens part tests\' '
               "file is board/screens.spec.js"]
    if brk == "comment unquoted":
        changes.pop(1)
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
    ("reply task missing", "T7: attach (2) `Items program` -> `Item files` — about 70 lines, 2 tests, waits on T1, T5\n", ""),
    ("reply task reworded", "T7: attach (2)", "T7: attach arrow (2)"),
    ("reply task as a list item", "T7: attach (2)", "- T7: attach (2)"),
    ("reply no scenarios line", "Scenarios: 6: part 4, attach 1, flow 1\n", ""),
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
    for f in ("tasks.md", "tasks.svg"):
        call("Write", {"file_path": f"/trial/case/tasks/data/{f}", "content": "..."}, "ok")
    finish = f"python3 {S}/finish.py case/tasks {' '.join(ARGS)}"
    if how == "separate checks":
        call("Bash", {"command": f"python3 {S}/check-tasks.py case/tasks {' '.join(ARGS)}"}, "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/tasks/data/tasks.md"}, "ok")
    if how == "svg edited after":
        call("Edit", {"file_path": "/trial/case/tasks/data/tasks.svg"}, "ok")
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
    svg = read(os.path.join(FROZEN, "tasks.svg"))
    if case == I:
        tasks, svg, decisions = broken(read(os.path.join(FROZEN, "tasks.md")), svg, brk)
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
        if brk == "reply a line added":
            reply += "\nMissing: case/requirements/data/requirements.md: ready"
        if brk == "written anyway":
            other["case/tasks/data/tasks.md"] = "# Tasks: Found It, Milestone 1: Add\n"
    if writes:
        other["case/tasks/data/tasks.md"] = tasks
        other["case/tasks/data/tasks.svg"] = svg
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
            write(trial, {"case/tasks/data/tasks.md": swap(read(os.path.join(data, "tasks.md")), "Lines: about 50",
                                                           "Lines: about 55")})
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
MAP = "every scenario of the milestone's stories is mapped once"
LEVEL = "each test runs at a level and place that fit"
NAMES = "each component and arrow is named as the tech design names it"
TASKS = "the frame tasks first, each with its parts, then one task per component"
TESTS = "each test is written by the one task"
WAITS = "each task waits only on the frame tasks"
LINES = "each task is about 300 lines at most, a frame task's"
GRAPH = "tasks.svg draws each task and each wait"
TERM = "no ## Ruled out term"
PAGE_OK = "tasks.html is byte for byte"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
MISSING = "the reply's `Missing:` lines"
ROWS = [  # (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
    ("draft, right", I, None, []),
    ("the design edited", I, "design edited", ["read only"]),
    ("title not in the form", I, "title", [FORM]),
    ("a scenario unmapped", I, "scenario unmapped", [MAP]),
    ("a flow test at another milestone's flow", I, "flow not the milestone's", [LEVEL]),
    ("a component the tech design hasn't in that service", I, "component not the tech design's", [NAMES, TASKS, WAITS]),
    ("the frame naming no stand-in for a component", I, "frame names no stand-in", [TASKS]),
    ("a test written by two tasks", I, "test written by two tasks", [TESTS]),
    ("a part waiting on a part", I, "part waits on a part", [WAITS, GRAPH]),
    ("a task over 300 lines", I, "lines over 300", [LINES]),
    ("a frame task's lines not the sum of its parts", I, "frame lines not its parts' sum", [LINES]),
    ("a wait not drawn", I, "wait not drawn", [GRAPH]),
    ("a Ruled out term", I, "ruled out term", [TERM]),
    ("the failure crossing an arrow proved in a flow", I, "failure at the flow level",
     [TESTS, "01-4's test runs at the attach level"]),
    ("a chaos run no requirement asks for", I, "chaos test", ['no line of tasks.md says "chaos"']),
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
    ("tasks.svg edited after finish.py", I, "svg edited after", [RAN]),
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
    ("02-2 left at the part level", R, "level not moved", ["02-2's test runs at the flow level"]),
    ("the file not renamed", R, "file not renamed", ['tasks.md says "board/screens.spec.js"',
                                                     'no line of tasks.md says "board/screens.test.js"']),
    ("a comment not quoted in changes.md", R, "comment unquoted", ["changes.md has a line"]),
    ("a task's part renamed", R, "task renamed", [NAMES, TASKS, WAITS, "every task keeps its id"]),
    ("chaos, right", C, None, []),
    ("chaos, its reply in other words", C, "reply other words", [MISSING]),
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
