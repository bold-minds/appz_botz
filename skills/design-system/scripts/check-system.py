#!/usr/bin/env python3
"""Check design-system's output: data/system.md in the contract's form, drawn in levels, every line resting on
something that stands, each level's drawing naming what system.md names, and the owner's questions in their form.

Usage: python3 check-system.py <folder> <round> <requirements folder> [--ids <A<n>,A<n>,...>]
  folder:              holds data/system.md, its drawings (data/level-1.svg, data/level-2-<service>.svg), each API
                       design-api wrote (data/api-<service>.md), data/system.html and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md; said.md beside it
  requirements folder: holds data/requirements.md, from write-requirements
  --ids:               the requirements added or changed since the system was written, when revising for them

Fails, each FAIL line starting with its kind:
  - form:     system.md not in the contract's form: `# System: <app>`; then `## Level 1: services and infrastructure`,
              one `## Level 2: <service>` or more, `## Built with`, `## Data`, `## How it runs`, `## How it's tested`, in
              that order and nothing else; each line in its section's form (no line indented under another: an
              endpoint's block is design-api's, in its API); Level 1 with a service; each Level 2 with a component; at
              least one Built with line; one How it's tested line;
  - endpoints: a service a Level 1 arrow brings calls into with no API from design-api (data/api-<the service's name,
              lower case, each run of other characters a hyphen>.md), or one whose API fails design-api's
              `check-api.py` (its FAILs given here, each with the API's file and its own kind; its `rests:` and
              `term:` FAILs given under those kinds); an API of a service no Level 1 arrow brings calls into, or of no
              service; an HTTP route in system.md, which is the API's to name;
  - levels:   a Level 1 arrow numbered out of turn (1, 2, 3, … once each), a Level 2 arrow lettered twice in its level;
              a `## Level 2:` naming no Level 1 service, or naming one twice; a Level 1 service with no Level 2; in a
              Level 2, a numbered arrow that isn't its Level 1 arrow (the same number, from or to one of the service's
              components, its other end the Level 1 arrow's), or a Level 1 arrow to or from the service that its Level 2
              doesn't carry by its number;
  - rests:    a line resting on nothing: a Built with line not ending `(A<n>, …)`, `(Q<n> picked)`,
              `(said: "<words>")` or `(default: <why>)`; a Built with choice that is code we write ourselves (`of
              our own`, `our own code`, `hand-written`, `hand-rolled`, `written by us`, `home-grown`) resting on a
              `default:`, which is never a reason for our own code; an Owns rule not ending with its requirement ids; a Data line
              with no `for A<n>, …`; a How it runs line not ending with its ids, picks or `said: "<words>"`; an id that
              is no requirement; a `Q<n> picked` with no Q<n> in decisions.md; with --ids, a named id that is no
              requirement, or that no line of system.md rests on;
  - tech:     a line stands.md keeps under `## For the tech design` (the owner's words on how or where the app is
              built or runs) that no line of system.md and no question in decisions.md quotes: each is honoured by a
              `said: "<words>"` rest or a question's pick;
  - one part: a requirement id owned by two components: each rule sits in exactly one component;
  - names:    a Level 1 arrow from or to no Level 1 box; a Level 2 lettered arrow from or to no component of its
              service; data kept in no component; two boxes of one name, at either level;
  - diagram:  a level with no drawing (data/level-1.svg; data/level-2-<the service's name, lower case, each run of
              other characters a hyphen>.svg), one that isn't SVG, one holding Mermaid; a drawing whose boxes
              (`<text class="box">`) aren't the names its level gives (Level 1: its boxes; Level 2: its components and
              the other end of each numbered arrow), every one and no other; or whose arrow marks (`<text
              class="arrow">`) aren't its level's numbers and letters, every one and no other;
  - tested:   the How it's tested line not `- unit, behavior and e2e tests: <how unit tests run>; behavior and e2e tests
              run against the app's programs started by Docker Compose, restarted on empty data before each scenario;
              behavior tests run each scenario's Given/When/Then word for word (<the tools>); e2e tests run the app as
              people use it (<the tool>)` (an app with no program that keeps running says `behavior and e2e tests run
              the built command, an app with no program that keeps running` instead of the Compose clause; after it,
              ``; `<outside box>` faked by <the mock server>, its mocks as files`` once per outside web service a
              program calls); chaos or performance tests named with no requirement id asking for them; a box faked
              that is no outside box of Level 1 (the mock server fakes any service a behavior test mocks, but a
              piece we build only in a task built ahead of it, which plan-tasks plans, never on this line);
  - stands:   no stands.md in the round, or one not in its form; no said.md beside the round;
  - quote:    a quote in system.md, an API or decisions.md resting on a said.md line stands.md doesn't list under
              `## Wants` (words `## For the tech design` keeps aside), or holding the words a `## Replaced` entry lists
              for its line; an API's example and error shape JSON are data, never read as a quote;
  - term:     a `## Ruled out` term, as a whole word or phrase whatever its case, in system.md, in a drawing's text, in
              system.html's text or in decisions.md; no data/system.html;
  - decisions: data/decisions.md not in `decisions.py check`'s form; holding a proposal; a question no line of
              system.md rests on (`Q<n> picked`).
What stands is read with design-app's own `check-design.py` (parse_stands, said_lines, lines_holding, holders,
match_line, sort_said, tech_quotes, tech_words, bare, ruled_terms, terms_in, visible), and each API with design-api's
own `check-api.py` (check, refs, api_name), never a copy. The design's own board and screens aren't read: how the app
is built and runs, and its drawings, are this design's.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import html
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
QUOTE = r'"((?:[^"\\]|\\.)*)"'
LEVEL1 = "Level 1: services and infrastructure"
AFTER = ("Built with", "Data", "How it runs", "How it's tested")
KINDS = ("service", "infrastructure", "outside")
# a rest: a requirement, an answered question, or the owner's words stands.md keeps for the tech design
REF = r'(?:A\d+|Q\d+ (?:picked|answered)|said: "(?:[^"\\]|\\.)+")'
REFS = re.compile(r"^" + REF + r"(?:, " + REF + r")*$")
BOX = re.compile(r"^- `([^`]+)` \((" + "|".join(KINDS) + r")\): (\S.*?)\.?$")
NUMBERED = re.compile(r"^- \((\d+)\) `([^`]+)` -> `([^`]+)`, ([^:]+?): (\S.*?)\. Fails: (\S.*?)\.?$")
COMPONENT = re.compile(r"^- `([^`]+)`: (\S.*?)\.(?: Owns: (\S.*?)\.)? Interface: (\S.*?)\.?$")
LETTERED = re.compile(r"^- \(([a-z]{1,2})\) `([^`]+)` -> `([^`]+)`, (calls|events): (\S.*?)\. Fails: (\S.*?)\.?$")
CARRIED = re.compile(r"^- \((\d+)\) `([^`]+)` -> `([^`]+)`\.?$")
HTTP = re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/[^\s,;`]*")
CHECK_API = os.path.join(HERE, "..", "..", "design-api", "scripts", "check-api.py")
# an API's examples and its error shape, their JSON left out where quotes are read: JSON's strings are data, not
# anyone's words
EXAMPLE_JSON = re.compile(r"^(    - Example (?:request|response): |- Shape: )`[^`]*`$", re.M)
DATA = re.compile(r"^- `([^`]+)`: (\S.*), kept in `?([^`,]+?)`?, for (A\d+(?:, A\d+)*)\.?$")
RUNS = re.compile(r"^- ([^`:][^:]*): (\S.*)$")
BUILT = re.compile(r"^- ([^`:][^:]*): (\S.*)$")
# a choice that is code we write ourselves: it needs a reason of its own (a requirement, a pick, the owner's words),
# never a default (the owner, December 10th, 2026: "it seems like we are not leaning into using popular libraries")
OWN = re.compile(r"\b(?:of our own|our own code|hand-?written|hand-?rolled|written (?:by us|ourselves)|home-?grown)\b",
                 re.I)
RULE = re.compile(r"^(\S.*?) \((A\d+(?:, A\d+)*)\)$")
TESTED = re.compile(r"^- unit, behavior and e2e tests: (\S.*); (?:behavior and e2e tests run against the app's programs "
                    r"started by Docker Compose, restarted on empty data before each scenario|behavior and e2e tests "
                    r"run the built command, an app with no program that keeps running)"
                    r"(?:; `[^`]+` faked by [^;()`]+, its mocks as files)*; behavior tests run each "
                    r"scenario's Given/When/Then word for word \(([^()]+)\); e2e tests run the app as people use it "
                    r"\(([^()]+)\)\.?$")
# an outside web service a program calls, faked in behavior and e2e tests by a widely used mock server (the owner,
# December 11th, 2026); the same mock server fakes any service a behavior test mocks, internal or external (December
# 12th, 2026), but a piece we build is mocked only in a task built ahead of it, so this line names outside boxes alone
FAKED = re.compile(r"; `([^`]+)` faked by [^;()`]+, its mocks as files(?=;)")
REQ = re.compile(r"^\*\*(A\d+)\. .+\.\*\*\s*$", re.M)
CHAOS = re.compile(r"(?<!\w)(chaos|perf|performance|load[- ]test\w*|stress[- ]test\w*)(?!\w)", re.I)
MARKED = re.compile(r"<text\b([^>]*)>(.*?)</text\s*>", re.S | re.I)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def drawing_name(level):
    """The drawing a level is drawn in: `level-1.svg`, or `level-2-<service, lower case, other runs a hyphen>.svg`."""
    if level is None:
        return "level-1.svg"
    return "level-2-" + (re.sub(r"[^a-z0-9]+", "-", level.lower()).strip("-") or "service") + ".svg"


def tail_paren(s):
    """(text before, inside) of the parenthesis that closes s, matched by depth; (s, None) when s doesn't end ')'."""
    s = s.rstrip()
    if s.endswith(")."):
        s = s[:-1]
    if not s.endswith(")"):
        return s, None
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(s[i], 0)
        if depth == 0:
            return s[:i].rstrip(), s[i + 1:-1]
    return s, None


