#!/usr/bin/env python3
"""Check a design round against the contract's checks.

Usage: python3 check-design.py [--stands|--approved] <round folder>
  --stands: only the What stands checks (an approved round's leftovers).
  --approved: only whether the owner's approval stands for the round, one line, exit 0 when it does:
    `Approved: yes: "Approved: all" in said.md, nothing after it`
    `Approved: yes: carried over from round-<k>/; nothing drawn changed since`
    `Approved: no: <why>`
    It stands when said.md has an `"Approved: all"` line by the owner and nothing after it but decision-page lines
    that revisions logged which changed nothing drawn: each matched by its P<n> or Q<n> to the round whose calls.md
    gave it; from the first such round to this one, each round's board.md screen rows (less Your calls, the decisions
    link and a System row from before design-app stopped drawing how the app runs) and screens/ are what the round
    before it had. A revision that only takes off a System row and its system.svg, or moves words to
    `## For the tech design`, draws nothing new. A board comment after it, or a decision-page line no round's
    calls.md gave, and it doesn't.
  round folder: <design folder>/round-<N>/, holding board.md, screens/, decisions.md and board-writes.json. What
  people said is read from <design folder>/said.md.

Fails:
  - a screen row whose phone or computer file is missing, or 14,000 characters or more;
  - a System row (a row with a `Diagram:` line) or a system.svg in the round: how the app is built and runs is
    design-system's, never drawn here;
  - a file in screens/ that no row names;
  - a quote on a row's trace line, or in Your calls, that isn't in said.md (whitespace and \\" aside);
  - rows not numbered 1 up with no gaps;
  - decisions.md failing write-requirements' `decisions.py check`;
  - board-writes.json not what scripts/board.py makes from board.md (the title and decisions link are
    taken as the file gives them), or an embed whose html doesn't match its file by hash.
What stands, read from <round>/stands.md (check_stands):
  - no stands.md, or one not in its form (`# What stands: <the board's app>`, then `## Wants`, `## Ruled out`,
    `## Replaced` in that order, then `## For the tech design` when any words are for it; each Ruled out entry
    followed by its `Terms:` line; each For the tech design entry `- "<words>" (<where>)`);
  - an entry whose quote and where match no line of said.md, or more than one;
  - a line of said.md the owner said or picked (`owner` among its where's fields; every `- dropped:` item, where
    `dropped`) in no section of stands.md, or in both `## Wants` and `## Replaced`; a `## Ruled
    out` entry quoting a line under `## Replaced`; a dropped item under `## Wants` or `## Replaced`. `## Wants` and
    `## Replaced` share out the owner's lines; `## Ruled out` is drawn from them: each entry quotes a Wants line, or
    a line that only says no (a dropped item, a removal), which is under Ruled out alone, and one line may back
    several entries. Words about how or where the app is built or runs are placed under `## For the tech design`,
    which places their line. An `"Approved: all"` line is about a round, not the app, and an answer to a question decisions.md
    asks with `Blocks: what stands` (where `Q<n> picked` or `Q<n> answered`) settles the sorting, not the app:
    neither is sorted. A line's `; note: "<note>"` is a line of its own with the same where, always sorted: a note
    in no section fails as `said.md's note (<where>) "<note>" is in no section of stands.md`;
  - words for the tech design that are a want: a `## Wants` or `## Replaced` quote holding words `## For the tech
    design` quotes on that line, or held in them;
  - words for the tech design that rule something out: a `## Ruled out` entry on a line under `## For the tech
    design` and not under `## Wants`, or quoting words it quotes;
  - words for the tech design drawn or asked: a row's trace quote or a Your calls quote holding words `## For the
    tech design` quotes, or held in them; those words in the Question or Pick of a decisions.md question, or the
    Proposal of a proposal;
  - a row's trace quote whose said.md line isn't under `## Wants` (an accepted proposal listed under `## Replaced`
    is named as still traced); a Your calls quote whose line is under `## Replaced` (a call may quote words that
    rule something out: it records the ruling);
  - a `## Ruled out` term, matched as a whole word or phrase whatever its case, in a row's name, Shows or trace
    lines, in a screen's visible text (its body less tags, scripts and styles, plus placeholder and value
    attributes), or in the Proposal or Why of a proposal that is open, or accepted and not listed under
    `## Replaced`;
  - a removal asked on the decision page (a `Blocks: what stands` question `Remove "<row name>"? It rests on
    "<words>", which "<later words>" replaced.`, or `... rules out.`) not in that form, with a Pick other than
    `Yes, remove it` or `No, keep it`, or a Why not ending `Nothing changes until you answer.`; while it is open, a
    row of that name not on the board, or words that are no line of said.md. While it is open the row is kept as it
    is: its traces, name, Shows and screens aren't checked against what stands, and a Ruled out term in its name
    isn't flagged anywhere (it is what the question asks about).
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import hashlib
import html
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
MAX_CHARS = 14000
QUOTE = re.compile(r'"((?:[^"\\]|\\.)*)"')
# SVG: an <svg> root after an optional XML declaration and comments, closed at the end (no XML parser: no entities).
# design-system draws the system diagram and checks it with this.
SVG_START = re.compile(r'\s*(<\?xml[^>]*\?>\s*)?(<!--.*?-->\s*)*<svg\b[^>]*xmlns="http://www\.w3\.org/2000/svg"', re.S)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


board = load("board", os.path.join(HERE, "board.py"))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def norm(s):
    return " ".join(s.replace('\\"', '"').split())


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def check_files(rnd, b):
    fails, named = [], set()
    rows = [r for s in b["sections"] for r in s["rows"]]
    for r in rows:
        if r["diagram"]:
            continue
        for kind in ("phone", "computer"):
            f = r[kind]
            if not f:
                fails.append(f"row {r['n']} has no `{kind.capitalize()}:` file")
                continue
            named.add(os.path.normpath(f))
            p = os.path.join(rnd, f)
            if not os.path.isfile(p):
                fails.append(f"row {r['n']}'s {kind} file {f} doesn't exist")
            elif len(read(p)) >= MAX_CHARS:
                fails.append(f"row {r['n']}'s {kind} file {f} is {len(read(p)):,} characters, not under {MAX_CHARS:,}")
    for r in rows:
        if r["diagram"]:
            fails.append(f"row {r['n']} is a System row (`Diagram: {r['diagram']}`): how the app is built and runs is "
                         "design-system's; take the row off")
    if os.path.isfile(os.path.join(rnd, "system.svg")):
        fails.append("system.svg is in the round: how the app is built and runs is design-system's; take it off")
    scr = os.path.join(rnd, "screens")
    if os.path.isdir(scr):
        for f in sorted(os.listdir(scr)):
            if os.path.normpath(os.path.join("screens", f)) not in named:
                fails.append(f"screens/{f} is in no row")
    return fails


def check_quotes(rnd, b):
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(said_path):
        return [f"no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    said = norm(read(said_path))
    fails = []
    for c in b["calls"]:
        if not re.search(r': "(?:[^"\\]|\\.)*"\s*$', c):
            fails.append(f"Your calls line doesn't end with the owner's words in quotes: {c[:60]}")
        for q in QUOTE.findall(c):
            if norm(q) not in said:
                fails.append(f"Your calls quotes words not in said.md: \"{q[:60]}\"")
    for s in b["sections"]:
        for r in s["rows"]:
            for t in r["traces"]:
                if not QUOTE.search(t.partition(": ")[2]):
                    fails.append(f"row {r['n']} has a trace line with no quote: {t[:60]}")
                for q in QUOTE.findall(t.partition(": ")[2]):
                    if norm(q) not in said:
                        fails.append(f"row {r['n']} quotes words not in said.md: \"{q[:60]}\"")
    return fails


def check_numbers(b):
    ns = [r["n"] for s in b["sections"] for r in s["rows"]]
    if ns != list(range(1, len(ns) + 1)):
        return [f"rows are numbered {ns}, not 1 up with no gaps"]
    return []


def check_decisions(rnd):
    p = os.path.join(rnd, "decisions.md")
    if not os.path.isfile(p):
        return ["no decisions.md"]
    dec = load("decisions", DECISIONS_PY)
    return [f"decisions.md: {x}" for x in dec.problems(dec.parse(read(p)))]


def check_writes(rnd):
    p = os.path.join(rnd, "board-writes.json")
    if not os.path.isfile(p):
        return ["no board-writes.json"]
    try:
        ops = json.loads(read(p))
        got = {o["path"]: o["data"] for o in ops if o.get("op") == "set"}
        if len(got) != len(ops):
            return ["board-writes.json holds an op that isn't {\"op\": \"set\", \"path\", \"data\"}"]
    except (ValueError, TypeError, KeyError, AttributeError):
        return ["board-writes.json isn't a JSON list of {\"op\": \"set\", \"path\", \"data\"}"]
    meta = got.get("board/meta") or {}
    link = (got.get("elements/decisions") or {}).get("text", "")
    link = link[len(board.DECISIONS_HEAD):] if link.startswith(board.DECISIONS_HEAD) else None
    try:
        want_ops, src = board.build(rnd, link, meta.get("title"))
    except board.BoardError as e:
        return [f"board-writes.json can't be checked: {e}"]
    except OSError:
        return []  # a row's file is missing: check_files has said so
    want = {o["path"]: o["data"] for o in want_ops}
    fails = []
    for path, data in want.items():
        if path not in got:
            fails.append(f"board-writes.json lacks {path}" + (f" ({src[path]})" if path in src else ""))
        elif path in src:
            if sha(got[path].get("html", "")) != sha(data["html"]):
                fails.append(f"board-writes.json: {path}'s html doesn't match {src[path]} by hash")
            elif got[path] != data:
                fails.append(f"board-writes.json: {path} isn't where or as board.md puts it")
        elif got[path] != data:
            fails.append(f"board-writes.json: {path} doesn't match board.md")
    for path in got:
        if path not in want:
            fails.append(f"board-writes.json has {path}, which board.md doesn't give")
    return fails


# ---- what stands -------------------------------------------------------------------------------------------------
STANDS_SECTIONS = ("Wants", "Ruled out", "Replaced")
# words about how or where the app is built or runs: the owner's, placed here for design-system, never designed here
TECH = "For the tech design"
Q = r'"((?:[^"\\]|\\.)*)"'
ENTRY = re.compile(r"- (.+?): %s \((.*)\)" % Q)                       # Wants and Ruled out
REPLACED = re.compile(r"- %s \((.*?)\): by %s \((.*)\)" % (Q, Q))
TECH_ENTRY = re.compile(r"- %s \((.*)\)" % Q)
TERMS = re.compile(r"\s+Terms: (.+)")
APPROVAL = '"Approved: all"'
STANDS_BLOCKS = "what stands"  # a decisions.md question's Blocks: one the two sorts disagreed on
ANSWER_ID = re.compile(r"\b(Q\d+) (?:picked|answered)\b")
# a removal what stands would force, asked instead of made: the round keeps the row until the owner answers
REMOVE = re.compile(r'Remove "(.+?)"\? It rests on %s, which %s (replaced|rules out)\.' % (Q, Q))
REMOVE_PICKS = {"remove": "Yes, remove it", "keep": "No, keep it"}
WAIT = "Nothing changes until you answer."


def stands_questions(path):
    """decisions.md's questions on what stands, by id: {id: question}; {} when there is no decisions.md."""
    if not path or not os.path.isfile(path):
        return {}
    dec = load("decisions", DECISIONS_PY)
    return {q["id"]: q for q in dec.parse(read(path))["questions"] if q.get("Blocks", "").strip() == STANDS_BLOCKS}


