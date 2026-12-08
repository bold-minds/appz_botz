#!/usr/bin/env python3
"""Compare two sortings of what stands, made apart from the same said.md, line by line.

Usage: python3 compare-stands.py <a.md> <b.md> [--said <said.md>] [--decisions <decisions.md>] [--keep <stands.md>]
                                 [--write <stands.md>]
       python3 compare-stands.py --keep <stands.md> --write <stands.md> [--said ...] [--decisions ...]
       python3 compare-stands.py --new <round> [--keep <stands.md>] [--said ...] [--decisions ...]
  a.md, b.md: two drafts in stands.md's form, in the round folder.
  --said: what people said; by default <the round>/../said.md.
  --decisions: the round's decisions.md, for the questions on what stands (`Blocks: what stands`) asked before; by
    default <the round>/decisions.md, when it is there.
  --keep: the earlier round's stands.md, <round-N>/stands.md, when revising. The board.md and screens/ beside it (read
    even when there is no stands.md) are what that round rests on: the lines its rows trace, and the words on its
    rows and screens.
  --write: write stands.md: what the earlier round settled, as it stood, and, from the drafts, what they agree on and
    each disagreement at its approved reading until a question in decisions.md answers it, then as the answer says.
    With no drafts, only when no line is new since the earlier round.
  --new: print the lines the two sorts must place for <round>: `NEW (<where>) <words>` each, then `NEW: <n>`.

Incremental: with --keep naming an earlier round whose stands.md is there and in its form, what that stands.md
settled is carried as it stood, every Wants, Replaced and Ruled out entry with its Terms, and never sorted again. The
drafts must place only the lines new since that round: each line stands.md sorts that the earlier stands.md doesn't
place. A draft may also move an earlier line, only under `## Replaced` by a new line; any other entry a draft gives an
earlier line isn't read. A move is compared like any line: when one sort moves it and the other doesn't, it is a
`still stand?` question, the line as it stood until answered. A question on what stands that decisions.md answers and
the earlier round's decisions.md had open (or didn't have) is applied to the lines it asks about: those lines are
taken as the earlier round's sorts read them with today's answers (each round's stands-a.md and stands-b.md replayed,
earlier rounds first; a round with no drafts holds what the round before it held, or its own stands.md when it is
the first). A conflict (below) is only looked for where a new, moved or answered line is one side of it. Without such
an earlier stands.md every line is new: the drafts sort everything.

Each line of said.md stands.md sorts (check-design.py's: the owner's, less an approval and an answer to a question on
what stands; a line's `; note: "<note>"` a line of its own, with that line's where, always sorted) is matched in each draft by an entry's quote and where. The drafts agree on a line when they put it in
the same place, `## Wants`, `## Replaced`, under `## Ruled out` alone or under `## For the tech design` alone (words
about how or where the app is built or runs, for design-system; a want may have such words there too, kept when either
sort finds them), and rule out the same things on it,
compared thing by thing: an entry of one sort is the same thing as one of the other's on that line when they share a
Term or a word of their names (less a plural s); on a line both read as only saying no, one entry each is one thing.
--write takes draft a's entry for each thing both rule out and adds the Terms b's entry for that thing gives, never
another thing's. A thing only one sort rules out is a disagreement (`rule out?`, asked by its line and its name),
unless the other sort rules it out on another line of the same words (one note given on two calls): then both rule it
out, and it is written once, as draft a's entry on the line a gives it. A
line no sort must place (someone else's words) is compared when both place it, and kept as placed when one does.

A draft not in stands.md's form, or not placing every new line (check-design.py's rules), is printed as
`FAIL <draft>: <what>`, then `FAILS: <n>` last, and nothing is compared or written; so is a --write with no drafts
while a line is new. Otherwise each disagreement no question in decisions.md has answered is printed as a question for
the decision page:
  DISAGREE (<where>) <the line's words>: a <place>; b <place>
  Question: Does "<earlier words>" still stand after "<later words>"?
            | Does "<words>" rule out <thing>?
            | Does "<words>" ask for anything besides ruling out <thing>?
            | Is "<words>" about how the app is built or runs, for the tech design, rather than about what it does?
  Pick: <the reading the evidence supports best: a suggestion, applied only once the owner answers>
  Why: <the evidence>. Nothing changes until you answer.
  Asked: Q<n>                     when decisions.md already asks it, still open
then `DISAGREEMENTS: <n>` last. Exits 1 when a draft fails, else 0.

Each question's two readings, the approved one first:
  still stand?  "Yes, it still stands": where the sort that kept the line put it | "No, the later words replace it"
  rule out?     "No, it doesn't rule that out": the thing not written | "Yes, it rules that out": its own entry
  besides?      "Yes, it's a want too": a want, and what it rules out | "No, it only rules that out"
  tech design?  "No, it's about what the app does": the other sort's place | "Yes, it's for the tech design"; while
                open, under `## For the tech design`, where nothing is drawn or ruled out on it
The pick: replaced when the later line's where says it replaces the line; else the approved reading when the earlier
round rests on it (a row traces the line; for rule out?, a Term of the thing is on a row or screen); else still
stands when the later line is a dropped item (dropping one thing decides nothing about another); else the reading of
the sort that found something (replaced, ruled out, only says no).
While a question is open, --write holds the approved reading whatever the pick: a line one sort keeps as a want stays a
want, and a Ruled out entry stays only when both sorts give it (so a line Replaced in one sort and under Ruled out
alone in the other is Replaced). Once it is answered: the reading the answer names; an answer in other words takes the
pick's reading when it is the pick, and the other reading when it isn't. An answered disagreement isn't printed.

Then, on what --write writes:
  A removal question in decisions.md (`Remove "<row name>"? It rests on "<words>", which "<later words>" replaced.`,
  or `... rules out.`) answered `No, keep it`: those words stand under `## Wants`, named for the row, and each Term in
  the row's name leaves the Ruled out entries the later words back (a Term in the words themselves is then a
  conflict, below). Open, or answered remove, it
  changes nothing here (check-design.py keeps the row while it is open).
  A Ruled out Term found in a standing want's quote (on another line than the entry's) is a conflict: the owner asked
  for that very thing. Unless answered, it is printed, and counted in DISAGREEMENTS:
    CONFLICT (<want's where>) <want's words>: Ruled out <thing> (<where>) uses <terms>
    Question: Does "<limiting words>" rule out <thing>, which "<want words>" asks for?
    Pick: "No, it doesn't rule that out" when the earlier round's board traces the want, or the want comes after the
          limit in said.md; else "Yes, it rules that out"
    Why: <the evidence>. Nothing changes until you answer.
    Asked: Q<n>
  Open or answered no, the terms leave the entry (an entry left with none goes; a line that then only said no is
  Replaced by the want); answered yes, they stay and the want is Replaced by the limit.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("check_design", os.path.join(HERE, "check-design.py"))
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)

ONLY_NO = "Ruled out alone"
TECH = cd.TECH
# each question's readings: "found", what one sort found (replaced, ruled out, only no, for the tech design); "kept",
# the approved one. An answer in other words to a pick neither reading names (an older wording) counts as against
# "found".
PICKS = {"replaced": {"found": "No, the later words replace it", "kept": "Yes, it still stands"},
         "ruled": {"found": "Yes, it rules that out", "kept": "No, it doesn't rule that out"},
         "only no": {"found": "No, it only rules that out", "kept": "Yes, it's a want too"},
         "tech": {"found": "Yes, it's for the tech design", "kept": "No, it's about what the app does"},
         "conflict": {"found": "Yes, it rules that out", "kept": "No, it doesn't rule that out"}}
# a question's kind and the words it quotes from the line it asks about (a conflict's: the limit's, then the want's)
CONFLICT = re.compile(r'Does "(.*?)" rule out (.*), which "(.*)" asks for\?$')
TECH_ASK = "about how the app is built or runs, for the tech design, rather than about what it does"
ASKS = [("replaced", re.compile(r'Does "(.*?)" still stand after "(.*)"\?$')),
        ("only no", re.compile(r'Does "(.*?)" ask for anything besides ruling out (.*)\?$')),
        ("tech", re.compile(r'Is "(.*?)" ' + re.escape(TECH_ASK) + r'\?$')),
        ("ruled", re.compile(r'Does "(.*?)" rule out (.*)\?$'))]
SAYS_REPLACES = re.compile(r'\breplaces "((?:[^"\\]|\\.)*)"')
WAIT = cd.WAIT


def title(text):
    first = text.lstrip().splitlines()[0] if text.strip() else ""
    return first[len("# What stands: "):].strip() if first.startswith("# What stands: ") else "<app>"


def plain(q):
    return q.replace('\\"', '"')


def by_line(secs, lines, settled):
    """Parsed stands.md sections -> {line index: {"place", "entry", "ruled": [entries], "tech": [entries]}}. A line
    under `## For the tech design` alone is in place TECH; a want may also have words there."""
    out = {}
    for sec in cd.STANDS_SECTIONS + (TECH,):
        for e in secs.get(sec, []):
            for i in cd.match_line(e["quote"], e["where"], lines) or []:
                if not cd.about_app(lines[i], settled):
                    continue
                got = out.setdefault(i, {"place": None, "entry": None, "ruled": [], "tech": []})
                if sec == "Ruled out":
                    got["ruled"].append(e)
                elif sec == TECH:
                    got["tech"].append(e)
                else:
                    got["place"], got["entry"] = sec, e
    for got in out.values():
        if got["place"] is None:
            got["place"] = TECH if got["tech"] and not got["ruled"] else ONLY_NO
    return out


def sort_draft(path, lines, settled, base=None, lenient=False):
    """A draft -> (app, {line index: {"place", "entry", "ruled": [entries]}}, fails). With base (what the earlier
    round settled, by line), the draft must place only the lines base doesn't, and of base's lines only a move under
    `## Replaced` by a new line is read. lenient: a replayed round's draft, checked when it was made; said.md has
    grown since, so nothing fails on lines it doesn't place."""
    text = cd.read(path)
    app = title(text)
    secs, fails = cd.parse_stands(text, app)
    if fails:
        return app, {}, fails
    where_of, fails = cd.sort_said(secs, lines)
    new = {i for i in range(len(lines)) if i not in (base or {})}
    if lenient:
        fails = []
    else:
        fails += cd.partition_fails(lines, where_of, settled, only=new) + cd.tech_fails(secs, lines, where_of)
    out = by_line(secs, lines, settled)
    for i in [i for i in out if i not in new]:
        d = out[i]
        by = d["entry"]["by"] if d["place"] == "Replaced" else None
        if by and any(j in new for j in cd.match_line(by[0], by[1], lines) or []):
            d["ruled"] = []
        else:
            del out[i]
    return app, out, fails