def sections(text):
    """[(heading, [lines])] for each `## ` heading, in order; lines before the first are under None."""
    out, head, cur = [], None, []
    for line in text.splitlines():
        if line.startswith("## "):
            out.append((head, cur))
            head, cur = line[3:].strip(), []
        else:
            cur.append(line)
    out.append((head, cur))
    return out


def parse(text):
    """The system as check-system.py reads it, and the form FAILs found reading it."""
    fails = []
    sys_ = {"app": None, "boxes": [], "arrows": [], "levels": [], "built": [], "data": [], "runs": [], "tested": [],
            "refs": []}  # refs: (where, ref text) for every id or question a line rests on
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    m = re.fullmatch(r"# System: (\S.*)", first.rstrip())
    if not m:
        fails.append("form: the first line isn't `# System: <app>`")
    else:
        sys_["app"] = m.group(1).strip()
    for l in lines:
        if re.match(r"^#{1,6} ", l) and not l.startswith("## ") and l.rstrip() != first.rstrip():
            fails.append(f"form: a heading the form doesn't have: {l[:60]}")
    secs = sections(text)
    if any(l.strip() for l in secs[0][1] if l.rstrip() != first.rstrip() and not l.startswith("#")):
        fails.append(f"form: text before `## {LEVEL1}`")
    heads = [h for h, _ in secs[1:]]
    shape = ["1" if h == LEVEL1 else "2" if re.fullmatch(r"Level 2: \S.*", h) else h for h in heads]
    while len(shape) > 2 and shape[1] == shape[2] == "2":
        shape.pop(1)
    if shape != ["1", "2", *AFTER]:
        fails.append(f"form: the sections are {heads}, not `{LEVEL1}`, `Level 2: <service>` for each service, "
                     f"{', '.join(AFTER)}")
    for head, body in secs[1:]:
        rows = [l.rstrip() for l in body if l.strip()]
        for l in rows:
            if not l.startswith("- "):
                fails.append(f"form: {head}: a line the form doesn't have: {l[:80]}"
                             + (" (an endpoint's block is design-api's, in the service's API)"
                                if l.startswith("  ") and head.startswith("Level 2: ") else ""))
        rows = [l for l in rows if l.startswith("- ")]
        if head == LEVEL1:
            for l in rows:
                b, a = BOX.match(l), NUMBERED.match(l)
                if b:
                    sys_["boxes"].append({"name": b.group(1), "kind": b.group(2), "what": b.group(3)})
                elif a:
                    sys_["arrows"].append({"n": a.group(1), "from": a.group(2), "to": a.group(3), "how": a.group(4),
                                           "what": a.group(5), "fails": a.group(6)})
                else:
                    fails.append(f"form: Level 1: a line not `- `<box>` (service|infrastructure|outside): <what it "
                                 f"is>.` or `- (<n>) `<box>` -> `<box>`, <how it crosses>: <what crosses>. Fails: "
                                 f"<what happens>.`: {l[:80]}")
            if not any(b["kind"] == "service" for b in sys_["boxes"]):
                fails.append("form: Level 1 has no service")
        elif head.startswith("Level 2: "):
            lv = {"service": head[len("Level 2: "):].strip(), "components": [], "arrows": [], "carried": []}
            for l in rows:
                c, a, n = COMPONENT.match(l), LETTERED.match(l), CARRIED.match(l)
                if a:
                    lv["arrows"].append({"mark": a.group(1), "from": a.group(2), "to": a.group(3),
                                         "kind": a.group(4), "what": a.group(5), "fails": a.group(6)})
                elif n:
                    lv["carried"].append({"n": n.group(1), "from": n.group(2), "to": n.group(3)})
                elif c:
                    comp = {"name": c.group(1), "job": c.group(2), "owns": [], "interface": c.group(4)}
                    for rule in (r.strip() for r in (c.group(3) or "").split("; ") if r.strip()):
                        r = RULE.match(rule)
                        if not r:
                            fails.append(f"rests: `{comp['name']}` owns a rule with no requirement ids: {rule[:60]}")
                            continue
                        comp["owns"].append({"rule": r.group(1), "ids": r.group(2).split(", ")})
                        sys_["refs"].append((f"`{comp['name']}`", r.group(2)))
                    lv["components"].append(comp)
                else:
                    fails.append(f"form: {head}: a line not `- `<component>`: <its one job>. Owns: <rules>. "
                                 f"Interface: <what it offers>.`, `- (<letter>) `<component>` -> `<component>`, "
                                 f"calls|events: <what crosses>. Fails: <what happens>.` or `- (<n>) `<from>` -> "
                                 f"`<to>`.`: {l[:80]}")
            if not lv["components"]:
                fails.append(f"form: {head} has no component")
            sys_["levels"].append(lv)
        elif head == "Built with":
            for l in rows:
                b = BUILT.match(l)
                if not b:
                    fails.append(f"form: Built with: a line not `- <what>: <the choice> (<what it rests on>)`: {l[:80]}")
                    continue
                choice, inside = tail_paren(b.group(2))
                sys_["built"].append({"what": b.group(1).strip(), "choice": choice, "rests": inside})
                if inside is None or not (REFS.match(inside) or re.match(r"^default: \S", inside)):
                    fails.append(f"rests: Built with `{b.group(1).strip()}` doesn't end `(A<n>, …)`, `(Q<n> picked)`, "
                                 f"`(said: \"<words>\")` or `(default: <why>)`")
                elif REFS.match(inside):
                    sys_["refs"].append((f"Built with `{b.group(1).strip()}`", inside))
                elif OWN.search(choice):
                    fails.append(f"rests: Built with `{b.group(1).strip()}` is built by us on a `default:`: name the "
                                 f"widely used library for the job, or rest the choice on a requirement, a question "
                                 f"or the owner's words that ask for our own")
        elif head == "Data":
            for l in rows:
                d = DATA.match(l)
                if not d:
                    fails.append(f"form: Data: a line not `- `<what is kept>`: <its fields>, kept in `<component>`, "
                                 f"for <requirement ids>.`: {l[:80]}")
                    continue
                sys_["data"].append({"what": d.group(1), "fields": d.group(2), "part": d.group(3).strip(),
                                     "ids": d.group(4).split(", ")})
                sys_["refs"].append((f"Data `{d.group(1)}`", d.group(4)))
        elif head == "How it runs":
            for l in rows:
                r = RUNS.match(l)
                if not r:
                    fails.append(f"form: How it runs: a line not `- <how people get, open or update it>: <how> "
                                 f"(<requirement ids>)`: {l[:80]}")
                    continue
                how, inside = tail_paren(r.group(2))
                sys_["runs"].append({"what": r.group(1).strip(), "how": how, "rests": inside})
                if inside is None or not REFS.match(inside):
                    fails.append(f"rests: How it runs `{r.group(1).strip()}` doesn't end with the requirement ids it "
                                 f"serves, the picks or the `said: \"<words>\"` it rests on")
                else:
                    sys_["refs"].append((f"How it runs `{r.group(1).strip()}`", inside))
        elif head == "How it's tested":
            sys_["tested"] = rows
    if "Built with" in heads and not sys_["built"]:
        fails.append("form: Built with has no line")
    return sys_, fails