def answer_reading(q, named):
    """The reading an answered question takes, of named ({reading: its words}): the one its answer names; else the
    pick's when the answer is the pick, and the other one when it isn't. None while it is open."""
    if not q.get("Status", "").startswith("answered: "):
        return None
    low = lambda s: norm(s).lower().rstrip(".")  # noqa: E731
    ans, pick = low(q["Status"][len("answered: "):]), low(q.get("Pick", ""))
    by_words = {low(t): r for r, t in named.items()}
    if ans in by_words:
        return by_words[ans]
    mine = by_words.get(pick, next(iter(named)))
    return mine if ans == pick else next(r for r in named if r != mine)


def removals(questions):
    """The removal questions among decisions.md's questions on what stands: [{"id", "row", "words", "later", "verb",
    "reading"}], reading None while open, else "remove" or "keep"; and the form FAILs of any that aren't right."""
    out, fails = [], []
    for q in questions.values():
        text = q.get("Question", "").strip()
        if not text.startswith("Remove "):
            continue
        m = REMOVE.fullmatch(text)
        if not m:
            fails.append(f'decisions.md {q["id"]}: a removal not in its form, `Remove "<row name>"? It rests on '
                         f'"<words>", which "<later words>" replaced.`: {text[:60]}')
            continue
        if q.get("Pick", "") not in REMOVE_PICKS.values():
            fails.append(f'decisions.md {q["id"]}: a removal\'s Pick is {REMOVE_PICKS["remove"]!r} or {REMOVE_PICKS["keep"]!r}')
        if not q.get("Why", "").rstrip().endswith(WAIT):
            fails.append(f'decisions.md {q["id"]}: a removal\'s Why ends "{WAIT}"')
        out.append({"id": q["id"], "row": m.group(1), "words": m.group(2), "later": m.group(3), "verb": m.group(4),
                    "reading": answer_reading(q, REMOVE_PICKS)})
    return out, fails


