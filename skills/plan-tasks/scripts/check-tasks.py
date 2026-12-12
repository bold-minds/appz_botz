#!/usr/bin/env python3
"""Check plan-tasks' output: data/tasks.md in the contract's form, the milestone cut into a foundation first and then one
task per scenario (or neighbouring scenarios of one story together, about 300 source lines, 400 at most), each task, and each part of a split
one, writing a behavior test of its own, then the e2e task(s) written last: the milestone's flows as focused,
non-overlapping journeys (a few scenarios in the order a person does them), a recovery journey for each failure, every
failure the tech design's arrows name in Failures, chaos tests only for named failures,
waiting on every scenario task; each
about 300 source lines aimed at and 400 at most, tests never counted, waiting only on the tasks before it, touching only components the tech design has; nothing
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
                       does: `Approved: yes: the owner's "<their words>" in approved.md; tasks.md is as approved` or
                       `Approved: no: <why>`. It stands when data/approved.md holds a line
                       `- (<where>, <date>, owner) "<their words, as given>"` (they approve in their own words) and
                       data/approved-tasks.md is data/tasks.md byte for byte.

Fails, each FAIL line starting with its kind:
  - form:       tasks.md not in the contract's form: `# Tasks: <app>, Milestone <N>: <name>`; `## Tasks` (`### T<n>:
                foundation`, `### T<n>: <NN>-<n>, …: <short name>` with `, part <k> of <m>` for a split task, or the
                last stage's `### T<n>: e2e: <short name>`, each with `Builds:`, `Behavior tests:` (``- `<name>` in `<path>.feature`: <NN>-<n>``, the foundation's ``- `<name>`
                in `features/foundation.feature`: foundation``; scenario tasks and each of their parts), `E2E tests:` (``- `<test>` in `<file>`: `<flow>` through <NN>-<n>, …; point
                <NN>-<n>, …`` and, for a recovery journey, `; recovers <failure>, …`; e2e tasks), `Chaos tests:`
                (``- `<test>` in `<file>`: <NN>-<n>``; e2e tasks), `Components:` (``- `<component>` in `<service>`
                ``, …), `Lines: about <n>`, an optional `Limit: <n> lines (<where>, <date>, owner) "<their words>"`, `Waits on:`); an optional `## Failures` (``- <failure>: recovered by
                `<e2e test>` `` or ``- <failure>: no way on, asked in Q<n>``; a failure is a scenario's <NN>-<n>, an
                arrow's (<mark>), or another's name in backticks); an optional `## Defaults taken` (`- <what>:
                <why>`); nothing else;
  - plan:       the plan not approved as it is now (check-milestones.py --approved), or no Milestone N in it;
  - stories:    the milestone's stories not ready: none of them, check-story.py or trace.py scenarios failing, or
                something open in their decisions.md;
  - system:     the tech design not ready: check-system.py failing, or a question open in its decisions.md;
  - tasks:      T1 not the foundation, or a foundation later; tasks not numbered T1, T2, … in order; a split task whose
                parts aren't `part 1 of m` … `part m of m` of one scenario list and name, in order; a task
                grouping scenarios that aren't consecutive in one story (different stories, a gap, out of order); a
                split scenario's part grouped with another scenario;
  - scenarios:  a scenario of the milestone's stories whose behavior test is in no task or in two (a split task's
                parts are one); a test for a scenario no story holds; a task's heading naming scenarios its tests
                don't prove (a part before the last may prove some of them), or the foundation's test proving a scenario;
  - tests:      a scenario task, or a part of a split one, with no behavior test of its own, or with e2e or chaos
                tests; an e2e task with no e2e test or with behavior tests; a test named twice; the foundation with a
                test that isn't for `foundation`; a behavior test not in a `.feature` file; a behavior test named
                by an id (a scenario's `<NN>-<n>`, a `part <k> of <m>`, a task's `T<n>`, a milestone's `M<n>` or
                `foundation`) rather than in plain words for what it proves; a task with two feature files, or a
                feature file named by two tasks; an e2e or chaos test in a `.feature` file; a test file named for a story, scenario, task or milestone id
                (`01-3-topic-feeds.feature`, `t4.spec.ts`) rather than for what it holds;
  - failures:   an arrow of the milestone whose `Fails:` the tech design gives, missing from `## Failures`; Failures
                listing an arrow the milestone lacks or the tech design gives no failure;
  - e2e:        a milestone with no final e2e task; a flow of the milestone with no e2e test; an e2e test for a flow
                the milestone lacks, travelling fewer than two scenarios, naming a scenario no story holds, or with a
                point that isn't among its steps; two e2e tests with a scenario as the point of both; a failure listed
                with no recovery journey that `recovers` it, or with a question that isn't in decisions.md; a journey
                recovering a failure the list lacks; a chaos test for a failure Failures doesn't list;
  - lines:      an estimate, of source lines (SKILL.md's `Lines:` says which count: never a test's), not a whole
                number from 0 to 400, unless the task has a `Limit:` line (the owner's own words lifting the pull
                request line limit for that task) at least as big as the estimate; a Limit line not in its form (a
                number of lines, the owner, quoted words) or not above 400;
  - waits:      a task waiting on a task that isn't one or isn't before it, T1 waiting on any, a task that doesn't
                build on T1 (waiting on it or on a task that does), a split part not waiting on the part before it,
                an e2e task not waiting on every scenario task;
  - mocks:      a task built ahead on a mock (its Builds: ``; mocks `<component>` in `<service>` with <the mock server>
                until T<k>``) whose T<k> is no scenario task after it, doesn't say in its Builds: ``; removes the mock
                of `<component>` in `<service>` from T<j>`` for that task, doesn't wait on it (directly or through
                another), or doesn't name the component in Components:; the mocking task not naming it there either; a
                `removes the mock of` no task's `mocks … until` this task matches;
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
HEAD = re.compile(r"^### (T\d+): (?:(foundation)|(e2e): (\S.*?)|(\d+-\d+(?:, \d+-\d+)*): (\S.*?)"
                  r"(?:, part (\d+) of (\d+))?)$")
CHAOS_LINE = re.compile(r"^- `([^`]+)` in `([^`]+)`: (\d+-\d+)$")
TEST_LINE = re.compile(r"^- `([^`]+)` in `([^`]+)`: (foundation|\d+-\d+)$")
SIDS = r"\d+-\d+(?:, \d+-\d+)*"
# a failure's key: a scenario's id, a tech design arrow's mark in parentheses, or any other failure's name in backticks
KEY = r"(?:\d+-\d+|\([0-9a-z]+\)|`[^`]+`)"
KEYS = rf"{KEY}(?:, {KEY})*"
E2E_LINE = re.compile(rf"^- `([^`]+)` in `([^`]+)`: `([^`]+)` through ({SIDS}); point ({SIDS})(?:; recovers ({KEYS}))?$")
FAIL_LINE = re.compile(rf"^- ({KEY}): (?:recovered by `([^`]+)`|no way on, asked in (Q\d+))$")
SCENARIO = re.compile(r"^\d+-\d+$")
COMP = re.compile(r"`([^`]+)` in `([^`]+)`")
COMPS = re.compile(r"^`[^`]+` in `[^`]+`(?:, `[^`]+` in `[^`]+`)*$")
SCEN = re.compile(r"^\d+-\d+$")
# a test file's name holding a story's (`01`), scenario's (`01-3`), task's (`t4`) or milestone's (`m1`) id, as a word of
# it: a file is named for what it holds, never for a point in time of the plan (the owner, reviewing a pull request:
# "We should not be naming files that reference point in time documentation.")
ID_IN_NAME = re.compile(r"(?:^|[-_.])(?:\d{2}(?:-\d+)?|[tm]\d+)(?=[-_.]|$)", re.I)
# a behavior test's name holding a scenario's (`01-5`), a part's (`part 1 of 3`), a task's (`T5`) or milestone's (`M1`)
# id, or `foundation`: a Gherkin scenario is named in plain words for what it proves, its id only after the colon (the
# owner, reviewing a pull request, "I thought we weren't naming scenarios with numbers and parts which are point in
# time references.")
ID_IN_TEST = re.compile(r"\b\d+-\d+\b|(?i:\bpart \d+ of \d+\b|\bfoundation\b)|\b[TM]\d+\b")
FIELDS =("Builds", "Behavior tests", "E2E tests", "Chaos tests", "Components", "Lines", "Limit", "Waits on")
OPTIONAL = ("Behavior tests", "E2E tests", "Chaos tests", "Limit")  # a task has the ones its kind has (check_tests)
# source lines only, tests never counted: the owner, December 12th, 2026, "we should not be altering tests just to fit a
# made up size limit", and "Yes, we want to limit PR size based on source code"; about 300 a task, 400 at most, the
# source half of December 10th, 2026's about 600 and 750, tests included, which this replaces
MAX_LINES = 400  # the most source lines a pull request holds
MIN_LIMIT = 401  # a Limit line only ever lifts MAX_LINES, so it is above it
# `Limit: <n> lines (<where>, <date>, owner) "<the owner's words>"`
LIMIT_LINE = re.compile(r'(\d+) lines \((\S[^()]*?), owner\) "(\S.*)"')
OWNER_LINE = re.compile(r'^- \((.+), owner\) "(.+)"\s*$')
# build ahead on a mock: a task whose way in comes first mocks the piece a later task builds, until that task, which
# removes it and waits on it (the owner, December 12th, 2026: "we should be flipping the order of T5 and 6, using
# mocking, and keeping behavior tests as defined")
MOCKS = re.compile(r"; mocks `([^`]+)` in `([^`]+)` with [^;]+? until (T\d+)(?=;|$)")
REMOVES = re.compile(r"; removes the mock of `([^`]+)` in `([^`]+)` from (T\d+)(?=;|$)")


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
    """tasks.md as this check reads it, and its form FAILs. A task: id, head, foundation (bool), scenarios (the
    heading's ids), name, part ((k, m) or None), fields, behavior (each test line: name, file, for), e2e (each: name,
    file, flow, through, point, recovers), tests (the names of both, in order), comps ([(service, component)]), lines, waits."""
    fails = []
    t = {"app": None, "n": None, "name": None, "tests": {}, "tasks": [], "defaults": [], "failures": []}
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
    want = ["Tasks"] + [h for h in ("Failures", "Defaults taken") if h in heads]
    if heads != want:
        fails.append(f"form: the sections are {heads}, not Tasks and, when there are any, Failures and Defaults taken")
    for head, body in secs[1:]:
        rows = [l.rstrip() for l in body if l.strip()]
        if head == "Tasks":
            cur = None
            for l in rows:
                if l.startswith("### "):
                    hm = HEAD.match(l)
                    if not hm:
                        fails.append(f"form: Tasks: a heading not `### T<n>: foundation`, `### T<n>: <NN>-<n>, …: "
                                     f"<short name>` (with `, part <k> of <m>` when split) or `### T<n>: e2e: <short "
                                     f"name>`: {l[:90]}")
                        cur = None
                        continue
                    part = (int(hm.group(7)), int(hm.group(8))) if hm.group(7) else None
                    cur = {"id": hm.group(1), "head": l[4:].split(": ", 1)[1], "foundation": hm.group(2) is not None,
                           "e2e_task": hm.group(3) is not None, "scenarios": ids(hm.group(5) or ""),
                           "name": hm.group(6) or hm.group(4) or "foundation", "part": part,
                           "fields": {}, "behavior": [], "e2e": [], "chaos": []}
                    t["tasks"].append(cur)
                    continue
                if cur is not None and l in ("Behavior tests:", "E2E tests:", "Chaos tests:") \
                        and l[:-1] not in cur["fields"]:
                    cur["fields"][l[:-1]] = ""
                    continue
                if cur is not None and l.startswith("- ") and list(cur["fields"])[-1:] == ["Chaos tests"]:
                    cm = CHAOS_LINE.match(l)
                    if not cm:
                        fails.append(f"form: {cur['id']}'s Chaos tests: a line not ``- `<test>` in `<file>`: "
                                     f"<NN>-<n>``: {l[:90]}")
                        continue
                    cur["chaos"].append({"name": cm.group(1), "file": cm.group(2), "for": cm.group(3)})
                    continue
                if cur is not None and l.startswith("- ") and list(cur["fields"])[-1:] == ["Behavior tests"]:
                    tm = TEST_LINE.match(l)
                    if not tm:
                        fails.append(f"form: {cur['id']}'s Behavior tests: a line not ``- `<test>` in `<file>`: "
                                     f"<NN>-<n> | foundation``: {l[:90]}")
                        continue
                    cur["behavior"].append({"name": tm.group(1), "file": tm.group(2), "for": tm.group(3)})
                    continue
                if cur is not None and l.startswith("- ") and list(cur["fields"])[-1:] == ["E2E tests"]:
                    em = E2E_LINE.match(l)
                    if not em:
                        fails.append(f"form: {cur['id']}'s E2E tests: a line not ``- `<test>` in `<file>`: `<flow>` "
                                     f"through <NN>-<n>, …; point <NN>-<n>, …`` (``; recovers <NN>-<n>`` for a "
                                     f"recovery journey): {l[:90]}")
                        continue
                    cur["e2e"].append({"name": em.group(1), "file": em.group(2), "flow": em.group(3),
                                       "through": ids(em.group(4)), "point": ids(em.group(5)),
                                       "recovers": re.findall(KEY, em.group(6) or "")})
                    continue
                f = re.match(r"^(Builds|Components|Lines|Limit|Waits on): (\S.*)$", l)
                if cur is None or not f or f.group(1) in cur["fields"]:
                    fails.append(f"form: Tasks: a line the form doesn't have: {l[:90]}")
                    continue
                cur["fields"][f.group(1)] = f.group(2).strip()
            for task in t["tasks"]:
                got = list(task["fields"])
                if got != [f for f in FIELDS if f in got] or any(f not in got for f in FIELDS if f not in OPTIONAL):
                    fails.append(f"form: {task['id']}'s lines are {got}, not {', '.join(FIELDS)} in that order "
                                 f"(the two tests lines only where the task has tests)")
                task["tests"] = [b["name"] for b in task["behavior"] + task["e2e"] + task["chaos"]]
                for b in task["behavior"] + task["chaos"]:
                    t["tests"].setdefault(b["name"], {"file": b["file"], "for": b["for"]})
                for b in task["e2e"]:
                    t["tests"].setdefault(b["name"], {"file": b["file"], "for": b["flow"]})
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
                lim = task["fields"].get("Limit")
                limm = LIMIT_LINE.fullmatch(lim) if lim is not None else None
                task["limit"] = int(limm.group(1)) if limm else None
                task["limit_by"] = f'({limm.group(2)}, owner) "{limm.group(3)}"' if limm else None
                if lim is not None and not limm:
                    fails.append(f"lines: {task['id']}'s Limit: not `<n> lines (<where>, <date>, owner) \"<the "
                                 f"owner's words>\"`, the owner's own words quoted: {lim[:60]}")
                elif limm and task["limit"] < MIN_LIMIT:
                    fails.append(f"lines: {task['id']}'s Limit is {task['limit']} lines: a Limit only lifts the "
                                 f"{MAX_LINES} a pull request holds, so it is above {MAX_LINES}")
                v = task["fields"].get("Waits on", "nothing")
                task["waits"] = [] if v == "nothing" else ids(v)
                if v != "nothing" and not re.fullmatch(r"T\d+(?:, T\d+)*", v):
                    fails.append(f"form: {task['id']}'s Waits on: not `T<n>, T<n>` or `nothing`")
                    task["waits"] = re.findall(r"T\d+", v)
            if not t["tasks"]:
                fails.append("form: Tasks has no task")
        elif head == "Failures":
            for l in rows:
                fm = FAIL_LINE.match(l)
                if fm:
                    t["failures"].append({"key": fm.group(1), "test": fm.group(2), "question": fm.group(3)})
                else:
                    fails.append(f"form: Failures: a line not ``- <failure>: recovered by `<e2e test>` `` or "
                                 f"``- <failure>: no way on, asked in Q<n>`` (a failure: a scenario's <NN>-<n>, an "
                                 f"arrow's (<mark>), or another's name in backticks): {l[:80]}")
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
    data/approved.md holds a line `- (<where>, <date>, owner) "<their words>"` (the last such line counts) and
    data/approved-tasks.md is tasks.md byte for byte."""
    data = os.path.join(folder, "data")
    try:
        lines = read(os.path.join(data, "approved.md")).splitlines()
    except OSError:
        return False, "Approved: no: no data/approved.md"
    said = [m.group(2) for m in map(OWNER_LINE.match, lines) if m]
    if not said:
        return False, 'Approved: no: no `- (<where>, <date>, owner) "<their words>"` line in data/approved.md'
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


