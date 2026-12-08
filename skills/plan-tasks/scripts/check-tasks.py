#!/usr/bin/env python3
"""Check plan-tasks' output: data/tasks.md in the contract's form, the milestone cut into a skeleton first and then one
task per scenario or a few that share new code, each task writing the behavior tests that prove its scenarios, each
about 300 lines at most, waiting only on the tasks before it, touching only components the tech design has; nothing
resting on what no longer stands.

Usage: python3 check-tasks.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
       python3 check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
       python3 check-tasks.py --approved <folder>
  folder:              holds data/tasks.md, data/tasks.html and, when there are questions, data/decisions.md
  plan folder:         holds data/milestones.md, from plan-milestones, approved
  N:                   the milestone the tasks are for
  stories folder:      the stories, from write-stories (`<NN>-<action>.md` and decisions.md)
  system folder:       holds data/system.md and its APIs and data/decisions.md, from design-system
  requirements folder: holds data/requirements.md, from write-requirements
  round:               the approved design round, <design folder>/round-<k>/, holding stands.md; said.md beside it
  --inputs:            only whether the inputs are there and ready: one `Missing: <path>: <what>` line for each that
                       isn't, each path as given, or `Inputs: ready`; exits 1 while anything is missing
  --approved:          only whether the owner's approval stands for tasks.md as it is now, one line, exit 0 when it
                       does: `Approved: yes: the owner's "<her words>" in approved.md; tasks.md is as approved` or
                       `Approved: no: <why>`. It stands when data/approved.md holds a line
                       `- (<where>, <date>, owner) "<her words, as given>"` (she approves in her own words) and
                       data/approved-tasks.md is data/tasks.md byte for byte.

Fails, each FAIL line starting with its kind:
  - form:       tasks.md not in the contract's form: `# Tasks: <app>, Milestone <N>: <name>`; `## Tasks` (`### T<n>:
                skeleton` or `### T<n>: <NN>-<n>, …: <short name>` with `, part <k> of <m>` for a split task, each
                with `Builds:`, `Behavior tests:` (``- `<test>` in `<file>`: <NN>-<n> | skeleton`` and, in a split
                part before the last, `; red until T<n>`), `Components:` (``- `<component>` in `<service>` ``, …),
                `Lines: about <n>`, `Waits on:`); an optional `## Defaults taken` (`- <what>: <why>`); nothing else;
  - plan:       the plan not approved as it is now (check-milestones.py --approved), or no Milestone N in it;
  - stories:    the milestone's stories not ready: none of them, check-story.py or trace.py scenarios failing, or
                something open in their decisions.md;
  - system:     the tech design not ready: check-system.py failing, or a question open in its decisions.md;
  - tasks:      T1 not the skeleton, or a skeleton later; tasks not numbered T1, T2, … in order; a split task whose
                parts aren't `part 1 of m` … `part m of m` of one scenario list and name, in order;
  - scenarios:  a scenario of the milestone's stories whose behavior test passes in no task or in two; a test for a
                scenario no story holds; a task's heading naming scenarios its tests don't prove, or the skeleton's
                test proving a scenario;
  - tests:      a task with no behavior test; a test named twice outside a split (or with another file or scenario);
                a split part before the last that doesn't say `red until` the last part, or a task that isn't one
                saying it; the skeleton with a test that isn't `skeleton`;
  - lines:      an estimate not a whole number from 1 to 300;
  - waits:      a task waiting on a task that isn't one or isn't before it, T1 waiting on any, a task that doesn't
                build on T1 (waiting on it or on a task that does), a split part not waiting on the part before it;
  - components: a component not the tech design's in that service;
  - stands:     no stands.md in the round, or not in its form;
  - term:       a `## Ruled out` term, as a whole word or phrase whatever its case, in tasks.md or tasks.html's text
                (less the page's own lede and notes); no data/tasks.html;
  - decisions:  data/decisions.md holding a proposal.
Read with the chain's own scripts, never a copy: plan-milestones' check-milestones.py (approval) and plan_page.py
(the milestone), write-stories' check-story.py, design-system's check-system.py, design-app's check-design.py (what
stands), write-requirements' decisions.py and the chain's trace.py.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
CHECK_DESIGN = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
CHECK_SYSTEM = os.path.join(SKILLS, "design-system", "scripts", "check-system.py")
CHECK_MILESTONES = os.path.join(SKILLS, "plan-milestones", "scripts", "check-milestones.py")
PLAN_PAGE = os.path.join(SKILLS, "plan-milestones", "scripts", "plan_page.py")
CHECK_STORY = os.path.join(SKILLS, "write-stories", "scripts", "check-story.py")
DECISIONS_PY = os.path.join(SKILLS, "write-requirements", "scripts", "decisions.py")
TRACE_PY = os.path.join(SKILLS, "..", "scripts", "trace.py")

TITLE = re.compile(r"^# Tasks: (\S.*?), Milestone (\d+): (\S.*)$")
HEAD = re.compile(r"^### (T\d+): (?:(skeleton)|(\d+-\d+(?:, \d+-\d+)*): (\S.*?)(?:, part (\d+) of (\d+))?)$")
TEST_LINE = re.compile(r"^- `([^`]+)` in `([^`]+)`: (skeleton|\d+-\d+)(?:; red until (T\d+))?$")
COMP = re.compile(r"`([^`]+)` in `([^`]+)`")
COMPS = re.compile(r"^`[^`]+` in `[^`]+`(?:, `[^`]+` in `[^`]+`)*$")
SCEN = re.compile(r"^\d+-\d+$")
FIELDS = ("Builds", "Behavior tests", "Components", "Lines", "Waits on")
MAX_LINES = 300
OWNER_LINE = re.compile(r'^- \((.+), owner\) "(.+)"\s*$')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sections(text):
    out, head, cur = [], None, []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((head, cur))
            head, cur = line[3:].strip(), []
        else:
            cur.append(line)
    out.append((head, cur))
    return out


def ids(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def tid(s):
    return int(s[1:]) if s[1:].isdigit() else 0


def parse(text):
    """tasks.md as this check reads it, and its form FAILs. A task: id, head, skeleton (bool), scenarios (the
    heading's ids), name, part ((k, m) or None), fields, behavior (each test line: name, file, for, until), tests (the
    names, in order), comps ([(service, component)]), lines, waits."""
    fails = []
    t = {"app": None, "n": None, "name": None, "tests": {}, "tasks": [], "defaults": []}
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    m = TITLE.match(first.rstrip())
    if m:
        t["app"], t["n"], t["name"] = m.group(1), int(m.group(2)), m.group(3).strip()
    else:
        fails.append("form: the first line isn't `# Tasks: <app>, Milestone <N>: <the milestone's name>`")
    for l in lines:
        if re.match(r"^#{1,6} ", l) and not l.startswith(("## ", "### ")) and l.rstrip() != first.rstrip():
            fails.append(f"form: a heading the form doesn't have: {l[:60]}")
    secs = sections(text)
    if any(l.strip() for l in secs[0][1] if l.rstrip() != first.rstrip()):
        fails.append("form: text before `## Tasks`")
    heads = [h for h, _ in secs[1:]]
    want = ["Tasks"] + (["Defaults taken"] if "Defaults taken" in heads else [])
    if heads != want:
        fails.append(f"form: the sections are {heads}, not Tasks and, when there are any, Defaults taken")
    for head, body in secs[1:]:
        rows = [l.rstrip() for l in body if l.strip()]
        if head == "Tasks":
            cur = None
            for l in rows:
                if l.startswith("### "):
                    hm = HEAD.match(l)
                    if not hm:
                        fails.append(f"form: Tasks: a heading not `### T<n>: skeleton` or `### T<n>: <NN>-<n>, …: "
                                     f"<short name>` (with `, part <k> of <m>` when split): {l[:90]}")
                        cur = None
                        continue
                    part = (int(hm.group(5)), int(hm.group(6))) if hm.group(5) else None
                    cur = {"id": hm.group(1), "head": l[4:].split(": ", 1)[1], "skeleton": hm.group(2) is not None,
                           "scenarios": ids(hm.group(3) or ""), "name": hm.group(4) or "skeleton", "part": part,
                           "fields": {}, "behavior": []}
                    t["tasks"].append(cur)
                    continue
                if cur is not None and l == "Behavior tests:" and "Behavior tests" not in cur["fields"]:
                    cur["fields"]["Behavior tests"] = ""
                    continue
                if cur is not None and l.startswith("- ") and list(cur["fields"])[-1:] == ["Behavior tests"]:
                    tm = TEST_LINE.match(l)
                    if not tm:
                        fails.append(f"form: {cur['id']}'s Behavior tests: a line not ``- `<test>` in `<file>`: "
                                     f"<NN>-<n> | skeleton`` (``; red until T<n>`` in a split part before the "
                                     f"last): {l[:90]}")
                        continue
                    cur["behavior"].append({"name": tm.group(1), "file": tm.group(2), "for": tm.group(3),
                                            "until": tm.group(4)})
                    continue
                f = re.match(r"^(Builds|Components|Lines|Waits on): (\S.*)$", l)
                if cur is None or not f or f.group(1) in cur["fields"]:
                    fails.append(f"form: Tasks: a line the form doesn't have: {l[:90]}")
                    continue
                cur["fields"][f.group(1)] = f.group(2).strip()
            for task in t["tasks"]:
                got = list(task["fields"])
                if got != list(FIELDS):
                    fails.append(f"form: {task['id']}'s lines are {got}, not {', '.join(FIELDS)} in that order")
                if "Behavior tests" in task["fields"] and not task["behavior"]:
                    fails.append(f"tests: {task['id']} has no behavior test: each task writes at least one")
                task["tests"] = [b["name"] for b in task["behavior"]]
                for b in task["behavior"]:
                    t["tests"].setdefault(b["name"], {"file": b["file"], "for": b["for"]})
                comps = task["fields"].get("Components", "")
                task["comps"] = [(s, c) for c, s in COMP.findall(comps)]
                if "Components" in task["fields"] and not COMPS.match(comps):
                    fails.append(f"form: {task['id']}'s Components: not `<component>` in `<service>`, … : "
                                 f"{comps[:60]}")
                ln = task["fields"].get("Lines", "")
                lm = re.fullmatch(r"about (\d+)", ln)
                task["lines"] = int(lm.group(1)) if lm else None
                if "Lines" in task["fields"] and not lm:
                    fails.append(f"lines: {task['id']}'s Lines: not `about <n>`: {ln[:40]}")
                v = task["fields"].get("Waits on", "nothing")
                task["waits"] = [] if v == "nothing" else ids(v)
                if v != "nothing" and not re.fullmatch(r"T\d+(?:, T\d+)*", v):
                    fails.append(f"form: {task['id']}'s Waits on: not `T<n>, T<n>` or `nothing`")
                    task["waits"] = re.findall(r"T\d+", v)
            if not t["tasks"]:
                fails.append("form: Tasks has no task")
        elif head == "Defaults taken":
            for l in rows:
                if not re.fullmatch(r"- [^:]+?: \S.*", l):
                    fails.append(f"form: Defaults taken: a line not `- <what was picked>: <why>`: {l[:80]}")
                else:
                    t["defaults"].append(l[2:])
    return t, fails


# ---- the inputs -----------------------------------------------------------------------------------------------------
def given(folder, *rest):
    """A path inside a folder, the folder written as the caller gave it."""
    return "/".join([folder.rstrip("/") or "/"] + list(rest))


def story_paths(stories, ms_text, n):
    cs = load("check_story", CHECK_STORY)
    return [os.path.join(stories, name) for name, _, _ in cs.milestone_stories(stories, ms_text, n)]


def approval(folder):
    """Whether the owner's approval stands for tasks.md as it is now: (True|False, the line to print). It stands when
    data/approved.md holds a line `- (<where>, <date>, owner) "<her words>"` (the last such line counts) and
    data/approved-tasks.md is tasks.md byte for byte."""
    data = os.path.join(folder, "data")
    try:
        lines = read(os.path.join(data, "approved.md")).splitlines()
    except OSError:
        return False, "Approved: no: no data/approved.md"
    said = [m.group(2) for m in map(OWNER_LINE.match, lines) if m]
    if not said:
        return False, 'Approved: no: no `- (<where>, <date>, owner) "<her words>"` line in data/approved.md'
    try:
        then = read(os.path.join(data, "approved-tasks.md"))
    except OSError:
        return False, "Approved: no: no data/approved-tasks.md, tasks.md as the owner approved it"
    try:
        now = read(os.path.join(data, "tasks.md"))
    except OSError:
        return False, "Approved: no: no data/tasks.md"
    if then != now:
        return False, ("Approved: no: tasks.md isn't approved-tasks.md, as the owner approved it; the owner approves "
                       "the tasks again")
    return True, f'Approved: yes: the owner\'s "{said[-1]}" in approved.md; tasks.md is as approved'


def opened(path):
    """The open proposals and questions of a decisions.md; [] when it isn't there."""
    try:
        d = load("decisions", DECISIONS_PY).parse(read(path))
    except OSError:
        return []
    return [i["id"] for i in d["proposals"] + d["questions"] if i.get("Status", "open") == "open"]