def split_refs(refs):
    """A line's rests, one each: `A2`, `Q1 picked`, `said: "<words>"` (whose words may hold commas)."""
    return [m.group(0) for m in re.finditer(REF, refs)]


def check_levels(sys_):
    """The levels: numbers and letters in turn, a Level 2 for each service, each Level 1 arrow carried by its number."""
    fails = []
    nums = [a["n"] for a in sys_["arrows"]]
    if nums != [str(i) for i in range(1, len(nums) + 1)]:
        fails.append(f"levels: the Level 1 arrows are numbered {', '.join(nums)}, not 1, 2, 3, … once each")
    services = [b["name"] for b in sys_["boxes"] if b["kind"] == "service"]
    drawn = [lv["service"] for lv in sys_["levels"]]
    for s in drawn:
        if s not in services:
            fails.append(f"levels: `Level 2: {s}` names no Level 1 service")
    for s in sorted({s for s in drawn if drawn.count(s) > 1}):
        fails.append(f"levels: `Level 2: {s}` is there twice")
    for s in services:
        if s not in drawn:
            fails.append(f"levels: the service `{s}` has no Level 2")
    for lv in sys_["levels"]:
        s, comps = lv["service"], {c["name"] for c in lv["components"]}
        marks = [a["mark"] for a in lv["arrows"]]
        for m in sorted({m for m in marks if marks.count(m) > 1}):
            fails.append(f"levels: Level 2 {s} letters two arrows ({m})")
        by_n = {a["n"]: a for a in sys_["arrows"]}
        for c in lv["carried"]:
            a = by_n.get(c["n"])
            ok = a is not None and ((a["from"] == s and c["from"] in comps and c["to"] == a["to"])
                                    or (a["to"] == s and c["to"] in comps and c["from"] == a["from"]))
            if not ok:
                fails.append(f"levels: Level 2 {s}'s ({c['n']}) `{c['from']}` -> `{c['to']}` isn't its Level 1 arrow "
                             f"({c['n']}) from or to one of its components")
        carried = {c["n"] for c in lv["carried"]}
        for a in sys_["arrows"]:
            if s in (a["from"], a["to"]) and a["n"] not in carried:
                fails.append(f"levels: Level 1's ({a['n']}) `{a['from']}` -> `{a['to']}` leaves {s}, and its Level 2 "
                             f"doesn't carry it by its number")
    return fails