def milestone_flows(ms_text, n):
    """The names of the milestone's flows, as plan-milestones' plan_page.py reads them."""
    for m in load("plan_page", PLAN_PAGE).parse(ms_text)["milestones"]:
        if m["n"] == n:
            return [f["name"] for f in m["flows"]]
    return []


def arrow_failures(sys_text, ms_text, n):
    """{mark: its `Fails:` text} for each arrow the milestone adds or changes that the tech design gives a failure:
    the numbered arrows of Level 1 and the lettered ones of each Level 2."""
    s, _ = load("check_system", CHECK_SYSTEM).parse(sys_text)
    mine = {a["mark"] for m in load("plan_page", PLAN_PAGE).parse(ms_text)["milestones"] if m["n"] == n
            for a in m["arrows"]}
    out = {a["n"]: a["fails"] for a in s["arrows"]}
    for lv in s["levels"]:
        out.update({a["mark"]: a["fails"] for a in lv["arrows"]})
    return {k: v for k, v in out.items() if k in mine and v.strip().lower() not in ("none", "nothing")}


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
    if t["tasks"] and not t["tasks"][0]["foundation"]:
        fails.append("tasks: T1 isn't the foundation")
    for x in t["tasks"][1:]:
        if x["foundation"]:
            fails.append(f"tasks: {x['id']} is a foundation: only T1 is, the app installing and starting")
    for x in t["tasks"]:
        if x["part"] and len(x["scenarios"]) > 1:
            fails.append(f"tasks: {x['id']} is a part of a split scenario and names {', '.join(x['scenarios'])}: a "
                         f"split scenario's parts are never grouped with another scenario")
    for (sc, name), parts in groups(t).items():
        got = [p["part"] for p in parts]
        if got != [(k, len(parts)) for k in range(1, len(parts) + 1)]:
            fails.append(f"tasks: the parts of `{name}` are " + ", ".join(f"{p['id']} part {p['part'][0]} of "
                                                                          f"{p['part'][1]}" for p in parts)
                         + f": a split task is part 1 of {len(parts)} … part {len(parts)} of {len(parts)}, in order")
    return fails


