#!/usr/bin/env python3
"""Check plan-tasks' output: data/tasks.md in the contract's form, every scenario of the milestone's stories proved by
one test at a level that fits, and the milestone cut into frame tasks (each listing its parts, each with its own
estimate), one task per component and one per arrow, each waiting only on what it joins; the task graph drawn; nothing resting on what no longer stands.

Usage: python3 check-tasks.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
       python3 check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
       python3 check-tasks.py --approved <folder>
  folder:              holds data/tasks.md, data/tasks.svg, data/tasks.html and, when there are questions,
                       data/decisions.md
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
  - form:      tasks.md not in the contract's form: `# Tasks: <app>, Milestone <N>: <name>`; `## Scenario → test`
               (``- `<NN>-<n>` <part|attach|flow> `<test>`: <where>``); `## Tests` (blocks `Part:`, `Attach:`,
               `Flow:`, in that order, each ``- `<test>` in `<file>`: <where>; <what it is for>``); `## Tasks`
               (`### T<n>: frame | part `<c>` in `<s>` | attach (<m>) `<a>` -> `<b>``, each with `Builds:`, `Tests:`,
               `Lines: about <n>`, `Waits on:`, `Runs beside:`; a frame task also `Parts:` after `Tests:`, each
               line ``- <what it builds>: about <n>``); an optional `## Defaults taken` (`- <what>: <why>`);
               nothing else;
  - plan:      the plan not approved as it is now (check-milestones.py --approved), or no Milestone N in it;
  - stories:   the milestone's stories not ready: none of them, check-story.py or trace.py scenarios failing, or
               something open in their decisions.md;
  - system:    the tech design not ready: check-system.py failing, or a question open in its decisions.md;
  - map:       a scenario of the milestone's stories mapped no time or twice, or one no story holds (trace.py tests);
               a map line whose test, level or place isn't the Tests list's, or whose test isn't for that scenario; a
               test for a scenario the map gives another;
  - level:     a test at a place its level doesn't fit: a part test not at one of the milestone's components, an
               attach test not at one of its arrows, a flow test not at one of its flows; `what crosses` or
               `how it fails` on a test that isn't an attach test; a test for nothing; a test named twice;
  - names:     a component not the tech design's in that service, an arrow not the tech design's by its number or
               letter and its ends;
  - tasks:     T1 not a frame task, a frame task after a part or attach task, tasks not numbered T1, T2, … in order; a
               frame task with no Parts; a component or arrow the milestone adds or changes with no task, or with two;
               a task for one it doesn't; the frame tasks' Builds not naming each component the milestone adds, in
               backticks;
  - tests:     a test written by no task, by two, or by a task its level and place don't give (a flow test by a
               frame task, a part test by its component's task, an attach test by its arrow's task); a task naming a
               test the list lacks; an attach task with no `what crosses` or no `how it fails` test;
  - waits:     a frame task waiting on anything but a frame task before it; a part task waiting on anything but every
               frame task; an attach task waiting on anything but every frame task and the part tasks of the
               components at its ends, or not on each of them; a task id that isn't one; a cycle;
  - beside:    a `Runs beside:` not exactly the tasks neither ordered before nor after it;
  - lines:     an estimate not a whole number from 1 to 300; a frame task's Lines not the sum of its parts;
  - graph:     no data/tasks.svg, or not SVG, or Mermaid; a task with no box (`<text class="box">T<n></text>`), a box
               that is no task; a wait not implied through another that isn't drawn (`data-wait="T<a> T<b>"`), a drawn
               wait that isn't one;
  - stands:    no stands.md in the round, or not in its form;
  - term:      a `## Ruled out` term, as a whole word or phrase whatever its case, in tasks.md, tasks.svg's text or
               tasks.html's text (less the page's own lede and notes); no data/tasks.html;
  - decisions: data/decisions.md holding a proposal.
Read with the chain's own scripts, never a copy: plan-milestones' check-milestones.py (approval) and plan_page.py
(the milestone's flows, parts and arrows), write-stories' check-story.py, design-system's check-system.py,
design-app's check-design.py (what stands), write-requirements' decisions.py and the chain's trace.py.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import html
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

LEVELS = ("part", "attach", "flow")
BLOCKS = {"Part:": "part", "Attach:": "attach", "Flow:": "flow"}
TITLE = re.compile(r"^# Tasks: (\S.*?), Milestone (\d+): (\S.*)$")
MAP_LINE = re.compile(r"^- `(\d+)-(\d+)` (part|attach|flow) `([^`]+)`: (\S.*)$")
TEST_LINE = re.compile(r"^- `([^`]+)` in `([^`]+)`: (\S.*?); (\S.*)$")
PART = re.compile(r"^`([^`]+)` in `([^`]+)`$")
ARROW = re.compile(r"^\((\d+|[a-z]{1,2})\) `([^`]+)` -> `([^`]+)`$")
FLOW = re.compile(r"^`([^`]+)`$")
HEAD = re.compile(r"^### (T\d+): (frame|part (`[^`]+` in `[^`]+`)|attach (\((?:\d+|[a-z]{1,2})\) `[^`]+` -> `[^`]+`))$")
FIELDS = ("Builds", "Tests", "Lines", "Waits on", "Runs beside")
FRAME_FIELDS = ("Builds", "Tests", "Parts", "Lines", "Waits on", "Runs beside")
PART_LINE = re.compile(r"^- (\S.*): about (\d+)$")
SCEN = re.compile(r"^(\d+)-(\d+)$")
ARROW_FOR = ("what crosses", "how it fails")
MAX_LINES = 300
BOX = re.compile(r"<text\b([^>]*)>(.*?)</text>", re.S)
WAIT = re.compile(r"""\bdata-wait\s*=\s*["']\s*(T\d+)\s+(T\d+)\s*["']""")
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


def place(level, where):
    """A test's place as a key: ("part", service, component), ("attach", mark, from, to), ("flow", name); None when
    `where` isn't in its level's form."""
    if level == "part":
        m = PART.match(where)
        return ("part", m.group(2), m.group(1)) if m else None
    if level == "attach":
        m = ARROW.match(where)
        return ("attach", m.group(1), m.group(2), m.group(3)) if m else None
    m = FLOW.match(where)
    return ("flow", m.group(1)) if m else None


def show(key):
    if key[0] == "part":
        return f"`{key[2]}` in `{key[1]}`"
    if key[0] == "attach":
        return f"({key[1]}) `{key[2]}` -> `{key[3]}`"
    return f"`{key[1]}`"


def task_key(head):
    """A task heading's kind and place: ("frame",), or a place key as `place` gives it."""
    m = HEAD.match(head)
    if not m:
        return None
    if m.group(2) == "frame":
        return ("frame",)
    return place("part", m.group(3)) if m.group(3) else place("attach", m.group(4))


def ids(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def parse(text):
    """tasks.md as this check reads it, and its form FAILs."""
    fails = []
    t = {"app": None, "n": None, "name": None, "map": [], "tests": {}, "order": [], "tasks": [], "defaults": []}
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
        fails.append("form: text before `## Scenario → test`")
    heads = [h for h, _ in secs[1:]]
    want = ["Scenario → test", "Tests", "Tasks"] + (["Defaults taken"] if "Defaults taken" in heads else [])
    if heads != want:
        fails.append(f"form: the sections are {heads}, not Scenario → test, Tests, Tasks and, when there are any, "
                     f"Defaults taken")
    for head, body in secs[1:]:
        rows = [l.rstrip() for l in body if l.strip()]
        if head == "Scenario → test":
            for l in rows:
                mm = MAP_LINE.match(l)
                key = place(mm.group(3), mm.group(5)) if mm else None
                if not mm or not key:
                    fails.append(f"form: Scenario → test: a line not ``- `<NN>-<n>` <part|attach|flow> `<test>`: "
                                 f"<where>`` with its level's place: {l[:90]}")
                    continue
                t["map"].append({"id": f"{mm.group(1)}-{mm.group(2)}", "level": mm.group(3), "test": mm.group(4),
                                 "key": key})
        elif head == "Tests":
            level, seen = None, []
            for l in rows:
                if l in BLOCKS:
                    level = BLOCKS[l]
                    if level in seen:
                        fails.append(f"form: Tests has two `{l}` blocks")
                    seen.append(level)
                    continue
                tm = TEST_LINE.match(l)
                key = place(level, tm.group(3)) if tm and level else None
                if not tm or not key:
                    fails.append(f"form: Tests: a line not ``- `<test>` in `<file>`: <where>; <what it is for>`` "
                                 f"under `Part:`, `Attach:` or `Flow:`, with its level's place: {l[:90]}")
                    continue
                name = tm.group(1)
                if name in t["tests"]:
                    fails.append(f"level: the test `{name}` is named twice")
                    continue
                t["tests"][name] = {"level": level, "file": tm.group(2), "key": key, "for": ids(tm.group(4))}
                t["order"].append(name)
            if seen != sorted(seen, key=LEVELS.index):
                fails.append(f"form: Tests' blocks are {seen}, not Part, Attach, Flow in that order")
        elif head == "Tasks":
            cur = None
            for l in rows:
                if l.startswith("### "):
                    key = task_key(l)
                    if key is None:
                        fails.append(f"form: Tasks: a heading not `### T<n>: frame`, `### T<n>: part `<component>` in "
                                     f"`<service>`` or `### T<n>: attach (<mark>) `<from>` -> `<to>``: {l[:90]}")
                        cur = None
                        continue
                    cur = {"id": l[4:].split(":", 1)[0], "key": key, "head": l[4:].split(": ", 1)[1], "fields": {},
                           "parts": []}
                    t["tasks"].append(cur)
                    continue
                if cur is not None and l == "Parts:" and "Parts" not in cur["fields"]:
                    cur["fields"]["Parts"] = ""
                    continue
                if cur is not None and l.startswith("- ") and list(cur["fields"])[-1:] == ["Parts"]:
                    pm = PART_LINE.match(l)
                    if not pm:
                        fails.append(f"form: {cur['id']}'s Parts: a line not `- <what it builds>: about <n>`: {l[:90]}")
                        continue
                    cur["parts"].append({"what": pm.group(1), "lines": int(pm.group(2))})
                    continue
                f = re.match(r"^(Builds|Tests|Lines|Waits on|Runs beside): (\S.*)$", l)
                if cur is None or not f or f.group(1) in cur["fields"]:
                    fails.append(f"form: Tasks: a line the form doesn't have: {l[:90]}")
                    continue
                cur["fields"][f.group(1)] = f.group(2).strip()
            for task in t["tasks"]:
                got = list(task["fields"])
                frame = task["key"] == ("frame",)
                if got != list(FIELDS) and not (frame and got == list(FRAME_FIELDS)):
                    want = FRAME_FIELDS if frame else FIELDS
                    fails.append(f"form: {task['id']}'s lines are {got}, not {', '.join(want)} in that order")
                tests = task["fields"].get("Tests", "none")
                task["tests"] = [] if tests == "none" else re.findall(r"`([^`]+)`", tests)
                if tests != "none" and not re.fullmatch(r"`[^`]+`(?:, `[^`]+`)*", tests):
                    fails.append(f"form: {task['id']}'s Tests: not ``- `<test>`, `<test>` `` or `none`")
                ln = task["fields"].get("Lines", "")
                lm = re.fullmatch(r"about (\d+)", ln)
                task["lines"] = int(lm.group(1)) if lm else None
                if "Lines" in task["fields"] and not lm:
                    fails.append(f"lines: {task['id']}'s Lines: not `about <n>`: {ln[:40]}")
                for k, name in (("Waits on", "waits"), ("Runs beside", "beside")):
                    v = task["fields"].get(k, "nothing")
                    task[name] = [] if v == "nothing" else ids(v)
                    if v != "nothing" and not re.fullmatch(r"T\d+(?:, T\d+)*", v):
                        fails.append(f"form: {task['id']}'s {k}: not `T<n>, T<n>` or `nothing`")
                        task[name] = re.findall(r"T\d+", v)
            if not t["tasks"]:
                fails.append("form: Tasks has no task")
        elif head == "Defaults taken":
            for l in rows:
                if not re.fullmatch(r"- [^:]+?: \S.*", l):
                    fails.append(f"form: Defaults taken: a line not `- <what was picked>: <why>`: {l[:80]}")
                else:
                    t["defaults"].append(l[2:])
    if not t["map"]:
        fails.append("form: Scenario → test has no line")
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
    """The `Missing:` lines, each path as given: (lines, the kind of check each belongs to)."""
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


# ---- the milestone and the tech design --------------------------------------------------------------------------
def milestone(ms_text, n):
    """The milestone's flows, components and arrows, as plan-milestones' plan_page.py reads them."""
    for m in load("plan_page", PLAN_PAGE).parse(ms_text)["milestones"]:
        if m["n"] == n:
            return {"name": m["name"], "flows": [f["name"] for f in m["flows"]],
                    "parts": [(p["service"], p["name"]) for p in m["parts"]],
                    "added": [(p["service"], p["name"]) for p in m["parts"] if p["op"] == "adds"],
                    "arrows": [(a["mark"], a["from"], a["to"]) for a in m["arrows"]]}
    return None


def tech(sys_text):
    """The tech design's components {(service, name)}, arrows {mark: [(from, to, service or "")]}, and each arrow's
    component ends {(mark, from, to): [(service, component)]}: a numbered arrow's from the Level 2 lines carrying it."""
    s, _ = load("check_system", CHECK_SYSTEM).parse(sys_text)
    comps = {(lv["service"], c["name"]) for lv in s["levels"] for c in lv["components"]}
    arrows, ends = {}, {}
    for a in s["arrows"]:
        arrows.setdefault(a["n"], []).append((a["from"], a["to"], ""))
        key, got = (a["n"], a["from"], a["to"]), []
        for lv in s["levels"]:
            names = {c["name"] for c in lv["components"]}
            for c in lv["carried"]:
                if c["n"] == a["n"]:
                    got += [(lv["service"], x) for x in (c["from"], c["to"]) if x in names]
        ends[key] = got
    for lv in s["levels"]:
        for a in lv["arrows"]:
            arrows.setdefault(a["mark"], []).append((a["from"], a["to"], lv["service"]))
            ends[(a["mark"], a["from"], a["to"])] = [(lv["service"], x) for x in (a["from"], a["to"])]
    return comps, arrows, ends


# ---- the checks -------------------------------------------------------------------------------------------------
def check_map(t, scen, tr, tasks_path, paths):
    fails = []
    tr.stage_tests([tasks_path], paths, None, None, lambda s, m: fails.append(f"map: {m}"), scen=scen)
    mapped = {}
    for r in t["map"]:
        mapped.setdefault(r["id"], []).append(r["test"])
        x = t["tests"].get(r["test"])
        if not x:
            fails.append(f"map: {r['id']}'s test `{r['test']}` isn't in the Tests list")
        elif x["level"] != r["level"] or x["key"] != r["key"]:
            fails.append(f"map: {r['id']} maps `{r['test']}` as {r['level']} at {show(r['key'])}; the Tests list has it "
                         f"{x['level']} at {show(x['key'])}")
        elif r["id"] not in x["for"]:
            fails.append(f"map: {r['id']} maps `{r['test']}`, whose Tests line isn't for {r['id']}")
    for name, x in t["tests"].items():
        for f in x["for"]:
            if SCEN.match(f) and name not in mapped.get(f, []):
                fails.append(f"map: `{name}` is for {f}, which the map gives " +
                             (", ".join(f"`{y}`" for y in mapped[f]) if mapped.get(f) else "no test"))
    return fails


def check_levels(t, ms):
    fails = []
    comps, arrows, flows = set(ms["parts"]), set(ms["arrows"]), set(ms["flows"])
    for name, x in t["tests"].items():
        k = x["key"]
        if k[0] == "part" and (k[1], k[2]) not in comps:
            fails.append(f"level: part test `{name}` runs at {show(k)}, which Milestone {t['n']} doesn't add or change")
        if k[0] == "attach" and k[1:] not in arrows:
            fails.append(f"level: attach test `{name}` runs at {show(k)}, which Milestone {t['n']} doesn't add or "
                         f"change")
        if k[0] == "flow" and k[1] not in flows:
            fails.append(f"level: flow test `{name}` runs at {show(k)}, which is no flow of Milestone {t['n']}")
        bad = [f for f in x["for"] if not SCEN.match(f) and f not in ARROW_FOR]
        if bad:
            fails.append(f"level: `{name}` is for {', '.join(bad)}: a scenario `<NN>-<n>`, `what crosses` or "
                         f"`how it fails`")
        if k[0] != "attach" and any(f in ARROW_FOR for f in x["for"]):
            fails.append(f"level: {k[0]} test `{name}` is for an arrow's crossing or failure: only an attach test is")
    return fails


def check_names(t, comps, arrows):
    fails, seen = [], set()
    keys = [r["key"] for r in t["map"]] + [x["key"] for x in t["tests"].values()] + \
        [task["key"] for task in t["tasks"] if task["key"][0] != "frame"]
    for k in keys:
        if k in seen or k[0] == "flow":
            continue
        seen.add(k)
        if k[0] == "part" and (k[1], k[2]) not in comps:
            homes = sorted(s for s, c in comps if c == k[2])
            fails.append(f"names: {show(k)}: the tech design has no component `{k[2]}` in `{k[1]}`"
                         + (f"; `{k[2]}` sits in `{homes[0]}`" if homes else ""))
        if k[0] == "attach":
            got = arrows.get(k[1], [])
            if not got:
                fails.append(f"names: {show(k)}: the tech design has no arrow ({k[1]})")
            elif not any((f, to) == (k[2], k[3]) for f, to, _ in got):
                fails.append(f"names: {show(k)}: the tech design's ({k[1]}) is "
                             + " or ".join(f"`{f}` -> `{to}`" for f, to, _ in got))
    return fails


def frames(t):
    """The frame tasks' ids, in order."""
    return [x["id"] for x in t["tasks"] if x["key"] == ("frame",)]


def needs(task, t, ms, ends, by_key):
    """What a task must wait on, as the form says: a part task on every frame task; an attach task on every frame task
    and the part tasks of the components at its ends. A frame task has no must: it may wait on frame tasks before it."""
    k = task["key"]
    if k[0] == "frame":
        return set()
    out = set(frames(t))
    for svc, comp in ends.get(k[1:], []):
        other = by_key.get(("part", svc, comp))
        if other:
            out.add(other)
    return out


def order(t):
    """{task: the tasks it waits on, directly or not}; and whether the waits hold a cycle."""
    waits = {x["id"]: set(x["waits"]) for x in t["tasks"]}
    before, cycle = {}, False

    def walk(i, path):
        nonlocal cycle
        if i in before:
            return before[i]
        if i in path:
            cycle = True
            return set()
        got = set()
        for w in waits.get(i, ()):
            if w in waits:
                got |= {w} | walk(w, path | {i})
        before[i] = got
        return got
    for i in waits:
        walk(i, frozenset())
    return before, cycle


def check_tasks(t, ms, ends):
    fails = []
    ids_ = [x["id"] for x in t["tasks"]]
    if ids_ != [f"T{i}" for i in range(1, len(ids_) + 1)]:
        fails.append(f"tasks: the tasks are {', '.join(ids_)}, not T1, T2, … in order")
    if t["tasks"] and t["tasks"][0]["key"] != ("frame",):
        fails.append("tasks: T1 isn't a frame task")
    fs = frames(t)
    late = [x["id"] for n, x in enumerate(t["tasks"]) if x["key"] == ("frame",)
            and any(y["key"] != ("frame",) for y in t["tasks"][:n])]
    if late:
        fails.append(f"tasks: {', '.join(late)} {'is a frame task' if len(late) == 1 else 'are frame tasks'} after a "
                     f"part or attach task: every frame task comes first")
    for x in t["tasks"]:
        if x["key"] == ("frame",):
            if not x["parts"]:
                fails.append(f"tasks: {x['id']}, a frame task, has no Parts: each with its own estimate")
            elif x["lines"] is not None and sum(p["lines"] for p in x["parts"]) != x["lines"]:
                fails.append(f"lines: {x['id']} is about {x['lines']} lines but its parts add up to "
                             f"{sum(p['lines'] for p in x['parts'])}: a frame task's Lines is the sum of its parts")
            for p in x["parts"]:
                if p["lines"] < 1:
                    fails.append(f"lines: {x['id']}'s part `{p['what'][:40]}` is about {p['lines']} lines")
    want = [("part", s, c) for s, c in ms["parts"]] + [("attach",) + a for a in ms["arrows"]]
    got = {}
    for x in t["tasks"]:
        if x["key"] != ("frame",):
            got.setdefault(x["key"], []).append(x["id"])
    for k in want:
        if k not in got:
            fails.append(f"tasks: {show(k)}, which Milestone {t['n']} {'adds or changes'}, has no task")
        elif len(got[k]) > 1:
            fails.append(f"tasks: {show(k)} has {len(got[k])} tasks: {', '.join(got[k])}")
    for k, which in got.items():
        if k not in want:
            fails.append(f"tasks: {', '.join(which)} builds {show(k)}, which Milestone {t['n']} doesn't add or change")
    if fs:
        builds = set()
        for x in t["tasks"]:
            if x["key"] == ("frame",):
                builds |= set(re.findall(r"`([^`]+)`", x["fields"].get("Builds", "")))
        loose = [c for _, c in ms["added"] if c not in builds]
        if loose:
            fails.append(f"tasks: the frame tasks' Builds name no stand-in for " + ", ".join(f"`{c}`" for c in loose)
                         + f", which Milestone {t['n']} adds")
    # the tests each task writes
    by_key = {x["key"]: x["id"] for x in t["tasks"]}
    writer = {}
    for x in t["tasks"]:
        for name in x["tests"]:
            writer.setdefault(name, []).append(x)
            if name not in t["tests"]:
                fails.append(f"tests: {x['id']} writes `{name}`, which the Tests list lacks")
    for name, test in t["tests"].items():
        k = test["key"]
        flow = k[0] == "flow"
        own = "a frame task" if flow else by_key.get(k)
        who = writer.get(name, [])
        if not who:
            fails.append(f"tests: `{name}` is written by no task" + (f"; {own} writes it" if own else ""))
        elif len(who) > 1:
            fails.append(f"tests: `{name}` is written by {', '.join(w['id'] for w in who)}")
        elif own and (who[0]["id"] not in fs if flow else who[0]["id"] != own):
            fails.append(f"tests: `{name}`, a {k[0]} test at {show(k) if not flow else 'a flow'}, is written by "
                         f"{who[0]['id']}, not {own}")
    for x in t["tasks"]:
        if x["key"][0] == "attach":
            mine = [t["tests"][n]["for"] for n in x["tests"] if n in t["tests"]]
            for f in ARROW_FOR:
                if not any(f in fs for fs in mine):
                    fails.append(f"tests: {x['id']}, attach {show(x['key'])}, has no test for `{f}`")
    # waits, beside, lines
    known = set(ids_)
    for x in t["tasks"]:
        loose = [w for w in x["waits"] + x["beside"] if w not in known]
        if loose:
            fails.append(f"waits: {x['id']} names {', '.join(loose)}, which is no task")
        need = needs(x, t, ms, ends, by_key)
        have = set(x["waits"]) & known
        if x["key"] == ("frame",):
            bad = sorted((w for w in have if w not in fs or tid(w) >= tid(x["id"])), key=tid)
            if bad:
                fails.append(f"waits: {x['id']} waits on {', '.join(bad)}: a frame task waits only on the frame tasks "
                             f"before it")
        elif have != need:
            what = "every frame task" + ("" if x["key"][0] == "part" else " and the part tasks at its ends")
            fails.append(f"waits: {x['id']} waits on {', '.join(sorted(have, key=tid)) or 'nothing'}, not "
                         f"{', '.join(sorted(need, key=tid)) or 'nothing'} ({what})")
        if x["lines"] is not None and not 1 <= x["lines"] <= MAX_LINES:
            fails.append(f"lines: {x['id']} is about {x['lines']} lines: each task is about {MAX_LINES} at most, "
                         f"tests included")
    before, cycle = order(t)
    if cycle:
        fails.append("waits: the tasks wait on each other in a cycle")
    for x in t["tasks"]:
        tied = before.get(x["id"], set()) | {y for y, b in before.items() if x["id"] in b} | {x["id"]}
        free = [y for y in ids_ if y not in tied]
        if not cycle and sorted(set(x["beside"]) & known, key=tid) != free:
            fails.append(f"beside: {x['id']} runs beside {', '.join(free) or 'nothing'}, not "
                         f"{', '.join(x['beside']) or 'nothing'}")
    return fails


def tid(s):
    return int(s[1:]) if s[1:].isdigit() else 0


def direct(t):
    """Each wait not implied through another: (waited on, waiting)."""
    waits = {x["id"]: set(x["waits"]) for x in t["tasks"]}
    before, _ = order(t)
    out = set()
    for i, ws in waits.items():
        for w in ws:
            if w in waits and not any(w in before.get(o, set()) for o in ws if o != w):
                out.add((w, i))
    return out


def check_graph(t, data, cd):
    p = os.path.join(data, "tasks.svg")
    if not os.path.isfile(p):
        return ["graph: no data/tasks.svg: the task graph, drawn by hand"], ""
    svg = read(p)
    fails = []
    if not (cd.SVG_START.match(svg) and svg.rstrip().endswith("</svg>")):
        fails.append("graph: tasks.svg isn't SVG")
    if re.search(r"mermaid", svg, re.I):
        fails.append("graph: tasks.svg holds Mermaid: draw it by hand")
    boxes = []
    for attrs, inner in BOX.findall(svg):
        c = re.search(r"""\bclass\s*=\s*["']([^"']*)["']""", attrs)
        if c and "box" in c.group(1).split():
            boxes.append(" ".join(html.unescape(re.sub(r"<[^>]*>", " ", inner)).split()))
    ids_ = [x["id"] for x in t["tasks"]]
    for i in ids_:
        if i not in boxes:
            fails.append(f"graph: tasks.svg draws no box for {i} (`<text class=\"box\">{i}</text>`)")
    for b in dict.fromkeys(boxes):
        if b not in ids_:
            fails.append(f"graph: tasks.svg draws a box `{b[:30]}` that is no task")
    drawn = set(WAIT.findall(svg))
    allw = {(w, x["id"]) for x in t["tasks"] for w in x["waits"]}
    for a, b in sorted(direct(t) - drawn, key=lambda p: (tid(p[1]), tid(p[0]))):
        fails.append(f"graph: tasks.svg doesn't draw {b} waiting on {a} (`data-wait=\"{a} {b}\"`)")
    for a, b in sorted(drawn - allw, key=lambda p: (tid(p[1]), tid(p[0]))):
        fails.append(f"graph: tasks.svg draws {b} waiting on {a}, which isn't a wait")
    return fails, " ".join(cd.visible(svg).split())


def page_text(page, cd):
    """tasks.html's text, less its own fixed lede and section notes (the skill's words, not the app's)."""
    page = re.sub(r'<p class="(?:lede|sub)">.*?</p>', "", page, flags=re.S)
    page = re.sub(r"<img\b[^>]*>", " ", page)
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
    ms = None
    try:
        ms_text = read(os.path.join(plan, "data", "milestones.md"))
        ms = milestone(ms_text, n)
    except OSError:
        ms_text = None
    if ms:
        if t["name"] is not None and t["name"] != ms["name"]:
            fails.append(f"form: the title names the milestone `{t['name']}`, not `{ms['name']}`")
        paths = story_paths(stories, ms_text, n) if os.path.isdir(stories) else []
        tr = load("trace", TRACE_PY)
        scen = tr.parse_stories(paths, lambda m: None) if paths else {}
        fails += check_map(t, scen, tr, os.path.join(data, "tasks.md"), paths)
        fails += check_levels(t, ms)
        ends = {}
        try:
            comps, arrows, ends = tech(read(os.path.join(sys_folder, "data", "system.md")))
            fails += check_names(t, comps, arrows)
        except OSError:
            pass
        fails += check_tasks(t, ms, ends)
    graph, svg_text = check_graph(t, data, cd)
    fails += graph
    try:
        page = page_text(read(os.path.join(data, "tasks.html")), cd)
    except OSError:
        page = None
        fails.append("term: no data/tasks.html: tasks_page.py builds it from tasks.md and tasks.svg")
    fails += check_stands([("tasks.md", text), ("tasks.svg's text", svg_text or None), ("tasks.html's text", page)],
                          rnd, cd)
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