def things(ruled):
    return "; ".join(plain(e["what"]) for e in ruled)


def ruled(d):
    return bool(d["ruled"]) and d["place"] != "Replaced"


def kind_of(a, b):
    """The question two drafts that put a line in different places raise, or None when they put it in one place (what
    they rule out on it is then compared thing by thing, apart())."""
    pa, pb = a["place"], b["place"]
    if pa == pb:
        return None
    if TECH in (pa, pb):
        return "tech"
    return "replaced" if "Replaced" in (pa, pb) else "only no"


SMALL = {"with", "from", "that", "this", "than", "them", "other", "else", "anyone", "between", "about", "into", "only"}


def name_words(e):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9+]+", plain(e["what"]).lower()) if len(w) > 3 and w not in SMALL}


def same_thing(e, f):
    """How much two Ruled out entries on one line look like one thing: the Terms they share and the words their names
    share (a word less a plural s). 0 is two things."""
    return len({t.lower() for t in e["terms"]} & {t.lower() for t in f["terms"]}) + len(name_words(e) & name_words(f))


def apart(a, b):
    """What two drafts that put a line in one place rule out on it, thing by thing: (the things both rule out, as
    draft a's entries; each thing only one rules out). An entry of one sort is a thing the other rules out too when it
    shares a Term or a name word with one of the other's entries; on a line both read as only saying no, one entry
    each is one thing."""
    ea = a["ruled"] if a["place"] != "Replaced" else []
    eb = b["ruled"] if b["place"] != "Replaced" else []
    if a["place"] == ONLY_NO and len(ea) == len(eb) == 1:
        return list(ea), []
    both = [e for e in ea if any(same_thing(e, f) for f in eb)]
    return both, [e for e in ea if e not in both] + [f for f in eb if not any(same_thing(f, e) for e in ea)]