def about_app(l, settled=()):
    """Whether a said.md line is about the app: not an approval of a round, nor an answer to a question on what
    stands (its id in settled), which settles the sorting, not the app. A note is the owner's own words, about the
    app whatever its call answered."""
    if l.get("note"):
        return True
    m = ANSWER_ID.search(l["where"])
    return norm(l["words"]) != APPROVAL and not (m and m.group(1) in settled)


def sorted_line(l, settled=()):
    """Whether a said.md line is one stands.md must sort: the owner's, and about the app."""
    return l["owner"] and about_app(l, settled)


NOTE = re.compile(r'^(.*?)\s*; note: ("(?:[^"\\]|\\.)*")\s*$')


def said_lines(text):
    """said.md -> [{"where", "words", "owner", "dropped", "note"}]: each `- (<where>) <words>` line and each
    `- dropped:` item. A line's `; note: "<note>"` is the owner's words too, a line of its own right after it, with
    the same where: its words are the note, and the line's are what comes before it."""
    out = []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("- dropped: "):
            out.append({"where": "dropped", "words": s[len("- dropped: "):], "owner": True, "dropped": True})
            continue
        if not s.startswith("- ("):
            continue
        depth, inq, end = 0, False, None
        for i in range(2, len(s)):
            c = s[i]
            if c == '"' and s[i - 1] != "\\":
                inq = not inq
            elif not inq and c == "(":
                depth += 1
            elif not inq and c == ")":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end is None:
            m = re.match(r"- \((.*?)\) \"", s)
            if not m:
                continue
            end = m.end(1)
        where = s[3:end]
        words, owner = s[end + 1:].strip(), "owner" in [f.strip() for f in where.split(",")]
        m = NOTE.match(words)
        out.append({"where": where, "words": m.group(1) if m else words, "dropped": False, "owner": owner})
        if m:
            out.append({"where": where, "words": m.group(2), "dropped": False, "owner": owner, "note": True})
    return out


