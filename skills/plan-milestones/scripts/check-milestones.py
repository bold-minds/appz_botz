#!/usr/bin/env python3
"""Check plan-milestones' output: data/milestones.md in the contract's form, cut against the tech design's real parts,
and nothing in the plan resting on what no longer stands.

Usage: python3 check-milestones.py <folder> <round> <requirements folder> <system folder>
       python3 check-milestones.py --approved <folder>
  folder:              holds data/milestones.md, data/plan.html and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md; said.md beside it
  requirements folder: holds data/requirements.md, from write-requirements
  system folder:       holds data/system.md, the tech design, and its data/decisions.md, from design-system
  --approved:          only whether the owner's approval stands for the plan, one line, exit 0 when it does:
    `Approved: yes: "Approved: all" in approved.md; the plan is as approved`
    `Approved: yes: carried over; only parts and arrows renamed to the tech design's since`
    `Approved: yes: carried over; only parts and arrows renamed to the tech design's, and its answered Q<n>, …
     applied, since`
    `Approved: no: <why>`
    It stands when data/approved.md holds the owner's `"Approved: all"` line and data/milestones.md is
    data/approved-milestones.md, the plan as approved, but for its parts and arrows: each milestone's number, name,
    `After it`, `Requirements:`, `Flows:` and `Frame:` lines, the requirements under Not in any milestone yet and the
    defaults taken as they were. A revision that only names the parts and arrows as the tech design does carries the
    approval. So does one that only applies the tech design's answered questions (owner, December 8th, 2026: what
    they settled drops out downstream, never re-asked): each section changed besides its parts and arrows (a
    milestone, Not in any milestone yet, Defaults taken) has a line in data/changes.md
    `- settled by the tech design's Q<n> (<its answer>), <M<n>|Not in any milestone yet|Defaults taken>: <what>`;
    the full check holds each such Q<n> to the tech design's answer (settled:). After any other change the owner
    approves again.

Fails, each FAIL line starting with its kind:
  - form:     milestones.md not in the contract's form: `# Milestones: <app>`; then `## Milestone 1: <name>` up to
              `## Milestone N: <name>`, each `After it, <who> can: <what>`, `Requirements: A<n>, …`, `Flows:`,
              `Parts:` (`- adds|changes `<component>` in `<service>`: <what>`), an optional `Arrows:`
              (`- adds|changes (<n or letter>) `<from>` -> `<to>`: <what crosses>`), and in Milestone 1 only,
              `Frame:`, each with at least one line in its form where the form has one; `## Not in any milestone yet`
              (requirements, components and arrows, each line in its form); `## Defaults taken` (`- <what>: <why>`),
              and nothing else: no `## The whole app` section (the whole app is the tech design's system.md), and no
              `## Cross-cutting` section (owner, December 7th, 2026: "remove it"; its rows only repeated Frame lines
              and requirements a milestone already holds);
  - system:   no system.md in the system folder; the tech design not ready: check-system.py failing on it, or a
              question open in its decisions.md (design-system's finish.py prints `Ready: yes` only without either);
  - parts:    a part, in a milestone or under Not in any milestone yet, that isn't a component the tech design's
              `## Level 2: <service>` has, in that service;
  - arrows:   an arrow, in a milestone or under Not in any milestone yet, that isn't the tech design's: a number no
              Level 1 arrow has, a letter no Level 2 arrow has, or ends that aren't that arrow's;
  - built:    a component or arrow of the tech design no milestone adds and Not in any milestone yet doesn't list, or
              one both added and listed; a requirement a component owns placed in a milestone before the one that
              adds the component, or placed while the component waits under Not in any milestone yet;
  - serves:   a Frame line not ending `(A<n>, A<n>)`, or naming an id placed in no milestone's `Requirements:` line:
              no line is there by habit;
  - not yet:  a requirement's `## Not in any milestone yet` line not `- A<n>: Said: "<quote>" (<where>)` quoting one
              of A<n>'s own `Said:` lines in the requirements, then, when the tech design's answer is why it waits,
              `; settled by the tech design's Q<n> (<its answer>)`;
  - settled:  `settled by the tech design's Q<n> (<its answer>)` in milestones.md, decisions.md or changes.md naming
              a question the tech design's decisions.md doesn't have answered, or with words other than its answer;
              a plan question left `Status: open` whose text cites the tech design's answered Q<n> (`the tech
              design's Q<n>`, or `its Q<n>` beside "tech design"): what that answer settles is applied as settled,
              `Status: answered: settled by the tech design's Q<n> (<its answer>)`, never put to the owner again;
  - stands:   no stands.md in the round, or one not in its form; no said.md beside the round; reported once: the
              tech design's own FAILs about it (check-system.py reads what stands too) are left out of system:;
  - quote:    a quote in milestones.md resting on a said.md line stands.md doesn't list under `## Wants` (a
              `## Replaced` or `## Ruled out` line), or holding the words a `## Replaced` entry lists for its line;
              a quote on no said.md line (a button's name) is left alone;
  - term:     a `## Ruled out` term, as a whole word or phrase whatever its case, in milestones.md or in plan.html's
              text (its visible text and the picture's labels); no data/plan.html;
  - decisions: data/decisions.md holding a proposal: only the questions settle-question can't settle go there.
What stands is read with design-app's own `check-design.py` (parse_stands, said_lines, lines_holding, holders,
match_line, sort_said, ruled_terms, terms_in, visible), and the tech design with design-system's own
`check-system.py` (parse, check), never a copy.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
CHECK_SYSTEM = os.path.join(HERE, "..", "..", "design-system", "scripts", "check-system.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
QUOTE = r'"((?:[^"\\]|\\.)*)"'
AFTER = ("Not in any milestone yet", "Defaults taken")
PART = re.compile(r"^- (adds|changes) `([^`]+)` in `([^`]+)`: \S.*$")
ARROW = re.compile(r"^- (adds|changes) \((\d+|[a-z]{1,2})\) `([^`]+)` -> `([^`]+)`: \S.*$")
MS_LINES = {"flows": re.compile(r"^- `[^`]+`: \S.*$"),
            "parts": PART,
            "arrows": ARROW,
            "frame": re.compile(r"^- ([^:`][^:]*): \S.*$")}
SERVES_END = re.compile(r" \((A\d+(?:, A\d+)*)\)\.?\s*$")
SETTLED_BY = re.compile(r"settled by the tech design's (Q\d+) \(")
NOT_YET = re.compile(r'^- (A\d+): Said: ' + QUOTE + r' \(([^()]*(?:\([^()]*\)[^()]*)*)\)'
                     r"(?:; settled by the tech design's Q\d+ \(.+\))?\s*$")
CHANGE_SETTLED = re.compile(r"^, (M\d+|Not in any milestone yet|Defaults taken): \S")
LATER_PART = re.compile(r"^- `([^`]+)` in `([^`]+)`: \S.*$")
LATER_ARROW = re.compile(r"^- \((\d+|[a-z]{1,2})\) `([^`]+)` -> `([^`]+)`: \S.*$")
REQ = re.compile(r"^\*\*(A\d+)\. .+\.\*\*\s*$")
SAID = re.compile(r'^Said: ' + QUOTE + r' \((.+)\)\s*$')
APPROVAL = re.compile(r'^- \((.+), owner\) "Approved: all"\s*$')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def low(s):
    return " ".join(s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
                    .replace('\\"', '"').split()).lower()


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


def blocks(lines, where, names, fails, need):
    """Read `Name:` headers and their `- ` lines: {name: [lines]} in order. Any other line is a form FAIL."""
    got, order, cur = {}, [], None
    for line in lines:
        s = line.rstrip()
        if not s.strip() or s.startswith("#"):
            continue  # a heading inside a section is the heading check's
        h = re.fullmatch(r"([A-Z][a-z]+(?: [a-z]+)*):", s)
        if h and h.group(1).lower() in names:
            cur = h.group(1).lower()
            if cur in got:
                fails.append(f"form: {where} has two `{h.group(1)}:` blocks")
            got.setdefault(cur, [])
            order.append(cur)
            continue
        if h:  # a block the form doesn't have here: one FAIL, its lines with it
            fails.append(f"form: {where}: a line the form doesn't have: {s[:80]}")
            cur = "skip"
            continue
        if cur == "skip" and s.startswith("- "):
            continue
        if cur and s.startswith("- "):
            if not names[cur].match(s):
                fails.append(f"form: {where}: `{cur.capitalize()}:` line not in its form: {s[:80]}")
            got[cur].append(s)
            continue
        fails.append(f"form: {where}: a line the form doesn't have: {s[:80]}")
    want = [n for n in names if n in got]
    if list(dict.fromkeys(order)) != want:  # a block twice is its own FAIL above
        fails.append(f"form: {where}'s blocks are {[o.capitalize() for o in order]}, not in the form's order")
    for n in need:
        if not got.get(n):
            fails.append(f"form: {where} has no `{n.capitalize()}:` line")
    return got


def requirement_saids(text):
    """{id: [(quote, where)]} from requirements.md, evened out."""
    out, cur = {}, None
    for line in text.splitlines():
        m = REQ.match(line)
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
            continue
        if line.startswith("#"):
            cur = None
            continue
        s = SAID.match(line)
        if s and cur:
            out[cur].append((low(s.group(1)), low(s.group(2))))
    return out


def check_form(text, req_text):
    """(the form, serves and not yet FAILs; the plan's cut: where each id sits, and the parts and arrows named)."""
    fails, serves = [], []
    cut = {"placed": {}, "parts": [], "arrows": [], "later_parts": [], "later_arrows": []}
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    if not re.fullmatch(r"# Milestones: \S.*", first.rstrip()):
        fails.append("form: the first line isn't `# Milestones: <app>`")
    for l in lines:
        if re.match(r"^#{1,6} ", l) and not l.startswith("## ") and l.rstrip() != first.rstrip():
            fails.append(f"form: a heading the form doesn't have: {l[:60]}")
    secs = sections(text)
    if any(l.strip() for l in secs[0][1] if l.rstrip() != first.rstrip()):
        fails.append("form: text before `## Milestone 1`")
    heads = [h for h, _ in secs[1:]]
    gone = [h for h in heads if h.lower().startswith(("cross-cutting", "the whole app"))]
    for h in gone:  # each one FAIL of its own, not the section order's too
        if h.lower().startswith("cross-cutting"):
            fails.append("form: a `## Cross-cutting` section: the plan has none; a Frame line names the ids it serves, "
                         "and each requirement sits in its milestone")
        else:
            fails.append("form: a `## The whole app` section: the whole app is the tech design's system.md; each "
                         "milestone names the components and arrows it adds as the tech design does")
    heads = [h for h in heads if h not in gone]
    nums = [int(m.group(1)) for m in (re.fullmatch(r"Milestone (\d+): \S.*", h) for h in heads) if m]
    want = [h for h in heads if re.fullmatch(r"Milestone \d+: \S.*", h)] + list(AFTER)
    if heads != want or not nums:
        fails.append(f"form: the sections are {heads}, not Milestone 1 to N, Not in any milestone yet, Defaults taken")
    if nums != list(range(1, len(nums) + 1)):
        fails.append(f"form: milestones are numbered {nums}, not 1 to {len(nums)}")
    saids = requirement_saids(req_text)
    for head, body in secs[1:]:
        m = re.fullmatch(r"Milestone (\d+): \S.*", head)
        if m:
            n, where = int(m.group(1)), f"Milestone {m.group(1)}"
            rest = [l.rstrip() for l in body if l.strip() and not l.startswith("#")]
            k = next((i for i, l in enumerate(rest) if re.fullmatch(r"[A-Z][a-z]+(?: [a-z]+)*:", l)), len(rest))
            pre, rest = rest[:k], rest[k:]  # the lines before the first block: After it, then Requirements
            if not pre or not re.fullmatch(r"After it, .+? can: \S.*", pre[0]):
                fails.append(f"form: {where} doesn't open `After it, <who> can: <what they can do now>`")
            if len(pre) < 2 or not re.fullmatch(r"Requirements: A\d+(?:, A\d+)*", pre[1]):
                fails.append(f"form: {where}'s second line isn't `Requirements: A<n>, A<n>, …`")
            for l in pre[2:]:
                fails.append(f"form: {where}: a line the form doesn't have: {l[:80]}")
            names = dict(MS_LINES) if n == 1 else {k: v for k, v in MS_LINES.items() if k != "frame"}
            got = blocks(rest, where, names, fails, ("flows", "parts") + (("frame",) if n == 1 else ()))
            if len(pre) > 1 and pre[1].startswith("Requirements:"):
                for i in re.findall(r"A\d+", pre[1]):
                    cut["placed"].setdefault(i, n)
            for l in got.get("parts", []):
                p = PART.match(l)
                if p:
                    cut["parts"].append({"n": n, "op": p.group(1), "name": p.group(2), "service": p.group(3)})
            for l in got.get("arrows", []):
                a = ARROW.match(l)
                if a:
                    cut["arrows"].append({"n": n, "op": a.group(1), "mark": a.group(2), "from": a.group(3),
                                          "to": a.group(4)})
            if n == 1:
                for l in got.get("frame", []):
                    f = MS_LINES["frame"].match(l)
                    if f:
                        s = SERVES_END.search(l)
                        serves.append((f"Frame line `{f.group(1).strip()}`", s.group(1) if s else None))
        elif head == "Not in any milestone yet":
            for l in (l.rstrip() for l in body if l.strip()):
                lp, la = LATER_PART.match(l), LATER_ARROW.match(l)
                if lp:
                    cut["later_parts"].append({"name": lp.group(1), "service": lp.group(2)})
                    continue
                if la:
                    cut["later_arrows"].append({"mark": la.group(1), "from": la.group(2), "to": la.group(3)})
                    continue
                nm = NOT_YET.match(l)
                if not nm:
                    fails.append(f'not yet: a line not `- A<n>: Said: "<quote>" (<where>)` (then `; settled by the '
                                 f"tech design's Q<n> (<its answer>)` when that is why it waits), `- `<component>` in "
                                 f'`<service>`: <why>` or `- (<n or letter>) `<from>` -> `<to>`: <why>`: {l[:80]}')
                    continue
                rid, q, w = nm.group(1), low(nm.group(2)).strip(" .,;:!"), low(nm.group(3))
                if rid not in saids:
                    fails.append(f"not yet: {rid} is no requirement")
                elif not q or not any(w == sw and q in sq for sq, sw in saids[rid]):
                    fails.append(f"not yet: {rid}'s quote isn't one of its own Said: lines in the requirements, "
                                 f"word for word with its where")
        elif head == "Defaults taken":
            for l in (l.rstrip() for l in body if l.strip()):
                if not re.fullmatch(r"- [^:]+?: \S.*", l):
                    fails.append(f"form: Defaults taken: a line not `- <what was picked>: <why>`: {l[:80]}")
    placed = set(cut["placed"])
    for what, ids in serves:  # no fixed list: each Frame line is there for the requirements it names
        if ids is None:
            fails.append(f"serves: {what} names no requirement it serves: end it `(A<n>, A<n>)`")
            continue
        loose = [i for i in ids.split(", ") if i not in placed]
        if loose:
            fails.append(f"serves: {what} serves {', '.join(loose)}, placed in no milestone")
    return fails, cut


def tech_design(sys_folder, rnd, req_folder, stands_broken=False):
    """(the tech design as check-system.py parses it, or None when there is none to cut against; the system FAILs).
    When what stands is missing or not in its form, check-system.py's FAILs about it are the stands: FAIL this check
    prints itself: they are left out here, so it is reported once."""
    path = os.path.join(sys_folder, "data", "system.md")
    if not os.path.isfile(path):
        return None, [f"system: no {path}: the tech design, from design-system"], {}
    cs = load("check_system", CHECK_SYSTEM)
    sys_, _ = cs.parse(read(path))
    fails = []
    got = cs.check(sys_folder, rnd, req_folder)
    if stands_broken:
        got = [g for g in got if not re.search(r"stands\.md|said\.md", g)]
    if got:
        fails.append(f"system: the tech design isn't ready: check-system.py finds {len(got)} "
                     f"FAIL{'s' if len(got) != 1 else ''}, the first: {got[0][:100]}")
    answers = {}
    try:
        d = load("decisions", DECISIONS_PY).parse(read(os.path.join(sys_folder, "data", "decisions.md")))
        opened = [i["id"] for i in d["proposals"] + d["questions"] if i.get("Status") == "open"]
        if opened:
            fails.append(f"system: the tech design isn't ready: open in its decisions.md: {', '.join(opened)}")
        for q in d["questions"]:
            st = q.get("Status", "open")
            answers[q["id"]] = st[len("answered: "):] if st.startswith("answered: ") else None
    except OSError:
        pass  # check-system.py reports a missing decisions.md
    return (sys_ if sys_["levels"] else None), fails, answers


def cites(text):
    """Each `settled by the tech design's Q<n> (<its answer>)` in text: [(Q<n>, the answer, where the citation
    ends)], the answer read to its own closing bracket, brackets inside it kept."""
    out = []
    for m in SETTLED_BY.finditer(text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        if depth == 0:
            out.append((m.group(1), text[m.end():i - 1], i))
    return out


def check_settled(texts, plan_questions, answers):
    """What the tech design's answered questions settle is applied as settled: every citation names one of its
    questions, answered, with its answer word for word; no plan question citing an answered one is left open."""
    fails = []
    for name, text in texts:
        for q, said, _ in cites(text):
            if q not in answers:
                why = f"the tech design has no {q}"
            elif answers[q] is None:
                why = f"its {q} is open"
            elif low(said) != low(answers[q]):
                why = f"its {q} is answered \"{answers[q][:70]}\""
            else:
                continue
            fails.append(f"settled: {name} cites the tech design's {q} ({said[:70]}): {why}")
    for item in plan_questions:
        if item.get("Status", "open") != "open":
            continue
        body = " ".join(item.get(k, "") for k in ("Question", "Blocks", "Pick", "Why"))
        if "tech design" not in body.lower():
            continue
        for q in dict.fromkeys(re.findall(r"(?:tech design's|\bits) (Q\d+)\b", body)):
            if answers.get(q):
                fails.append(f"settled: {item['id']} is open, but the tech design's {q} answers it "
                             f"(\"{answers[q][:70]}\"): apply it as settled, `Status: answered: settled by the tech "
                             f"design's {q} (<its answer>)`, never asked again")
                break
    return fails


def arrow_name(mark, frm, to):
    return f"({mark}) `{frm}` -> `{to}`"


def check_cut(cut, sys_):
    """The plan's parts and arrows against the tech design: each one it has, and each built or waiting."""
    fails = []
    comps = {(lv["service"], c["name"]): c for lv in sys_["levels"] for c in lv["components"]}
    services = [lv["service"] for lv in sys_["levels"]]
    arrows = {("", a["n"]): (a["from"], a["to"]) for a in sys_["arrows"]}
    for lv in sys_["levels"]:
        for a in lv["arrows"]:
            arrows.setdefault((lv["service"], a["mark"]), (a["from"], a["to"]))

    def part(p, where):
        key = (p["service"], p["name"])
        if key in comps:
            return key
        homes = [s for s, c in comps if c == p["name"]]
        if p["service"] not in services:
            why = f"the tech design has no service `{p['service']}`"
        else:
            why = f"the tech design's `{p['service']}` has no component `{p['name']}`"
        if homes:
            why += f"; `{p['name']}` sits in `{homes[0]}`"
        fails.append(f"parts: {where} names `{p['name']}` in `{p['service']}`: {why}")
        return None

    def arrow(a, where):
        if a["mark"].isdigit():
            ends = arrows.get(("", a["mark"]))
            if ends is None:
                fails.append(f"arrows: {where} names ({a['mark']}): the tech design has no Level 1 arrow ({a['mark']})")
                return None
            if ends != (a["from"], a["to"]):
                fails.append(f"arrows: {where} names {arrow_name(a['mark'], a['from'], a['to'])}: the tech design's "
                             f"({a['mark']}) is {arrow_name(a['mark'], *ends)}")
                return None
            return ("", a["mark"])
        cands = [(s, ends) for (s, mk), ends in arrows.items() if s and mk == a["mark"]]
        if not cands:
            fails.append(f"arrows: {where} names ({a['mark']}): the tech design has no Level 2 arrow ({a['mark']})")
            return None
        for s, ends in cands:
            if ends == (a["from"], a["to"]):
                return (s, a["mark"])
        fails.append(f"arrows: {where} names {arrow_name(a['mark'], a['from'], a['to'])}: the tech design's "
                     f"({a['mark']}) is " + " or ".join(arrow_name(a["mark"], *e) for _, e in cands))
        return None

    added, waiting = {}, set()
    for p in cut["parts"]:
        key = part(p, f"Milestone {p['n']}")
        if key and p["op"] == "adds":
            added.setdefault(key, p["n"])
    for a in cut["arrows"]:
        key = arrow(a, f"Milestone {a['n']}")
        if key and a["op"] == "adds":
            added.setdefault(key, a["n"])
    for p in cut["later_parts"]:
        key = part(p, "Not in any milestone yet")
        if key:
            waiting.add(key)
    for a in cut["later_arrows"]:
        key = arrow(a, "Not in any milestone yet")
        if key:
            waiting.add(key)

    def label(key):
        if key in comps:
            return f"`{key[1]}` in `{key[0]}`"
        return arrow_name(key[1], *arrows[key])

    for key in list(comps) + list(arrows):
        if key not in added and key not in waiting:
            fails.append(f"built: {label(key)} is added by no milestone and isn't under Not in any milestone yet")
        elif key in added and key in waiting:
            fails.append(f"built: {label(key)} is added in Milestone {added[key]} and listed under Not in any "
                         f"milestone yet")
    for key, c in comps.items():
        if key not in added and key not in waiting:
            continue  # its own FAIL above
        m, seen = added.get(key), set()
        for rule in c["owns"]:
            for i in rule["ids"]:
                k = cut["placed"].get(i)
                if k is None or i in seen or (m is not None and k >= m):
                    continue
                seen.add(i)
                fails.append(f"built: {i} sits in Milestone {k}, but {label(key)}, which owns it, "
                             + (f"comes in Milestone {m}" if m is not None else "waits under Not in any milestone yet"))
    return fails


def plan_text(page, cd):
    """plan.html's text: what it shows, and the labels its picture draws from its data. The page's own fixed
    wording (its lede and section notes, `class="lede"` / `class="sub"`) is the skill's, not the app's, and is left out:
    a word the skill uses to invite comments is not the app offering one."""
    page = re.sub(r'<p class="(?:lede|sub)">.*?</p>', "", page, flags=re.S)
    out = [cd.visible(page)]
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)
    if m:
        try:
            data = json.loads(m.group(1).replace("<\\/", "</"))
        except ValueError:
            data = None

        def walk(x):
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(data)
    return "\n".join(out)


def check_stands(text, page, rnd):
    p = os.path.join(rnd, "stands.md")
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(p):
        return [f"stands: no stands.md in {rnd}: what stands, from design-app"]
    if not os.path.isfile(said_path):
        return [f"stands: no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    cd = load("check_design", CHECK_DESIGN)
    st = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", st.lstrip().splitlines()[0] if st.strip() else "")
    secs, form = cd.parse_stands(st, head.group(1) if head else "<app>")
    if form:
        return [f"stands: {f}" for f in form]
    lines = cd.said_lines(read(said_path))
    where_of, _ = cd.sort_said(secs, lines)  # stands.md's own misses are design-app's check to report
    replaced = [(i, cd.norm(e["quote"]).lower().strip(" .,;:!")) for e in secs["Replaced"]
                for i in (cd.match_line(e["quote"], e["where"], lines) or [])]
    fails = []
    for m in re.finditer(QUOTE + r"(?: \(([^()]*(?:\([^()]*\)[^()]*)*)\))?", text):
        q = cd.norm(m.group(1))
        if len(q.strip(" .,;:!")) < 2:
            continue
        hits = cd.lines_holding(q, m.group(2), lines) if m.group(2) else []
        hits = hits or cd.holders(q, lines)
        if not hits:
            continue  # words on no said.md line: a name the plan uses, not a quote
        got = set().union(*(where_of.get(i, set()) for i in hits))
        ql = q.lower().strip(" .,;:!")
        moot = any(i in hits and (rq in ql or ql in rq) for i, rq in replaced)
        if moot or ("Replaced" in got and "Wants" not in got):
            fails.append(f"quote: \"{q[:60]}\" rests on words stands.md lists under ## Replaced")
        elif "Wants" not in got and "Ruled out" in got:
            fails.append(f"quote: \"{q[:60]}\" quotes a line stands.md lists under ## Ruled out")
        elif "Wants" not in got:
            fails.append(f"quote: \"{q[:60]}\" quotes a line that isn't under stands.md's ## Wants")
    terms = cd.ruled_terms(secs)
    if terms:
        for n, line in enumerate(text.splitlines(), 1):
            found = cd.terms_in(cd.norm(line), terms)
            if found:
                fails.append(f"term: milestones.md line {n} uses a Ruled out term: {', '.join(found)}")
        if page is not None:
            found = cd.terms_in(cd.norm(plan_text(page, cd)), terms)
            if found:
                fails.append(f"term: plan.html's text uses a Ruled out term: {', '.join(found)}")
    return fails


def check(folder, rnd, req_folder, sys_folder):
    data = os.path.join(folder, "data")
    try:
        text = read(os.path.join(data, "milestones.md"))
    except OSError:
        return ["form: no data/milestones.md"]
    try:
        req_text = read(os.path.join(req_folder, "data", "requirements.md"))
    except OSError:
        return [f"not yet: no {os.path.join(req_folder, 'data', 'requirements.md')}"]
    fails, cut = check_form(text, req_text)
    try:
        page = read(os.path.join(data, "plan.html"))
    except OSError:
        page = None
    stands = check_stands(text, page, rnd)
    broken = any(re.match(r"stands: (no stands\.md|no said\.md|stands\.md)", f) for f in stands)
    sys_, sys_fails, answers = tech_design(sys_folder, rnd, req_folder, broken)
    fails += sys_fails
    if sys_ is not None:
        fails += check_cut(cut, sys_)
    if page is None:
        fails.append("term: no data/plan.html: plan_page.py builds it from milestones.md")
    fails += stands
    texts, questions = [("milestones.md", text)], []
    try:
        dec_text = read(os.path.join(data, "decisions.md"))
        dec = load("decisions", DECISIONS_PY).parse(dec_text)
        texts.append(("decisions.md", dec_text))
        questions = dec["questions"]
        for p in dec["proposals"]:
            fails.append(f"decisions: decisions.md holds proposal {p['id']}: only the questions settle-question "
                         f"can't settle go to the owner")
    except OSError:
        pass  # decisions.py check reports a missing file
    try:
        texts.append(("changes.md", read(os.path.join(data, "changes.md"))))
    except OSError:
        pass
    fails += check_settled(texts, questions, answers)
    return fails


def as_approved(text):
    """What the owner approves of a plan, line by line: all but its parts and arrows (the Parts: and Arrows: blocks,
    an older `## The whole app` section, and the components and arrows waiting under Not in any milestone yet)."""
    out, head, block = [], None, None
    for line in text.splitlines():
        s = line.rstrip()
        if s.startswith("## "):
            head, block = s[3:].strip(), None
            if head != "The whole app":
                out.append(s)
            continue
        if not s.strip() or head == "The whole app":
            continue
        if head and head.startswith("Milestone "):
            h = re.fullmatch(r"([A-Z][a-z]+(?: [a-z]+)*):", s)
            if h:
                block = h.group(1).lower()
            if block in ("parts", "arrows"):
                continue
        if head == "Not in any milestone yet" and not re.match(r"^- A\d+:", s):
            continue
        out.append(s)
    return out


def approval(folder):
    """Whether the owner's approval stands for the plan: (True|False, the line to print)."""
    data = os.path.join(folder, "data")
    try:
        lines = read(os.path.join(data, "approved.md")).splitlines()
    except OSError:
        return False, "Approved: no: no data/approved.md"
    if not any(APPROVAL.match(l) for l in lines):
        return False, 'Approved: no: no `- (<where>, <date>, owner) "Approved: all"` line in data/approved.md'
    try:
        then = read(os.path.join(data, "approved-milestones.md"))
    except OSError:
        return False, "Approved: no: no data/approved-milestones.md, the plan as the owner approved it"
    try:
        now = read(os.path.join(data, "milestones.md"))
    except OSError:
        return False, "Approved: no: no data/milestones.md"
    if now == then:
        return True, 'Approved: yes: "Approved: all" in approved.md; the plan is as approved'
    a, b = as_approved(then), as_approved(now)
    if a == b:
        return True, "Approved: yes: carried over; only parts and arrows renamed to the tech design's since"
    cited = settled_sections(data)
    sa, sb = by_section(a), by_section(b)
    if list(sa) == list(sb):  # the same sections: each one changed must be one changes.md cites
        changed = [s for s in sa if sa[s] != sb[s]]
        loose = [s for s in changed if s not in cited]
        if not loose:
            qs = sorted({q for s in changed for q in cited[s]}, key=lambda q: int(q[1:]))
            return True, (f"Approved: yes: carried over; only parts and arrows renamed to the tech design's, and its "
                          f"answered {', '.join(qs)} applied, since")
        a, b = sa[loose[0]], sb[loose[0]]
    k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    what = b[k] if k < len(b) else a[k]
    return False, f'Approved: no: "{what[:70]}" isn\'t as the owner approved it; the owner approves the plan again'


def by_section(lines):
    """{section: its lines, heading first}, in order: a milestone as `M<n>`, any other section by its heading."""
    out, key = {}, None
    for line in lines:
        if line.startswith("## "):
            head = line[3:].strip()
            m = re.match(r"Milestone (\d+):", head)
            key = f"M{m.group(1)}" if m else head
            while key in out:  # a section twice is a change of its own
                key += "+"
        out.setdefault(key, []).append(line)
    return out


def settled_sections(data):
    """{section: [Q<n>, …]}: the sections changes.md says only applied the tech design's answered questions, each line
    `- settled by the tech design's Q<n> (<its answer>), <M<n>|Not in any milestone yet|Defaults taken>: <what>`.
    Whether each Q<n> is answered, with that answer, is the full check's (settled:), which has the tech design."""
    out = {}
    try:
        lines = read(os.path.join(data, "changes.md")).splitlines()
    except OSError:
        return out
    for line in lines:
        if not line.startswith("- settled by the tech design's "):
            continue
        got = cites(line)
        m = CHANGE_SETTLED.match(line[got[0][2]:]) if got else None
        if m:
            out.setdefault(m.group(1), []).append(got[0][0])
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--approved"]:
        if len(sys.argv) != 3:
            print(__doc__)
            sys.exit(2)
        ok, line = approval(sys.argv[2])
        print(line)
        sys.exit(0 if ok else 1)
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(2)
    fails = check(sys.argv[1], sys.argv[2].rstrip("/") or "/", sys.argv[3], sys.argv[4])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