def called(sys_):
    """Each service a Level 1 arrow brings calls into, in Level 1's order."""
    services = [b["name"] for b in sys_["boxes"] if b["kind"] == "service"]
    return [s for s in services if any(a["to"] == s for a in sys_["arrows"])]


def check_apis(sys_, text, folder, rnd, req_folder):
    """Each service other parts call has its API, from design-api, passing design-api's own check; no other API is
    there; no HTTP route is named in system.md. (FAILs, the APIs' rests, [(file, text)] of each API there)."""
    fails, rests, texts = [], [], []
    ca = load("check_api", CHECK_API)
    data = os.path.join(folder, "data")
    wanted = {ca.api_name(s): s for s in called(sys_)}
    services = {ca.api_name(b["name"]): b["name"] for b in sys_["boxes"] if b["kind"] == "service"}
    for name in sorted(n for n in os.listdir(data) if n.startswith("api-") and n.endswith(".md")) \
            if os.path.isdir(data) else []:
        if name not in wanted:
            fails.append(f"endpoints: data/{name} is the API of " + (f"`{services[name]}`, which no Level 1 arrow "
                         f"brings calls into" if name in services else "no Level 1 service"))
    for name, service in wanted.items():
        found, api = ca.check(folder, service, rnd, req_folder)
        if api is None:
            fails.append(f"endpoints: `{service}` takes calls over a Level 1 arrow and has no API: run design-api for "
                         f"it (data/{name})")
            continue
        texts.append((name, read(os.path.join(data, name))))
        rests += ca.refs(api)
        for f in found:
            kind, _, msg = f.partition(": ")
            fails.append(f"{kind}: {name}: {msg}" if kind in ("rests", "term") else f"endpoints: {name}: {f}")
    for n, line in enumerate(text.splitlines(), 1):
        for m in HTTP.finditer(line):
            fails.append(f"endpoints: system.md line {n} names {m.group(0).rstrip('.')}: an endpoint is its API's to "
                         f"name, from design-api")
    return fails, rests, texts