def parse_stands(text, app):
    """stands.md -> ({section: [entry]}, form fails). An entry: {"quote", "where", "what", "terms", "by"}. The
    sections are Wants, Ruled out, Replaced and For the tech design, the last [] when stands.md has none."""
    secs, fails, part, last = {TECH: []}, [], None, None
    lines = text.splitlines()
    heads = [l for l in lines if l.startswith("#")]
    if not heads or heads[0].rstrip() != f"# What stands: {app}":
        fails.append(f"stands.md doesn't open `# What stands: {app}`")
    got = [l[3:].strip() for l in heads if l.startswith("## ")]
    if got not in (list(STANDS_SECTIONS), list(STANDS_SECTIONS) + [TECH]):
        fails.append(f"stands.md's sections are {got}, not Wants, Ruled out, Replaced (then {TECH})")
    for raw in lines:
        line = raw.rstrip()
        if not line.strip() or line.startswith("# "):
            continue
        if line.startswith("## "):
            part = line[3:].strip()
            secs.setdefault(part, [])
            last = None
            continue
        tm = TERMS.fullmatch(line)
        if part == "Ruled out" and tm and last is not None and last["terms"] is None:
            last["terms"] = [t.strip() for t in tm.group(1).split(",") if t.strip()]
            continue
        form = {"Replaced": REPLACED, TECH: TECH_ENTRY}.get(part, ENTRY)
        m = form.fullmatch(line) if part in STANDS_SECTIONS + (TECH,) else None
        if not m:
            fails.append(f"stands.md has a line not in its form: {line[:70]}")
            continue
        if part == "Replaced":
            last = {"quote": m.group(1), "where": m.group(2), "what": "", "terms": None, "by": (m.group(3), m.group(4))}
        elif part == TECH:
            last = {"quote": m.group(1), "where": m.group(2), "what": "", "terms": None, "by": None}
        else:
            last = {"what": m.group(1), "quote": m.group(2), "where": m.group(3), "terms": None, "by": None}
        secs[part].append(last)
    for e in secs.get("Ruled out", []):
        if not e["terms"]:
            fails.append(f"stands.md: Ruled out \"{e['quote'][:50]}\" has no `Terms:` line")
    return secs, fails


