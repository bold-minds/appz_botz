#!/usr/bin/env python3
"""Check plan-milestones' output: data/milestones.md in the contract's form, and nothing in the plan resting on what
no longer stands.

Usage: python3 check-milestones.py <folder> <round> <requirements folder>
  folder:              holds data/milestones.md, data/plan.html and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md; said.md beside it
  requirements folder: holds data/requirements.md, from write-requirements

Fails, each FAIL line starting with its kind:
  - form:     milestones.md not in the contract's form: `# Milestones: <app>`; then `## The whole app` (`Parts:`,
              `Arrows:`, `Outside edges:` in that order, each line in its form); `## Milestone 1: <name>` up to
              `## Milestone N: <name>`, each `After it, <who> can: <what>`, `Requirements: A<n>, …`, `Flows:`,
              `Parts:`, an optional `Arrows:`, and in Milestone 1 only, `Frame:`, each with at least one line in its
              form where the form has one; `## Cross-cutting`, a `| Concern | Owner | Serves | How or why |` table
              with a row for each Frame line's thing; `## Not in any milestone yet`; `## Defaults taken`
              (`- <what>: <why>`), and nothing else;
  - serves:   a Frame line not ending `(A<n>, A<n>)`, or a Cross-cutting row whose Serves cell isn't `A<n>, A<n>`, or
              either naming an id placed in no milestone's `Requirements:` line: no line or row is there by habit;
  - not yet:  a `## Not in any milestone yet` line not `- A<n>: Said: "<quote>" (<where>)` quoting one of A<n>'s own
              `Said:` lines in the requirements;
  - stands:   no stands.md in the round, or one not in its form; no said.md beside the round;
  - quote:    a quote in milestones.md resting on a said.md line stands.md doesn't list under `## Wants` (a
              `## Replaced` or `## Ruled out` line), or holding the words a `## Replaced` entry lists for its line;
              a quote on no said.md line (a button's name) is left alone;
  - term:     a `## Ruled out` term, as a whole word or phrase whatever its case, in milestones.md or in plan.html's
              text (its visible text and the picture's labels); no data/plan.html;
  - decisions: data/decisions.md holding a proposal: only the questions settle-question can't settle go there.
What stands is read with design-app's own `check-design.py` (parse_stands, said_lines, lines_holding, holders,
match_line, sort_said, ruled_terms, terms_in, visible), never a copy.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
QUOTE = r'"((?:[^"\\]|\\.)*)"'
WHOLE = ("The whole app", "Cross-cutting", "Not in any milestone yet", "Defaults taken")
WHOLE_LINES = {"parts": re.compile(r"^- `[^`]+`: \S.*$"),
               "arrows": re.compile(r"^- `[^`]+` -> `[^`]+`: \S.*$"),
               "outside edges": re.compile(r"^- `[^`]+`: \S.*$")}
MS_LINES = {"flows": re.compile(r"^- `[^`]+`: \S.*$"),
            "parts": re.compile(r"^- (?:adds|changes) `[^`]+`: \S.*$"),
            "arrows": re.compile(r"^- (?:adds|changes) `[^`]+` -> `[^`]+`: \S.*$"),
            "frame": re.compile(r"^- ([^:`][^:]*): \S.*$")}
SERVES_END = re.compile(r" \((A\d+(?:, A\d+)*)\)\.?\s*$")
NOT_YET = re.compile(r'^- (A\d+): Said: ' + QUOTE + r' \((.+)\)\s*$')
REQ = re.compile(r"^\*\*(A\d+)\. .+\.\*\*\s*$")
SAID = re.compile(r'^Said: ' + QUOTE + r' \((.+)\)\s*$')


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
    fails, frames, rows, serves, placed = [], [], [], [], set()
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    if not re.fullmatch(r"# Milestones: \S.*", first.rstrip()):
        fails.append("form: the first line isn't `# Milestones: <app>`")
    for l in lines:
        if re.match(r"^#{1,6} ", l) and not l.startswith("## ") and l.rstrip() != first.rstrip():
            fails.append(f"form: a heading the form doesn't have: {l[:60]}")
    secs = sections(text)
    if any(l.strip() for l in secs[0][1] if l.rstrip() != first.rstrip()):
        fails.append("form: text before `## The whole app`")
    heads = [h for h, _ in secs[1:]]
    nums = [int(m.group(1)) for m in (re.fullmatch(r"Milestone (\d+): \S.*", h) for h in heads) if m]
    want = ["The whole app"] + [h for h in heads if re.fullmatch(r"Milestone \d+: \S.*", h)] + list(WHOLE[1:])
    if heads != want or not nums:
        fails.append(f"form: the sections are {heads}, not The whole app, Milestone 1 to N, Cross-cutting, "
                     f"Not in any milestone yet, Defaults taken")
    if nums != list(range(1, len(nums) + 1)):
        fails.append(f"form: milestones are numbered {nums}, not 1 to {len(nums)}")
    saids = requirement_saids(req_text)
    for head, body in secs[1:]:
        m = re.fullmatch(r"Milestone (\d+): \S.*", head)
        if head == "The whole app":
            got = blocks(body, "The whole app", WHOLE_LINES, fails, ("parts",))
            for k in ("arrows", "outside edges"):
                if k not in got:
                    fails.append(f"form: The whole app has no `{k.capitalize()}:` block")
        elif m:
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
            placed |= set(re.findall(r"A\d+", pre[1])) if len(pre) > 1 and pre[1].startswith("Requirements:") else set()
            if n == 1:
                for l in got.get("frame", []):
                    f = MS_LINES["frame"].match(l)
                    if f:
                        frames.append(f.group(1).strip())
                        s = SERVES_END.search(l)
                        serves.append((f"Frame line `{f.group(1).strip()}`", s.group(1) if s else None))
        elif head == "Cross-cutting":
            table = [l.strip() for l in body if l.strip() and not l.startswith("#")]
            head = re.compile(r"\|\s*Concern\s*\|\s*Owner\s*\|\s*Serves\s*\|\s*How or why\s*\|")
            rule = re.compile(r"\|(\s*:?-+:?\s*\|){4}")
            if not table or not head.fullmatch(table[0]):
                fails.append("form: Cross-cutting doesn't open `| Concern | Owner | Serves | How or why |`")
            if table and head.fullmatch(table[0]) and not (len(table) > 1 and rule.fullmatch(table[1])):
                fails.append("form: Cross-cutting has no `|---|---|---|---|` line under its head")
            # a head or rule line in another shape is the head's FAIL, not a row's
            body_rows = [l for l in table if not re.fullmatch(r"\|\s*Concern\s*\|.*", l)
                         and not re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", l)]
            for l in body_rows:
                cells = [c.strip() for c in l.strip("|").split("|")] if l.startswith("|") and l.endswith("|") else []
                if len(cells) != 4 or not all(cells[:2] + cells[3:]):
                    fails.append(f"form: Cross-cutting: a row not `| <concern> | <owner> | <serves> | <how or why> |`: "
                                 f"{l[:80]}")
                if cells:
                    rows.append(cells[0].strip("`*").lower())
                if len(cells) == 4:
                    ids = cells[2].strip("`* ")
                    serves.append((f"Cross-cutting row `{cells[0].strip('`*')}`",
                                   ids if re.fullmatch(r"A\d+(?:, A\d+)*", ids) else None))
            if not body_rows:
                fails.append("form: Cross-cutting has no row")
        elif head == "Not in any milestone yet":
            for l in (l.rstrip() for l in body if l.strip()):
                nm = NOT_YET.match(l)
                if not nm:
                    fails.append(f'not yet: a line not `- A<n>: Said: "<quote>" (<where>)`: {l[:80]}')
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
    for f in frames:
        if f.lower() not in rows:
            fails.append(f"form: Frame's `{f}` has no Cross-cutting row")
    for what, ids in serves:  # no fixed list: each line or row is there for the requirements it names
        if ids is None:
            fails.append(f"serves: {what} names no requirement it serves: (A<n>, A<n>) or a Serves cell `A<n>, A<n>`")
            continue
        loose = [i for i in ids.split(", ") if i not in placed]
        if loose:
            fails.append(f"serves: {what} serves {', '.join(loose)}, placed in no milestone")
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


def check(folder, rnd, req_folder):
    data = os.path.join(folder, "data")
    try:
        text = read(os.path.join(data, "milestones.md"))
    except OSError:
        return ["form: no data/milestones.md"]
    try:
        req_text = read(os.path.join(req_folder, "data", "requirements.md"))
    except OSError:
        return [f"not yet: no {os.path.join(req_folder, 'data', 'requirements.md')}"]
    fails = check_form(text, req_text)
    try:
        page = read(os.path.join(data, "plan.html"))
    except OSError:
        page = None
        fails.append("term: no data/plan.html: plan_page.py builds it from milestones.md")
    fails += check_stands(text, page, rnd)
    try:
        dec = load("decisions", DECISIONS_PY).parse(read(os.path.join(data, "decisions.md")))
        for p in dec["proposals"]:
            fails.append(f"decisions: decisions.md holds proposal {p['id']}: only the questions settle-question "
                         f"can't settle go to the owner")
    except OSError:
        pass  # decisions.py check reports a missing file
    return fails


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    fails = check(sys.argv[1], sys.argv[2].rstrip("/") or "/", sys.argv[3])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