def thing_key(e):
    return cd.norm(plain(e["what"])).lower()


def readings(kind, a, b):
    """A disagreement's readings, each (place, its draft, its Ruled out entries): "kept" and "found", the answers'
    two, and "open", what stands.md holds until the owner answers."""
    if kind == "tech":
        tech, other = (a, b) if a["place"] == TECH else (b, a)
        found = (TECH, tech, [])
        # only a new line is sorted, so nothing approved rests on it: until answered its words wait for the tech
        # design, where nothing is drawn or ruled out on them
        return {"found": found, "kept": (other["place"], other, other["ruled"]), "open": found}
    if kind == "replaced":
        rep, other = (a, b) if a["place"] == "Replaced" else (b, a)
        found = ("Replaced", rep, [])
        kept = (other["place"], other, other["ruled"])
        # the approved reading: a want stays a want; the other sort's Ruled out entries aren't in both sorts
        return {"found": found, "kept": kept, "open": ("Wants", other, []) if other["place"] == "Wants" else found}
    if kind == "only no":
        no, want = (a, b) if a["place"] == ONLY_NO else (b, a)
    return {"found": (ONLY_NO, no, no["ruled"]), "kept": ("Wants", want, want["ruled"] or no["ruled"]),
            "open": ("Wants", want, want["ruled"])}


