#!/usr/bin/env python3
"""Check design-system's output: data/system.md in the contract's form, drawn in levels, every line resting on
something that stands, each level's drawing naming what system.md names, and the owner's questions in their form.

Usage: python3 check-system.py <folder> <round> <requirements folder> [--ids <A<n>,A<n>,...>]
  folder:              holds data/system.md, its drawings (data/level-1.svg, data/level-2-<service>.svg), data/system.html
                       and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md; said.md beside it
  requirements folder: holds data/requirements.md, from write-requirements
  --ids:               the requirements added or changed since the system was written, when revising for them

Fails, each FAIL line starting with its kind:
  - form:     system.md not in the contract's form: `# System: <app>`; then `## Level 1: services and infrastructure`,
              one `## Level 2: <service>` or more, `## Built with`, `## Data`, `## How it runs`, `## How it's tested`, in
              that order and nothing else; each line in its section's form; Level 1 with a service; each Level 2 with a
              component; at least one Built with line; one How it's tested line; under a component, each endpoint block
              in its form: `  - `<endpoint>`: <what it's for> (A<n>, …).`, then `    - Request:`, `    - Response:`,
              `    - Fails:` (each with its lines under it, or ` none.`), `    - Example request: `<JSON>``,
              `    - Example response: `<JSON>``, in that order; each field `      - `<field>` (<type>,
              required|optional): <what it is>.`;
  - endpoints: a component a Level 1 arrow comes into whose Interface names no endpoint in backticks; an endpoint the
              Interface names (in backticks) with no block under it, a block whose endpoint the Interface doesn't name,
              two blocks for one endpoint; an HTTP route in an Interface outside backticks; a `{<param>}` in an
              endpoint that isn't a required request field; an example that isn't a JSON object, that holds a field
              its request or response doesn't declare (a field in an object is `<parent>.<field>`, in a list
              `<list>[].<field>`), or leaves out a required one where its parent is; a failure not
              `<status or error>: <what the caller sees>`;
  - levels:   a Level 1 arrow numbered out of turn (1, 2, 3, … once each), a Level 2 arrow lettered twice in its level;
              a `## Level 2:` naming no Level 1 service, or naming one twice; a Level 1 service with no Level 2; in a
              Level 2, a numbered arrow that isn't its Level 1 arrow (the same number, from or to one of the service's
              components, its other end the Level 1 arrow's), or a Level 1 arrow to or from the service that its Level 2
              doesn't carry by its number;
  - rests:    a line resting on nothing: a Built with line not ending `(A<n>, …)`, `(Q<n> picked)`,
              `(said: "<words>")` or `(default: <why>)`; an Owns rule or an endpoint not ending with its requirement
              ids; a Data line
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
  - tested:   the How it's tested line not `- part, attach and flow tests: <how>; flows run the app as people use it
              (<the tool>)`; chaos or performance tests named with no requirement id asking for them;
  - stands:   no stands.md in the round, or one not in its form; no said.md beside the round;
  - quote:    a quote in system.md or decisions.md resting on a said.md line stands.md doesn't list under `## Wants`
              (words `## For the tech design` keeps aside), or holding the words a `## Replaced` entry lists for its
              line; an endpoint's example JSON is data, never read as a quote;
  - term:     a `## Ruled out` term, as a whole word or phrase whatever its case, in system.md, in a drawing's text, in
              system.html's text or in decisions.md; no data/system.html;
  - decisions: data/decisions.md not in `decisions.py check`'s form; holding a proposal; a question no line of
              system.md rests on (`Q<n> picked`).
What stands is read with design-app's own `check-design.py` (parse_stands, said_lines, lines_holding, holders,
match_line, sort_said, tech_quotes, tech_words, bare, ruled_terms, terms_in, visible), never a copy. The design's
own board and screens aren't read: how the app is built and runs, and its drawings, are this design's.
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
# an endpoint block, under the component that serves it: the endpoint, then its parts, each field or failure under them
ENDPOINT = re.compile(r"^  - `([^`]+)`: (\S.*?)\.?$")
IDS = re.compile(r"^A\d+(?:, A\d+)*$")
PART = re.compile(r"^    - (Request|Response|Fails):( none\.?)?$")
FIELD = re.compile(r"^      - `([^`\s]+)` \(([^,()]+), (required|optional)\): (\S.*?)\.?$")
FAILURE = re.compile(r"^      - (\S.*?)\.?$")
EXAMPLE = re.compile(r"^    - Example (request|response): `([^`]*)`$")
PARTS = ("Request", "Response", "Fails", "Example request", "Example response")
HTTP = re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/[^\s,;]*")
TICK = re.compile(r"`([^`]+)`")
# an endpoint's example, its JSON left out where quotes are read: JSON's strings are data, not anyone's words
EXAMPLE_JSON = re.compile(r"^(    - Example (?:request|response): )`[^`]*`$", re.M)
DATA = re.compile(r"^- `([^`]+)`: (\S.*), kept in `?([^`,]+?)`?, for (A\d+(?:, A\d+)*)\.?$")
RUNS = re.compile(r"^- ([^`:][^:]*): (\S.*)$")
BUILT = re.compile(r"^- ([^`:][^:]*): (\S.*)$")
RULE = re.compile(r"^(\S.*?) \((A\d+(?:, A\d+)*)\)$")
TESTED = re.compile(r"^- part, attach and flow tests: (\S.*); flows run the app as people use it \(([^()]+)\)\.?$")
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


def parse_endpoints(comp, lines):
    """The endpoint blocks under a component: ([{name, for, ids, Request, Response, Fails, Example request, Example
    response}], form and rests FAILs). Request and Response are [fields] (none: []), each field {name, type, required,
    what}; Fails is [(status, what the caller sees)]."""
    eps, fails, ep, part = [], [], None, None

    def where():
        return f"form: `{comp}`'s endpoint `{ep['name']}`" if ep else f"form: `{comp}`'s endpoints"

    for l in lines:
        e, p, x = ENDPOINT.match(l), PART.match(l), EXAMPLE.match(l)
        if e:
            purpose, ids = tail_paren(e.group(2))
            ep = {"name": e.group(1), "for": purpose, "ids": [], "seen": []}
            if ids is None or not IDS.match(ids):
                fails.append(f"rests: `{comp}`'s endpoint `{ep['name']}` doesn't end with the requirement ids it "
                             f"serves")
            else:
                ep["ids"] = ids.split(", ")
            eps.append(ep)
            part = None
        elif ep is None:
            fails.append(f"{where()}: a line before the first `  - `<endpoint>`: <what it's for> (<ids>).`: "
                         f"{l.strip()[:60]}")
        elif p or x:
            name = p.group(1) if p else f"Example {x.group(1)}"
            want = PARTS[len(ep["seen"])] if len(ep["seen"]) < len(PARTS) else None
            if name != want:
                fails.append(f"{where()}: `{name}` where the form has "
                             + (f"`{want}`" if want else "nothing more") + f" ({', '.join(PARTS)}, in that order)")
            ep["seen"].append(name)
            if p:
                ep[name], part = [], (name if not p.group(2) else None)
                if not p.group(2):
                    ep.setdefault("open", []).append(name)
            else:
                ep[name], part = x.group(2), None
        elif part in ("Request", "Response") and l.startswith("      - "):
            f = FIELD.match(l)
            if f:
                ep[part].append({"name": f.group(1), "type": f.group(2).strip(), "required": f.group(3) == "required",
                                 "what": f.group(4)})
            else:
                fails.append(f"{where()}: a {part.lower()} field not `- `<field>` (<type>, required|optional): <what "
                             f"it is>.`: {l.strip()[:60]}")
        elif part == "Fails" and l.startswith("      - "):
            status, _, sees = FAILURE.match(l).group(1).partition(": ")
            ep["Fails"].append((status.strip(), sees.strip()))
        else:
            fails.append(f"{where()}: a line the form doesn't have: {l.strip()[:60]}")
    for ep in eps:
        for name in PARTS:
            if name not in ep["seen"]:
                fails.append(f"form: `{comp}`'s endpoint `{ep['name']}` has no `{name}:` line")
        for name in ep.pop("open", []):
            if not ep.get(name):
                fails.append(f"form: `{comp}`'s endpoint `{ep['name']}`: `{name}:` with nothing under it; write "
                             f"`{name}: none.`")
        ep.pop("seen")
    return eps, fails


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
        level2 = head.startswith("Level 2: ")
        for l in rows:
            if not l.startswith("- ") and not (level2 and l.startswith("  ")):
                fails.append(f"form: {head}: a line the form doesn't have: {l[:80]}")
        # under a Level 2, each run of indented lines is the endpoint blocks of the list line just before it
        under = []
        for l in rows:
            if l.startswith("- "):
                under.append((l, []))
            elif level2 and l.startswith("  "):
                if under:
                    under[-1][1].append(l)
                else:
                    fails.append(f"form: {head}: an endpoint line under no component: {l.strip()[:80]}")
        rows = [l for l, _ in under]
        indented = dict(under)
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
                if indented.get(l) and not (c and not a and not n):
                    fails.append(f"form: {head}: endpoint lines under a line that isn't a component: {l[:60]}")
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
                    comp["endpoints"], bad = parse_endpoints(comp["name"], indented.get(l, []))
                    fails += bad
                    for ep in comp["endpoints"]:
                        sys_["refs"].append((f"`{comp['name']}`'s `{ep['name']}`", ", ".join(ep["ids"])))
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


def objects(value, path=""):
    """Each JSON object in an example, with its path: ("", {...}) for the whole, ("feed", {...}), ("items[]", {...})
    for each object in a list, ("items[].tags[]", ...) as deep as it goes."""
    if isinstance(value, dict):
        yield path, value
        for k, v in value.items():
            yield from objects(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for v in value:
            yield from objects(v, path + "[]")


def check_example(where, kind, text, fields):
    """An example: JSON, an object, holding only the declared fields, and each required one wherever its parent is."""
    import json
    try:
        value = json.loads(text)
    except ValueError as err:
        return [f"endpoints: {where}'s example {kind} isn't JSON: {err}"]
    if not isinstance(value, dict):
        return [f"endpoints: {where}'s example {kind} isn't a JSON object `{{…}}`"]
    fails, declared = [], {f["name"]: f for f in fields}
    for path, obj in objects(value):
        for k in obj:
            name = f"{path}.{k}" if path else k
            if name not in declared:
                fails.append(f"endpoints: {where}'s example {kind} holds `{name}`, which its {kind} doesn't declare")
        for f in fields:
            parent, _, key = f["name"].rpartition(".")
            if f["required"] and parent == path and key not in obj:
                fails.append(f"endpoints: {where}'s example {kind} leaves out `{f['name']}`, which is required")
    return fails


def check_endpoints(sys_):
    """Each endpoint a component serves over a Level 1 arrow has its block, and each block is right in itself."""
    fails = []
    for lv in sys_["levels"]:
        comps = {c["name"] for c in lv["components"]}
        serving = {}
        for c in lv["carried"]:
            if c["to"] in comps:
                serving.setdefault(c["to"], c["n"])
        for comp in lv["components"]:
            name, iface = comp["name"], comp["interface"]
            named = TICK.findall(iface)
            for m in HTTP.finditer(TICK.sub("", iface)):
                fails.append(f"endpoints: `{name}`'s Interface names an endpoint outside backticks "
                             f"({m.group(0).rstrip('.')}): write each one `<endpoint>`, with its block")
            if name in serving and not named:
                fails.append(f"endpoints: `{name}` serves Level 1's ({serving[name]}) and its Interface names no "
                             f"endpoint in backticks")
            blocks = [ep["name"] for ep in comp.get("endpoints", [])]
            for n in named:
                if n not in blocks:
                    fails.append(f"endpoints: `{name}`'s Interface names `{n}`, which has no block under it")
            for n in blocks:
                if n not in named:
                    fails.append(f"endpoints: `{name}` has a block for `{n}`, which its Interface doesn't name")
            for n in sorted({n for n in blocks if blocks.count(n) > 1}):
                fails.append(f"endpoints: `{name}` has two blocks for `{n}`")
            for ep in comp.get("endpoints", []):
                where = f"`{name}`'s `{ep['name']}`"
                req = {f["name"]: f for f in ep.get("Request", [])}
                for p in re.findall(r"\{([^{}/]+)\}", ep["name"]):
                    if not (p in req and req[p]["required"]):
                        fails.append(f"endpoints: {where} takes `{{{p}}}`, which its request doesn't declare as a "
                                     f"required field")
                for kind in ("request", "response"):
                    text = ep.get(f"Example {kind}")
                    if text is not None:
                        fails += check_example(where, kind, text, ep.get(kind.capitalize(), []))
                for status, sees in ep.get("Fails", []):
                    if not status or len(sees.split()) < 2:
                        fails.append(f"endpoints: {where}'s failure `{status}` doesn't say what the caller sees: "
                                     f"`<status or error>: <what the caller sees>`")
    return fails


def check_system(sys_, req_text, decisions, new_ids=()):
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
    for rid in new_ids:
        if rid not in ids:
            fails.append(f"rests: {rid}, named as new, is no requirement")
        elif rid not in rested:
            fails.append(f"rests: {rid} is new in the requirements and no line of system.md rests on it")
    fails += check_levels(sys_)
    fails += check_endpoints(sys_)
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
        fails.append("tested: How it's tested isn't one line `- part, attach and flow tests: <how each is run>; flows "
                     "run the app as people use it (<the tool>)`")
    for l in sys_["tested"]:
        if CHAOS.search(l) and not re.search(r"\bA\d+\b", l):
            fails.append(f"tested: `{CHAOS.search(l).group(1)}` tests named with no requirement id asking for them")
    if decisions:
        for q in decisions["questions"]:
            if q["id"] not in cited:
                fails.append(f"decisions: {q['id']} is a question no line of system.md rests on (`{q['id']} picked`)")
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
        if terms:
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
    fails += check_system(sys_, req_text, decisions, new_ids)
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
    fails += check_stands([("system.md", text, True)] + drawings +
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
