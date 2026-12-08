#!/usr/bin/env python3
"""Check write-stories' stories: each in the contract's form, built only from the milestone's requirements and the
screens, and resting on nothing that no longer stands.

Usage: python3 check-story.py <folder> <plan folder> <N> <requirements folder> <design round>
  folder:              the stories, `<NN>-<action>.md`, and decisions.md
  plan folder:         holds data/milestones.md, from plan-milestones
  N:                   the milestone the stories are for
  requirements folder: holds data/requirements.md, from write-requirements
  design round:        <design folder>/round-<k>/, the approved round, holding board.md, stands.md and screens/; said.md beside it

A story is a `.md` file in the folder whose name starts with a digit. One whose requirement ids all sit in one earlier
milestone is that milestone's story: its ids are checked against that milestone.

Fails, each FAIL line starting with its kind:
  - form:   a file name not `<NN>-<action>.md` (two digits, lower-case words joined by `-`), two stories with one
            number, no story; a story not in the form: `# <title>`; `Shows: <one line>`; `Design: screens/<stem>.html
            (<n>. <row name>)`; `## Journey` (Given … When … Then …); `## Scenarios`, each line `<n>. Given … When …
            Then … (<trace>)`, numbers unique and rising; `## Changelog` (`- ` lines); nothing else;
  - ids:    a trace not `(A<n>, A<n>)` nor `(accepted P<n>, <date>)`; an id that isn't one of the milestone's
            requirements; a proposal the owner didn't accept on that date in decisions.md;
  - design: a `Design:` line naming no screen row of the board by its `Phone:` file, number and name;
  - number: a number in the title, Shows, Journey or a scenario that no requirement, screen or accepted proposal
            gives (`2,000` and `2000` are one number);
  - marks:  a ` *` mark or `Defaults taken`: nothing in a story is added by AI or taken as a default;
  - stands: no stands.md in the round, or one not in its form; no said.md beside the round;
  - quote:  a quote resting on a said.md line stands.md doesn't list under `## Wants`, or holding the words a
            `## Replaced` entry lists; a quote on no said.md line (a screen's words) is left alone;
  - term:   a `## Ruled out` term, as a whole word or phrase whatever its case, anywhere in a story;
  - action: a When (a scenario's or the Journey's) that only looks: every clause of it is built on a verb of looking
            (LOOKING, below), so nothing is done by anyone or anything;
  - layout: a Then (a scenario's or the Journey's) every clause of which says only where things sit or how text wraps
            or looks (PLACEMENT, below): it belongs in the Then of a behaviour scenario on that screen;
  - concrete: a Given with nothing concrete in it: no digit, no quoted text, no name in the design's words (a board
            row's name, or a capitalised word a screen shows that isn't the app's name);
  - duplicate: two scenarios, in one story or two, with the same Given and the same When: one moment is one scenario;
  - later:  a Shows, Journey or scenario naming a thing (a part's name in backticks, or a run of capitalised words, such
            as a control or screen) that a later milestone's `After it`, `Flows` or `Parts` lines name and none of
            this milestone's or an earlier one's does: a scenario shows only what its milestone builds, even when a
            requirement's sentence mentions what a later milestone adds;
  - whole:  the file `whole.md`, beside the stories, holds a requirement no behaviour can show, in the form `# <title>`,
            `## Shown by the whole milestone`, then `- A<n>: <why, in a few words>` lines: a line with no id or no
            reason, an id that is no requirement or sits in a later milestone, an id twice, any other line.
            trace.py scenarios counts such an id as covered, as if a scenario named it.
What stands is read with design-app's own `check-design.py` (parse_stands, said_lines, sort_said, match_line,
lines_holding, holders, ruled_terms, terms_in, visible), the milestones with the chain's `trace.py`, and decisions.md
with write-requirements' `decisions.py`, never a copy.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import glob
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
NAME = re.compile(r"^\d{2,}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
DESIGN = re.compile(r"^Design: (screens/[^\s()]+\.html) \((\d+)\. (.+)\)$")
SCENARIO = re.compile(r"^(\d+)\. (.+) \(([^()]+)\)$")
IDS = re.compile(r"A\d+(?:, A\d+)*")
ACCEPTED = re.compile(r"accepted (P\d+), (\S.*)")
GWT = re.compile(r"\bGiven\b.*\bWhen\b.*\bThen\b", re.I | re.S)
NUMBER = re.compile(r"(?<![\w.,:])\d+(?:[.,:]\d+)*")
MARK = re.compile(r"(?<=\S) \*(?=[\s,)]|$)")
DEFAULTS = re.compile(r"defaults taken", re.I)
QUOTE = r'"((?:[^"\\]|\\.)*)"'
SECTIONS = ("Journey", "Scenarios", "Changelog")
GIVEN_WHEN_THEN = re.compile(r"^Given\s+(.*?)[,;]?\s+When\s+(.*?)[,;]?\s+Then\s+(.*)$", re.S)
WHOLE_FILE = "whole.md"
WHOLE_HEAD = "Shown by the whole milestone"
WHOLE_LINE = re.compile(r"^- (A\d+): (\S+(?:\s+\S+)+)$")
# The one place that lists words, because English has no mark for "a verb that only looks": a clause built on one of
# these, with nothing else done, is not an action (someone or something has to do something for a behaviour to show).
# A clause is read for its own words only. Such a word is the verb only when the word before it isn't one that makes it
# a noun (`out of view`, `a look`) or a purpose (`to see`): that word is read from the grammar of the line.
NOT_A_VERB_AFTER = {"to", "of", "in", "at", "on", "into", "by", "for", "from", "the", "a", "an", "its", "their", "your",
                    "my", "our", "his", "her", "this", "that", "no", "each", "every"}
LOOKING = {"look", "looks", "looked", "looking", "see", "sees", "saw", "view", "views", "viewed", "watch", "watches",
           "watched", "notice", "notices", "noticed", "glance", "glances", "glanced", "peek", "peeks", "observe",
           "observes", "observed"}
# Words of grammar that end a control's or screen's name in a plan line (`tap Print label to print`, `Mark all read just
# below`): the name is the capitalised words and the lowercase ones that go on with them, up to one of these.
NOT_PART_OF_A_NAME = {"to", "of", "in", "at", "on", "into", "by", "for", "from", "with", "without", "the", "a", "an",
                      "its", "their", "your", "my", "our", "his", "her", "this", "that", "and", "or", "then", "before",
                      "after", "beside", "just", "when", "while", "once", "as", "it", "is", "are", "so", "you", "can",
                      "each", "every", "only", "next", "than", "if", "where", "which", "till", "until", "below",
                      "above", "under", "over", "too", "but", "not", "no"}
CLAUSE_BREAK =re.compile(r",|;|\band\b|\bor\b|\bthen\b", re.I)
# Words that say where something sits or how it looks; a Then every clause of which is built on one of these shows no
# behaviour, only the design's placement (`above` and `below` alone are left out: an order is behaviour).
PLACEMENT = re.compile(r"\b(?:sits?|sitting|placed|positioned|aligned|wraps?|wrapped|truncated|cut off|bold|italic|"
                       r"font|colou?rs?)\b|\b(?:at|on|to) the (?:left|right|top|bottom)\b|\b(?:left|right) (?:of|side)\b",
                       re.I)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def story_files(folder):
    """The story files in the folder, in name order."""
    try:
        return sorted(f for f in os.listdir(folder) if f.endswith(".md") and f[:1].isdigit()
                      and os.path.isfile(os.path.join(folder, f)))
    except OSError:
        return []


def parse(text):
    """A story -> {title, shows, design: (line no, line), journey: [lines], scenarios: [(n, text, trace, line no)],
    changelog: [lines], fails: [form fails]}. Lines naming `Defaults taken` are the marks check's, not the form's."""
    s = {"title": None, "shows": None, "design": None, "journey": [], "scenarios": [], "changelog": [], "fails": []}
    f, state, heads, first = s["fails"], "head", [], True
    for i, raw in enumerate(text.splitlines(), 1):
        line = MARK.sub("", raw.rstrip())  # a ` *` is the marks check's
        if not line.strip() or DEFAULTS.search(line):
            continue
        if first:
            first = False
            if re.fullmatch(r"# \S.*", line):
                s["title"] = line[2:].strip()
                continue
            f.append("the first line isn't `# <the action>`")
            if not line.startswith("#"):
                continue
        if line.startswith("#"):
            h = line[3:].strip() if line.startswith("## ") else None
            if h in SECTIONS:
                heads.append(h)
                state = h
            else:
                f.append(f"line {i}: a heading the form doesn't have: {line[:60]}")
                state = "other"
            continue
        if state == "head":
            if line.startswith("Shows: ") and s["shows"] is None and s["design"] is None:
                s["shows"] = line[7:].strip()
            elif line.startswith("Design: ") and s["design"] is None:
                s["design"] = (i, line)
            else:
                f.append(f"line {i}: a line the form doesn't have before `## Journey`: {line[:60]}")
        elif state == "Journey":
            s["journey"].append(line.strip())
        elif state == "Scenarios":
            m = SCENARIO.match(line)
            if not m:
                f.append(f"line {i}: not a scenario `<n>. Given … When … Then … (<ids>)`: {line[:60]}")
            else:
                s["scenarios"].append((int(m.group(1)), m.group(2), m.group(3).strip(), i))
        elif state == "Changelog":
            if not line.startswith("- "):
                f.append(f"line {i}: a Changelog line not `- <what changed>`: {line[:60]}")
            s["changelog"].append(line)
    if not s["shows"]:
        f.append("no `Shows: <the happy path>` line after the title")
    if s["design"] is None:
        f.append("no `Design: screens/<stem>.html (<n>. <row name>)` line")
    elif not DESIGN.match(s["design"][1]):
        f.append(f"line {s['design'][0]}: `Design:` not `screens/<stem>.html (<n>. <row name>)`: {s['design'][1][:60]}")
    if heads != list(SECTIONS):
        f.append(f"the sections are {heads}, not Journey, Scenarios, Changelog")
    if "Journey" in heads and not GWT.search(" ".join(s["journey"])):
        f.append("the Journey isn't Given … When … Then …")
    if "Scenarios" in heads and not s["scenarios"]:
        f.append("no numbered scenario")
    last = 0
    for n, t, _, i in s["scenarios"]:
        if not GWT.search(t):
            f.append(f"line {i}: scenario {n} isn't Given … When … Then …")
        if n <= last:
            f.append(f"line {i}: scenario {n} comes after {last}: numbers are unique and rising")
        last = max(last, n)
    return s


def board_rows(text):
    """board.md -> {n: (name, phone file)} for each row with a `Phone:` line."""
    rows, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^### (\d+)\. (.+?)\s*$", line)
        if m:
            cur = (int(m.group(1)), m.group(2))
            continue
        if line.startswith("#"):
            cur = None
            continue
        p = re.match(r"^Phone: (screens/\S+)\s*$", line)
        if p and cur:
            rows[cur[0]] = (cur[1], p.group(1))
    return rows


def gwt(text):
    """(Given, When, Then) of a Given … When … Then … text, or None."""
    m = GIVEN_WHEN_THEN.match(" ".join(text.split()))
    return m.groups() if m else None


def only_looks(when):
    """True when every clause of a When rests on a verb of looking, so no one does anything."""
    clauses = [re.findall(r"[a-z']+", c.lower()) for c in CLAUSE_BREAK.split(when)]
    clauses = [c for c in clauses if c]
    return bool(clauses) and all(any(w in LOOKING and (i == 0 or c[i - 1] not in NOT_A_VERB_AFTER)
                                     for i, w in enumerate(c)) for c in clauses)


def only_placement(then):
    """True when every clause of a Then says only where things sit or how they look."""
    clauses = [c for c in CLAUSE_BREAK.split(then) if re.search(r"[a-z]", c, re.I)]
    return bool(clauses) and all(PLACEMENT.search(c) for c in clauses)


def design_words(board, pages, cd):
    """(the board rows' names as phrases of two words or more, in lower case; the capitalised words the screens and
    the rows show, in lower case, less the app's own name): what a Given may name to be concrete."""
    app = re.match(r"# Board: (.+?)\s*$", board.lstrip().splitlines()[0] if board.strip() else "")
    own = set(re.findall(r"[a-z0-9]+", (app.group(1) if app else "").lower()))
    names = [r[0] for r in board_rows(board).values()]
    phrases = set()
    for name in names:
        for part in [name] + name.split(", "):
            if len(part.split()) >= 2:
                phrases.add(" ".join(part.lower().split()))
    shown = " ".join(names + [cd.visible(p) for p in pages])
    caps = {w.lower() for w in re.findall(r"\b[A-Z][A-Za-z0-9'&]+", shown)} - own
    return phrases, caps


def is_concrete(given, phrases, caps):
    """A Given names something: a digit, a quoted text, a board row's name, or a capitalised word of the design."""
    if re.search(r"\d|\"[^\"]+\"|“[^”]+”", given):
        return True
    low = " ".join(re.findall(r"[a-z0-9']+", given.lower()))
    if any(re.search(r"(?<![a-z0-9'])" + re.escape(p) + r"(?![a-z0-9'])", low) for p in phrases):
        return True
    return any(w[0].isupper() and w.lower() in caps for w in re.findall(r"[A-Za-z][A-Za-z0-9'&]*", given)[1:])


def same_moment(text):
    """A Given or a When as the duplicate check compares it: lower case, words only."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def check_whole(name, text, ms_of, reqs, n):
    """The FAILs of whole.md, in the form: a title, `## Shown by the whole milestone`, `- A<n>: <why>` lines."""
    fails, seen, heads, first = [], set(), 0, True
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if first:
            first = False
            if re.fullmatch(r"# \S.*", line):
                continue
            fails.append(f"whole: {name} line {i}: the first line isn't `# <title>`")
        if line.startswith("#"):
            if line == f"## {WHOLE_HEAD}":
                heads += 1
            else:
                fails.append(f"whole: {name} line {i}: a heading the form doesn't have: {line[:60]}")
            continue
        m = WHOLE_LINE.match(line)
        if not m:
            fails.append(f"whole: {name} line {i}: not `- A<n>: <why>`, an id and a reason: {line[:60]}")
            continue
        rid = m.group(1)
        if rid not in reqs:
            fails.append(f"whole: {name} line {i}: {rid} is no requirement")
        elif ms_of.get(rid) is None or ms_of[rid] > n:
            fails.append(f"whole: {name} line {i}: {rid} isn't one of Milestone {n}'s requirements, nor an earlier one's")
        if rid in seen:
            fails.append(f"whole: {name} line {i}: {rid} is listed twice")
        seen.add(rid)
    if heads != 1:
        fails.append(f"whole: {name} has {heads} `## {WHOLE_HEAD}` headings, not one")
    return fails


def plan_text(m):
    """(the text of a milestone's `After it`, `Flows` and `Parts` lines, the names it puts in backticks): the milestone's
    own words for what it builds. A flow's id and a part's verb are left out; Requirements, Arrows and Frame aren't read."""
    texts, names = [], set()
    for line in m["lines"]:
        if line.startswith("After it"):
            texts.append(line.partition(":")[2])
    for line in m["flows"]:
        f = re.match(r"^\s*[-*]\s+`[^`]+`\s*:\s*(.*)$", line)
        if f:
            texts.append(f.group(1))
    for line in m["parts"]:
        p = re.match(r"^\s*[-*]\s+(?:adds|changes)\s+(.*?)\s*:\s+(\S.*)$", line)
        if p:
            names.update(x for x in re.findall(r"`([^`]+)`", p.group(1)) if x[:1].isupper())
            texts.append(p.group(2))
    return texts, names


def plan_terms(m):
    """The things a milestone's plan lines name: a part's name in backticks, and each run of capitalised words (with the
    lowercase words that go on with it, up to a word of grammar) that doesn't merely begin a sentence."""
    texts, terms = plan_text(m)
    for text in texts:
        toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9'&-]*|[.;:,()]", re.sub(r"`[^`]*`", " ", text))
        word = lambda k: k < len(toks) and toks[k][0].isalnum() and "'" not in toks[k]
        i, start = 0, True  # start: the word begins a sentence, so its capital says nothing
        while i < len(toks):
            if not (word(i) and toks[i][0].isupper()):
                start, i = toks[i] in ".;:", i + 1
                continue
            first, j = i + start, i + 1
            while word(j) and toks[j][0].isupper():
                j += 1
            caps = j - first
            while word(j) and toks[j][0].islower() and toks[j] not in NOT_PART_OF_A_NAME and j - first < caps + 2:
                j += 1
            if caps >= 1:
                terms.add(" ".join(toks[first:j]))
            start, i = False, j
    return terms


def later_only(ms, mine):
    """{term: the first later milestone naming it} for each thing the plan lines of a milestone after `mine` name that
    no plan line of milestones up to `mine` holds."""
    have = " ".join(" ".join(plan_text(m)[0]) + " " + " ".join(plan_text(m)[1]) for m in ms if m["n"] <= mine)
    out = {}
    for m in sorted(ms, key=lambda x: x["n"]):
        if m["n"] > mine:
            for t in sorted(plan_terms(m)):
                if t not in out and not re.search(r"(?<![A-Za-z0-9'])" + re.escape(t) + r"(?![A-Za-z0-9'])", have):
                    out[t] = m["n"]
    return out


def digits(s):
    return s.replace(",", "")


def owned(s, ms_of, n):
    """The milestone a story's ids hold it to: an earlier one when all its ids sit there, else n."""
    got = {ms_of.get(i) for _, _, t, _ in s["scenarios"] for i in re.findall(r"A\d+", t)}
    return got.pop() if len(got) == 1 and None not in got and next(iter(got)) < n else n


def milestone_stories(folder, ms_text, n):
    """[(file, title, scenario count)] for each story of milestone n in the folder, as finish.py prints them."""
    ms, _, _, _ = load("trace", TRACE_PY).parse_milestones(ms_text)
    ms_of = {i: m["n"] for m in ms for i in m["ids"]}
    out = []
    for name in story_files(folder):
        s = parse(read(os.path.join(folder, name)))
        if owned(s, ms_of, n) == n:
            out.append((name, s["title"] or "", len(s["scenarios"])))
    return out


def what_stands(rnd, cd):
    """(what stands as the quote and term checks read it, or None; the stands FAILs)."""
    p = os.path.join(rnd, "stands.md")
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(p):
        return None, [f"stands: no stands.md in {rnd}: what stands, from design-app"]
    if not os.path.isfile(said_path):
        return None, [f"stands: no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    st = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", st.lstrip().splitlines()[0] if st.strip() else "")
    secs, form = cd.parse_stands(st, head.group(1) if head else "<app>")
    if form:
        return None, [f"stands: {x}" for x in form]
    lines = cd.said_lines(read(said_path))
    where_of, _ = cd.sort_said(secs, lines)  # stands.md's own misses are design-app's check to report
    replaced = [(i, cd.norm(e["quote"]).lower().strip(" .,;:!")) for e in secs["Replaced"]
                for i in (cd.match_line(e["quote"], e["where"], lines) or [])]
    return {"lines": lines, "where_of": where_of, "replaced": replaced, "terms": cd.ruled_terms(secs)}, []


def check_stands(name, text, ctx, cd):
    lines, where_of, replaced = ctx["lines"], ctx["where_of"], ctx["replaced"]
    fails = []
    for m in re.finditer(QUOTE + r"(?: \(([^()]*(?:\([^()]*\)[^()]*)*)\))?", text):
        q = cd.norm(m.group(1))
        if len(q.strip(" .,;:!")) < 2:
            continue
        hits = (cd.lines_holding(q, m.group(2), lines) if m.group(2) else []) or cd.holders(q, lines)
        if not hits:
            continue  # words on no said.md line: a screen's words, not a quote
        got = set().union(*(where_of.get(i, set()) for i in hits))
        ql = q.lower().strip(" .,;:!")
        if any(i in hits and (rq in ql or ql in rq) for i, rq in replaced) or ("Replaced" in got and "Wants" not in got):
            fails.append(f"quote: {name}: \"{q[:60]}\" rests on words stands.md lists under ## Replaced")
        elif "Wants" not in got and "Ruled out" in got:
            fails.append(f"quote: {name}: \"{q[:60]}\" quotes a line stands.md lists under ## Ruled out")
        elif "Wants" not in got:
            fails.append(f"quote: {name}: \"{q[:60]}\" quotes a line that isn't under stands.md's ## Wants")
    terms = ctx["terms"]
    for i, line in enumerate(text.splitlines(), 1):
        found = cd.terms_in(cd.norm(line), terms) if terms else []
        if found:
            fails.append(f"term: {name} line {i} uses a Ruled out term: {', '.join(found)}")
    return fails


def check(folder, plan, n, req_folder, rnd):
    fails = []
    try:
        ms_text = read(os.path.join(plan, "data", "milestones.md"))
        req_text = read(os.path.join(req_folder, "data", "requirements.md"))
        board = read(os.path.join(rnd, "board.md"))
    except OSError as e:
        return [f"form: can't read {e.filename}"]
    trace, cd = load("trace", TRACE_PY), load("check_design", CHECK_DESIGN)
    ms, _, _, _ = trace.parse_milestones(ms_text)
    if not any(m["n"] == n for m in ms):
        return [f"ids: milestones.md has no Milestone {n}"]
    ms_of = {i: m["n"] for m in ms for i in m["ids"]}
    reqs = trace.parse_requirements(req_text)
    rows = board_rows(board)
    try:
        dec = load("decisions", DECISIONS_PY).parse(read(os.path.join(folder, "decisions.md")))
    except OSError:
        dec = {"proposals": []}
    accepted = {p["id"]: p for p in dec["proposals"]
                if re.fullmatch(r"accepted|changed: .+", p.get("Status", "")) and p.get("Decided")}
    given = [req_text, board] + [p.get("Proposal", "") + " " + p.get("Status", "") for p in accepted.values()]
    pages = [read(page) for page in sorted(glob.glob(os.path.join(rnd, "screens", "*.html")))]
    given += [cd.visible(p) for p in pages]
    allowed = {digits(x) for x in NUMBER.findall("\n".join(given))}
    phrases, caps = design_words(board, pages, cd)
    moments = {}

    files = story_files(folder)
    if not files:
        return [f"form: no story in {folder}: one `<NN>-<action>.md` per action"]
    ctx, fails = what_stands(rnd, cd)
    numbers = {}
    for name in files:
        if not NAME.match(name):
            fails.append(f"form: {name}: not `<NN>-<action>.md`, two digits and lower-case words joined by `-`")
        k = int(re.match(r"\d+", name).group())
        if k in numbers:
            fails.append(f"form: {name} and {numbers[k]} share the number {k:02d}")
        numbers.setdefault(k, name)
    for name in files:
        text = read(os.path.join(folder, name))
        s = parse(text)
        fails += [f"form: {name}: {x}" for x in s["fails"]]
        for i, line in enumerate(text.splitlines(), 1):
            if MARK.search(line):
                fails.append(f"marks: {name} line {i}: a ` *` mark: nothing in a story is added by AI")
            if DEFAULTS.search(line):
                fails.append(f"marks: {name} line {i}: `Defaults taken`: every scenario comes from a requirement or "
                             f"a screen; what nothing gives is a question or a proposal")
        mine = owned(s, ms_of, n)
        for k, t, tr, i in s["scenarios"]:
            a = ACCEPTED.fullmatch(tr)
            if IDS.fullmatch(tr):
                for rid in tr.split(", "):
                    if rid not in reqs:
                        fails.append(f"ids: {name} scenario {k}: {rid} is no requirement")
                    elif ms_of.get(rid) != mine:
                        fails.append(f"ids: {name} scenario {k}: {rid} isn't one of Milestone {mine}'s requirements")
            elif a:
                p = accepted.get(a.group(1))
                if not p or p["Decided"] != a.group(2).strip():
                    fails.append(f"ids: {name} scenario {k}: {a.group(1)} isn't a proposal the owner accepted on "
                                 f"{a.group(2).strip()} in decisions.md")
            else:
                fails.append(f"ids: {name} scenario {k}: `({tr[:40]})` isn't `(A<n>, A<n>)` or "
                             f"`(accepted P<n>, <date>)`")
        d = DESIGN.match(s["design"][1]) if s["design"] else None
        if d:
            row = rows.get(int(d.group(2)))
            if not row or row[1] != d.group(1) or " ".join(row[0].split()) != " ".join(d.group(3).split()):
                fails.append(f"design: {name}: `{s['design'][1][8:][:70]}` names no screen row of the board by its "
                             f"Phone: file, number and name")
        said = [s["title"] or "", s["shows"] or ""] + s["journey"] + [t for _, t, _, _ in s["scenarios"]]
        for line in said:
            loose = sorted({x for x in NUMBER.findall(line) if digits(x) not in allowed})
            if loose:
                fails.append(f"number: {name}: {', '.join(loose)} in \"{line[:60]}\": no requirement, screen or "
                             f"accepted proposal gives it")
        later = later_only(ms, mine)
        for line in said[1:]:
            for t in sorted(later, key=len, reverse=True):
                if re.search(r"(?<![A-Za-z0-9'])" + re.escape(t) + r"(?![A-Za-z0-9'])", line):
                    fails.append(f"later: {name}: \"{t}\" in \"{line[:60]}\": only Milestone {later[t]}'s plan lines "
                                 f"name it, none of Milestone {mine}'s or an earlier one's: a scenario shows only what "
                                 f"this milestone builds")
                    break
        parts = [("the Journey", " ".join(s["journey"]))] + [(f"scenario {k}", t) for k, t, _, _ in s["scenarios"]]
        for label, t in parts:
            g = gwt(t)
            if not g:
                continue  # not Given … When … Then …: the form's FAIL
            if only_looks(g[1]):
                fails.append(f"action: {name} {label}: the When \"{g[1][:60]}\" only looks: a When is something "
                             f"someone or something does")
            if only_placement(g[2]):
                fails.append(f"layout: {name} {label}: the Then \"{g[2][:60]}\" says only where things sit or how they "
                             f"look: put it in the Then of a behaviour scenario on that screen")
            if not is_concrete(g[0], phrases, caps):
                fails.append(f"concrete: {name} {label}: the Given \"{g[0][:60]}\" names nothing: a number, a quoted "
                             f"text or a name from the design's screens")
        for k, t, _, _ in s["scenarios"]:
            g = gwt(t)
            if g:
                key = (same_moment(g[0]), same_moment(g[1]))
                if key in moments:
                    fails.append(f"duplicate: {name} scenario {k} has the Given and the When of {moments[key]}: one "
                                 f"moment is one scenario")
                else:
                    moments[key] = f"{name} scenario {k}"
        if ctx:
            fails += check_stands(name, text, ctx, cd)
    if os.path.isfile(os.path.join(folder, WHOLE_FILE)):
        text = read(os.path.join(folder, WHOLE_FILE))
        fails += check_whole(WHOLE_FILE, text, ms_of, reqs, n)
        if ctx:
            fails += check_stands(WHOLE_FILE, text, ctx, cd)
    return fails


if __name__ == "__main__":
    if len(sys.argv) != 6 or not sys.argv[3].isdigit():
        print(__doc__)
        sys.exit(2)
    a = sys.argv[1:]
    fails = check(a[0], a[1], int(a[2]), a[3], a[4].rstrip("/") or "/")
    for x in fails:
        print(f"FAIL {x}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