def lines_holding(quote, where, lines):
    """Every said.md line, by index, whose where is this where and whose words hold this quote."""
    q, w = norm(quote), norm(where)
    return [i for i, l in enumerate(lines) if norm(l["where"]) == w and q and q in norm(l["words"])]


def match_line(quote, where, lines):
    """The said.md lines an entry's quote and where name: [index], or None when they name more than one."""
    hits = lines_holding(quote, where, lines)
    return hits if len({norm(lines[i]["words"]) for i in hits}) <= 1 else None


def holders(q, lines):
    """The said.md lines a quote with no where rests on: a quote that is a line whole is that line, even when a later
    line also holds its words (a renamed label quotes the old one); otherwise every line holding it."""
    whole = [i for i, l in enumerate(lines)
             if norm(q) and norm(q).strip('"').rstrip(".") == norm(l["words"]).strip('"').rstrip(".")]
    return whole or [i for i, l in enumerate(lines) if norm(q) and norm(q) in norm(l["words"])]


def sort_said(secs, lines):
    """Each said.md line's sections in stands.md: ({index: {section}}, fails). An entry counts for the line its quote
    and where name; a Replaced entry's `by` side must name a line too, but doesn't count."""
    where_of, fails = {}, []
    for sec in STANDS_SECTIONS + (TECH,):
        for e in secs.get(sec, []):
            sides = [(e["quote"], e["where"], True)] + ([(e["by"][0], e["by"][1], False)] if e["by"] else [])
            for quote, where, counts in sides:
                hit = match_line(quote, where, lines)
                if hit is None:
                    fails.append(f"stands.md: \"{quote[:50]}\" ({where[:40]}) matches more than one line of said.md")
                elif not hit:
                    fails.append(f"stands.md: \"{quote[:50]}\" ({where[:40]}) is no line of said.md, by its quote and where")
                elif counts:
                    for i in hit:
                        where_of.setdefault(i, set()).add(sec)
    return where_of, fails


def partition_fails(lines, where_of, settled=(), only=None):
    """`## Wants` and `## Replaced` share out the owner's lines, each in one of them; a line in neither only says no
    and is quoted under `## Ruled out`; a Ruled out entry never quotes a Replaced line; a dropped item only says no.
    only: the lines to check (a revision's sorts place only the lines new since the earlier round)."""
    fails = []
    for i, l in enumerate(lines):
        if not sorted_line(l, settled) or (only is not None and i not in only):
            continue
        got = where_of.get(i, set())
        base = got & {"Wants", "Replaced"}
        name = f"({l['where'][:40]}) {l['words'][:50]}"
        if not got and l.get("note"):
            fails.append(f"said.md's note ({l['where']}) {l['words'][:50]} is in no section of stands.md: a note is "
                         f"the owner's words, placed like any line (words on how the app is built or runs under "
                         f"## {TECH})")
        elif not got:
            fails.append(f"said.md's line {name} is in no section of stands.md")
        elif len(base) > 1:
            fails.append(f"said.md's line {name} is under both ## Wants and ## Replaced")
        elif l["dropped"] and base:
            fails.append(f"said.md's dropped item {l['words'][:50]} is under ## {next(iter(base))}: it only says no,"
                         " so it is under ## Ruled out alone")
        elif base == {"Replaced"} and "Ruled out" in got:
            fails.append(f"said.md's line {name} is under ## Replaced and quoted under ## Ruled out: what a replaced"
                         " line ruled out no longer stands")
    return fails


def bare(q):
    return norm(q).lower().strip(' .,;:!"')


def tech_quotes(secs, lines):
    """The words `## For the tech design` quotes, by said.md line: {index: [words, evened out]}."""
    out = {}
    for e in secs.get(TECH, []):
        for i in match_line(e["quote"], e["where"], lines) or []:
            out.setdefault(i, []).append(bare(e["quote"]))
    return out


def tech_words(q, idx, tq):
    """Whether quote q, on said.md lines idx, holds words for the tech design or is held in them."""
    b = bare(q)
    return bool(b) and any(b in t or t in b for i in idx for t in tq.get(i, []))


