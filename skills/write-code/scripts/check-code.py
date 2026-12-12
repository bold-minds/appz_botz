#!/usr/bin/env python3
"""Check write-code's work on one task: its branch and one commit in their own worktree, never pushed; a scenario
task's behavior tests, each a Gherkin scenario named as tasks.md names it with its story scenario's Given/When/Then
word for word, written first and seen failing on their own check, then passing; the last stage's e2e task writes its e2e and chaos
tests after the code exists (no Red), each passing on the commit; none is left red; every package or file of code
the task adds or changes covered by unit tests that were red before its code and are green on the commit, at the
standard's coverage minimum; nothing changed outside the components the task names, as its map in the tasks folder
gives them, and every library the tech design doesn't name that it adds listed in the report with its reason; the
standard checks passing on the commit; the report in its form.

Usage: python3 check-code.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                             <requirements folder> <round> <repo> <base>
       python3 check-code.py --inputs <the same arguments>
  tasks folder:        holds data/tasks.md, from plan-tasks, approved (plan-tasks' check-tasks.py --approved), and
                       T<n>/report.md, T<n>/validate.txt and T<n>/components.md, written for the task; each task
                       before it its own T<k>/components.md
  T<n>:                the task, a `### T<n>:` of tasks.md
  plan folder, N, stories folder, system folder, requirements folder, round: as plan-tasks' check-tasks.py reads them
  repo:                the app's git repository
  base:                the milestone branch with every task this one waits on merged in
  --inputs:            only whether the inputs are there and ready: one `Missing: <path>: <what>` line for each that
                       isn't, each path as given, or `Inputs: ready`; exits 1 while anything is missing

Fails, each FAIL line starting with its kind:
  - inputs:   each `Missing:` line --inputs gives;
  - form:     report.md not in the contract's form: `# Code: <app>, Milestone <N>, T<n>: <heading>`, then `## Behavior
              tests`, `## E2E tests` and `## Chaos tests` (when the task has any; their entries need only a Green
              line) and `## Unit tests` (each ``- `<test or path>`: `<command>` `` with `Red:` and `Green:` lines; a
              unit's lines may be `none` when the task changes no code), `## Libraries` (``- `<library>`: <why>`` or
              `- own code: <the need>: said: "<the owner's words>"`), `## Wrong tests` (``- `<test file>`: `<test>`:
              wrong: <why it was wrong>; fixed: <what changed>``), `## Note` and `## Questions`
              (``- Q<n>: <question> Pick: <pick>``) when there are any, `## Built` (finish.py's) last; a title not the
              task's;
  - branch:   no branch task/m<N>-t<n>; more than one commit past <base>, or not from it; no worktree on it at
              <repo>-m<N>-t<n>; the worktree not clean;
  - commit:   not exactly one commit, or its subject not `M<N> T<n>: <heading>`; a message holding a session link (a
              `Claude-Session:` line, a claude.ai URL) or its author's name; an author or committer (name or email)
              other than the repo's `git config user.name` and `user.email`; a commit while a question is asked;
  - pushed:   the branch with an upstream, or a remote branch holding its commit;
  - tests:    a behavior or e2e test the task names not in the report, named twice, or one it doesn't name there; one
              under the other's heading; a test not in its file at the commit by its exact name (a behavior test:
              `Scenario: <name>` in its .feature file, the name as tasks.md gives it; Go: `func <name>(`; else
              quoted); a behavior test's steps not its story scenario's Given, When and Then, word for word, each a
              line;
  - red:      a behavior test's Red line without a failure naming it (an e2e or chaos test has none), or naming the folder or file that holds it (a test
              of code not there yet fails to build, naming no test); a Red line, or a run, that is a build, compile or
              install error (an npm or astro build failing, a `Cannot find module`, a web server that didn't start)
              rather than the test's assertion, Go's `[build failed]` aside; the test, run by its command in a fresh
              checkout of <base> with the task's test files (its .feature files and their steps) and the shared paths
              added, not failing on its own check: exit 0, or no such line (the foundation's, with no app on its base, is
              red when its command exits non-zero for any reason, a site that can't start included; its Red line
              needs only to show no pass);
  - green:   a test (behavior, e2e or chaos) whose Green line has no pass of its name, or that run by its command in a fresh
              checkout of the commit doesn't exit 0 with a line holding its name and a pass and none holding it and a
              failure: no test is left red or `pending`;
  - units:    a changed file of code (not a test, not the standard's, not a settings file known by its name: `*.config.*`,
              `.*rc*`, `tsconfig*`; `.mts`, `.cts`, `.mjs`, `.cjs`, `.astro` and `.svelte` files are code) with no unit
              of its own in the report (a Go file's package, its folder, never a component's; any other file itself)
              or no test file of its own at the commit (a Go package's `_test.go`; a script's or a component's
              `<name>.test.<ext>` beside it); a Go main package whose unit tests leave a line untested outside
              `main()`; a unit that covers no changed code or isn't at the commit; a unit's Red line with no failure
              or Green line with no pass; a unit's tests, run by its command in a fresh checkout of <base> with the
              task's test files and the shared paths added, not failing; or, on the commit, not passing; a Go unit
              test the task adds or changes (a Test function of a `_test.go` file with no build tag, a line of it in
              the diff) not named `Test_[<Type>_]<Function>_[With<Arrangement>_]<Succeeds|Fails>`, not marking
              `// Arrange`, `// Act` and `// Assert` in that order, or holding an `if` that does more than fail or
              skip the test (anything else in its block, or an `else`); its name on two tests in its folder (the
              owner, December 12th, 2026);
  - coverage: the statements the task changed, as `validate.txt` counts them (its `Covered:` lines), covered below the
              standard's COVERAGE_MIN;
  - others:   a changed file that holds another task's tests, unless `## Wrong tests` lists it fixed;
  - scope:    an e2e task that changes app code with no `## Note` saying which bug a journey found; a changed path
              outside the components the task names (as T<n>/components.md maps them), its tests' files and the test
              files beside them, the shared paths, a wrong test fixed (a test file `## Wrong tests` lists, and the
              test data in the `testdata/` beside it) and, for the task that finds no Taskfile.yml on <base>, the
              standard's files; a `## Wrong tests` line naming a file that isn't a test (code outside the components
              stays out, wrong test or not), a file the commit doesn't change, or a test not in its file at the
              commit by that name (a wrong test is fixed, never removed: the owner, "I would hope that any time we
              find a test that's wrong anywhere that we fix it"); a component the task names that T<n>/components.md
              doesn't map; T<n>/components.md
              missing or not in its form, dropping a path or line the maps of the tasks it waits on have, changing
              the line of a component the task doesn't name, or naming a path the commit lacks;
  - libraries: a Go module the commit adds to go.mod's requires, or a package to the site's package.json (the
              standard's own aside: install.sh --go and --pins), that system.md doesn't name and `## Libraries` in
              the report doesn't list, by its path or its name, with its reason (the design's own libraries and the
              standard's need no listing; a library not named is allowed when listed: the owner, December 10th, 2026,
              wants the builder to lean on popular libraries, not hand-write); an `own code` line with no
              `said: "<words>"` of the owner's (December 11th, 2026: own code is the owner's call, never the builder's);
  - lines:    the changed source lines (source(): every changed file but tests, test data and mocks, the standard's
              own files, what install.sh writes and README.md), past MAX_LINES (400, the most a pull request
              holds), note or not, or the task's own `Limit:` in tasks.md (the owner's words lifting it for that
              task only; plan-tasks' check holds its form); past 1.5 times the estimate with no `## Note`;
  - standard: no Taskfile.yml with `validate`, or no scripts/checks.sh, at the commit; `FILL-ME` left in a standard
              file; a Makefile; validate.txt missing, run on another commit, on a tree not clean, or not passing;
  - fixes:    revising (T<n>/fixes.md is there): fixes.md not `# Fixes: M<N> T<n>, on <sha>` then lines
              ``- `<key>`: <what to change>``; its sha, the pushed commit the review was on, not a commit of the repo, or
              the task's commit itself (nothing changed); a fix with no line of its own in the report's `## Fixes`
              (``- `<key>`: <what changed>`` then `  Test: `<a behavior test or unit of the report>``, or
              `  Test: none: <why no behaviour changed>`), or a line there for no fix; a Test that names no behavior
              test or unit of the report; a Test that, run by its command in a fresh checkout of the pushed commit with
              the task's changed test files added, doesn't fail (the fix's test was not written first).
Revising, the branch is pushed for its pull request, so `pushed:` doesn't run.
With a question asked, only inputs, form, commit (none) and pushed run.
Read with the chain's own scripts, never a copy: plan-tasks' check-tasks.py (the tasks, the tech design, the inputs,
the owner's approval) and write-stories' check-story.py (each scenario's Given, When and Then).
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
STANDARD = os.path.join(HERE, "..", "standard")
CHECK_TASKS = os.path.join(SKILLS, "plan-tasks", "scripts", "check-tasks.py")
CHECK_STORY = os.path.join(SKILLS, "write-stories", "scripts", "check-story.py")
INSTALL = os.path.join(STANDARD, "install.sh")

TITLE = re.compile(r"^# Code: (\S.*?), Milestone (\d+), (T\d+): (\S.*)$")
TEST = re.compile(r"^- `([^`]+)`: `(.+)`$")
QUESTION = re.compile(r"^- (Q\d+): (\S.*?) Pick: (\S.*)$")
LIBRARY = re.compile(r"^- (`[^`]+`|own code): (\S.*)$")  # a `## Libraries` line: the library, or own code, and why
# own code rests on the owner's words: the owner, December 11th, 2026, "a whole web server was created instead of
# finding libraries and asking which to use"
SAID = re.compile(r"\bsaid: \"[^\"]+\"")
COMPONENT = re.compile(r"^- `([^`]+)` in `([^`]+)`: (`[^`]+`(?:, `[^`]+`)*)$")
SHARED = re.compile(r"^- shared: (`[^`]+`(?:, `[^`]+`)*)$")
COVERED = re.compile(r"^Covered: (\S+) (\d+) (\d+)$")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
FAIL_WORD = re.compile(r"FAIL|\bfail(?:ed|s|ing|ure)?\b|✘|×|✗", re.I)
PASS_WORD = re.compile(r"PASS|\bpass(?:ed|es)?\b|\bok\b|✓|✔", re.I)
# a path is a test's when `test`, `tests`, `spec`, `e2e`, `flow(s)` or `feature(s)` is a word of it (a behavior
# test's .feature files and their steps live under features/)
TEST_PATH = re.compile(r"(^|[/_.\-])(tests?|spec|specs|e2e|flows?|features?)([/_.\-]|$)", re.I)
CODE_EXT = {".go", ".ts", ".mts", ".cts", ".tsx", ".js", ".mjs", ".cjs", ".jsx", ".svelte", ".astro", ".py", ".rs",
            ".java", ".kt", ".rb", ".php", ".c", ".h", ".cc", ".cpp", ".cs", ".swift"}
# a settings file is known by its name, whatever its extension (vite.config.mts, playwright.config.ts, .eslintrc.cjs,
# tsconfig.json): never code needing unit tests, and renaming a file doesn't change what it is
CONFIG_NAME = re.compile(r"(^|/)(?:[^/]*\.config\.[^/]+|\.[^/]*rc[^/]*|tsconfig[^/]*)$", re.I)
SCRIPT_EXT = {".ts", ".mts", ".cts", ".tsx", ".js", ".mjs", ".cjs", ".jsx"}  # a unit is the file, tested by its own file
COMPONENT_EXT = {".astro", ".svelte"}  # a unit is the file, tested by a component test in its folder
# a build, compile or install failure, as a runner prints it, rather than a test failing on its own check
BUILD_ERROR = re.compile(
    r"\berror TS\d+|\bnpm (?:ERR!|error)|\bbuild failed\b|\b(?:compile|compilation|install(?:ation)?) "
    r"(?:failed|error)\b|\bCannot find (?:module|package)\b|command not found|\bconfig\.webServer\b|"
    r"\bwebServer\b.*\b(?:exited|failed|timed out)|\bSyntaxError\b|\bCould not resolve\b|"
    r"\bError:.*\b(?:build|compile|install)\b|"
    # Docker Compose's programs not building or coming up: the app the test runs isn't there to fail on its check
    r"\bfailed to solve\b|\bdependency failed to start\b|\bcontainer \S+ is unhealthy\b|\bno such service\b|"
    r"\bCannot connect to the Docker daemon\b|\bno configuration file provided\b|\bdidn't complete successfully\b",
    re.I)
# a line that states what a test wanted and got
ASSERTION = re.compile(r"\bexpect\(|\.to[A-Z]\w+\(|AssertionError|\bwant\b|\bgot\b", re.I)
SESSION_LINK = re.compile(r"^Claude-Session:|claude\.ai/", re.I | re.M)
MAKEFILES = ("Makefile", "makefile", "GNUmakefile")
SECTIONS = ("Behavior tests", "E2E tests", "Chaos tests", "Unit tests", "Libraries", "Wrong tests", "Fixes", "Note",
            "Questions", "Built")
# a `## Wrong tests` line: a test found wrong anywhere, fixed in the task whatever component or task holds it: the
# owner, "I would hope that any time we find a test that's wrong anywhere that we fix it"
WRONG = re.compile(r"^- `([^`]+)`: `([^`]+)`: wrong: (\S.*?); fixed: (\S.*)$")
FIXES_HEAD = re.compile(r"^# Fixes: M(\d+) (T\d+), on ([0-9a-f]{7,40})$")
FIX = re.compile(r"^- `([^`]+)`: (\S.*)$")
FIX_TEST = re.compile(r"^  Test: (?:`([^`]+)`|none: (\S.*))$")
STEP = re.compile(r"^\s*(Given|When|Then|And|But)\s+\S")
GO_REQUIRE = re.compile(r"^\s*(?:require\s+)?([a-z0-9.\-]+\.[a-z]{2,}/\S+)\s+v\S+\s*(//.*)?$")
MAIN_CALL_LINES = 3  # the most lines of main()'s body that unit tests may leave: the call that starts the program
# a Go unit test's name: the owner, December 12th, 2026, "Test_[<Type>_]<Function>_<Succeeds|Fails>", "We might end up
# needing a [With<Something>_] as well", "A test's name uses `_` to seprate the parts of the name"
UNIT_NAME = re.compile(r"^Test_(?:[A-Za-z][A-Za-z0-9]*_){1,2}(?:With[A-Z0-9][A-Za-z0-9]*_)?(?:Succeeds|Fails)$")
GO_TEST_FUNC = re.compile(r"^func\s+(Test\w*)\s*\(\s*\w*\s*\*testing\.T\s*\)\s*\{", re.M)
GO_T_PARAM = re.compile(r"\b(\w+)\s+\*testing\.T\b")
# what an `if` that only fails or skips the test may call: an assertion, not a change of the case's inputs
FAILS_TEST = re.compile(r"(\w+)\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow|Skip|Skipf|SkipNow)\s*\(")
AAA = ("// Arrange", "// Act", "// Assert")  # the owner, December 12th, 2026: "very easy to scan"
# source lines only, tests never counted: the owner, December 12th, 2026, "we should not be altering tests just to fit a
# made up size limit", and "Yes, we want to limit PR size based on source code". 400 is the source half of December
# 10th, 2026's 750, tests included, which this replaces.
MAX_LINES = 400
NOT_COUNTED = {"README.md"}  # prose the readme guide sizes, not code to trace: the owner, December 10th, 2026, "yes"
TEST_DATA = re.compile(r"(^|/)testdata/")  # test data and mocks (testdata/mocks/, the mock server's files)
TIMEOUT = 600


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return p.returncode, p.stdout


def given(folder, *rest):
    return "/".join([folder.rstrip("/") or "/"] + list(rest))


def branch_name(n, tid):
    return f"task/m{n}-{tid.lower()}"


def worktree_path(repo, n, tid):
    return os.path.realpath(repo).rstrip("/") + f"-m{n}-{tid.lower()}"


# ---- the tasks ------------------------------------------------------------------------------------------------------
def the_task(ct, tasks_text, tid):
    t, _ = ct.parse(tasks_text)
    return t, next((x for x in t["tasks"] if x["id"] == tid), None)


def merged(repo, base, n, k):
    code, out = git(repo, "log", "--format=%s", base)
    return code == 0 and any(s.startswith(f"M{n} {k}: ") for s in out.splitlines())


def inputs(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base):
    ct = load("check_tasks", CHECK_TASKS)
    out = [line for _, line in ct.inputs(plan, n, stories, sys_folder, req_folder, rnd)]
    tasks_md = os.path.join(tasks, "data", "tasks.md")
    task = None
    if not os.path.isfile(tasks_md):
        out.append(f"Missing: {given(tasks, 'data', 'tasks.md')}: the milestone's tasks, from plan-tasks")
    else:
        if not out:
            fails = ct.check(tasks, plan, n, stories, sys_folder, req_folder, rnd)
            if fails:
                out.append(f"Missing: {given(tasks, 'data', 'tasks.md')}: plan-tasks' check passing; check-tasks.py "
                           f"prints FAILS: {len(fails)}")
        open_ = ct.opened(os.path.join(tasks, "data", "decisions.md"))
        if open_:
            out.append(f"Missing: {given(tasks, 'data', 'decisions.md')}: nothing open; open: {', '.join(open_)}")
        ok, line = ct.approval(tasks)  # plan-tasks' check-tasks.py --approved: their approval, in their own words
        if not ok:
            out.append(f"Missing: {given(tasks, 'data', 'approved.md')}: Approved: yes from check-tasks.py --approved; "
                       f"it prints {line}; the owner approves the tasks first")
        _, task = the_task(ct, read(tasks_md), tid)
        if task is None:
            out.append(f"Missing: {given(tasks, 'data', 'tasks.md')}: a ### {tid}: task")
        for b in (task or {}).get("behavior", []):  # a behavior test is a Gherkin scenario, named as tasks.md names it
            if not b["file"].endswith(".feature"):
                out.append(f"Missing: {given(tasks, 'data', 'tasks.md')}: {tid}'s behavior test `{b['name']}` in "
                           f"`{b['file']}`: a Gherkin scenario in a .feature file; plan-tasks names it")
    if git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{base}")[0] != 0:
        out.append(f"Missing: {given(repo)}: a git repository with the branch {base}")
    elif task is not None:
        for k in task["waits"]:
            if not merged(repo, base, n, k):
                out.append(f'Missing: {given(repo)} {base}: {k} merged in, a commit "M{n} {k}: …"; {k} is built first')
    if task is not None and not task["foundation"] and not os.path.isfile(os.path.join(tasks, "T1", "components.md")):
        out.append(f"Missing: {given(tasks, 'T1', 'components.md')}: the foundation's map of each component to its paths")
    return out


# ---- the report -----------------------------------------------------------------------------------------------------
def parse_tests(rows, what, fails):
    """The `- `<name>`: `<command>`` entries of a section with their Red and Green lines; ([entries], none?)."""
    if rows == ["none"]:
        return [], True
    out, cur = [], None
    for l in rows:
        tm = TEST.match(l)
        if tm:
            cur = {"name": tm.group(1), "command": tm.group(2), "red": None, "green": None}
            out.append(cur)
            continue
        fm = re.match(r"^  (Red|Green): (\S.*)$", l)
        if cur is not None and fm and cur[fm.group(1).lower()] is None:
            cur[fm.group(1).lower()] = fm.group(2)
            continue
        fails.append(f"form: {what}: a line not ``- `<{'path' if what.startswith('Unit') else 'test'}>`: "
                     f"`<command>` ``, `  Red: <line>` or `  Green: <line>`: {l[:80]}")
    for x in out:  # an e2e or chaos test is written after the code, so it has no Red line: only a Green one
        late = what in ("E2E tests", "Chaos tests")
        if (x["red"] is None and not late) or x["green"] is None:
            fails.append(f"form: `{x['name']}` has no Red: or no Green: line" if not late else
                         f"form: `{x['name']}` has no Green: line")
    return out, False


def parse_report(text):
    """report.md as this check reads it, and its form FAILs."""
    r = {"title": None, "tests": [], "e2e": [], "chaos": [], "units": [], "no_units": False, "libraries": [], "note": "",
         "questions": [], "heads": [], "fixes": [], "wrong": []}
    fails = []
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    m = TITLE.match(first.rstrip())
    if m:
        r["title"] = (m.group(1), int(m.group(2)), m.group(3), m.group(4).strip())
    else:
        fails.append("form: the first line isn't `# Code: <app>, Milestone <N>, T<n>: <the task's heading>`")
    secs, head = {}, None
    for l in lines[lines.index(first) + 1 if first in lines else 0:]:
        if l.startswith("## "):
            head = l[3:].strip()
            r["heads"].append(head)
            secs[head] = []
        elif head is None:
            if l.strip():
                fails.append(f"form: text before `## Behavior tests`: {l[:60]}")
        else:
            secs[head].append(l.rstrip())
    want = [h for h in SECTIONS if h in r["heads"]]
    if r["heads"] != want or any(h not in r["heads"] for h in ("Behavior tests", "Unit tests", "Built")):
        fails.append(f"form: the sections are {r['heads']}, not Behavior tests, E2E tests and Chaos tests when the "
                     f"task has any, Unit tests, Libraries, Wrong tests, Fixes, Note and Questions when there are any, "
                     f"and Built (finish.py writes it) in that order")
    r["tests"], _ = parse_tests([l for l in secs.get("Behavior tests", []) if l.strip()], "Behavior tests", fails)
    r["e2e"], _ = parse_tests([l for l in secs.get("E2E tests", []) if l.strip()], "E2E tests", fails)
    r["chaos"], _ = parse_tests([l for l in secs.get("Chaos tests", []) if l.strip()], "Chaos tests", fails)
    r["units"], r["no_units"] = parse_tests([l for l in secs.get("Unit tests", []) if l.strip()], "Unit tests", fails)
    for l in (l for l in secs.get("Libraries", []) if l.strip()):
        lm = LIBRARY.match(l)
        if lm:
            r["libraries"].append((lm.group(1).strip("`"), lm.group(2)))
        else:
            fails.append(f"form: Libraries: a line not ``- `<library>`: <why>`` or `- own code: <the need>: said: \"<words>\"`: "
                         f"{l[:80]}")
    if "Libraries" in secs and not r["libraries"] and not any("Libraries: a line" in f for f in fails):
        fails.append("form: ## Libraries has no library")
    for l in (l for l in secs.get("Wrong tests", []) if l.strip()):
        wm = WRONG.match(l)
        if wm:
            r["wrong"].append(wm.groups())
        else:
            fails.append(f"form: Wrong tests: a line not ``- `<test file>`: `<test>`: wrong: <why it was wrong>; "
                         f"fixed: <what changed>``: {l[:80]}")
    if "Wrong tests" in secs and not r["wrong"] and not any("Wrong tests: a line" in f for f in fails):
        fails.append("form: ## Wrong tests has no test")
    cur = None
    for l in (l for l in secs.get("Fixes", []) if l.strip()):
        fm, tm = FIX.match(l), FIX_TEST.match(l)
        if fm:
            cur = {"key": fm.group(1), "what": fm.group(2), "test": None, "none": None}
            r["fixes"].append(cur)
        elif tm and cur is not None and cur["test"] is None and cur["none"] is None:
            cur["test"], cur["none"] = tm.group(1), tm.group(2)
        else:
            fails.append(f"form: Fixes: a line not ``- `<key>`: <what changed>`` or ``  Test: `<test or unit>` `` "
                         f"or `  Test: none: <why>`: {l[:80]}")
    for x in r["fixes"]:
        if x["test"] is None and x["none"] is None:
            fails.append(f"form: Fixes: `{x['key']}` has no `  Test:` line")
    if "Fixes" in secs and not r["fixes"]:
        fails.append("form: ## Fixes has no fix")
    r["note"] = "\n".join(l for l in secs.get("Note", []) if l.strip())
    if "Note" in secs and not r["note"]:
        fails.append("form: ## Note is empty")
    for l in (l for l in secs.get("Questions", []) if l.strip()):
        qm = QUESTION.match(l)
        if qm:
            r["questions"].append((qm.group(1), qm.group(2), qm.group(3)))
        else:
            fails.append(f"form: Questions: a line not `- Q<n>: <question> Pick: <pick>`: {l[:80]}")
    if "Questions" in secs and not r["questions"]:
        fails.append("form: ## Questions has no question")
    return r, fails


def fixes_of(tasks, tid):
    """T<n>/fixes.md, revising: (None when it isn't there, else {"n", "tid", "sha", "fixes": [(key, what)]}, its form
    FAILs)."""
    try:
        text = read(os.path.join(tasks, tid, "fixes.md"))
    except OSError:
        return None, []
    out, fails = {"n": None, "tid": None, "sha": None, "fixes": []}, []
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    m = FIXES_HEAD.match(lines[0]) if lines else None
    if m:
        out["n"], out["tid"], out["sha"] = int(m.group(1)), m.group(2), m.group(3)
    else:
        fails.append("fixes: fixes.md's first line isn't `# Fixes: M<N> T<n>, on <the pushed commit's sha>`")
    for l in lines[1:]:
        fm = FIX.match(l)
        if fm:
            out["fixes"].append((fm.group(1), fm.group(2)))
        else:
            fails.append(f"fixes: fixes.md: a line not ``- `<key>`: <what to change>``: {l[:80]}")
    if not out["fixes"]:
        fails.append("fixes: fixes.md lists no fix")
    return out, fails


# ---- the repo -------------------------------------------------------------------------------------------------------
def show(repo, rev, path):
    p = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True)
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def var(taskfile, name, default):
    m = re.search(rf"^\s+{name}:\s*['\"]?([^'\"#\s]+)", taskfile or "", re.M)
    return m.group(1) if m else default


def standard_files(web):
    """The standard's own files as they sit in a repo, and what install.sh writes beside them."""
    out = set()
    for root, _, files in os.walk(STANDARD):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), STANDARD).replace(os.sep, "/")
            if rel == "install.sh":
                continue
            out.add(web + rel[3:] if rel.startswith("web/") else rel)
    return out | {f"{web}/package-lock.json", f"{web}/go.mod"}