def check_system(sys_, req_text, decisions, new_ids=(), api_rests=()):
    fails = []
    ids = set(REQ.findall(req_text))
    qs = {q["id"] for q in decisions["questions"]} if decisions else set()
    cited, rested = set(), set()
    for where, refs in sys_["refs"]:
        for r in split_refs(refs):
            if r.startswith("said: "):
                continue  # the owner's words: the tech check holds them to stands.md
            rid = r.split(" ")[0]
            rested.add(rid)
            if rid.startswith("A") and rid not in ids:
                fails.append(f"rests: {where} names {rid}, which is no requirement")
            if rid.startswith("Q"):
                cited.add(rid)
                if rid not in qs:
                    fails.append(f"rests: {where} rests on {r}, but decisions.md has no {rid}")
    # an API's own rests are design-api's check; here they count as lines resting on an id or a question
    for _, refs in api_rests:
        for r in split_refs(refs):
            if not r.startswith("said: "):
                rested.add(r.split(" ")[0])
                if r.startswith("Q"):
                    cited.add(r.split(" ")[0])
    for rid in new_ids:
        if rid not in ids:
            fails.append(f"rests: {rid}, named as new, is no requirement")
        elif rid not in rested:
            fails.append(f"rests: {rid} is new in the requirements and no line of system.md or an API rests on it")
    fails += check_levels(sys_)
    # each rule in exactly one component
    comps = [c for lv in sys_["levels"] for c in lv["components"]]
    owner = {}
    for c in comps:
        for o in c["owns"]:
            for i in o["ids"]:
                owner.setdefault(i, [])
                if c["name"] not in owner[i]:
                    owner[i].append(c["name"])
    for i, cs in owner.items():
        if len(cs) > 1:
            fails.append(f"one part: {i} is owned by {', '.join(f'`{c}`' for c in cs)}: each rule sits in one component")
    boxes = [b["name"] for b in sys_["boxes"]]
    names = boxes + [c["name"] for c in comps]
    for n in sorted({n for n in names if names.count(n) > 1}):
        fails.append(f"names: two boxes named `{n}`")
    for a in sys_["arrows"]:
        for end in (a["from"], a["to"]):
            if end not in boxes:
                fails.append(f"names: Level 1's ({a['n']}) `{a['from']}` -> `{a['to']}` names `{end}`, which is no "
                             f"Level 1 box")
    for lv in sys_["levels"]:
        mine = {c["name"] for c in lv["components"]}
        for a in lv["arrows"]:
            for end in (a["from"], a["to"]):
                if end not in mine:
                    fails.append(f"names: Level 2 {lv['service']}'s ({a['mark']}) `{a['from']}` -> `{a['to']}` names "
                                 f"`{end}`, which is no component of it")
    for d in sys_["data"]:
        if d["part"] not in {c["name"] for c in comps}:
            fails.append(f"names: `{d['what']}` is kept in `{d['part']}`, which is no component")
    # the test layers
    if len(sys_["tested"]) != 1 or not TESTED.match(sys_["tested"][0]):
        fails.append("tested: How it's tested isn't one line `- unit, behavior and e2e tests: <how unit tests run>; "
                     "behavior and e2e tests run against the app's programs started by Docker Compose, restarted on "
                     "empty data before each scenario; behavior tests run each scenario's Given/When/Then word for "
                     "word (<the tools>); e2e tests run the app as people use it (<the tool>)`")
    for l in sys_["tested"]:
        if CHAOS.search(l) and not re.search(r"\bA\d+\b", l):
            fails.append(f"tested: `{CHAOS.search(l).group(1)}` tests named with no requirement id asking for them")
        outside = {b["name"] for b in sys_["boxes"] if b["kind"] == "outside"}
        for box in FAKED.findall(l):
            if box not in outside:
                fails.append(f"tested: `{box}` is faked by a mock server, but it is no outside box of Level 1: a "
                             f"piece we build runs real here, mocked only in a task built ahead of it (plan-tasks)")
    if decisions:
        for q in decisions["questions"]:
            if q["id"] not in cited:
                fails.append(f"decisions: {q['id']} is a question no line of system.md or an API rests on "
                             f"(`{q['id']} picked`)")
    return fails