def story_order(label):
    s, n = label.split("-")
    return int(s), int(n)


def check_neighbours(t, scen):
    """A task naming several scenarios names neighbours of one story: consecutive in that story's order, which is the
    order of their numbers (`scen` is every scenario of the milestone's stories)."""
    fails = []
    for x in t["tasks"]:
        sc = x["scenarios"]
        if len(sc) < 2 or x["part"] or not all(SCEN.match(s) for s in sc):
            continue
        if len({s.split("-")[0] for s in sc}) > 1:
            fails.append(f"tasks: {x['id']} groups {', '.join(sc)}, scenarios of different stories: a task groups "
                         f"neighbours of one story")
            continue
        story = sorted((s for s in scen if s.split("-")[0] == sc[0].split("-")[0]), key=story_order)
        i = story.index(sc[0]) if sc[0] in story else -1
        if i < 0 or story[i:i + len(sc)] != sc:
            fails.append(f"tasks: {x['id']} groups {', '.join(sc)}, which aren't consecutive in their story: a task "
                         f"groups neighbours, in the story's order")
    return fails


def check_scenarios(t, scen):
    """Each scenario of the stories has its behavior test in exactly one task, or in exactly one split task's parts: the
    last part's is the scenario's whole, the earlier parts' prove what each part builds."""
    fails, passing = [], {}
    for x in t["tasks"]:
        where = (tuple(x["scenarios"]), x["name"]) if x["part"] else x["id"]
        for b in x["behavior"]:
            if b["for"] != "foundation":
                passing.setdefault(b["for"], [])
                if where not in [w for w, _ in passing[b["for"]]]:
                    passing[b["for"]].append((where, x["id"]))
        proved = {b["for"] for b in x["behavior"]} - {"foundation"}
        if x["foundation"]:
            if proved:
                fails.append(f"scenarios: {x['id']}, the foundation, has a test for {', '.join(sorted(proved))}: it "
                             f"proves the app opens, no scenario")
        elif x["part"] and x["part"][0] < x["part"][1]:
            if proved - set(x["scenarios"]):  # a part before the last proves part of the heading's scenarios
                fails.append(f"scenarios: {x['id']}'s heading names {', '.join(x['scenarios'])} but its tests prove "
                             f"{', '.join(sorted(proved))}")
        elif set(x["scenarios"]) != proved:
            fails.append(f"scenarios: {x['id']}'s heading names {', '.join(x['scenarios'])} but its tests prove "
                         f"{', '.join(sorted(proved)) or 'none'}")
    for label in sorted(scen, key=lambda s: tuple(int(p) for p in s.split("-"))):
        got = [i for _, i in passing.get(label, [])]
        if not got:
            fails.append(f"scenarios: {label} passes in no task: a task writes its behavior test")
        elif len(passing[label]) > 1:
            fails.append(f"scenarios: {label} passes in {', '.join(got)}: each scenario is in exactly one task")
    for label in passing:
        if label not in scen:
            fails.append(f"scenarios: {', '.join(i for _, i in passing[label])} has a test for {label}, which no "
                         f"story of the milestone holds")
    return fails