def numstat(repo, a, b):
    _, out = git(repo, "diff", "--numstat", "--no-renames", f"{a}..{b}")
    rows = []
    for l in out.splitlines():
        parts = l.split("\t", 2)
        if len(parts) == 3:
            rows.append((None if parts[0] == "-" else int(parts[0]), None if parts[1] == "-" else int(parts[1]),
                         parts[2]))
    return rows


def source(path, std):
    """Whether a changed path's lines count against MAX_LINES, as SKILL.md's `## Out` defines source lines: never a
    test (TEST_PATH: a `_test.go`, a `.feature` file and its steps, a `.test.ts` or `.spec.ts`, all under `tests/` or
    `e2e/`), test data or a mock (TEST_DATA), the standard's own files or what install.sh writes (std), or README.md."""
    return not (TEST_PATH.search(path) or TEST_DATA.search(path) or path in std or path in NOT_COUNTED)


def parse_components(text):
    """components.md: ({(service, component): [paths]}, [shared paths], form FAILs)."""
    comps, shared, fails = {}, [], []
    lines = [l.rstrip() for l in (text or "").splitlines() if l.strip()]
    if not lines or not re.match(r"^# Components: \S", lines[0]):
        fails.append("the first line isn't `# Components: <app>`")
    for l in lines[1:]:
        m, s = COMPONENT.match(l), SHARED.match(l)
        if m:
            comps[(m.group(2), m.group(1))] = re.findall(r"`([^`]+)`", m.group(3))
        elif s:
            shared += re.findall(r"`([^`]+)`", s.group(1))
        else:
            fails.append(f"a line not ``- `<component>` in `<service>`: `<path>`, …`` or ``- shared: `<path>`, …``: "
                         f"{l[:70]}")
    return comps, shared, fails