def inputs(plan, n, stories, sys_folder, req_folder, rnd):
    """The `Missing:` lines, each path as given: (kind of check each belongs to, line)."""
    out = []
    req = os.path.join(req_folder, "data", "requirements.md")
    if not os.path.isfile(req):
        out.append(("stories", f"Missing: {given(req_folder, 'data', 'requirements.md')}: the requirements, from "
                               f"write-requirements"))
    if not os.path.isfile(os.path.join(rnd, "stands.md")):
        out.append(("stands", f"Missing: {given(rnd, 'stands.md')}: what stands (Wants, Ruled out, Replaced), from "
                              f"design-app"))
    ms_path = os.path.join(plan, "data", "milestones.md")
    ms_text = None
    if not os.path.isfile(ms_path):
        out.append(("plan", f"Missing: {given(plan, 'data', 'milestones.md')}: the plan, from plan-milestones"))
    else:
        ms_text = read(ms_path)
        ok, line = load("check_milestones", CHECK_MILESTONES).approval(plan)
        if not ok:
            out.append(("plan", f"Missing: {given(plan, 'data', 'approved.md')}: Approved: yes from "
                                f"check-milestones.py --approved; it prints {line}; the owner approves the plan first"))
        if not any(m["n"] == n for m in load("plan_page", PLAN_PAGE).parse(ms_text)["milestones"]):
            out.append(("plan", f"Missing: {given(plan, 'data', 'milestones.md')}: a ## Milestone {n}: section"))
            ms_text = None
    if not os.path.isdir(stories):
        out.append(("stories", f"Missing: {given(stories)}/: milestone {n}'s stories, from write-stories"))
    elif ms_text is not None and os.path.isfile(req) and os.path.isfile(os.path.join(rnd, "stands.md")):
        why = None
        if not story_paths(stories, ms_text, n):
            why = f"none is milestone {n}'s"
        else:
            got = load("check_story", CHECK_STORY).check(stories, plan, n, req_folder, rnd)
            if got:
                why = f"check-story.py prints FAILS: {len(got)}"
            else:
                tr, gaps = load("trace", TRACE_PY), []
                tr.stage_scenarios(read(req), [stories], ms_text, n, lambda s, m: gaps.append(m))
                if gaps:
                    why = f"trace.py scenarios prints GAPS: {len(gaps)}"
        if why:
            out.append(("stories", f"Missing: {given(stories)}/: milestone {n}'s stories, passing check-story.py and "
                                   f"trace.py scenarios; {why}"))
    if os.path.isdir(stories):
        open_ = opened(os.path.join(stories, "decisions.md"))
        if open_:
            out.append(("stories", f"Missing: {given(stories, 'decisions.md')}: nothing open; open: "
                                   f"{', '.join(open_)}"))
    if not os.path.isfile(os.path.join(sys_folder, "data", "system.md")):
        out.append(("system", f"Missing: {given(sys_folder, 'data', 'system.md')}: the tech design, from "
                              f"design-system"))
    else:
        if os.path.isfile(req) and os.path.isfile(os.path.join(rnd, "stands.md")):
            got = load("check_system", CHECK_SYSTEM).check(sys_folder, rnd, req_folder)
            if got:
                out.append(("system", f"Missing: {given(sys_folder, 'data', 'system.md')}: check-system.py passing; "
                                      f"it prints FAILS: {len(got)}"))
        open_ = opened(os.path.join(sys_folder, "data", "decisions.md"))
        if open_:
            out.append(("system", f"Missing: {given(sys_folder, 'data', 'decisions.md')}: nothing open; open: "
                                  f"{', '.join(open_)}"))
    return out