def approved(keep_path, lines):
    """What the earlier round rests on: (the said.md lines its rows trace, the words on its rows and screens)."""
    if not keep_path:
        return set(), []
    rnd = keep_path if os.path.isdir(keep_path) else os.path.dirname(os.path.abspath(keep_path))
    bp = os.path.join(rnd, "board.md")
    if not os.path.isfile(bp):
        return set(), []
    try:
        b = cd.board.parse(cd.read(bp))
    except cd.board.BoardError:
        return set(), []
    traced, texts = set(), []
    for r in (r for s in b["sections"] for r in s["rows"]):
        texts.append(cd.norm(" ".join([r["name"], r["shows"] or ""] + r["traces"])))
        for t in r["traces"]:
            for q in cd.QUOTE.findall(t.partition(": ")[2]):
                traced.update(cd.holders(q, lines))
    scr = os.path.join(rnd, "screens")
    if os.path.isdir(scr):
        texts += [cd.norm(cd.visible(cd.read(os.path.join(scr, f)))) for f in sorted(os.listdir(scr))
                  if f.endswith(".html")]
    return traced, texts


def question(kind, i, a, b, lines, rests):
    """(the question, its pick's reading, why) for a disagreement on line i; rests is approved()'s."""
    traced, texts = rests
    if kind == "tech":
        words = plain(next(e for e in (a["entry"], b["entry"], *a["tech"], *b["tech"], *a["ruled"], *b["ruled"])
                           if e)["quote"])
        text = f'Is "{words}" {TECH_ASK}?'
        if i in traced:
            return text, "kept", "The approved design rests on it; one sort read it as about how the app is built or runs."
        return text, "found", "One sort read it as about how the app is built or runs; the other as about what it does."
    if kind == "replaced":
        rep = a if a["place"] == "Replaced" else b
        e = rep["entry"]
        # the later words as the owner said them, whole, so the question reads without the sorts' short quote
        hit = cd.match_line(e["by"][0], e["by"][1], lines) or []
        later = plain(lines[hit[0]]["words"].strip().strip('"')) if len(hit) == 1 else plain(e["by"][0])
        text = f'Does "{plain(e["quote"])}" still stand after "{later}"?'
        says = SAYS_REPLACES.search(e["by"][1])
        if says and cd.norm(says.group(1)) in cd.norm(lines[i]["words"]):
            return text, "found", "The later words say they replace it."
        if i in traced:
            return text, "kept", "The approved design rests on it; one sort read the later words as replacing it."
        if e["by"][1] == "dropped":
            return text, "kept", "The later words drop something else; that decides nothing about this."
        return text, "found", "One sort read the later words as deciding the same thing differently; the other kept it."
    words = plain(next(e for e in (a["entry"], b["entry"], *a["ruled"], *b["ruled"]) if e)["quote"])
    no = a if a["place"] == ONLY_NO else b
    text = f'Does "{words}" ask for anything besides ruling out {things(no["ruled"])}?'
    if i in traced:
        return text, "kept", "The approved design rests on it as a want; one sort read it as only saying no."
    return text, "found", "One sort read it as only saying no; the other as a want."


def thing_question(e, words, rests):
    """(the question, its pick's reading, why) for a thing one sort rules out on a line and the other doesn't."""
    _, texts = rests
    text = f'Does "{plain(words)}" rule out {plain(e["what"])}?'
    terms = [(t, cd.term_re(cd.norm(t))) for t in e["terms"]]
    shown = list(dict.fromkeys(t for x in texts for t in cd.terms_in(x, terms)))
    if shown:
        return text, "kept", f"The approved design shows {', '.join(shown)}; one sort read it as ruling out {plain(e['what'])}."
    return text, "found", f"One sort read it as ruling out {plain(e['what'])}; the other didn't."


def answered(kind, q):
    """The reading an answered question takes: the one its answer names; else the pick's when the answer is the
    pick, and the other one when it isn't."""
    return cd.answer_reading(q, PICKS[kind])


def asked(questions, lines):
    """decisions.md's questions on what stands, by the line and kind they ask about: {(kind, line): question}; a
    conflict by ("conflict", the want's line, the limit's line)."""
    out = {}
    for q in questions.values():
        m = CONFLICT.match(q.get("Question", "").strip())
        if m:
            for i in cd.holders(m.group(3), lines):
                for j in cd.holders(m.group(1), lines):
                    out.setdefault(("conflict", i, j), q)
            continue
        for kind, rx in ASKS:
            m = rx.match(q.get("Question", "").strip())
            if m:
                for i in cd.holders(m.group(1), lines):
                    # a thing one sort rules out is asked by its line and its name
                    out.setdefault((kind, i) if kind != "ruled" else (kind, i, cd.norm(m.group(2)).lower()), q)
                break
    return out