def task_map(tasks, tid):
    """A task's T<n>/components.md, as text, or None."""
    try:
        return read(os.path.join(tasks, tid, "components.md"))
    except OSError:
        return None


def maps_before(tasks, waits):
    """The maps of the tasks a task waits on, together: ({(service, component): [paths]}, [shared paths])."""
    comps, shared = {}, []
    for k in waits:
        c, s, _ = parse_components(task_map(tasks, k)) if task_map(tasks, k) is not None else ({}, [], [])
        for key, paths in c.items():
            comps[key] = list(dict.fromkeys(comps.get(key, []) + paths))
        shared = list(dict.fromkeys(shared + s))
    return comps, shared


def go_requires(text):
    """The modules go.mod requires directly (not `// indirect`)."""
    out, block = set(), False
    for l in (text or "").splitlines():
        block = (block or l.startswith("require (")) and not l.startswith(")")
        m = GO_REQUIRE.match(l) if block or l.startswith("require ") else None
        if m and "indirect" not in (m.group(2) or ""):
            out.add(m.group(1))
    return out


def web_packages(text):
    try:
        p = json.loads(text or "{}")
    except ValueError:
        return set()
    return set(p.get("dependencies", {})) | set(p.get("devDependencies", {}))


def standard_packages():
    p = subprocess.run(["bash", INSTALL, "--pins"], capture_output=True, text=True)
    return {pin.rsplit("@", 1)[0] for _, pin in (l.split(" ", 1) for l in p.stdout.splitlines() if " " in l)}