def tech_fails(secs, lines, where_of):
    """Words for the tech design are never a want, and nothing is ruled out on them."""
    tq, fails = tech_quotes(secs, lines), []
    if not tq:
        return fails
    for sec in ("Wants", "Replaced"):
        for e in secs[sec]:
            if tech_words(e["quote"], match_line(e["quote"], e["where"], lines) or [], tq):
                fails.append(f"stands.md: ## {sec} quotes words kept for the tech design: \"{e['quote'][:60]}\" "
                             f"({e['where'][:40]}): how the app is built or runs is never a want")
    for e in secs["Ruled out"]:
        idx = match_line(e["quote"], e["where"], lines) or []
        if tech_words(e["quote"], idx, tq) or any(i in tq and "Wants" not in where_of.get(i, set()) for i in idx):
            fails.append(f"stands.md: ## Ruled out \"{e['what'][:40]}\" rests on words kept for the tech design "
                         f"(\"{e['quote'][:50]}\"): their Terms never go in Ruled out")
    return fails


def ruled_terms(secs):
    """Every `## Ruled out` term once, whatever its case: [(term, its whole-word pattern)]."""
    terms, seen = [], set()
    for e in secs["Ruled out"]:
        for t in e["terms"]:
            if t.lower() not in seen:
                seen.add(t.lower())
                terms.append((t, term_re(norm(t))))
    return terms


def term_re(t):
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in t.split()) + r"(?!\w)", re.I)


def terms_in(text, terms):
    return [t for t, rx in terms if rx.search(text)]


def visible(page):
    """A screen's visible text: its body less tags, scripts, styles and comments, plus placeholder and value."""
    s = re.sub(r"(?is)<!--.*?-->|<(head|script|style|title)\b.*?</\1\s*>", " ", page)
    attrs = re.findall(r"""\b(?:placeholder|value)\s*=\s*(?:"([^"]*)"|'([^']*)')""", s, re.I)
    s = re.sub(r"<[^>]*>", " ", s)
    return html.unescape(" ".join([s] + [a or b for a, b in attrs]))