def check_tests(t):
    """A scenario task writes behavior tests, each part of a split one its own, the final e2e task(s) write the e2e and
    chaos tests, and no test is named twice."""
    fails, seen, feature_of = [], {}, {}
    for x in t["tasks"]:
        if x["e2e_task"]:
            if "Behavior tests" in x["fields"]:
                fails.append(f"tests: {x['id']}, an e2e task, lists behavior tests: those are written with their "
                             f"scenario's task")
            elif not x["e2e"]:
                fails.append(f"tests: {x['id']}, an e2e task, has no e2e test")
        else:
            if "E2E tests" in x["fields"] or "Chaos tests" in x["fields"]:
                fails.append(f"tests: {x['id']} lists e2e or chaos tests: they are written in the last stage, the e2e "
                             f"task(s)")
            if not x["behavior"]:
                fails.append(f"tests: {x['id']} has no behavior test of its own: each task, and each part of a split "
                             f"one, writes at least one at the level it builds")
        files = []
        for b in x["behavior"]:
            if not b["file"].endswith(".feature"):
                fails.append(f"tests: `{b['name']}` in `{b['file']}` is not a behavior test in the new form: a Gherkin "
                             f"scenario in a `.feature` file, ``- `<what it proves>` in `<path>.feature`: {b['for']}``, "
                             f"not a Go or Playwright test")
            if ID_IN_TEST.search(b["name"]):
                fails.append(f"tests: `{b['name']}` in `{b['file']}` is named by an id: a behavior test is named in "
                             f"plain words for what it proves, never by a scenario id, a part, a task or milestone id "
                             f"or `foundation`; the id goes after the colon, ``- `<what it proves>` in "
                             f"`{b['file']}`: {b['for']}``")
            if b["file"] not in files:
                files.append(b["file"])
            if x["foundation"] and b["for"] != "foundation":
                fails.append(f"tests: `{b['name']}` in the foundation proves {b['for']}: the foundation's test is for "
                             f"`foundation`")
            if not x["foundation"] and b["for"] == "foundation":
                fails.append(f"tests: `{b['name']}` in {x['id']} is for `foundation`: only T1's is")
        if len(files) > 1:
            fails.append(f"tests: {x['id']} names {len(files)} feature files, {', '.join(f'`{f}`' for f in files)}: "
                         f"one feature file per task")
        for f in files:
            if f in feature_of:
                fails.append(f"tests: `{f}` is named by {feature_of[f]} and {x['id']}: a task never edits another "
                             f"task's feature file")
            feature_of.setdefault(f, x["id"])
        for f in dict.fromkeys(b["file"] for b in x["behavior"] + x["e2e"] + x["chaos"]):
            if ID_IN_NAME.search(os.path.basename(f)):
                fails.append(f"tests: `{f}` is named for an id of the stories or the plan: a test file is named for "
                             f"what it holds, never for a story, scenario, task or milestone id")
        for b in x["e2e"] + x["chaos"]:
            if b["file"].endswith(".feature"):
                fails.append(f"tests: `{b['name']}` in `{b['file']}`: an e2e or chaos test is code (a Go test with "
                             f"`//go:build e2e`, or a Playwright test under `<web>/e2e/`), never a .feature file")
        for name in x["tests"]:
            if name in seen:
                fails.append(f"tests: `{name}` is named in {seen[name]} and {x['id']}: one task writes each test")
            seen.setdefault(name, x["id"])
    return fails