def svg_text(svg, cd):
    return " ".join(cd.visible(svg).split())


def marked(svg, cls):
    """The text of each `<text class="<cls>">` in a drawing, its spaces evened out."""
    out = []
    for attrs, inner in MARKED.findall(svg):
        c = re.search(r"""\bclass\s*=\s*["']([^"']*)["']""", attrs)
        if c and cls in c.group(1).split():
            out.append(" ".join(html.unescape(re.sub(r"<[^>]*>", " ", inner)).split()))
    return out


def levels_drawn(sys_):
    """[(drawing file, the level's name for messages, its box names, its arrow marks)], Level 1 first."""
    out = [(drawing_name(None), "Level 1", [b["name"] for b in sys_["boxes"]], [a["n"] for a in sys_["arrows"]])]
    for lv in sys_["levels"]:
        comps = [c["name"] for c in lv["components"]]
        ends = [c["to"] if c["from"] in comps else c["from"] for c in lv["carried"]]
        out.append((drawing_name(lv["service"]), f"Level 2 {lv['service']}", list(dict.fromkeys(comps + ends)),
                    [a["mark"] for a in lv["arrows"]] + [c["n"] for c in lv["carried"]]))
    return out


def check_diagrams(sys_, data, cd):
    fails = []
    for name, level, boxes, marks in levels_drawn(sys_):
        p = os.path.join(data, name)
        if not os.path.isfile(p):
            fails.append(f"diagram: {level} has no data/{name}: its boxes and arrows, drawn by hand")
            continue
        svg = read(p)
        if not (cd.SVG_START.match(svg) and svg.rstrip().endswith("</svg>")):
            fails.append(f"diagram: {name} isn't SVG")
        if re.search(r"mermaid", svg, re.I):
            fails.append(f"diagram: {name} holds Mermaid: draw it by hand")
        drawn = marked(svg, "box")
        for b in boxes:
            if b not in drawn:
                fails.append(f"diagram: {name} doesn't draw the box `{b}` (`<text class=\"box\">{b}</text>`)")
        for b in drawn:
            if b not in boxes:
                fails.append(f"diagram: {name} draws a box `{b}` that {level} doesn't name")
        shown = marked(svg, "arrow")
        for m in marks:
            if m not in shown:
                fails.append(f"diagram: {name} doesn't mark the arrow ({m}) (`<text class=\"arrow\">{m}</text>`)")
        for m in shown:
            if m not in marks:
                fails.append(f"diagram: {name} marks an arrow ({m}) that {level} doesn't have")
    return fails