def check_stands(rnd, b):
    p = os.path.join(rnd, "stands.md")
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(said_path):
        return []  # check_quotes has said so
    if not os.path.isfile(p):
        return ["no stands.md"]
    secs, fails = parse_stands(read(p), b["app"])
    if fails:
        return fails
    lines = said_lines(read(said_path))
    where_of, fails = sort_said(secs, lines)  # said.md line -> the sections it is in
    questions = stands_questions(os.path.join(rnd, "decisions.md"))
    fails += partition_fails(lines, where_of, questions)
    fails += tech_fails(secs, lines, where_of)
    tq = tech_quotes(secs, lines)

    # a removal asked and still open: its row stays as it is, and what it would remove isn't flagged anywhere
    rows = [r for s in b["sections"] for r in s["rows"]]
    named = {norm(r["name"]).lower(): r for r in rows}
    asked, rfails = removals(questions)
    fails += rfails
    held = []
    for x in asked:
        if x["reading"] is not None:
            continue
        if norm(x["row"]).lower() not in named:
            fails.append(f'decisions.md {x["id"]} asks to remove "{x["row"][:50]}", which no row of the board is named: '
                         "a round keeps what it asks to remove until the owner answers")
        elif not holders(x["words"], lines):
            fails.append(f'decisions.md {x["id"]}: "{x["words"][:50]}" is no line of said.md')
        else:
            held.append(named[norm(x["row"]).lower()])
    held_n = {r["n"] for r in held}
    held_files = {os.path.basename(f) for r in held for f in (r["phone"], r["computer"]) if f}

    # the accepted proposals listed under Replaced, by id
    replaced_p = {}
    for i, l in enumerate(lines):
        m = re.match(r"decision page,.*\b(?:accepted|changed) (P\d+)\b", norm(l["where"]))
        if m and "Replaced" in where_of.get(i, set()):
            replaced_p[i] = m.group(1)

    for c in b["calls"]:
        for q in QUOTE.findall(c):
            hs = holders(q, lines)
            if tech_words(q, hs, tq):
                fails.append(f"Your calls rests on words kept for the tech design: \"{q[:60]}\": how the app is built "
                             "or runs is design-system's, never drawn here")
            elif hs and all("Replaced" in where_of.get(i, set()) for i in hs):
                fails.append(f"Your calls rests on words listed under ## Replaced: \"{q[:60]}\"")
    for r in rows:
        if r["n"] in held_n:
            continue
        for t in r["traces"]:
            for q in QUOTE.findall(t.partition(": ")[2]):
                hs = holders(q, lines)
                if tech_words(q, hs, tq):
                    fails.append(f"row {r['n']} rests on words kept for the tech design: \"{q[:60]}\": how the app is "
                                 "built or runs is design-system's, never drawn here")
                    continue
                if not hs or any("Wants" in where_of.get(i, set()) for i in hs):
                    continue
                pid = next((replaced_p[i] for i in hs if i in replaced_p), None)
                if pid:
                    fails.append(f"row {r['n']} still traces {pid}, an accepted proposal listed under ## Replaced: \"{q[:60]}\"")
                elif any("Replaced" in where_of.get(i, set()) for i in hs):
                    fails.append(f"row {r['n']} rests on words listed under ## Replaced: \"{q[:60]}\"")
                else:
                    fails.append(f"row {r['n']} quotes words not under ## Wants: \"{q[:60]}\"")

    dp = os.path.join(rnd, "decisions.md")
    if tq and os.path.isfile(dp):
        dec = load("decisions", DECISIONS_PY)
        parsed = dec.parse(read(dp))
        words = sorted({t for ts in tq.values() for t in ts})
        for item, fields in [(x, ("Question", "Pick")) for x in parsed["questions"]] + \
                            [(x, ("Proposal",)) for x in parsed["proposals"]]:
            if item.get("Status", "") != "open":
                continue
            text = bare(" ".join(item.get(f, "") for f in fields))
            hit = next((w for w in words if w in text), None)
            if hit:
                fails.append(f"decisions.md {item['id']} asks about words kept for the tech design: \"{hit[:60]}\": "
                             "how the app is built or runs is design-system's to ask")

    terms = [(t, rx) for t, rx in ruled_terms(secs) if not any(rx.search(norm(r["name"])) for r in held)]
    if not terms:
        return fails
    for r in rows:
        if r["n"] in held_n:
            continue
        places =[(where, terms_in(norm(text), terms)) for where, text in
                  (("name", r["name"]), ("Shows", r["shows"] or ""), ("trace", " ".join(r["traces"])))]
        found = [(w, ts) for w, ts in places if ts]
        if found:
            fails.append(f"row {r['n']} uses a Ruled out term: " + "; ".join(f"{', '.join(ts)} in its {w}" for w, ts in found))
    scr = os.path.join(rnd, "screens")
    if os.path.isdir(scr):
        for f in sorted(os.listdir(scr)):
            if f.endswith(".html") and f not in held_files:
                ts = terms_in(norm(visible(read(os.path.join(scr, f)))), terms)
                if ts:
                    fails.append(f"screens/{f} shows a Ruled out term: {', '.join(ts)}")
    if os.path.isfile(dp):
        dec = load("decisions", DECISIONS_PY)
        out_ids = set(replaced_p.values())
        for pr in dec.parse(read(dp))["proposals"]:
            st = pr.get("Status", "")
            if st == "open" or ((st == "accepted" or st.startswith("changed: ")) and pr["id"] not in out_ids):
                ts = terms_in(norm(" ".join([pr.get("Proposal", ""), pr.get("Why", ""), st])), terms)
                if ts:
                    fails.append(f"decisions.md {pr['id']} ({st.split(':')[0]}) uses a Ruled out term: {', '.join(ts)}")
    return fails


# ---- approval ----------------------------------------------------------------------------------------------------
ROUND = re.compile(r"round-(\d+)")
CALL_ID = re.compile(r"\b(?:accepted|changed|rejected) (P\d+)\b|\b(Q\d+) (?:picked|answered)\b")


def drawn(rnd):
    """What a round draws: its board's screen rows (section, number, name, Shows, traces, files; not Your calls, the
    decisions link or a System row, which an older round drew for how the app runs) and every file under screens/,
    by hash. None when board.md doesn't parse."""
    try:
        b = board.parse(read(os.path.join(rnd, "board.md")))
    except (OSError, board.BoardError):
        return None
    rows = [(s["name"], r["n"], norm(r["name"]), norm(r["shows"] or ""), tuple(norm(t) for t in r["traces"]),
             r["phone"], r["computer"]) for s in b["sections"] for r in s["rows"] if not r["diagram"]]
    files, scr = {}, os.path.join(rnd, "screens")
    for rel in ([os.path.join("screens", f) for f in sorted(os.listdir(scr))] if os.path.isdir(scr) else []):
        p = os.path.join(rnd, rel)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                files[rel] = hashlib.sha256(f.read()).hexdigest()
    return rows, files