def standard_go_modules():
    """The Go modules the standard owns (install.sh --go): its web framework and its behavior-test runner."""
    p = subprocess.run(["bash", INSTALL, "--go"], capture_output=True, text=True)
    return set(p.stdout.split())


def unnamed_libraries(repo, base_rev, head, web, design):
    """Each Go module or site package the commit adds that the tech design doesn't name (by its path or its name, the
    last word of its path less a major version), the standard's own modules and packages aside."""
    added = go_requires(show(repo, head, "go.mod")) - go_requires(show(repo, base_rev, "go.mod")) - standard_go_modules()
    added |= (web_packages(show(repo, head, f"{web}/package.json"))
              - web_packages(show(repo, base_rev, f"{web}/package.json")) - standard_packages())
    words = design.lower()
    out = []
    for lib in sorted(added):
        name = re.sub(r"/v\d+$", "", lib).rsplit("/", 1)[-1].lower()
        if lib.lower() not in words and not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", words):
            out.append(lib)
    return out


def library_named(lib, name):
    """Whether a `## Libraries` line's name is this library: its path or the last word of its path less a major version."""
    short = lambda s: re.sub(r"/v\d+$", "", s.lower()).rsplit("/", 1)[-1]
    return name.lower() == lib.lower() or short(name) == short(lib)


def pushed(repo, b, head, count):
    """Why the branch counts as pushed, or None: an upstream, a remote branch of its name, or one holding its commit."""
    if git(repo, "config", f"branch.{b}.remote")[1].strip():
        return f"{b} has an upstream"
    named = git(repo, "branch", "-r", "--list", f"*/{b}")[1].split()
    if named:
        return f"{', '.join(named)} is there"
    holding = git(repo, "branch", "-r", "--contains", head)[1].split() if count else []
    if holding:
        return f"{', '.join(holding)} holds {b}'s commit"
    return None


def under(path, roots):
    return any(path == r.rstrip("/") or path.startswith(r.rstrip("/") + "/") for r in roots)


class Checkout:
    """A fresh checkout of a commit, beside the repo's own worktrees, removed on exit."""

    def __init__(self, repo, rev):
        self.repo, self.rev = repo, rev

    def __enter__(self):
        # beside the repo, not in the system temp folder: Docker Desktop shares the home folder but not /tmp, so a
        # Compose bind mount (a mock server's files) from a checkout under /tmp is refused
        self.tmp = tempfile.mkdtemp(prefix=".write-code-", dir=os.path.dirname(os.path.abspath(self.repo)))
        self.path = os.path.join(self.tmp, "checkout")
        code, _ = git(self.repo, "worktree", "add", "--detach", "-q", self.path, self.rev)
        if code != 0:
            raise RuntimeError(f"can't check out {self.rev}")
        return self.path

    def __exit__(self, *exc):
        git(self.repo, "worktree", "remove", "--force", self.path)
        shutil.rmtree(self.tmp, ignore_errors=True)
        git(self.repo, "worktree", "prune")


def add_files(repo, rev, co, paths):
    """Put each path as the commit holds it into a checkout, its mode too (a script stays runnable)."""
    for f in paths:
        body = show(repo, rev, f)
        if body is not None:
            os.makedirs(os.path.dirname(os.path.join(co, f)) or co, exist_ok=True)
            with open(os.path.join(co, f), "w", encoding="utf-8") as fh:
                fh.write(body)
            if git(repo, "ls-tree", rev, "--", f)[1].startswith("100755"):
                os.chmod(os.path.join(co, f), 0o755)