def milestone_name(ms_text, n):
    """The milestone's name, as plan-milestones' plan_page.py reads it; None when there is no such milestone."""
    for m in load("plan_page", PLAN_PAGE).parse(ms_text)["milestones"]:
        if m["n"] == n:
            return m["name"]
    return None


def components(sys_text):
    """The tech design's components, {(service, name)}."""
    s, _ = load("check_system", CHECK_SYSTEM).parse(sys_text)
    return {(lv["service"], c["name"]) for lv in s["levels"] for c in lv["components"]}


# ---- the checks -----------------------------------------------------------------------------------------------------
def groups(t):
    """The split tasks, {(scenarios, name): [tasks with a part]}, each in file order."""
    out = {}
    for x in t["tasks"]:
        if x["part"]:
            out.setdefault((tuple(x["scenarios"]), x["name"]), []).append(x)
    return out


def check_tasks(t):
    fails = []
    ids_ = [x["id"] for x in t["tasks"]]
    if ids_ != [f"T{i}" for i in range(1, len(ids_) + 1)]:
        fails.append(f"tasks: the tasks are {', '.join(ids_)}, not T1, T2, … in order")
    if t["tasks"] and not t["tasks"][0]["skeleton"]:
        fails.append("tasks: T1 isn't the skeleton")
    for x in t["tasks"][1:]:
        if x["skeleton"]:
            fails.append(f"tasks: {x['id']} is a skeleton: only T1 is, the app installing and starting")
    for (sc, name), parts in groups(t).items():
        got = [p["part"] for p in parts]
        if got != [(k, len(parts)) for k in range(1, len(parts) + 1)]:
            fails.append(f"tasks: the parts of `{name}` are " + ", ".join(f"{p['id']} part {p['part'][0]} of "
                                                                          f"{p['part'][1]}" for p in parts)
                         + f": a split task is part 1 of {len(parts)} … part {len(parts)} of {len(parts)}, in order")
    return fails