def check_e2e(t, scen, flows, asked):
    """The last stage: the milestone ends with e2e task(s); each flow has focused journeys, no scenario the point of
    two; every failure listed has a recovery journey or a question; a chaos test shakes a failure that is listed."""
    fails, e2e = [], []
    for x in t["tasks"]:
        e2e += [(x, b) for b in x["e2e"]]
    if t["tasks"] and not any(x["e2e_task"] for x in t["tasks"]):
        fails.append("e2e: the milestone has no final e2e task: its journeys and chaos tests are written last, in "
                     "`### T<n>: e2e: <short name>`")
    for flow in flows:
        if not any(b["flow"] == flow for _, b in e2e):
            fails.append(f"e2e: the flow `{flow}` has no e2e test: each flow has the journeys a person takes")
    for x in t["tasks"]:
        for b in x["chaos"]:
            if b["for"] not in scen:
                fails.append(f"e2e: chaos test `{b['name']}` shakes {b['for']}, which no story of the milestone holds")
            elif b["for"] not in {f["key"] for f in t["failures"]}:
                fails.append(f"e2e: chaos test `{b['name']}` shakes {b['for']}, which Failures doesn't list: chaos "
                             f"only where a requirement or accepted proposal names the failure")
    point_of = {}
    for x, b in e2e:
        n = f"`{b['name']}`"
        if b["flow"] not in flows:
            fails.append(f"e2e: {n} is for the flow `{b['flow']}`, which the milestone doesn't have")
        if len(b["through"]) < 2:
            fails.append(f"e2e: {n} travels one scenario: a behavior test does that, an e2e test a few in order")
        for s in b["through"]:
            if s not in scen:
                fails.append(f"e2e: {n} travels {s}, which no story of the milestone holds")
        for s in b["point"]:
            if s not in b["through"]:
                fails.append(f"e2e: {n}'s point {s} isn't among the scenarios it travels")
            if s in point_of and point_of[s] != b["name"]:
                fails.append(f"e2e: {s} is the point of `{point_of[s]}` and {n}: journeys don't overlap")
            point_of.setdefault(s, b["name"])
        for k in b["recovers"]:
            if SCENARIO.match(k) and k not in b["through"]:
                fails.append(f"e2e: {n} recovers {k}, which it doesn't travel")
    names = {b["name"]: b for _, b in e2e}
    listed = {f["key"] for f in t["failures"]}
    for f in t["failures"]:
        if SCENARIO.match(f["key"]) and f["key"] not in scen:
            fails.append(f"e2e: Failures lists {f['key']}, which no story of the milestone holds")
        if f["test"]:
            b = names.get(f["test"])
            if b is None or f["key"] not in b["recovers"]:
                fails.append(f"e2e: {f['key']} fails and `{f['test']}` is no e2e test that recovers it: the "
                             f"person must be able to get on")
        elif f["question"] not in asked:
            fails.append(f"e2e: {f['key']} has no way on, asked in {f['question']}, which decisions.md lacks")
    for _, b in e2e:
        for k in b["recovers"]:
            if k not in listed:
                fails.append(f"e2e: `{b['name']}` recovers {k}, which Failures doesn't list")
    return fails