def page_text(page, cd):
    """system.html's text: what it shows. The page's own fixed wording (`class="lede"` / `class="sub"`) is the
    skill's, not the app's, and is left out."""
    page = re.sub(r'<p class="(?:lede|sub)">.*?</p>', "", page, flags=re.S)
    return cd.visible(page)


def check_stands(texts, rnd, cd):
    """texts: [(name, text, quotes are checked)]."""
    p = os.path.join(rnd, "stands.md")
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(p):
        return [f"stands: no stands.md in {rnd}: what stands, from design-app"]
    if not os.path.isfile(said_path):
        return [f"stands: no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    st = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", st.lstrip().splitlines()[0] if st.strip() else "")
    secs, form = cd.parse_stands(st, head.group(1) if head else "<app>")
    if form:
        return [f"stands: {f}" for f in form]
    lines = cd.said_lines(read(said_path))
    where_of, _ = cd.sort_said(secs, lines)  # stands.md's own misses are design-app's check to report
    replaced = [(i, cd.norm(e["quote"]).lower().strip(" .,;:!")) for e in secs["Replaced"]
                for i in (cd.match_line(e["quote"], e["where"], lines) or [])]
    tq = cd.tech_quotes(secs, lines)
    terms = cd.ruled_terms(secs)
    fails = []
    # every line stands.md keeps for the tech design is honoured: quoted by a line of system.md or by a question
    quoted = {cd.bare(m.group(1)) for name, text, quotes in texts if quotes and text
              for m in re.finditer(QUOTE, EXAMPLE_JSON.sub(r"\1", text))}
    for e in secs.get(cd.TECH, []):
        words = cd.bare(e["quote"])
        if not any(words in q or (len(q.split()) > 1 and q in words) for q in quoted):
            fails.append(f"tech: \"{e['quote'][:60]}\" ({e['where'][:50]}), which stands.md keeps for the tech "
                         "design, is quoted by no line of system.md and no question: honour it with a "
                         "`said: \"<words>\"` rest or a question's pick")
    for name, text, quotes in texts:
        if text is None:
            continue
        words = EXAMPLE_JSON.sub(r"\1", text)
        for m in re.finditer(r'\bsaid: ' + QUOTE, words) if quotes else ():
            if not cd.holders(cd.norm(m.group(1)), lines):
                fails.append(f"quote: {name}: said: \"{m.group(1)[:60]}\" rests on words no line of said.md holds")
        for m in re.finditer(QUOTE + r"(?: \(([^()]*(?:\([^()]*\)[^()]*)*)\))?", words) if quotes else ():
            q = cd.norm(m.group(1))
            if len(q.strip(" .,;:!")) < 2:
                continue
            hits = cd.lines_holding(q, m.group(2), lines) if m.group(2) else []
            hits = hits or cd.holders(q, lines)
            if not hits:
                continue  # words on no said.md line: a name the system uses, not a quote
            got = set().union(*(where_of.get(i, set()) for i in hits))
            ql = q.lower().strip(" .,;:!")
            moot = any(i in hits and (rq in ql or ql in rq) for i, rq in replaced)
            if cd.tech_words(q, hits, tq):
                continue  # the owner's words for the tech design: this design's to honour
            if moot or ("Replaced" in got and "Wants" not in got):
                fails.append(f"quote: {name}: \"{q[:60]}\" rests on words stands.md lists under ## Replaced")
            elif "Wants" not in got:
                fails.append(f"quote: {name}: \"{q[:60]}\" quotes a line that isn't under stands.md's ## Wants "
                             f"or ## {cd.TECH}")
        if terms and not name.startswith("api-"):  # an API's terms are design-api's check, given here as term:
            if name == "system.md":
                for n, line in enumerate(text.splitlines(), 1):
                    found = cd.terms_in(cd.norm(line), terms)
                    if found:
                        fails.append(f"term: system.md line {n} uses a Ruled out term: {', '.join(found)}")
            else:
                found = cd.terms_in(cd.norm(text), terms)
                if found:
                    fails.append(f"term: {name} uses a Ruled out term: {', '.join(found)}")
    return fails