def check_scenarios(t, scen):
    """Each scenario of the stories passes in exactly one task: the task with its test unmarked `red until`."""
    fails, passing = [], {}
    for x in t["tasks"]:
        for b in x["behavior"]:
            if b["for"] != "skeleton" and not b["until"]:
                passing.setdefault(b["for"], [])
                if x["id"] not in passing[b["for"]]:
                    passing[b["for"]].append(x["id"])
        proved = {b["for"] for b in x["behavior"]} - {"skeleton"}
        if x["skeleton"]:
            if proved:
                fails.append(f"scenarios: {x['id']}, the skeleton, has a test for {', '.join(sorted(proved))}: it "
                             f"proves the app opens, no scenario")
        elif set(x["scenarios"]) != proved:
            fails.append(f"scenarios: {x['id']}'s heading names {', '.join(x['scenarios'])} but its tests prove "
                         f"{', '.join(sorted(proved)) or 'none'}")
    for label in sorted(scen, key=lambda s: tuple(int(p) for p in s.split("-"))):
        got = passing.get(label, [])
        if not got:
            fails.append(f"scenarios: {label} passes in no task: a task writes its behavior test")
        elif len(got) > 1:
            fails.append(f"scenarios: {label} passes in {', '.join(got)}: each scenario is in exactly one task")
    for label in passing:
        if label not in scen:
            fails.append(f"scenarios: {', '.join(passing[label])} has a test for {label}, which no story of the "
                         f"milestone holds")
    return fails