def check_failures(t, arrows):
    """Every failure the tech design's arrows name (their `Fails:` lines, for the milestone's arrows) is in Failures,
    and no arrow Failures lists is one the tech design lacks. `arrows`: {mark: its Fails text}."""
    fails, listed = [], {f["key"] for f in t["failures"]}
    for mark, text in arrows.items():
        if f"({mark})" not in listed:
            fails.append(f"failures: arrow ({mark}) fails (\"{text[:60]}\") and Failures doesn't list ({mark}): each "
                         f"failure the tech design names has a recovery journey, or a question when there is no way on")
    for k in sorted(listed):
        if k.startswith("(") and k[1:-1] not in arrows:
            fails.append(f"failures: Failures lists {k}, an arrow of this milestone the tech design gives no failure")
    return fails


def check_lines(t):
    """An estimate of source lines is 0 to MAX_LINES (an e2e task changes app code only for a bug a journey finds, so
    it is most often 0); past it only with the owner's Limit line, at least as big (its form is checked in parse)."""
    out = []
    for x in t["tasks"]:
        n, lim = x["lines"], x.get("limit")
        if n is None or 0 <= n <= (lim if lim is not None and lim >= MIN_LIMIT else MAX_LINES):
            continue
        out.append(f"lines: {x['id']} is about {n} lines: each task is {MAX_LINES} source lines at most, tests never "
                   f"counted or cut to fit, unless the owner's words lift it: `Limit: <n> lines (<where>, <date>, "
                   f"owner) \"<their words>\"` with <n> at least {n}")
    return out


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
            fails.append("waits: T1, the foundation, waits on nothing")
        elif x["id"] != "T1" and "T1" not in before.get(x["id"], set()) and t["tasks"]:
            fails.append(f"waits: {x['id']} doesn't build on T1: it waits on T1, or on a task that does")
    scenario_tasks = [x["id"] for x in t["tasks"] if not x["foundation"] and not x["e2e_task"]]
    for x in t["tasks"]:
        if x["e2e_task"]:
            missing = [k for k in scenario_tasks if k not in before.get(x["id"], set())]
            if missing:
                fails.append(f"waits: {x['id']}, an e2e task, doesn't wait on every scenario task: {', '.join(missing)}")
    for parts in groups(t).values():
        for a, b in zip(parts, parts[1:]):
            if a["id"] not in b["waits"]:
                fails.append(f"waits: {b['id']}, part {b['part'][0]} of {b['part'][1]}, doesn't wait on {a['id']}, "
                             f"the part before it")
    return fails