def keep_round(keep_path):
    """The earlier round's folder --keep names (its stands.md, or the folder itself), or None."""
    if not keep_path:
        return None
    return os.path.abspath(keep_path) if os.path.isdir(keep_path) else os.path.dirname(os.path.abspath(keep_path))


def round_before(rnd):
    """round-<k-1>/ beside round-<k>/, when it is there."""
    m = re.fullmatch(r"round-(\d+)", os.path.basename(rnd or ""))
    if not m:
        return None
    p = os.path.join(os.path.dirname(rnd), f"round-{int(m.group(1)) - 1}")
    return p if os.path.isdir(p) else None


def stands_file(rnd, lines, settled):
    """(app, the round's stands.md by line), or None when it has none in its form."""
    p = os.path.join(rnd, "stands.md") if rnd else None
    if not p or not os.path.isfile(p):
        return None
    text = cd.read(p)
    secs, bad = cd.parse_stands(text, title(text))
    return None if bad else (title(text), by_line(secs, lines, settled))


def written_by_line(wants, rul, replaced, tech):
    out = {i: {"place": "Wants", "entry": e, "ruled": [], "tech": []} for i, e in wants.items()}
    out.update({i: {"place": "Replaced", "entry": e, "ruled": [], "tech": []} for i, e in replaced.items()})
    for i, e in rul:
        out.setdefault(i, {"place": ONLY_NO, "entry": None, "ruled": [], "tech": []})["ruled"].append(e)
    for i, es in tech.items():
        out.setdefault(i, {"place": TECH, "entry": None, "ruled": [], "tech": []})["tech"] = es
    return out


def replay(rnd, lines, questions):
    """What round rnd's stands.md holds with today's answers, by line, or None when it has no stands.md: its two
    sorts compared again on what the round before it held, replayed the same way; a round with no sorts holds what the
    round before it held, or its own stands.md when it is the first."""
    if not rnd:
        return None
    before = round_before(rnd)
    drafts = [os.path.join(rnd, f"stands-{x}.md") for x in "ab"]
    if all(os.path.isfile(d) for d in drafts):
        got = merge(drafts[0], drafts[1], lines, questions, replay(before, lines, questions), before, lenient=True)
        if not got["fails"]:
            return written_by_line(got["wants"], got["rul"], got["replaced"], got["tech"])
    own = stands_file(rnd, lines, questions)
    if own is None:
        return None
    earlier = replay(before, lines, questions)
    return earlier if earlier is not None else own[1]


def answered_since(rnd, lines, questions):
    """The lines a question on what stands asks about that decisions.md answers and the earlier round's decisions.md
    had open, or didn't have."""
    then = cd.stands_questions(os.path.join(rnd, "decisions.md"))
    now = {k: q for k, q in questions.items() if q.get("Status", "").startswith("answered: ")
           and not then.get(k, {}).get("Status", "").startswith("answered: ")}
    return {i for key in asked(now, lines) for i in key[1:] if isinstance(i, int)}


def new_lines(lines, questions, base):
    return [i for i, l in enumerate(lines) if cd.sorted_line(l, questions) and i not in (base or {})]


def carried(keep_path, lines, questions):
    """(app, what the earlier round settled by line, the lines answers since moved), or (None, None, set()) when the
    earlier round has no stands.md: then everything is sorted."""
    rnd = keep_round(keep_path)
    own = stands_file(rnd, lines, questions)
    if own is None:
        return None, None, set()
    app, base = own
    moved = answered_since(rnd, lines, questions)
    if moved:
        again = replay(rnd, lines, questions) or {}
        for i in moved:
            if i in again:
                base[i] = again[i]
            else:
                base.pop(i, None)
    return app, base, moved


def compare(a_path, b_path, said_path, dec_path=None, keep_path=None):
    """(printed lines, number of disagreements or None when a draft fails, stands.md as --write writes it)."""
    lines = cd.said_lines(cd.read(said_path))
    questions = cd.stands_questions(dec_path)
    app, base, moved = carried(keep_path, lines, questions)
    if a_path is None:
        new = new_lines(lines, questions, base)
        if new:
            return [f"FAIL no sorts: {len(new)} line(s) of said.md are new since the earlier round's stands.md; sort "
                    f"them twice: {lines[new[0]]['words'][:60]}"], None, None
    got = merge(a_path, b_path, lines, questions, base, keep_round(keep_path), fresh=moved)
    if got["fails"]:
        return got["fails"], None, None
    return got["out"], got["n"], render(got["app"] or app or "<app>", got["wants"], got["rul"], got["replaced"],
                                        got["tech"])


