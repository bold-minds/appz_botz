#!/usr/bin/env python3
"""Compare two sortings of what stands, made apart from the same said.md, line by line.

Usage: python3 compare-stands.py <a.md> <b.md> [--said <said.md>] [--decisions <decisions.md>] [--keep <stands.md>]
                                 [--write <stands.md>]
  a.md, b.md: two drafts in stands.md's form, in the round folder.
  --said: what people said; by default <the drafts' folder>/../said.md.
  --decisions: the round's decisions.md, for the questions on what stands (`Blocks: what stands`) asked before; by
    default <the drafts' folder>/decisions.md, when it is there.
  --keep: the earlier round's stands.md, <round-N>/stands.md, when revising: each Ruled out line it quoted keeps its
    Terms. The board.md and screens/ beside it (read even when there is no stands.md) are what that round rests on:
    the lines its rows trace, and the words on its rows and screens.
  --write: write stands.md from the drafts: what they agree on, and each disagreement at its approved reading until
    a question in decisions.md answers it, then as the answer says.

Each line of said.md stands.md sorts (check-design.py's: the owner's, less an approval and an answer to a question on
what stands) is matched in each draft by an entry's quote and where. The drafts agree on a line when they put it in
the same place, `## Wants`, `## Replaced` or under `## Ruled out` alone, and rule out the same things on it,
compared thing by thing: an entry of one sort is the same thing as one of the other's on that line when they share a
Term or a word of their names (less a plural s); on a line both read as only saying no, one entry each is one thing.
--write takes draft a's entry for each thing both rule out and adds the Terms b's entry for that thing gives, never
another thing's (with --keep, the earlier round's entry for the same thing likewise, or as its own entry when no
entry here is that thing). A thing only one sort rules out is a disagreement (`rule out?`, asked by its line and its
name). A line no sort must place (someone else's words) is compared when both place it, and kept as placed when one
does.

A draft not in stands.md's form, or not sorting every line (check-design.py's rules), is printed as
`FAIL <draft>: <what>`, then `FAILS: <n>` last, and nothing is compared or written. Otherwise each disagreement no
question in decisions.md has answered is printed as a question for the decision page:
  DISAGREE (<where>) <the line's words>: a <place>; b <place>
  Question: Does "<earlier words>" still stand after "<later words>"?
            | Does "<words>" rule out <thing>?
            | Does "<words>" ask for anything besides ruling out <thing>?
  Pick: <the reading the evidence supports best: a suggestion, applied only once the owner answers>
  Why: <the evidence>. Nothing changes until you answer.
  Asked: Q<n>                     when decisions.md already asks it, still open
then `DISAGREEMENTS: <n>` last. Exits 1 when a draft fails, else 0.

Each question's two readings, the approved one first:
  still stand?  "Yes, it still stands": where the sort that kept the line put it | "No, the later words replace it"
  rule out?     "No, it doesn't rule that out": the thing not written | "Yes, it rules that out": its own entry
  besides?      "Yes, it's a want too": a want, and what it rules out | "No, it only rules that out"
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
# each question's readings: "found", what one sort found (replaced, ruled out, only no); "kept", the approved one.
# An answer in other words to a pick neither reading names (an older wording) counts as against "found".
PICKS = {"replaced": {"found": "No, the later words replace it", "kept": "Yes, it still stands"},
         "ruled": {"found": "Yes, it rules that out", "kept": "No, it doesn't rule that out"},
         "only no": {"found": "No, it only rules that out", "kept": "Yes, it's a want too"},
         "conflict": {"found": "Yes, it rules that out", "kept": "No, it doesn't rule that out"}}
# a question's kind and the words it quotes from the line it asks about (a conflict's: the limit's, then the want's)
CONFLICT = re.compile(r'Does "(.*?)" rule out (.*), which "(.*)" asks for\?$')
ASKS = [("replaced", re.compile(r'Does "(.*?)" still stand after "(.*)"\?$')),
        ("only no", re.compile(r'Does "(.*?)" ask for anything besides ruling out (.*)\?$')),
        ("ruled", re.compile(r'Does "(.*?)" rule out (.*)\?$'))]
SAYS_REPLACES = re.compile(r'\breplaces "((?:[^"\\]|\\.)*)"')
WAIT = cd.WAIT


def title(text):
    first = text.lstrip().splitlines()[0] if text.strip() else ""
    return first[len("# What stands: "):].strip() if first.startswith("# What stands: ") else "<app>"


def plain(q):
    return q.replace('\\"', '"')


def sort_draft(path, lines, settled):
    """A draft -> (app, {line index: {"place", "entry", "ruled": [entries]}}, fails)."""
    text = cd.read(path)
    app = title(text)
    secs, fails = cd.parse_stands(text, app)
    if fails:
        return app, {}, fails
    where_of, fails = cd.sort_said(secs, lines)
    fails += cd.partition_fails(lines, where_of, settled)
    out = {}
    for sec in cd.STANDS_SECTIONS:
        for e in secs[sec]:
            for i in cd.match_line(e["quote"], e["where"], lines) or []:
                if not cd.about_app(lines[i], settled):
                    continue
                got = out.setdefault(i, {"place": None, "entry": None, "ruled": []})
                if sec == "Ruled out":
                    got["ruled"].append(e)
                else:
                    got["place"], got["entry"] = sec, e
    for got in out.values():
        if got["place"] is None:
            got["place"] = ONLY_NO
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


def compare(a_path, b_path, said_path, dec_path=None, keep_path=None):
    """(printed lines, number of disagreements or None when a draft fails, stands.md as --write writes it)."""
    lines = cd.said_lines(cd.read(said_path))
    questions = cd.stands_questions(dec_path)
    app, a, fa = sort_draft(a_path, lines, questions)
    _, b, fb = sort_draft(b_path, lines, questions)
    fails = [f"FAIL {a_path}: {f}" for f in fa] + [f"FAIL {b_path}: {f}" for f in fb]
    if fails:
        return fails, None, None
    asks = asked(questions, lines)
    rests = approved(keep_path, lines)
    out, n, final = [], 0, {}
    for i, l in enumerate(lines):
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
            words = next(e for e in (da["entry"], db["entry"], *da["ruled"], *db["ruled"]) if e)["quote"]
            for e in only:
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
    wants, rul, replaced = gather(lines, final, a, b, keep_path)
    owner_keeps(questions, lines, wants, rul, replaced)
    more = conflicts(lines, wants, rul, replaced, asks, rests)
    return out + more, n + sum(l.startswith("CONFLICT ") for l in more), render(app, wants, rul, replaced)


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


def conflicts(lines, wants, rul, replaced, asks, rests):
    """A Ruled out Term in a standing want's own words (the owner asked for that very thing): a conflict, not an
    exclusion. Open, or answered no, the term leaves the entry; answered yes, the want is Replaced by the limit and the
    term stays. Each one not answered is printed as a question. Returns the printed lines."""
    traced, _ = rests
    found, out = [], []
    for i, w in sorted(wants.items()):
        for j, e in rul:
            if j == i:  # a want and what it rules out, on one line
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


def render(app, wants, rul, replaced):
    out = [f"# What stands: {app}", "", "## Wants"]
    out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})' for _, e in sorted(wants.items())]
    out += ["", "## Ruled out"]
    for _, e in rul:
        out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})', f"  Terms: {', '.join(e['terms'])}"]
    out += ["", "## Replaced"]
    out += [f'- "{e["quote"]}" ({e["where"]}): by "{e["by"][0]}" ({e["by"][1]})' for _, e in sorted(replaced.items())]
    return "\n".join(out) + "\n"


def gather(lines, final, a, b, keep_path):
    """Each line where it settled: ({line: want entry}, [(line, Ruled out entry)], {line: Replaced entry}); Ruled out
    entries with b's and the earlier round's Terms added."""
    kept = {}
    if keep_path and os.path.isdir(keep_path):
        keep_path = os.path.join(keep_path, "stands.md")
    if keep_path and os.path.isfile(keep_path):
        secs, bad = cd.parse_stands(cd.read(keep_path), title(cd.read(keep_path)))
        for e in ([] if bad else secs["Ruled out"]):
            for i in cd.match_line(e["quote"], e["where"], lines) or []:
                kept.setdefault(i, []).append(e)
    wants, rul, replaced = {}, [], {}
    for i in sorted(final):
        place, src, entries = final[i]
        if place == "Wants":
            wants[i] = dict(src["entry"])
        elif place == "Replaced":
            replaced[i] = dict(src["entry"])
            continue
        mine = {id(e) for e in entries}
        entries = [dict(e, terms=list(e["terms"])) for e in entries]
        sorts = [e for d in (a.get(i), b.get(i)) if d for e in d["ruled"] if id(e) not in mine]
        one_each = place == ONLY_NO and len(entries) == 1 and len(sorts) == 1
        for e, earlier in [(e, False) for e in sorts] + [(e, True) for e in kept.get(i, [])]:
            # another entry's Terms join only the entry that is the same thing (shares a Term or a name word), the
            # likest on a tie; never a different thing's. One the earlier round wrote that no entry here matches
            # stays as its own entry, while the line still rules something out
            if not entries:
                break
            to = max(entries, key=lambda x: same_thing(x, e))
            if not same_thing(to, e) and not (one_each and not earlier):
                if earlier:
                    entries.append(dict(e, terms=list(e["terms"])))
                continue
            seen = {t.lower() for t in to["terms"]}
            to["terms"] += [t for t in dict.fromkeys(e["terms"]) if t.lower() not in seen]
        rul += [(i, e) for e in entries]
    return wants, rul, replaced


def place(d):
    if d["place"] == "Replaced":
        return f'Replaced by "{d["entry"]["by"][0]}"'
    if d["place"] == ONLY_NO:
        return f"Ruled out alone ({things(d['ruled'])})"
    return "Wants" + (f", and Ruled out ({things(d['ruled'])})" if d["ruled"] else "")


def main(argv):
    flags = ("--said", "--decisions", "--keep", "--write")
    opts, args, it = {}, [], iter(argv)
    for x in it:
        if x in flags:
            opts[x] = next(it, None)
        else:
            args.append(x)
    if len(args) != 2 or None in opts.values():
        print(__doc__)
        return 2
    folder = os.path.dirname(os.path.abspath(args[0]))
    said = opts.get("--said") or os.path.join(os.path.dirname(folder), "said.md")
    if not os.path.isfile(said):
        print(f"FAIL no said.md at {said}")
        print("FAILS: 1")
        return 1
    dec = opts.get("--decisions") or os.path.join(folder, "decisions.md")
    out, n, merged = compare(args[0], args[1], said, dec, opts.get("--keep"))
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