def redraws(earlier, later):
    """What later draws differently from earlier, in a few words, or "" when it draws the same."""
    a, b = drawn(earlier), drawn(later)
    if a is None or b is None:
        return "a board.md that doesn't parse"
    (ra, fa), (rb, fb) = a, b
    if len(ra) != len(rb):
        return f"{len(rb)} rows, not {len(ra)}"
    for x, y in zip(ra, rb):
        if x != y:
            what = ["section", "number", "name", "Shows", "traces", "phone file", "computer file"]
            return f"row {y[1]}'s " + ", ".join(w for w, p, q in zip(what, x, y) if p != q)
    for f in sorted(set(fa) | set(fb)):
        if fa.get(f) != fb.get(f):
            return f"{f} " + ("added" if f not in fa else "removed" if f not in fb else "changed")
    return ""


def approval(rnd):
    """Whether the owner's approval stands for this round: (True|False, the line to print). It stands when said.md
    has an `"Approved: all"` line by the owner and nothing after it but decision-page lines (calls) that revisions
    logged which changed nothing drawn: each such line is matched by its P<n> or Q<n> to the round whose calls.md
    gave it, and from the first of those rounds to this one, each round draws what the round before it drew (board.md
    screen rows less Your calls; screens/, byte for byte). A board comment after it, or a call no round's calls.md
    gave, means the owner approves again."""
    rnd = os.path.abspath(rnd.rstrip("/"))
    design = os.path.dirname(rnd)
    said_path = os.path.join(design, "said.md")
    if not os.path.isfile(said_path):
        return False, "Approved: no: no said.md"
    lines = said_lines(read(said_path))
    ok = [i for i, l in enumerate(lines) if l["owner"] and norm(l["words"]) == APPROVAL]
    if not ok:
        return False, 'Approved: no: no "Approved: all" line in said.md'
    after = [l for l in lines[ok[-1] + 1:] if l["where"].startswith(("design board comment", "decision page"))]
    if not after:
        return True, 'Approved: yes: "Approved: all" in said.md, nothing after it'
    m = ROUND.fullmatch(os.path.basename(rnd))
    here = int(m.group(1)) if m else 0
    calls = {}
    for k in range(1, here + 1):
        p = os.path.join(design, f"round-{k}", "calls.md")
        for cid in (re.findall(r"^\s*([PQ]\d+):", read(p), re.M) if os.path.isfile(p) else []):
            calls[cid] = k  # the latest round that gave it
    first = None
    for l in after:
        if l["where"].startswith("design board comment"):
            return False, f'Approved: no: a board comment after "Approved: all": {l["words"][:60]}'
        cm = CALL_ID.search(l["where"])
        k = calls.get(cm.group(1) or cm.group(2)) if cm else None
        if k is None:
            return False, f'Approved: no: a decision-page line after "Approved: all" that no round\'s calls.md gave: ' \
                          f'{l["words"][:60]}'
        first = k if first is None else min(first, k)
    for k in range(max(first, 2), here + 1):
        diff = redraws(os.path.join(design, f"round-{k - 1}"), os.path.join(design, f"round-{k}"))
        if diff:
            return False, f"Approved: no: round-{k}/ redraws round-{k - 1}/ ({diff}); the owner approves it again"
    return True, f"Approved: yes: carried over from round-{first - 1}/; nothing drawn changed since"


def check(rnd, stands_only=False):
    p = os.path.join(rnd, "board.md")
    if not os.path.isfile(p):
        return [f"no board.md in {rnd}"]
    try:
        b = board.parse(read(p))
    except board.BoardError as e:
        return [str(e)]
    if stands_only:
        return check_stands(rnd, b)
    return (check_files(rnd, b) + check_quotes(rnd, b) + check_numbers(b)
            + check_decisions(rnd) + check_writes(rnd) + check_stands(rnd, b))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a not in ("--stands", "--approved")]
    if len(args) != 1 or {"--stands", "--approved"} <= set(sys.argv[1:]):
        print(__doc__)
        sys.exit(2)
    if "--approved" in sys.argv[1:]:
        ok, line = approval(args[0])
        print(line)
        sys.exit(0 if ok else 1)
    fails = check(args[0].rstrip("/"), stands_only="--stands" in sys.argv[1:])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