def check_tests(t):
    fails, seen = [], {}
    split = groups(t)
    last = {key: parts[-1]["id"] for key, parts in split.items()}
    for x in t["tasks"]:
        key = (tuple(x["scenarios"]), x["name"]) if x["part"] else None
        for b in x["behavior"]:
            if x["skeleton"] and b["for"] != "skeleton":
                fails.append(f"tests: `{b['name']}` in the skeleton proves {b['for']}: the skeleton's test is for "
                             f"`skeleton`")
            if not x["skeleton"] and b["for"] == "skeleton":
                fails.append(f"tests: `{b['name']}` in {x['id']} is for `skeleton`: only T1's is")
            if b["until"]:
                if key is None or x["part"][0] == x["part"][1]:
                    fails.append(f"tests: {x['id']}'s `{b['name']}` is red until {b['until']}, but {x['id']} isn't a "
                                 f"split part before the last")
                elif b["until"] != last[key]:
                    fails.append(f"tests: {x['id']}'s `{b['name']}` is red until {b['until']}, not until "
                                 f"{last[key]}, the last part")
            elif key is not None and x["part"][0] < x["part"][1]:
                fails.append(f"tests: {x['id']}, part {x['part'][0]} of {x['part'][1]}, doesn't say its "
                             f"`{b['name']}` is red until {last[key]}, the part where it passes")
            before = seen.get(b["name"])
            if before is None:
                seen[b["name"]] = (x, b)
            else:
                px, pb = before
                same = key is not None and px["part"] and (tuple(px["scenarios"]), px["name"]) == key
                if not same:
                    fails.append(f"tests: `{b['name']}` is named in {px['id']} and {x['id']}: only the parts of a "
                                 f"split task name one test twice")
                elif (pb["file"], pb["for"]) != (b["file"], b["for"]):
                    fails.append(f"tests: `{b['name']}` in {x['id']} has another file or scenario than in "
                                 f"{px['id']}")
        names = [b["name"] for b in x["behavior"]]
        for name in dict.fromkeys(names):
            if names.count(name) > 1:
                fails.append(f"tests: `{name}` is named twice in {x['id']}")
    for key, parts in split.items():
        a, z = parts[0], parts[-1]
        if {b["name"] for b in a["behavior"]} != {b["name"] for b in z["behavior"]}:
            fails.append(f"tests: the first part {a['id']} and the last part {z['id']} of `{key[1]}` name different "
                         f"behavior tests")
    return fails