def merge(a_path, b_path, lines, questions, base, keep_rnd, lenient=False, fresh=()):
    """Compare two drafts on what base (by line, or None) leaves to sort: {"fails", "out", "n", "app", "wants", "rul",
    "replaced"}. No drafts (a_path None): base alone, with what answers and conflicts change."""
    a, b, app = {}, {}, None
    if a_path:
        app, a, fa = sort_draft(a_path, lines, questions, base, lenient)
        _, b, fb = sort_draft(b_path, lines, questions, base, lenient)
        fails = [f"FAIL {a_path}: {f}" for f in fa] + [f"FAIL {b_path}: {f}" for f in fb]
        if fails:
            return {"fails": fails}
    asks = asked(questions, lines)
    rests = approved(keep_rnd, lines)
    out, n, final, fresh = [], 0, {}, set(fresh)
    for i, l in enumerate(lines):
        was = base.get(i) if base is not None else None
        if was is not None:
            if i not in a and i not in b:  # settled in the earlier round, and nothing new moves it
                final[i] = (was["place"], was, was["ruled"])
                continue
            fresh.add(i)
            da, db = a.get(i, was), b.get(i, was)
            kind = kind_of(da, db)
            if not kind:  # both sorts move it, or it was Replaced already
                final[i] = (was["place"], was, []) if was["place"] == "Replaced" else ("Replaced", da, [])
                continue
            read = readings(kind, da, db)
            read["open"] = (was["place"], was, was["ruled"])  # as it stood, until the owner answers
            q_asked = asks.get((kind, i))
            if q_asked and q_asked.get("Status", "").startswith("answered: "):
                final[i] = read[answered(kind, q_asked)]
                continue
            final[i] = read["open"]
            text, pick, why = question(kind, i, da, db, lines, rests)
            n += 1
            out += [f'DISAGREE ({l["where"]}) {l["words"]}: a {place(da)}; b {place(db)}',
                    f"Question: {text}", f"Pick: {PICKS[kind][pick]}", f"Why: {why} {WAIT}"]
            if q_asked:
                out.append(f"Asked: {q_asked['id']}")
            continue
        if i in a or i in b:
            fresh.add(i)
        if i not in a or i not in b:  # a line no one need sort (not the owner's), placed by one sort only
            if i in a or i in b:
                d = a.get(i) or b.get(i)
                final[i] = (d["place"], d, d["ruled"])
            continue
        da, db = a[i], b[i]
        kind = kind_of(da, db)
        if not kind:
            both, only = apart(da, db)
            written = list(both)
            words = next(e for e in (da["entry"], db["entry"], *da["ruled"], *db["ruled"], *da.get("tech", []),
                                     *db.get("tech", [])) if e)["quote"]
            twins = [j for j in range(len(lines)) if j != i and j in a and j in b
                     and cd.norm(lines[j]["words"]) == cd.norm(l["words"])]
            for e in only:
                # the same words on another line (one note on two calls): what one sort rules out here and the other
                # on that line is one thing both rule out, written once, as draft a's
                mine = any(e is x for x in da["ruled"])
                if any(same_thing(e, f) for j in twins for f in (b if mine else a)[j]["ruled"]):
                    if mine:
                        written.append(e)
                    continue
                q_asked = asks.get(("ruled", i, thing_key(e)))
                if q_asked and q_asked.get("Status", "").startswith("answered: "):
                    if answered("ruled", q_asked) == "found":
                        written.append(e)
                    continue
                text, pick, why = thing_question(e, words, rests)
                n += 1
                out += [f'DISAGREE ({l["where"]}) {l["words"]}: a {place(da)}; b {place(db)}',
                        f"Question: {text}", f"Pick: {PICKS['ruled'][pick]}", f"Why: {why} {WAIT}"]
                if q_asked:
                    out.append(f"Asked: {q_asked['id']}")
            if da["place"] == ONLY_NO and not written:  # a line that only says no rules out something
                written = [e for e in only if e in da["ruled"]] or list(only)
            final[i] = (da["place"], da, written)
            continue
        read = readings(kind, da, db)
        q_asked = asks.get((kind, i))
        if q_asked and q_asked.get("Status", "").startswith("answered: "):
            final[i] = read[answered(kind, q_asked)]
            continue
        final[i] = read["open"]
        text, pick, why = question(kind, i, da, db, lines, rests)
        n += 1
        out += [f'DISAGREE ({l["where"]}) {l["words"]}: a {place(da)}; b {place(db)}',
                f"Question: {text}", f"Pick: {PICKS[kind][pick]}", f"Why: {why} {WAIT}"]
        if q_asked:
            out.append(f"Asked: {q_asked['id']}")
    wants, rul, replaced, tech = gather(lines, final, a, b)
    owner_keeps(questions, lines, wants, rul, replaced)
    more = conflicts(lines, wants, rul, replaced, asks, rests, None if base is None else fresh)
    return {"fails": [], "out": out + more, "n": n + sum(l.startswith("CONFLICT ") for l in more), "app": app,
            "wants": wants, "rul": rul, "replaced": replaced, "tech": tech}