def check_mocks(t):
    """Each `mocks … until T<k>` has its T<k>: a scenario task after it that names the component, removes that mock
    and waits on the mocking task; each `removes the mock of … from T<j>` has its mock."""
    fails = []
    by_id = {x["id"]: x for x in t["tasks"]}
    before = reach(t)
    mocks, removes = [], []
    for x in t["tasks"]:
        builds = x["fields"].get("Builds", "")
        mocks += [(x, (svc, c), k) for c, svc, k in MOCKS.findall(builds)]
        removes += [(x, (svc, c), j) for c, svc, j in REMOVES.findall(builds)]
    for x, comp, k in mocks:
        name = f"`{comp[1]}` in `{comp[0]}`"
        if comp not in x["comps"]:
            fails.append(f"mocks: {x['id']} mocks {name} but doesn't name it in Components: the mock's client sits at "
                         f"the component's paths")
        y = by_id.get(k)
        if y is None or y["foundation"] or y["e2e_task"] or tid(k) <= tid(x["id"]):
            fails.append(f"mocks: {x['id']} mocks {name} until {k}, which is no scenario task after it")
            continue
        if (y, comp, x["id"]) not in removes:
            fails.append(f"mocks: {x['id']} mocks {name} until {k}, but {k}'s Builds doesn't say "
                         f"``; removes the mock of {name} from {x['id']}``")
        if x["id"] not in before.get(k, set()):
            fails.append(f"mocks: {k} puts the real {name} in for {x['id']}'s mock but doesn't wait on {x['id']}")
        if comp not in y["comps"]:
            fails.append(f"mocks: {k} puts the real {name} in for {x['id']}'s mock but doesn't name it in Components")
    for y, comp, j in removes:
        if not any(x["id"] == j and c == comp and k == y["id"] for x, c, k in mocks):
            fails.append(f"mocks: {y['id']} removes the mock of `{comp[1]}` in `{comp[0]}` from {j}, which mocks no "
                         f"such component until {y['id']}")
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
    fails += check_mocks(t)
    if name is not None:
        if t["name"] is not None and t["name"] != name:
            fails.append(f"form: the title names the milestone `{t['name']}`, not `{name}`")
        paths = story_paths(stories, ms_text, n) if os.path.isdir(stories) else []
        scen = {label for label, _ in load("trace", TRACE_PY).parse_stories(paths, lambda m: None).values()} \
            if paths else set()
        fails += check_scenarios(t, scen)
        fails += check_neighbours(t, scen)
        try:
            d = load("decisions", DECISIONS_PY).parse(read(os.path.join(data, "decisions.md")))
            asked = {q["id"] for q in d["questions"]}
        except OSError:
            asked = set()
        fails += check_e2e(t, scen, milestone_flows(ms_text, n), asked)
    try:
        sys_text = read(os.path.join(sys_folder, "data", "system.md"))
        fails += check_components(t, components(sys_text))
        if name is not None:
            fails += check_failures(t, arrow_failures(sys_text, ms_text, n))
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