def check_lines(t):
    return [f"lines: {x['id']} is about {x['lines']} lines: each task is about {MAX_LINES} at most, tests included"
            for x in t["tasks"] if x["lines"] is not None and not 1 <= x["lines"] <= MAX_LINES]


def reach(t):
    """{task: the tasks it waits on, directly or not}; tasks that wait on a task not there or not before it are
    left out of the walk."""
    known = {x["id"] for x in t["tasks"]}
    before = {}
    for x in t["tasks"]:
        got = set()
        for w in x["waits"]:
            if w in known and tid(w) < tid(x["id"]):
                got |= {w} | before.get(w, set())
        before[x["id"]] = got
    return before


def check_waits(t):
    fails = []
    known = {x["id"] for x in t["tasks"]}
    before = reach(t)
    for x in t["tasks"]:
        loose = [w for w in x["waits"] if w not in known]
        if loose:
            fails.append(f"waits: {x['id']} waits on {', '.join(loose)}, which is no task")
        late = [w for w in x["waits"] if w in known and tid(w) >= tid(x["id"])]
        if late:
            fails.append(f"waits: {x['id']} waits on {', '.join(late)}: a task waits only on the tasks before it")
        if x["id"] == "T1" and x["waits"]:
            fails.append("waits: T1, the skeleton, waits on nothing")
        elif x["id"] != "T1" and "T1" not in before.get(x["id"], set()) and t["tasks"]:
            fails.append(f"waits: {x['id']} doesn't build on T1: it waits on T1, or on a task that does")
    for parts in groups(t).values():
        for a, b in zip(parts, parts[1:]):
            if a["id"] not in b["waits"]:
                fails.append(f"waits: {b['id']}, part {b['part'][0]} of {b['part'][1]}, doesn't wait on {a['id']}, "
                             f"the part before it")
    return fails


def check_components(t, comps):
    fails = []
    for x in t["tasks"]:
        for svc, c in x["comps"]:
            if (svc, c) not in comps:
                homes = sorted(s for s, n in comps if n == c)
                fails.append(f"components: {x['id']} names `{c}` in `{svc}`: the tech design has no such component"
                             + (f"; `{c}` sits in `{homes[0]}`" if homes else ""))
    return fails