def owner_keeps(questions, lines, wants, rul, replaced):
    """A removal the owner answered `No, keep it`: the words the row rests on stand as a want, and each Term in the
    row's name leaves the Ruled out entries the later words back (a Term in those words is left to conflicts(), which
    asks: the words may name more than the row). An open removal or one answered remove changes nothing here:
    check-design.py keeps the row while open."""
    asked_rm, _ = cd.removals(questions)
    for x in asked_rm:
        if x["reading"] != "keep":
            continue
        for i in cd.holders(x["words"], lines):
            if i not in wants:
                replaced.pop(i, None)
                wants[i] = {"what": x["row"], "quote": x["words"], "where": lines[i]["where"], "terms": None, "by": None}
        later = set(cd.holders(x["later"], lines))
        for j, e in list(rul):
            if j in later:
                drop(e, [t for t in e["terms"] if cd.term_re(cd.norm(t)).search(cd.norm(x["row"]))],
                     j, wants, rul, replaced, (x["words"], lines[min(cd.holders(x["words"], lines))]["where"]))


def drop(e, terms, j, wants, rul, replaced, by):
    """Take terms off Ruled out entry e (backed by line j). An entry left with none goes; a line then in no section
    (it only said no) is Replaced by the words that keep what it ruled out."""
    low = {t.lower() for t in terms}
    e["terms"] = [t for t in e["terms"] if t.lower() not in low]
    if e["terms"]:
        return
    rul[:] = [(k, x) for k, x in rul if x is not e]
    if j not in wants and all(k != j for k, _ in rul):
        replaced[j] = {"what": "", "quote": e["quote"], "where": e["where"], "terms": None, "by": by}


def conflicts(lines, wants, rul, replaced, asks, rests, fresh=None):
    """A Ruled out Term in a standing want's own words (the owner asked for that very thing): a conflict, not an
    exclusion. Open, or answered no, the term leaves the entry; answered yes, the want is Replaced by the limit and the
    term stays. Each one not answered is printed as a question. Returns the printed lines. fresh: when only part of
    said.md was sorted, the lines a conflict must have on one side; the rest was settled in an earlier round."""
    traced, _ = rests
    found, out = [], []
    for i, w in sorted(wants.items()):
        for j, e in rul:
            if j == i:  # a want and what it rules out, on one line
                continue
            if fresh is not None and i not in fresh and j not in fresh:
                continue
            hits = [t for t in e["terms"] if cd.term_re(cd.norm(t)).search(cd.norm(w["quote"]))]
            if hits:
                found.append((i, w, j, e, hits))
    gone = set()
    for i, w, j, e, hits in found:
        q = asks.get(("conflict", i, j))
        if q and answered("conflict", q) == "found":
            gone.add(i)
            replaced[i] = dict(w, by=(e["quote"], e["where"]))
    for i in gone:
        wants.pop(i, None)
        rul[:] = [(k, x) for k, x in rul if k != i]  # what a replaced line ruled out no longer stands
    for i, w, j, e, hits in found:
        if i in gone or all(x is not e for _, x in rul):
            continue
        q = asks.get(("conflict", i, j))
        if not (q and q.get("Status", "").startswith("answered: ")):
            if i in traced:
                pick, why = "kept", "The approved design rests on the want; the limit's Terms name what it asks for."
            elif i > j:
                pick, why = "kept", "The want comes after the limit in what was said."
            else:
                pick, why = "found", "The limit comes after the want in what was said."
            out += [f'CONFLICT ({w["where"]}) {plain(w["quote"])}: Ruled out {plain(e["what"])} ({e["where"]}) uses '
                    f'{", ".join(hits)}',
                    f'Question: Does "{plain(e["quote"])}" rule out {plain(e["what"])}, which "{plain(w["quote"])}" '
                    f'asks for?', f"Pick: {PICKS['conflict'][pick]}", f"Why: {why} {WAIT}"]
            if q:
                out.append(f"Asked: {q['id']}")
        drop(e, hits, j, wants, rul, replaced, (w["quote"], w["where"]))
    return out


