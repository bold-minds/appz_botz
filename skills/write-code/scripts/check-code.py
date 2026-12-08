#!/usr/bin/env python3
"""Check write-code's work on one task: its branch and one commit in their own worktree, never pushed; the tests the
task names written first and seen failing on their own check, then passing; nothing changed outside the task's own
components; the standard checks passing on the commit; the report in its form.

Usage: python3 check-code.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                             <requirements folder> <round> <repo> <base>
       python3 check-code.py --inputs <the same arguments>
  tasks folder:        holds data/tasks.md, from plan-tasks, approved (plan-tasks' check-tasks.py --approved), and
                       T<n>/report.md and T<n>/validate.txt, written for the task
  T<n>:                the task, a `### T<n>:` of tasks.md
  plan folder, N, stories folder, system folder, requirements folder, round: as plan-tasks' check-tasks.py reads them
  repo:                the app's git repository
  base:                the branch the task is built on, every task it waits on merged in
  --inputs:            only whether the inputs are there and ready: one `Missing: <path>: <what>` line for each that
                       isn't, each path as given, or `Inputs: ready`; exits 1 while anything is missing

Fails, each FAIL line starting with its kind:
  - inputs:   each `Missing:` line --inputs gives;
  - form:     report.md not in the contract's form: `# Code: <app>, Milestone <N>, T<n>: <heading>`, then `## Tests`
              (``- `<test>`: `<command>` `` with `Red:` and `Green:` lines, or `none`), `## Note` and `## Questions`
              (``- Q<n>: <question> Pick: <pick>``) when there are any, `## Built` (finish.py's) last; a title not the
              task's;
  - branch:   no branch task/m<N>-t<n>; more than one commit past <base>, or not from it; no worktree on it at
              <repo>-m<N>-t<n>; the worktree not clean;
  - commit:   not exactly one commit, or its subject not `M<N> T<n>: <heading>`; a commit while a question is asked;
  - pushed:   the branch with an upstream, or a remote branch holding its commit;
  - tests:    a test the task names not in the report, named twice, or one it doesn't name there; a test not in its
              file at the commit by its exact name (Go: `func <name>(`; else quoted);
  - red:      a Red line without the test's name and a failure; the test, run by its command in a fresh checkout of
              <base> with the task's test files added (a frame task's: of the commit), not failing on its own check:
              exit 0, or no line holding its name and a failure;
  - green:    for a part or attach task, a Green line without the test's name and a pass; the test, run by its command
              in a fresh checkout of the commit, not exiting 0 with a line holding its name and a pass, or with one
              holding its name and a failure;
  - others:   a changed file that holds a flow test or another task's tests; a line added to the pending file by a
              task other than a frame task, or by a frame task for a flow test it doesn't write; a line taken off it
              by a frame task;
  - scope:    a part or attach task changing a path outside its components (components.md on <base>), its tests'
              files, the shared paths and the pending file, or changing components.md; a frame task changing a path
              outside the components its Builds names, its tests' files, the shared paths, components.md, the
              pending file and, for the frame task that finds no Taskfile.yml on <base>, the standard's files; a frame
              task's components.md not in its form, not mapping each component its Builds names that the milestone
              adds, changing or dropping a line <base>'s has, or naming a path the commit lacks; the pending file
              not naming each flow test the frame task writes;
  - lines:    the changed lines, less the standard's own files and what install.sh writes, tests included, past
              MAX_LINES (400, the most a pull request holds), note or not; past 1.5 times the estimate with no
              `## Note`;
  - standard: no Taskfile.yml with `validate` and `fast`, or no scripts/checks.sh, at the commit; `FILL-ME` left; a
              Makefile; validate.txt missing, run on another commit, on a tree not clean, or not passing.
With a question asked, only inputs, form, commit (none) and pushed run.
Read with the chain's own scripts, never a copy: plan-tasks' check-tasks.py (the tasks, the tech design, the inputs,
the owner's approval).
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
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

TITLE = re.compile(r"^# Code: (\S.*?), Milestone (\d+), (T\d+): (\S.*)$")
TEST = re.compile(r"^- `([^`]+)`: `(.+)`$")
QUESTION = re.compile(r"^- (Q\d+): (\S.*?) Pick: (\S.*)$")
COMPONENT = re.compile(r"^- `([^`]+)` in `([^`]+)`: (`[^`]+`(?:, `[^`]+`)*)$")
SHARED = re.compile(r"^- shared: (`[^`]+`(?:, `[^`]+`)*)$")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
FAIL_WORD = re.compile(r"FAIL|\bfail(?:ed|s|ing|ure)?\b|✘|×|✗", re.I)
PASS_WORD = re.compile(r"PASS|\bpass(?:ed|es)?\b|\bok\b|✓|✔", re.I)
MAKEFILES = ("Makefile", "makefile", "GNUmakefile")
SECTIONS = ("Tests", "Note", "Questions", "Built")
MAX_LINES = 400  # the owner, November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"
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
        ok, line = ct.approval(tasks)  # plan-tasks' check-tasks.py --approved: her approval, in her own words
        if not ok:
            out.append(f"Missing: {given(tasks, 'data', 'approved.md')}: Approved: yes from check-tasks.py --approved; "
                       f"it prints {line}; the owner approves the tasks first")
        _, task = the_task(ct, read(tasks_md), tid)
        if task is None:
            out.append(f"Missing: {given(tasks, 'data', 'tasks.md')}: a ### {tid}: task")
    if git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{base}")[0] != 0:
        out.append(f"Missing: {given(repo)}: a git repository with the branch {base}")
    elif task is not None:
        for k in task["waits"]:
            if not merged(repo, base, n, k):
                out.append(f'Missing: {given(repo)} {base}: {k} merged in, a commit "M{n} {k}: …"; {k} is built first')
        if task["key"] != ("frame",) and git(repo, "cat-file", "-e", f"{base}:components.md")[0] != 0:
            out.append(f"Missing: {given(repo)} {base}: components.md, the frame tasks' map of each component to its "
                       f"paths")
    return out


# ---- the report -----------------------------------------------------------------------------------------------------
def parse_report(text):
    """report.md as this check reads it, and its form FAILs."""
    r = {"title": None, "tests": [], "none": False, "note": "", "questions": [], "heads": []}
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
                fails.append(f"form: text before `## Tests`: {l[:60]}")
        else:
            secs[head].append(l.rstrip())
    want = [h for h in SECTIONS if h in r["heads"]]
    if r["heads"] != want or "Tests" not in r["heads"] or "Built" not in r["heads"]:
        fails.append(f"form: the sections are {r['heads']}, not Tests, Note and Questions when there are any, and "
                     f"Built (finish.py writes it) in that order")
    rows = [l for l in secs.get("Tests", []) if l.strip()]
    if rows == ["none"]:
        r["none"] = True
    else:
        cur = None
        for l in rows:
            tm = TEST.match(l)
            if tm:
                cur = {"name": tm.group(1), "command": tm.group(2), "red": None, "green": None}
                r["tests"].append(cur)
                continue
            fm = re.match(r"^  (Red|Green): (\S.*)$", l)
            if cur is not None and fm and cur[fm.group(1).lower()] is None:
                cur[fm.group(1).lower()] = fm.group(2)
                continue
            fails.append(f"form: Tests: a line not ``- `<test>`: `<command>` ``, `  Red: <line>` or "
                         f"`  Green: <line>`: {l[:80]}")
        for x in r["tests"]:
            if x["red"] is None or x["green"] is None:
                fails.append(f"form: `{x['name']}` has no Red: or no Green: line")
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
        self.tmp = tempfile.mkdtemp(prefix="write-code-")
        self.path = os.path.join(self.tmp, "checkout")
        code, _ = git(self.repo, "worktree", "add", "--detach", "-q", self.path, self.rev)
        if code != 0:
            raise RuntimeError(f"can't check out {self.rev}")
        return self.path

    def __exit__(self, *exc):
        git(self.repo, "worktree", "remove", "--force", self.path)
        shutil.rmtree(self.tmp, ignore_errors=True)
        git(self.repo, "worktree", "prune")


def run(command, cwd):
    try:
        p = subprocess.run(["bash", "-c", command], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
        return p.returncode, ANSI.sub("", p.stdout + p.stderr).splitlines()
    except subprocess.TimeoutExpired:
        return 124, [f"timed out after {TIMEOUT}s"]


def says(line, name, word):
    return name in line and bool(word.search(line.replace(name, " ")))


def holds_test(text, name, path):
    if text is None:
        return False
    if path.endswith(".go"):
        return re.search(rf"\bfunc {re.escape(name)}\(", text) is not None
    return any(f"{q}{name}{q}" in text for q in ('"', "'", "`"))


# ---- the checks -----------------------------------------------------------------------------------------------------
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
    # pushed
    if head:
        why = pushed(repo, b, head, count)
        if why:
            fails.append(f"pushed: {why}: the task is never pushed; build-app pushes it")
    if r["questions"]:
        if count:
            fails.append(f"commit: {b} has {count} commit(s) past {base} while a question is asked: nothing is built "
                         f"on a question")
        return fails
    # branch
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
    frame = task["key"] == ("frame",)
    own = list(task["tests"])
    own_files = {t["tests"][x]["file"] for x in own if x in t["tests"]}
    other_files = {v["file"] for k, v in t["tests"].items() if k not in own} - own_files
    own_flows = [x for x in own if t["tests"].get(x, {}).get("level") == "flow"]
    taskfile = show(repo, head, "Taskfile.yml")
    pending = var(taskfile, "FLOWS_PENDING", "flows-pending.txt")
    web = var(taskfile, "WEB_DIR", "web")
    rows = numstat(repo, base_rev, head)
    changed = [p for _, _, p in rows]
    # tests
    named = [x["name"] for x in r["tests"]]
    for x in own:
        if x not in named:
            fails.append(f"tests: `{x}`, which {tid} names, isn't in the report")
    for x in dict.fromkeys(named):
        if named.count(x) > 1:
            fails.append(f"tests: `{x}` is in the report {named.count(x)} times")
        if x not in own:
            fails.append(f"tests: the report has `{x}`, which {tid} doesn't name")
    if own and r["none"]:
        fails.append(f"tests: the report says none; {tid} names {', '.join(f'`{x}`' for x in own)}")
    if not own and r["tests"]:
        fails.append(f"tests: {tid} names no test; the report has some")
    for x in own:
        f = t["tests"].get(x, {}).get("file")
        if f and not holds_test(show(repo, head, f), x, f):
            fails.append(f"tests: `{x}` isn't in `{f}` at the commit by that name")
    # red and green, each run again
    mine = [x for x in r["tests"] if x["name"] in own]
    for x in mine:
        if not says(x["red"] or "", x["name"], FAIL_WORD):
            fails.append(f"red: `{x['name']}`'s Red line doesn't show it failing: {(x['red'] or '')[:70]}")
        if frame:
            if (x["green"] or "") != "pending":
                fails.append(f"green: `{x['name']}` is a flow test a frame task writes red: its Green line is `pending`")
        elif not says(x["green"] or "", x["name"], PASS_WORD) or says(x["green"] or "", x["name"], FAIL_WORD):
            fails.append(f"green: `{x['name']}`'s Green line doesn't show it passing: {(x['green'] or '')[:70]}")
    if mine:
        try:
            with Checkout(repo, head if frame else base_rev) as co:
                if not frame:
                    for f in own_files:
                        body = show(repo, head, f)
                        if body is not None:
                            os.makedirs(os.path.dirname(os.path.join(co, f)) or co, exist_ok=True)
                            with open(os.path.join(co, f), "w", encoding="utf-8") as fh:
                                fh.write(body)
                for x in mine:
                    code, out = run(x["command"], co)
                    if code == 0 or not any(says(l, x["name"], FAIL_WORD) for l in out):
                        where = "the commit" if frame else f"{base} with the task's tests added"
                        fails.append(f"red: `{x['name']}`, run by its command on {where}, doesn't fail on its own "
                                     f"check (exit {code}): {(out[-1] if out else 'no output')[:80]}")
            if not frame:
                with Checkout(repo, head) as co:
                    for x in mine:
                        code, out = run(x["command"], co)
                        if code != 0 or not any(says(l, x["name"], PASS_WORD) for l in out) or \
                                any(says(l, x["name"], FAIL_WORD) for l in out):
                            fails.append(f"green: `{x['name']}`, run by its command on the commit, doesn't pass "
                                         f"(exit {code}): {(out[-1] if out else 'no output')[:80]}")
        except RuntimeError as e:
            fails.append(f"red: {e}")
    # others
    for p in changed:
        if p in other_files:
            whose = [k for k, v in t["tests"].items() if v["file"] == p]
            fails.append(f"others: `{p}` holds {', '.join(f'`{w}`' for w in whose[:2])}, another task's test: "
                         f"{tid} never changes it")
    if pending in changed:
        diff = git(repo, "diff", f"{base_rev}..{head}", "--", pending)[1].splitlines()
        added = [l[1:].strip() for l in diff if l.startswith("+") and not l.startswith("+++")]
        gone = [l[1:].strip() for l in diff if l.startswith("-") and not l.startswith("---")]
        if frame:
            for x in (a for a in added if a and a not in own_flows):
                fails.append(f"others: {tid} adds `{x}` to {pending}: a frame task names only the flow tests it "
                             f"writes red")
            for x in (g for g in gone if g):
                fails.append(f"others: {tid} takes `{x}` off {pending}: a frame task takes no line off")
        elif any(added):
            fails.append(f"others: {tid} adds a line to {pending}: only a frame task names a flow there")
    # scope
    if frame:
        had = show(repo, base_rev, "components.md")
        before, before_shared, _ = parse_components(had) if had is not None else ({}, [], [])
        text = show(repo, head, "components.md")
        comps, shared, cform = parse_components(text)
        ms = ct.milestone(read(os.path.join(plan, "data", "milestones.md")), n)
        named = set(re.findall(r"`([^`]+)`", task["fields"].get("Builds", "")))
        mine_c = [(svc, c) for svc, c in (ms or {}).get("added", []) if c in named]
        if text is None:
            if mine_c:
                fails.append(f"scope: {tid} writes no components.md, and its Builds names a component the milestone "
                             f"adds")
        else:
            fails += [f"scope: components.md: {f}" for f in cform]
        for svc, c in mine_c:
            if (svc, c) not in comps:
                fails.append(f"scope: components.md maps no `{c}` in `{svc}`, which {tid}'s Builds names")
        for key, paths in before.items():
            if comps.get(key) != paths:
                fails.append(f"scope: components.md changes or drops the line for `{key[1]}` in `{key[0]}`, which "
                             f"{base} maps: a frame task adds lines, never changes one")
        for p in before_shared:
            if p not in shared:
                fails.append(f"scope: components.md drops the shared path `{p}`, which {base} has")
        for key, paths in comps.items():
            for p in paths:
                if git(repo, "cat-file", "-e", f"{head}:{p.rstrip('/')}")[0] != 0:
                    fails.append(f"scope: components.md maps `{key[1]}` to `{p}`, which the commit doesn't hold")
        names = [l.strip() for l in (show(repo, head, pending) or "").splitlines()]
        for x in own_flows:
            if x not in names:
                fails.append(f"scope: {pending} doesn't name `{x}`, a flow test {tid} writes red")
        roots = list(shared)
        for c in mine_c:
            roots += comps.get(c, [])
        installs = show(repo, base_rev, "Taskfile.yml") is None  # the frame task that finds no standard installs it
        theirs = standard_files(web) | {".gitignore"} if installs else set()
        for p in changed:
            if not (under(p, roots) or p in own_files or p in theirs or p in (pending, "components.md")):
                fails.append(f"scope: {tid} changes `{p}`, outside the components its Builds names ("
                             + ", ".join(f"`{c[1]}`" for c in mine_c) + "), its tests, the shared paths and, for the "
                             "frame task that installs the standard, the standard's files")
    else:
        comps, shared, cform = parse_components(show(repo, base_rev, "components.md"))
        if cform:
            fails += [f"scope: components.md on {base}: {f}" for f in cform]
        k = task["key"]
        if k[0] == "part":
            mine_c = [(k[1], k[2])]
        else:
            _, _, ends = ct.tech(read(os.path.join(sys_folder, "data", "system.md")))
            mine_c = ends.get(k[1:], [])
        roots = list(shared)
        for c in mine_c:
            if c not in comps:
                fails.append(f"scope: components.md maps no `{c[1]}` in `{c[0]}`")
            roots += comps.get(c, [])
        for p in changed:
            if p == "components.md":
                fails.append(f"scope: {tid} changes components.md: only a frame task writes it")
            elif not (under(p, roots) or p in own_files or p == pending):
                fails.append(f"scope: {tid} changes `{p}`, outside its components ("
                             + ", ".join(f"`{c[1]}`" for c in mine_c) + "), its tests and the shared paths")
    # lines
    std = standard_files(web)
    lines = sum((a or 0) + (d or 0) for a, d, p in rows if p not in std)
    est = task["lines"]
    if lines > MAX_LINES:
        fails.append(f"lines: {lines} lines changed, tests included, past the {MAX_LINES} a pull request holds: cut "
                     f"the change, or the task is split in plan-tasks")
    if est and lines > 1.5 * est and not r["note"]:
        fails.append(f"lines: {lines} lines changed, past 1.5 times the estimate of about {est}, and no ## Note says "
                     f"why")
    # standard
    if taskfile is None or not re.search(r"^  validate:", taskfile, re.M) or not re.search(r"^  fast:", taskfile, re.M):
        fails.append("standard: no Taskfile.yml with `validate` and `fast` at the commit: the first frame task installs the "
                     "standard checks")
    if show(repo, head, "scripts/checks.sh") is None:
        fails.append("standard: no scripts/checks.sh at the commit")
    for f in ("Taskfile.yml", ".golangci.yml", ".github/workflows/checks.yml", f"{web}/eslint.config.js",
              f"{web}/vite.config.ts", f"{web}/vitest.config.ts"):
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