def page_text(page, cd):
    """tasks.html's text, less its own fixed lede and section notes (the skill's words, not the app's)."""
    page = re.sub(r'<p class="(?:lede|sub)">.*?</p>', "", page, flags=re.S)
    return cd.visible(page)


def check_stands(texts, rnd, cd):
    p = os.path.join(rnd, "stands.md")
    if not os.path.isfile(p):
        return [f"stands: no stands.md in {rnd}: what stands, from design-app"]
    st = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", st.lstrip().splitlines()[0] if st.strip() else "")
    secs, form = cd.parse_stands(st, head.group(1) if head else "<app>")
    if form:
        return [f"stands: {f}" for f in form]
    terms, fails = cd.ruled_terms(secs), []
    for name, text in texts:
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            found = cd.terms_in(cd.norm(line), terms)
            if found:
                fails.append(f"term: {name}" + (f" line {n}" if name == "tasks.md" else "")
                             + f" uses a Ruled out term: {', '.join(found)}")
    return fails


def check(folder, plan, n, stories, sys_folder, req_folder, rnd):
    data = os.path.join(folder, "data")
    fails = [f"{kind}: {line[len('Missing: '):]}" for kind, line in inputs(plan, n, stories, sys_folder, req_folder,
                                                                             rnd) if kind != "stands"]
    try:
        text = read(os.path.join(data, "tasks.md"))
    except OSError:
        return fails + ["form: no data/tasks.md"]
    t, form = parse(text)
    fails += form
    if t["n"] is not None and t["n"] != n:
        fails.append(f"form: the title names Milestone {t['n']}, not {n}")
    cd = load("check_design", CHECK_DESIGN)
    ms_text, name = None, None
    try:
        ms_text = read(os.path.join(plan, "data", "milestones.md"))
        name = milestone_name(ms_text, n)
    except OSError:
        pass
    fails += check_tasks(t)
    fails += check_tests(t)
    fails += check_lines(t)
    fails += check_waits(t)
    if name is not None:
        if t["name"] is not None and t["name"] != name:
            fails.append(f"form: the title names the milestone `{t['name']}`, not `{name}`")
        paths = story_paths(stories, ms_text, n) if os.path.isdir(stories) else []
        scen = {label for label, _ in load("trace", TRACE_PY).parse_stories(paths, lambda m: None).values()} \
            if paths else set()
        fails += check_scenarios(t, scen)
    try:
        fails += check_components(t, components(read(os.path.join(sys_folder, "data", "system.md"))))
    except OSError:
        pass
    try:
        page = page_text(read(os.path.join(data, "tasks.html")), cd)
    except OSError:
        page = None
        fails.append("term: no data/tasks.html: tasks_page.py builds it from tasks.md")
    fails += check_stands([("tasks.md", text), ("tasks.html's text", page)], rnd, cd)
    try:
        d = load("decisions", DECISIONS_PY).parse(read(os.path.join(data, "decisions.md")))
        for p in d["proposals"]:
            fails.append(f"decisions: decisions.md holds proposal {p['id']}: only the hard-to-undo choices nothing "
                         f"settles go to the owner, as questions")
    except OSError:
        pass
    return fails


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--approved"]:
        if len(a) != 2:
            print(__doc__)
            sys.exit(2)
        ok, line = approval(a[1])
        print(line)
        sys.exit(0 if ok else 1)
    if a[:1] == ["--inputs"]:
        if len(a) != 7 or not a[2].isdigit():
            print(__doc__)
            sys.exit(2)
        lines = [l for _, l in inputs(a[1], int(a[2]), a[3], a[4], a[5], a[6].rstrip("/") or "/")]
        print("\n".join(lines) if lines else "Inputs: ready")
        sys.exit(1 if lines else 0)
    if len(a) != 7 or not a[2].isdigit():
        print(__doc__)
        sys.exit(2)
    fails = check(a[0], a[1], int(a[2]), a[3], a[4], a[5], a[6].rstrip("/") or "/")
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