def run(command, cwd):
    try:
        p = subprocess.run(["bash", "-c", command], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
        return p.returncode, ANSI.sub("", p.stdout + p.stderr).splitlines()
    except subprocess.TimeoutExpired:
        return 124, [f"timed out after {TIMEOUT}s"]


def says(line, name, word):
    """Whether a line names the test, whole (`01-1` is not in `01-10`; Go writes a subtest's spaces as `_`), and says
    the word besides."""
    for n in dict.fromkeys((name, name.replace(" ", "_"))):
        whole = re.compile(rf"(?<![\w-]){re.escape(n)}(?![\w-])")
        if whole.search(line) and word.search(whole.sub(" ", line)):
            return True
    return False


def fails_own(line, name, path):
    """Whether a line of a run shows a behavior test failing on its own check: its name with a failure, or a failure
    on the folder or file that holds it (a test of code that isn't there yet fails to build, naming no test)."""
    if says(line, name, FAIL_WORD):
        return True
    where = [w for w in (os.path.dirname(path), os.path.basename(path)) if w]
    return bool(FAIL_WORD.search(line)) and any(w in line for w in where)


def build_failure(lines):
    """The first line of a run's output that shows a build, compile or install error (of the test, or of the app it
    runs) and no test's own assertion, or None. Go's `[build failed]` is left out: a test of a package whose code isn't
    written yet fails to build or to set up, and that is its red."""
    for l in lines:
        l = l.replace("[build failed]", " ").replace("[setup failed]", " ")
        if BUILD_ERROR.search(l) and not ASSERTION.search(l):
            return l.strip()
    return None


def scenario_steps(text, name):
    """The step lines of the Gherkin scenario named name in a .feature file's text, or None when it has none."""
    lines = (text or "").splitlines()
    at = next((i for i, l in enumerate(lines) if re.match(rf"^\s*Scenario(?: Outline)?:\s*{re.escape(name)}\s*$", l)),
              None)
    if at is None:
        return None
    steps = []
    for l in lines[at + 1:]:
        if STEP.match(l):
            steps.append(" ".join(l.split()))
        elif l.strip() and not l.strip().startswith("#"):
            break
    return steps


def story_steps(stories, sid):
    """A story scenario `<NN>-<n>` as its Given, When and Then step lines, read with write-stories' check-story.py."""
    cs = load("check_story", CHECK_STORY)
    nn, n = sid.split("-")
    for f in cs.story_files(stories):
        if f.split("-")[0] == nn:
            for k, text, _, _ in cs.parse(read(os.path.join(stories, f)))["scenarios"]:
                g = cs.gwt(text) if k == int(n) else None
                if g:
                    return [f"Given {g[0]}", f"When {g[1]}", f"Then {g[2]}"]
    return None


def holds_test(text, name, path):
    if text is None:
        return False
    if path.endswith(".feature"):
        return scenario_steps(text, name) is not None
    if path.endswith(".go"):
        return re.search(rf"\bfunc {re.escape(name)}\(", text) is not None
    return any(f"{q}{name}{q}" in text for q in ('"', "'", "`"))


def is_code(path):
    return os.path.splitext(path)[1] in CODE_EXT and not TEST_PATH.search(path) and not CONFIG_NAME.search(path)


def unit_of(path):
    """The unit a changed file of code belongs to: a Go file's own package (its folder), any other file itself."""
    if path.endswith(".go"):
        return (os.path.dirname(path) or ".") + "/"
    return path


def own_tests(path, files):
    """The test files among `files` that are this file of code's own: a Go package's `_test.go` files (its folder's),
    a script's `<name>.test.<ext>` or `<name>.spec.<ext>` beside it, in its `tests/` or `__tests__/` folder or under
    `tests/` at the same place as under `src/`, a component's `<name>.test.<ext>` beside it."""
    folder, base = os.path.split(path)
    stem = os.path.splitext(base)[0]
    if path.endswith(".go"):
        return [f for f in files if f.endswith("_test.go") and os.path.dirname(f) == folder]
    own = []
    for f in files:
        fd, fb = os.path.split(f)
        m = re.match(rf"^{re.escape(stem)}\.(?:test|spec)\.[^.]+$", fb)
        if not m:
            continue
        if fd == folder or fd == re.sub(r"(^|/)src(/|$)", r"\1tests\2", folder, count=1):
            own.append(f)  # beside it, or under tests/ where it sits under src/ (a page's: Astro routes src/pages/)
        elif os.path.splitext(path)[1] in SCRIPT_EXT and fd in (folder + "/tests", folder + "/__tests__"):
            own.append(f)
    return own


def main_untested(co, path):
    """The lines of a Go `package main` file that its package's unit tests don't run, less the body of `func main()`
    (the one call that starts the program), or None when this isn't a main package or the tests can't be measured."""
    text = read(os.path.join(co, path)) if os.path.isfile(os.path.join(co, path)) else ""
    if not re.search(r"^package main\b", text, re.M):
        return None
    lines = text.splitlines()
    start = next((i + 1 for i, l in enumerate(lines) if re.match(r"func main\(\)\s*\{", l)), None)
    end = next((i + 1 for i in range(start or 0, len(lines)) if lines[i].startswith("}")), None) if start else None
    prof = os.path.join(co, ".write-code-main.cover")
    code, _ = run(f"go test -count=1 -coverprofile={prof} ./{os.path.dirname(path)}", co)
    if not os.path.isfile(prof):
        return None
    out = set()
    for l in read(prof).splitlines()[1:]:
        m = re.match(r"^(\S+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$", l)
        if m and m.group(1).endswith("/" + path) and m.group(4) == "0":
            out |= set(range(int(m.group(2)), int(m.group(3)) + 1))
    if start and end:  # what main() leaves is its call: a few lines, not logic
        body = {n for n in out if start < n < end and lines[n - 1].strip()}
        out -= {n for n in out if start <= n <= end} if len(body) <= MAIN_CALL_LINES else set()
    return sorted(out)


def go_blank(text):
    """Go source with its comments and the insides of its string and rune literals blanked, its newlines kept, so a
    brace, a parenthesis or a keyword found in it is code."""
    out, i, n = list(text), 0, len(text)

    def blank(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
        elif text[i] == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j
            blank(i + 1, j)
            j += 1
        elif text[i] in "\"'":
            j = i + 1
            while j < n and text[j] not in (text[i], "\n"):
                j += 2 if text[j] == "\\" else 1
            blank(i + 1, j)
            j += 1
        else:
            j = i + 1
        i = j
    return "".join(out)


def closing(code, i):
    """Where the bracket that closes the one at code[i] is, in blanked Go."""
    pair, depth = {"{": "}", "(": ")", "[": "]"}[code[i]], 0
    for j in range(i, len(code)):
        depth += (code[j] == code[i]) - (code[j] == pair)
        if depth == 0:
            return j
    return len(code) - 1


def go_unit_tests(text):
    """The Test functions of a Go test file: each its name, first and last line, body as written and blanked, and the
    names its `*testing.T` goes by (its subtests' too)."""
    b = go_blank(text)
    out = []
    for m in GO_TEST_FUNC.finditer(b):
        at = m.end() - 1
        end = closing(b, at)
        out.append({"name": m.group(1), "first": b.count("\n", 0, m.start()) + 1, "last": b.count("\n", 0, end) + 1,
                    "raw": text[at:end + 1], "code": b[at:end + 1], "t": set(GO_T_PARAM.findall(b[m.start():end]))})
    return out


def only_fails(block, names):
    """Whether a blanked block holds only calls that fail or skip the test (`t.Errorf(…)`, `t.Fatal(…)`, …), one or
    more."""
    calls, i = 0, 0
    while True:
        while i < len(block) and block[i] in " \t\r\n;":
            i += 1
        if i == len(block):
            return calls > 0
        m = FAILS_TEST.match(block, i)
        if not m or m.group(1) not in names:
            return False
        i, calls = closing(block, m.end() - 1) + 1, calls + 1


def ifs_beyond_failing(fn):
    """The lines of each `if` in a Test function's body, its subtests' included, that does more than fail or skip the
    test: its block holds anything else, or it has an `else`. One that only fails the test is an assertion; one that
    does more changes a case's inputs or setup (the owner, December 12th, 2026: "A test should have little to no `if`
    statements to change the inputs per table driven test case")."""
    code, out = fn["code"], []
    for m in re.finditer(r"\bif\b", code):
        i, depth = m.end(), 0
        while i < len(code) and not (code[i] == "{" and depth == 0):
            depth += (code[i] in "([") - (code[i] in ")]")
            i += 1
        if i == len(code):
            continue
        end = closing(code, i)
        if not only_fails(code[i + 1:end], fn["t"]) or code[end + 1:].lstrip(" \t").startswith("else"):
            out.append(fn["first"] + code.count("\n", 0, m.start()))
    return out


def marks_parts(fn):
    """Whether a Test function marks `// Arrange`, `// Act` and `// Assert`, each a line of its own, in that order
    (a table-driven test's in its subtest's body)."""
    lines = [l.strip() for l in fn["raw"].splitlines()]
    at = [lines.index(c) if c in lines else -1 for c in AAA]
    return -1 not in at and at[0] < at[1] < at[2]


def added_lines(repo, a, b, path):
    """The lines of path at b that the diff from a adds or changes."""
    _, out = git(repo, "diff", "-U0", "--no-renames", f"{a}..{b}", "--", path)
    lines = set()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", out, re.M):
        start = int(m.group(1))
        lines |= set(range(start, start + int(m.group(2) if m.group(2) is not None else 1)))
    return lines


def unit_go_tests(repo, rev, path):
    """A Go file's Test functions at rev when it is a unit test file (`_test.go` with no build tag), else []."""
    text = show(repo, rev, path) if path.endswith("_test.go") else None
    return [] if text is None or re.search(r"^//go:build ", text, re.M) else go_unit_tests(text)


def unit_test_shape(repo, base_rev, head, changed):
    """The Go unit tests the task adds or changes (a Test function of a `_test.go` file with no build tag, one of its
    lines in the diff), held to the owner's rules of December 12th, 2026: the name's parts, Arrange, Act and Assert
    marked, no `if` beyond failing the test, and one test of a name in a package's folder."""
    fails, mine = [], {}
    for p in changed:
        tests = unit_go_tests(repo, head, p)
        new = added_lines(repo, base_rev, head, p) if tests else set()
        for fn in (fn for fn in tests if new & set(range(fn["first"], fn["last"] + 1))):
            mine.setdefault(os.path.dirname(p), set()).add(fn["name"])
            if not UNIT_NAME.match(fn["name"]):
                fails.append(f"units: `{p}`'s `{fn['name']}` isn't named `Test_[<Type>_]<Function>_[With<Arrangement>_]"
                             f"<Succeeds|Fails>`, each part split by `_`")
            if not marks_parts(fn):
                fails.append(f"units: `{p}`'s `{fn['name']}` doesn't mark its parts `// Arrange`, `// Act` and "
                             f"`// Assert`, each a line, in that order (a table-driven test's in its subtest)")
            for line in ifs_beyond_failing(fn):
                fails.append(f"units: `{p}`'s `{fn['name']}` has an `if` at line {line} that does more than fail the "
                             f"test: a case that needs other Arrange code is a test of its own, `With<Arrangement>`")
    for folder, names in sorted(mine.items()):
        listed = git(repo, "ls-tree", "--name-only", head, f"{folder}/" if folder else ".")[1].splitlines()
        every = [fn["name"] for f in listed for fn in unit_go_tests(repo, head, f)]
        for name in sorted(n for n in names if every.count(n) > 1):
            fails.append(f"units: `{name}` is {every.count(name)} tests in `{folder or '.'}/`: one test a function, "
                         f"arrangement and outcome; another way it succeeds or fails is a case of its table")
    return fails


# ---- the checks -----------------------------------------------------------------------------------------------------
def revised(repo, head, fx, r, n, tid, units):
    """A revise's fixes: each fix of fixes.md has its line in the report's `## Fixes`, and a fix that changes behaviour
    names the test that proves it, which fails on the pushed commit with the task's changed test files added."""
    fails = []
    if (fx["n"], fx["tid"]) != (None, None) and (fx["n"], fx["tid"]) != (n, tid):
        fails.append(f"fixes: fixes.md is for M{fx['n']} {fx['tid']}, not M{n} {tid}")
    pushed_sha = None
    if fx["sha"]:
        code, out = git(repo, "rev-parse", "--verify", "-q", f"{fx['sha']}^{{commit}}")
        if code != 0:
            fails.append(f"fixes: fixes.md's `{fx['sha']}`, the pushed commit, isn't a commit of the repo")
        elif out.strip() == head:
            fails.append(f"fixes: the task's commit is still the pushed one, `{fx['sha'][:12]}`: no fix is in it")
        else:
            pushed_sha = out.strip()
    want = [k for k, _ in fx["fixes"]]
    got = [x["key"] for x in r["fixes"]]
    for k in dict.fromkeys(want):
        if got.count(k) != 1:
            fails.append(f"fixes: `{k}` of fixes.md has {got.count(k)} lines in the report's `## Fixes`, not one")
    for k in dict.fromkeys(got):
        if k not in want:
            fails.append(f"fixes: the report's `## Fixes` has `{k}`, which fixes.md doesn't list")
    runs = {x["name"]: x for x in r["tests"] + r["e2e"] + r["chaos"] + units}
    proving = []
    for x in r["fixes"]:
        if x["test"] is None:
            continue
        if x["test"] not in runs:
            fails.append(f"fixes: `{x['key']}`'s Test `{x['test']}` is no behavior test or unit of the report")
        else:
            proving.append((x, runs[x["test"]]))
    if pushed_sha and proving:
        changed = [l for l in git(repo, "diff", "--name-only", "--no-renames", pushed_sha, head)[1].splitlines()]
        tests = [p for p in changed if TEST_PATH.search(p)]
        with Checkout(repo, pushed_sha) as co:
            add_files(repo, head, co, tests)
            for x, run_ in proving:
                code, out = run(run_["command"], co)
                if code == 0 or not any(FAIL_WORD.search(l) for l in out):
                    fails.append(f"fixes: `{x['key']}`'s Test `{x['test']}`, run on the pushed commit with the fix's "
                                 f"tests added, doesn't fail (exit {code}): write the test that shows the fix first")
    return fails


def check(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base):
    fails = [f"inputs: {l[len('Missing: '):]}" for l in inputs(tasks, tid, plan, n, stories, sys_folder, req_folder,
                                                                 rnd, repo, base)]
    ct = load("check_tasks", CHECK_TASKS)
    try:
        t, task = the_task(ct, read(os.path.join(tasks, "data", "tasks.md")), tid)
    except OSError:
        return fails
    if task is None:
        return fails
    try:
        r, form = parse_report(read(os.path.join(tasks, tid, "report.md")))
    except OSError:
        return fails + [f"form: no {tid}/report.md in the tasks folder"]
    fails += form
    if r["title"] and (r["title"][1], r["title"][2], r["title"][3]) != (n, tid, task["head"]):
        fails.append(f"form: the title names Milestone {r['title'][1]}, {r['title'][2]}: {r['title'][3]}, not "
                     f"Milestone {n}, {tid}: {task['head']}")
    b = branch_name(n, tid)
    code, tip = git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{base}")
    tip = tip.strip()
    code, head = git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{b}")
    head = head.strip() if code == 0 else None
    count = int(git(repo, "rev-list", "--count", f"{base}..{b}")[1].strip() or 0) if head else 0
    fx, fx_fails = fixes_of(tasks, tid)  # revising: the branch is pushed for its pull request
    fails += fx_fails
    if head and fx is None:
        why = pushed(repo, b, head, count)
        if why:
            fails.append(f"pushed: {why}: the task is never pushed; build-app pushes it")
    if r["questions"]:
        if count:
            fails.append(f"commit: {b} has {count} commit(s) past {base} while a question is asked: nothing is built "
                         f"on a question")
        return fails
    if not head:
        return fails + [f"branch: no branch {b}"]
    parent = git(repo, "rev-parse", "-q", f"{head}^")[1].strip()
    if count != 1:
        fails.append(f"commit: {b} has {count} commits past {base}, not one")
    elif git(repo, "merge-base", "--is-ancestor", parent, base)[0] != 0:
        fails.append(f"branch: {b} isn't from {base}")
    subject = git(repo, "log", "-1", "--format=%s", head)[1].strip()
    if subject != f"M{n} {tid}: {task['head']}":
        fails.append(f"commit: the subject is `{subject[:80]}`, not `M{n} {tid}: {task['head']}`")
    message = git(repo, "log", "-1", "--format=%B", head)[1]
    if SESSION_LINK.search(message):
        fails.append("commit: the message holds a session link (a `Claude-Session:` line or a claude.ai URL): the "
                     "message is the subject alone")
    # the commit is made as the repo's git identity is configured: never set or overridden
    mine_id = tuple(git(repo, "config", k)[1].strip() for k in ("user.name", "user.email"))
    for role, fmt in (("author", "%an <%ae>"), ("committer", "%cn <%ce>")):
        got = git(repo, "log", "-1", f"--format={fmt}", head)[1].strip()
        if got != f"{mine_id[0]} <{mine_id[1]}>":
            fails.append(f"commit: its {role} is `{got}`, not the repo's git identity `{mine_id[0]} <{mine_id[1]}>` "
                         f"(`git config user.name`, `user.email`): never set or override the author or committer")
    for who in {git(repo, "log", "-1", f"--format={f}", head)[1].strip() for f in ("%an", "%cn")}:
        if len(who) >= 3 and re.search(rf"(?<!\w){re.escape(who)}(?!\w)", message, re.I):
            fails.append(f"commit: the message holds `{who}`, its author's name: the message is the subject alone")
    wt = None
    for block in git(repo, "worktree", "list", "--porcelain")[1].split("\n\n"):
        if f"branch refs/heads/{b}" in block.splitlines():
            wt = block.splitlines()[0][len("worktree "):]
    want_wt = worktree_path(repo, n, tid)
    if wt is None:
        fails.append(f"branch: no worktree on {b}")
    else:
        if os.path.realpath(wt) != want_wt:
            fails.append(f"branch: {b}'s worktree is {wt}, not {want_wt}")
        if git(wt, "status", "--porcelain")[1].strip():
            fails.append(f"branch: {b}'s worktree isn't clean: the work is all in the one commit")
    base_rev = parent if count == 1 else tip
    own = list(task["tests"])
    own_files = {t["tests"][x]["file"] for x in own if x in t["tests"]}
    other_files = {v["file"] for k, v in t["tests"].items() if k not in own} - own_files
    taskfile = show(repo, head, "Taskfile.yml")
    web = var(taskfile, "WEB_DIR", "web")
    cover_min = float(var(taskfile, "COVERAGE_MIN", "80"))
    rows = numstat(repo, base_rev, head)
    changed = [p for _, _, p in rows]
    std = standard_files(web)
    # behavior tests: named, in their files
    named = [x["name"] for x in r["tests"] + r["e2e"] + r["chaos"]]
    for section, found, want in (("Behavior tests", r["tests"], {b["name"] for b in task["behavior"]}),
                                 ("E2E tests", r["e2e"], {b["name"] for b in task["e2e"]}),
                                 ("Chaos tests", r["chaos"], {b["name"] for b in task["chaos"]})):
        for x in found:
            if x["name"] in own and x["name"] not in want:
                fails.append(f"tests: `{x['name']}` is not a {section[:-1].lower()}: tasks.md lists it under another "
                             f"kind, so it goes under that `## ` heading, not `## {section}`")
    for x in own:
        if x not in named:
            fails.append(f"tests: `{x}`, which {tid} names, isn't in the report")
    for x in dict.fromkeys(named):
        if named.count(x) > 1:
            fails.append(f"tests: `{x}` is in the report {named.count(x)} times")
        if x not in own:
            fails.append(f"tests: the report has `{x}`, which {tid} doesn't name")
    for x in own:
        f = t["tests"].get(x, {}).get("file")
        if f and not holds_test(show(repo, head, f), x, f):
            fails.append(f"tests: `{x}` isn't in `{f}` at the commit by that name")
    for b_ in task["behavior"]:  # a behavior test's steps are its story scenario's, word for word
        got = scenario_steps(show(repo, head, b_["file"]), b_["name"]) if b_["file"].endswith(".feature") else None
        # the foundation's scenario is no story's, and a part before the last proves only what it adds
        early = task["part"] and task["part"][0] < task["part"][1]
        want = story_steps(stories, b_["for"]) if b_["for"] != "foundation" and not early else None
        if got is not None and want is not None and got != want:
            fails.append(f"tests: `{b_['name']}`'s steps in `{b_['file']}` aren't its scenario's word for word, each a "
                         f"line: " + "; ".join(want))
    # every test the task writes passes on the commit; a behavior test was also red before its code, while an e2e or
    # chaos test is written last, after the code, so it has no Red (the e2e task)
    mine = [x for x in r["tests"] + r["e2e"] + r["chaos"] if x["name"] in own]
    first = [x for x in r["tests"] if x["name"] in own]
    shared_now = parse_components(task_map(tasks, tid))[1]
    # the task's test files: its tests' own and the test files beside them (a .feature file's steps)
    test_files = sorted(p for p in changed if (TEST_PATH.search(p) or p in own_files) and p not in other_files)
    foundation = bool(task["foundation"])  # no app on its base: its test is red by failing, however (a site that can't start)
    for x in first:
        if foundation:
            if not (x["red"] or "").strip() or (PASS_WORD.search(x["red"]) and not FAIL_WORD.search(x["red"])):
                fails.append(f"red: `{x['name']}`'s Red line doesn't show it failing: {(x['red'] or '')[:70]}")
            continue
        if not fails_own(x["red"] or "", x["name"], t["tests"].get(x["name"], {}).get("file", "")):
            fails.append(f"red: `{x['name']}`'s Red line doesn't show it failing: {(x['red'] or '')[:70]}")
        if build_failure([x["red"] or ""]):
            fails.append(f"red: `{x['name']}`'s Red line is a build or install error, not the test failing on its own "
                         f"check: {(x['red'] or '')[:70]}")
    for x in mine:
        if not says(x["green"] or "", x["name"], PASS_WORD) or says(x["green"] or "", x["name"], FAIL_WORD):
            fails.append(f"green: `{x['name']}`'s Green line doesn't show it passing: {(x['green'] or '')[:70]}")
    try:
        if first:
            with Checkout(repo, base_rev) as co:
                add_files(repo, head, co, test_files + shared_now)
                for x in first:
                    code, out = run(x["command"], co)
                    if foundation:  # red when its command fails (non-zero exit) for any reason
                        if code == 0:
                            fails.append(f"red: `{x['name']}`, run by its command on {base} with the task's tests "
                                         f"added, doesn't fail (exit 0): {(out[-1] if out else 'no output')[:80]}")
                        continue
                    on_check = [l for l in out if fails_own(l, x["name"], t["tests"][x["name"]]["file"])
                           and not build_failure([l])]
                    if code == 0 or not any(fails_own(l, x["name"], t["tests"][x["name"]]["file"]) for l in out):
                        fails.append(f"red: `{x['name']}`, run by its command on {base} with the task's tests added, "
                                     f"doesn't fail on its own check (exit {code}): "
                                     f"{(out[-1] if out else 'no output')[:80]}")
                    elif not on_check and build_failure(out):
                        fails.append(f"red: `{x['name']}`, run by its command on {base} with the task's tests added, "
                                     f"fails on a build or install error, not on its own check: "
                                     f"{build_failure(out)[:80]}")
        if mine:
            with Checkout(repo, head) as co:
                for x in mine:
                    code, out = run(x["command"], co)
                    if code != 0 or not any(says(l, x["name"], PASS_WORD) for l in out) or \
                            any(says(l, x["name"], FAIL_WORD) for l in out):
                        fails.append(f"green: `{x['name']}`, run by its command on the commit, doesn't pass "
                                     f"(exit {code}): {(out[-1] if out else 'no output')[:80]}")
        # the unit tests
        skip = std | {".gitignore"}
        code_files = [p for p in changed if is_code(p) and p not in own_files and p not in skip]
        if task["e2e_task"] and code_files and not r["note"]:
            fails.append(f"scope: {tid}, an e2e task, changes app code ({', '.join(f'`{p}`' for p in code_files[:3])}): "
                         f"only to fix a bug a journey found, and `## Note` says which")
        units = r["units"]
        at_commit = git(repo, "ls-tree", "-r", "--name-only", head)[1].splitlines()
        for p in code_files:
            # a unit is the file's own: a Go package (its folder), any other file itself; never a component's folder
            if not any(unit_of(p).rstrip("/") == u["name"].rstrip("/") for u in units):
                fails.append(f"units: `{p}` is code the task changes, and no unit of the report is its own "
                             f"(`{unit_of(p)}`): list it with the command that runs its unit tests")
            elif not own_tests(p, at_commit):
                fails.append(f"units: `{p}` has no unit test file of its own at the commit: a Go package's `_test.go`, "
                             f"a script's or a component's `<name>.test.<ext>` beside it")
        if r["no_units"] and code_files:
            fails.append("units: the report says none, but the task changes code: " + ", ".join(
                f"`{p}`" for p in code_files[:3]))
        for u in units:
            if not any(unit_of(p).rstrip("/") == u["name"].rstrip("/") for p in code_files):
                fails.append(f"units: `{u['name']}` covers no code the task changes")
            if git(repo, "cat-file", "-e", f"{head}:{u['name'].rstrip('/')}")[0] != 0:
                fails.append(f"units: `{u['name']}` isn't at the commit")
            if not FAIL_WORD.search(u["red"] or ""):
                fails.append(f"units: `{u['name']}`'s Red line doesn't show a unit test failing: "
                             f"{(u['red'] or '')[:70]}")
            if not PASS_WORD.search(u["green"] or "") or FAIL_WORD.search(u["green"] or ""):
                fails.append(f"units: `{u['name']}`'s Green line doesn't show its unit tests passing: "
                             f"{(u['green'] or '')[:70]}")
        if units:
            with Checkout(repo, base_rev) as co:
                add_files(repo, head, co, test_files + shared_now)
                for u in units:
                    code, out = run(u["command"], co)
                    if code == 0 or not any(FAIL_WORD.search(l) for l in out):
                        fails.append(f"units: `{u['name']}`'s unit tests, run by its command on {base} with the "
                                     f"task's tests added, don't fail before the task's code (exit {code}): "
                                     f"{(out[-1] if out else 'no output')[:80]}")
            with Checkout(repo, head) as co:
                for u in units:
                    code, out = run(u["command"], co)
                    if code != 0 or not any(PASS_WORD.search(l) for l in out):
                        fails.append(f"units: `{u['name']}`'s unit tests, run by its command on the commit, don't "
                                     f"pass (exit {code}): {(out[-1] if out else 'no output')[:80]}")
                for p in code_files:  # a main package: only the call in main() may be left to the behavior tests
                    left = main_untested(co, p) if p.endswith(".go") else None
                    if left:
                        fails.append(f"units: `{p}` is a main package whose unit tests leave lines {left[0]}"
                                     f"{'-' + str(left[-1]) if len(left) > 1 else ''} untested: keep its logic in a "
                                     f"tested function (`run(args, …) error`) and let `main()` only call it")
        if fx is not None:
            fails += revised(repo, head, fx, r, n, tid, units)
    except RuntimeError as e:
        fails.append(f"red: {e}")
    fails += unit_test_shape(repo, base_rev, head, changed)  # the unit tests' names, parts and `if`s
    # wrong tests: a test found wrong anywhere is fixed in the task, whatever component or task holds it, and listed in
    # `## Wrong tests`; it stays in its file, and code outside the task's components stays out
    fixed = set()
    task_test_files = {v["file"] for v in t["tests"].values()}
    for path, name, _, _ in r["wrong"]:
        if not (TEST_PATH.search(path) or path in task_test_files):
            fails.append(f"scope: `## Wrong tests` names `{path}`, which isn't a test: only a test found wrong is "
                         f"fixed outside the components {tid} names; code outside them stays out")
        elif path not in changed:
            fails.append(f"scope: `## Wrong tests` names `{path}`, which the commit doesn't change")
        elif not holds_test(show(repo, head, path), name, path):
            fails.append(f"scope: `## Wrong tests` names `{name}`, which isn't in `{path}` at the commit by that name: "
                         f"a wrong test is fixed to check what is right, never removed or renamed away")
        else:
            fixed.add(path)
    fixed_data = {os.path.join(os.path.dirname(f), "testdata") for f in fixed}  # a fixed test's own test data
    fixed |= {p for p in changed if TEST_DATA.search(p) and under(p, fixed_data)}
    # others: no other task's tests, but a wrong one fixed
    for p in changed:
        if p in other_files and p not in fixed:
            whose = [k for k, v in t["tests"].items() if v["file"] == p]
            fails.append(f"others: `{p}` holds {', '.join(f'`{w}`' for w in whose[:2])}, another task's test: "
                         f"{tid} never changes it")
    # scope: the task's map, T<n>/components.md in the tasks folder, against the maps of the tasks it waits on
    before, before_shared = maps_before(tasks, task["waits"])
    text = task_map(tasks, tid)
    comps, shared, cform = parse_components(text)
    if text is None:
        fails.append(f"scope: no {tid}/components.md in the tasks folder: the map of each component to its paths, "
                     f"the foundation's and then each task's with the components it names added")
    else:
        fails += [f"scope: components.md: {f}" for f in cform]
    mine_c = list(task["comps"])
    for svc, c in mine_c:
        if (svc, c) not in comps:
            fails.append(f"scope: components.md maps no `{c}` in `{svc}`, which {tid} names")
    for key, paths in before.items():
        if not set(paths) <= set(comps.get(key, [])):
            fails.append(f"scope: components.md drops a path of the line for `{key[1]}` in `{key[0]}`, which the "
                         f"tasks before it map")
        elif comps.get(key) != paths and key not in mine_c:
            fails.append(f"scope: components.md changes the line for `{key[1]}` in `{key[0]}`, which {tid} doesn't "
                         f"name")
    for key in comps:
        if key not in before and key not in mine_c and text is not None:
            fails.append(f"scope: components.md adds a line for `{key[1]}` in `{key[0]}`, which {tid} doesn't name")
    for p in before_shared:
        if p not in shared:
            fails.append(f"scope: components.md drops the shared path `{p}`, which the tasks before it have")
    for key, paths in comps.items():
        for p in paths:
            if git(repo, "cat-file", "-e", f"{head}:{p.rstrip('/')}")[0] != 0:
                fails.append(f"scope: components.md maps `{key[1]}` to `{p}`, which the commit doesn't hold")
    for p in shared:
        if git(repo, "cat-file", "-e", f"{head}:{p.rstrip('/')}")[0] != 0:
            fails.append(f"scope: components.md names the shared path `{p}`, which the commit doesn't hold")
    roots = list(shared)
    for c in mine_c:
        roots += comps.get(c, [])
    installs = show(repo, base_rev, "Taskfile.yml") is None  # the task that finds no standard installs it
    theirs = (std | {".gitignore"}) if installs else set()
    beside = {os.path.dirname(f) for f in own_files}  # a .feature file's steps and runner, in its folder
    for p in changed:
        if not (under(p, roots) or p in own_files or p in theirs or p in fixed
                or (TEST_PATH.search(p) and p not in other_files and under(p, beside))):
            fails.append(f"scope: {tid} changes `{p}`, outside the components it names ("
                         + ", ".join(f"`{c[1]}`" for c in mine_c) + "), its tests and the test files beside them, "
                         "the shared paths, a wrong test fixed and listed in `## Wrong tests` and, for the task that "
                         "installs the standard, the standard's files")
    design = "\n".join(read(os.path.join(sys_folder, "data", f)) for f in sorted(os.listdir(os.path.join(
        sys_folder, "data"))) if f.endswith(".md") and f != "decisions.md")
    for lib in unnamed_libraries(repo, base_rev, head, web, design):
        if not any(library_named(lib, name) for name, _ in r["libraries"]):
            fails.append(f"libraries: {tid} adds `{lib}`, which the tech design doesn't name, and `## Libraries` in "
                         f"the report doesn't list it with its reason: take the feature a framework or library "
                         f"already in use has, else the widely used library for the job, and list each one added")
    for name, why in r["libraries"]:
        if name == "own code" and not SAID.search(why):
            fails.append(f"libraries: an `own code` line rests on no words of the owner's (`said: \"<words>\"`): "
                         f"{why[:60]}; our own code for a need is the owner's call: ask, naming the widely used "
                         f"candidates with a pick")
    # lines
    lines = sum((a or 0) + (d or 0) for a, d, p in rows if source(p, std))
    est = task["lines"]
    cap = task.get("limit") or MAX_LINES  # the owner's words in tasks.md's `Limit:` line lift it for this task only
    if lines > cap:
        fails.append(f"lines: {lines} source lines changed, past the {cap} "
                     + ("the owner's `Limit:` in tasks.md allows this task" if cap != MAX_LINES
                        else "a pull request holds") + ": build nothing more and ask, a split of the task or a "
                     "`Limit:` in the owner's words as the pick; never cut, merge or thin a test to fit")
    if est and lines > 1.5 * est and not r["note"]:
        fails.append(f"lines: {lines} source lines changed, past 1.5 times the estimate of about {est}, and no ## Note "
                     f"says why")
    # standard
    if taskfile is None or not re.search(r"^  validate:", taskfile, re.M):
        fails.append("standard: no Taskfile.yml with `validate` at the commit: the foundation installs the standard "
                     "checks")
    if show(repo, head, "scripts/checks.sh") is None:
        fails.append("standard: no scripts/checks.sh at the commit")
    for f in sorted(std):
        if "FILL-ME" in (show(repo, head, f) or ""):
            fails.append(f"standard: {f} has a FILL-ME left: fill each spot install.sh lists")
    tree = git(repo, "ls-tree", "-r", "--name-only", head)[1].splitlines()
    for p in tree:
        if os.path.basename(p) in MAKEFILES:
            fails.append(f"standard: `{p}`: a Taskfile, never a Makefile")
    try:
        v = ANSI.sub("", read(os.path.join(tasks, tid, "validate.txt"))).splitlines()
    except OSError:
        v = None
        fails.append(f"standard: no {tid}/validate.txt: run scripts/validate.sh on the commit")
    if v is not None:
        if not v or v[0] != f"HEAD: {head}":
            fails.append(f"standard: validate.txt ran on `{(v[0] if v else '')[6:18]}`, not the commit {head[:12]}")
        if "Clean: yes" not in v[:3]:
            fails.append("standard: validate.txt ran on a tree that wasn't clean")
        failed = [int(m.group(1)) for l in v for m in [re.search(r"Failed:\s+(\d+)", l)] if m]
        if not v or v[-1] != "Exit: 0" or not failed or failed[-1] != 0:
            fails.append(f"standard: the standard checks didn't pass: {(v[-1] if v else 'no output')[:60]}")
        # coverage of what the task changed, as validate.txt counts it
        counted = {m.group(1): (int(m.group(2)), int(m.group(3))) for l in v for m in [COVERED.match(l)] if m}
        got = [counted[p] for p in changed if p in counted]
        hit, total = sum(c for c, _ in got), sum(s for _, s in got)
        if total and 100.0 * hit / total < cover_min:
            fails.append(f"coverage: the code {tid} changed is covered {100.0 * hit / total:.1f}% ({hit} of {total} "
                         f"statements), below the standard's {cover_min:g}%: add unit tests for what isn't covered")
    return fails


def main(a):
    if a[:1] == ["--inputs"]:
        if len(a) != 11 or not a[4].isdigit():
            print(__doc__)
            return 2
        lines = inputs(a[1], a[2], a[3], int(a[4]), a[5], a[6], a[7], a[8].rstrip("/") or "/", a[9], a[10])
        print("\n".join(lines) if lines else "Inputs: ready")
        return 1 if lines else 0
    if len(a) != 10 or not a[3].isdigit():
        print(__doc__)
        return 2
    fails = check(a[0], a[1], a[2], int(a[3]), a[4], a[5], a[6], a[7].rstrip("/") or "/", a[8], a[9])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