def check(folder, rnd, req_folder, new_ids=()):
    data = os.path.join(folder, "data")
    cd = load("check_design", CHECK_DESIGN)
    dec = load("decisions", DECISIONS_PY)
    try:
        text = read(os.path.join(data, "system.md"))
    except OSError:
        return ["form: no data/system.md"]
    try:
        req_text = read(os.path.join(req_folder, "data", "requirements.md"))
    except OSError:
        return [f"rests: no {os.path.join(req_folder, 'data', 'requirements.md')}"]
    sys_, fails = parse(text)
    decisions, dec_text = None, None
    try:
        dec_text = read(os.path.join(data, "decisions.md"))
        decisions = dec.parse(dec_text)
        fails += [f"decisions: {p}" for p in (dec.problems(decisions) if decisions["title"]
                                              else ["no `# Decisions: <app>` title"])]
        for p in decisions["proposals"]:
            fails.append(f"decisions: decisions.md holds proposal {p['id']}: only the hard-to-undo choices go to the "
                         f"owner, as questions")
    except OSError:
        fails.append("decisions: no data/decisions.md: write it even when it holds no question")
    api_fails, api_rests, apis = check_apis(sys_, text, folder, rnd, req_folder)
    fails += check_system(sys_, req_text, decisions, new_ids, api_rests) + api_fails
    fails += check_diagrams(sys_, data, cd)
    try:
        page = page_text(read(os.path.join(data, "system.html")), cd)
    except OSError:
        page = None
        fails.append("term: no data/system.html: system_page.py builds it from system.md and its drawings")
    drawings = []
    for name, _, _, _ in levels_drawn(sys_):
        try:
            drawings.append((f"{name}'s text", svg_text(read(os.path.join(data, name)), cd), False))
        except OSError:
            pass
    fails += check_stands([("system.md", text, True)] + [(n, t, True) for n, t in apis] + drawings +
                          [("system.html's text", page, False), ("decisions.md", dec_text, True)], rnd, cd)
    return fails


if __name__ == "__main__":
    args, new_ids = sys.argv[1:], []
    if len(args) == 5 and args[3] == "--ids":
        new_ids, args = [i.strip() for i in args[4].split(",") if i.strip()], args[:3]
    if len(args) != 3:
        print(__doc__)
        sys.exit(2)
    fails = check(args[0], args[1].rstrip("/") or "/", args[2], new_ids)
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