def render(app, wants, rul, replaced, tech=None):
    out = [f"# What stands: {app}", "", "## Wants"]
    out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})' for _, e in sorted(wants.items())]
    out += ["", "## Ruled out"]
    for _, e in rul:
        out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})', f"  Terms: {', '.join(e['terms'])}"]
    out += ["", "## Replaced"]
    out += [f'- "{e["quote"]}" ({e["where"]}): by "{e["by"][0]}" ({e["by"][1]})' for _, e in sorted(replaced.items())]
    if tech:
        out += ["", f"## {TECH}"]
        out += [f'- "{e["quote"]}" ({e["where"]})' for _, es in sorted(tech.items()) for e in es]
    return "\n".join(out) + "\n"


def tech_of(i, place, src, a, b):
    """The For the tech design entries of line i: its settled source's; on a line both sorts keep as a want, either
    sort's (one sort finding words for the tech design on a want keeps them: nothing is drawn or ruled out on them)."""
    both_want = place == "Wants" and all(d and d["place"] == "Wants" for d in (a.get(i), b.get(i)))
    for d in (src, a.get(i), b.get(i)) if both_want else (src,):
        if d and d.get("tech"):
            return [dict(e) for e in d["tech"]]
    return []


def gather(lines, final, a, b):
    """Each line where it settled: ({line: want entry}, [(line, Ruled out entry)], {line: Replaced entry},
    {line: [For the tech design entries]}); Ruled out entries with b's Terms added. A line the earlier round settled
    comes as it stood (its entries are base's, neither sort's)."""
    wants, rul, replaced, tech = {}, [], {}, {}
    for i in sorted(final):
        place, src, entries = final[i]
        if place in ("Wants", TECH) and tech_of(i, place, src, a, b):
            tech[i] = tech_of(i, place, src, a, b)
        if place == TECH:
            continue
        if place == "Wants":
            wants[i] = dict(src["entry"])
        elif place == "Replaced":
            replaced[i] = dict(src["entry"])
            continue
        mine = {id(e) for e in entries}
        entries = [dict(e, terms=list(e["terms"])) for e in entries]
        sorts = [e for d in (a.get(i), b.get(i)) if d for e in d["ruled"] if id(e) not in mine]
        one_each = place == ONLY_NO and len(entries) == 1 and len(sorts) == 1
        for e in sorts:
            # another entry's Terms join only the entry that is the same thing (shares a Term or a name word), the
            # likest on a tie; never a different thing's
            if not entries:
                break
            to = max(entries, key=lambda x: same_thing(x, e))
            if not same_thing(to, e) and not one_each:
                continue
            seen = {t.lower() for t in to["terms"]}
            to["terms"] += [t for t in dict.fromkeys(e["terms"]) if t.lower() not in seen]
        rul += [(i, e) for e in entries]
    return wants, rul, replaced, tech


def place(d):
    if d["place"] == TECH:
        return TECH
    if d["place"] == "Replaced":
        return f'Replaced by "{d["entry"]["by"][0]}"'
    if d["place"] == ONLY_NO:
        return f"Ruled out alone ({things(d['ruled'])})"
    return "Wants" + (f", and Ruled out ({things(d['ruled'])})" if d["ruled"] else "")


def main(argv):
    flags = ("--said", "--decisions", "--keep", "--write", "--new")
    opts, args, it = {}, [], iter(argv)
    for x in it:
        if x in flags:
            opts[x] = next(it, None)
        else:
            args.append(x)
    new = "--new" in opts
    if None in opts.values() or (new and (args or "--write" in opts)) or \
            (not new and len(args) != 2 and not (not args and opts.get("--write") and opts.get("--keep"))):
        print(__doc__)
        return 2
    folder = os.path.abspath(opts["--new"]) if new else \
        os.path.dirname(os.path.abspath(args[0] if args else opts["--write"]))
    said = opts.get("--said") or os.path.join(os.path.dirname(folder), "said.md")
    if not os.path.isfile(said):
        print(f"FAIL no said.md at {said}")
        print("FAILS: 1")
        return 1
    dec = opts.get("--decisions") or os.path.join(folder, "decisions.md")
    if new:
        lines = cd.said_lines(cd.read(said))
        questions = cd.stands_questions(dec)
        _, base, _ = carried(opts.get("--keep"), lines, questions)
        got = new_lines(lines, questions, base)
        for i in got:
            print(f"NEW ({lines[i]['where']}) {lines[i]['words']}")
        print(f"NEW: {len(got)}")
        return 0
    out, n, merged = compare(*(args or (None, None)), said, dec, opts.get("--keep"))
    for l in out:
        print(l)
    if n is None:
        print(f"FAILS: {len(out)}")
        return 1
    if opts.get("--write"):
        with open(opts["--write"], "w", encoding="utf-8") as f:
            f.write(merged)
    print(f"DISAGREEMENTS: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
