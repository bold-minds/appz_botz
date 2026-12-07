#!/usr/bin/env python3
"""Compare two sortings of what stands, made apart from the same said.md, line by line.

Usage: python3 compare-stands.py <a.md> <b.md> [--said <said.md>] [--decisions <decisions.md>] [--keep <stands.md>]
                                 [--write <stands.md>]
  a.md, b.md: two drafts in stands.md's form, in the round folder.
  --said: what people said; by default <the drafts' folder>/../said.md.
  --decisions: the round's decisions.md, for the questions on what stands (`Blocks: what stands`) asked before; by
    default <the drafts' folder>/decisions.md, when it is there.
  --keep: the earlier round's stands.md, when revising: each Ruled out line it quoted keeps its Terms.
  --write: write stands.md from the drafts: what they agree on, each disagreement at its answer or else its pick.

Each line of said.md stands.md sorts (check-design.py's: the owner's, less an approval and an answer to a question on
what stands) is matched in each draft by an entry's quote and where. The drafts agree on a line when they put it in
the same place, `## Wants`, `## Replaced` or under `## Ruled out` alone, and both or neither quote it under
`## Ruled out`. What a Ruled out entry is called, and its Terms, aren't compared: --write takes draft a's entries
(b's when a has none) and adds each Term only b gives. A line no sort must place (someone else's words) is compared
when both place it, and kept as placed when one does.

A draft not in stands.md's form, or not sorting every line (check-design.py's rules), is printed as
`FAIL <draft>: <what>`, then `FAILS: <n>` last, and nothing is compared or written. Otherwise each disagreement no
question in decisions.md has answered is printed as a question for the decision page, the stricter reading its pick
(Replaced over Wants, a line that only says no over a want; ruled out over not):
  DISAGREE (<where>) <the line's words>: a <place>; b <place>
  Question: Does "<earlier words>" still stand after "<later words>"?
            | Does "<words>" rule out <thing>?
            | Does "<words>" ask for anything besides ruling out <thing>?
  Pick: <the stricter reading>
  Why: <one line>
  Asked: Q<n>                     when decisions.md already asks it, still open
then `DISAGREEMENTS: <n>` last. A disagreement a question answered takes the pick when the answer is the pick, and
the other reading when it isn't. Exits 1 when a draft fails, else 0.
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
STRICT = {"Wants": 0, ONLY_NO: 1, "Replaced": 2}
PICK = {"replaced": "No, the later words replace it", "ruled": "Yes, it rules that out",
        "only no": "No, it only rules that out"}
# a question's kind and the words it quotes from the line it asks about
ASKS = [("replaced", re.compile(r'Does "(.*?)" still stand after "(.*)"\?$')),
        ("only no", re.compile(r'Does "(.*?)" ask for anything besides ruling out (.*)\?$')),
        ("ruled", re.compile(r'Does "(.*?)" rule out (.*)\?$'))]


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


def question(a, b):
    """The question two drafts that sort a line apart raise: (kind, question, why), or None when they agree."""
    pa, pb = a["place"], b["place"]
    if pa == pb and ruled(a) == ruled(b):
        return None
    if "Replaced" in (pa, pb) and pa != pb:
        rep, other = (a, pb) if pa == "Replaced" else (b, pa)
        e = rep["entry"]
        kept = "kept it as a want" if other == "Wants" else "kept it as a ruling"
        return ("replaced", f'Does "{plain(e["quote"])}" still stand after "{plain(e["by"][0])}"?',
                f"One sort {kept}; the other read the later words as replacing it.")
    words = plain(next(e for e in (a["entry"], b["entry"], *a["ruled"], *b["ruled"]) if e)["quote"])
    if pa != pb:  # Wants and Ruled out alone
        no = a if pa == ONLY_NO else b
        return ("only no", f'Does "{words}" ask for anything besides ruling out {things(no["ruled"])}?',
                "One sort read it as a want; the other as only saying no.")
    rul = a if ruled(a) else b
    return ("ruled", f'Does "{words}" rule out {things(rul["ruled"])}?',
            f"One sort read it as ruling out {things(rul['ruled'])}; the other didn't.")


def asked(questions, lines):
    """decisions.md's questions on what stands, by the line and kind they ask about: {(kind, line): question}."""
    out = {}
    for q in questions.values():
        for kind, rx in ASKS:
            m = rx.match(q.get("Question", "").strip())
            if m:
                for i in cd.holders(m.group(1), lines):
                    out.setdefault((kind, i), q)
                break
    return out


def settle(a, b, kind, q):
    """Where a line two drafts sort apart goes: (place, its draft, its Ruled out entries). q is the question asked on
    it, or None; an answer other than the pick takes the other reading."""
    looser = q is not None and q.get("Status", "").startswith("answered: ") \
        and cd.norm(q["Status"][len("answered: "):]) != cd.norm(q.get("Pick", ""))
    if kind == "replaced":
        rep, other = (a, b) if a["place"] == "Replaced" else (b, a)
        src = other if looser else rep
        return src["place"], src, src["ruled"] if src["place"] != "Replaced" else []
    if kind == "only no":
        no, want = (a, b) if a["place"] == ONLY_NO else (b, a)
        src = want if looser else no
        return src["place"], src, want["ruled"] or no["ruled"]
    rul, other = (a, b) if ruled(a) else (b, a)
    return a["place"], a, ([] if looser else rul["ruled"])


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
    out, n, final = [], 0, {}
    for i, l in enumerate(lines):
        if i not in a or i not in b:  # a line no one need sort (not the owner's), placed by one sort only
            if i in a or i in b:
                d = a.get(i) or b.get(i)
                final[i] = (d["place"], d, d["ruled"])
            continue
        da, db = a[i], b[i]
        q = question(da, db)
        if not q:
            final[i] = (da["place"], da, da["ruled"] or db["ruled"])
            continue
        kind, text, why = q
        q_asked = asks.get((kind, i))
        final[i] = settle(da, db, kind, q_asked)
        if q_asked and q_asked.get("Status", "").startswith("answered: "):
            continue
        n += 1
        out += [f'DISAGREE ({l["where"]}) {l["words"]}: a {place(da)}; b {place(db)}',
                f"Question: {text}", f"Pick: {PICK[kind]}", f"Why: {why}"]
        if q_asked:
            out.append(f"Asked: {q_asked['id']}")
    return out, n, write(app, lines, final, a, b, keep_path)


def write(app, lines, final, a, b, keep_path):
    """stands.md: each line where it settled; Ruled out entries with b's and the earlier round's Terms added."""
    kept = {}
    if keep_path and os.path.isfile(keep_path):
        secs, bad = cd.parse_stands(cd.read(keep_path), title(cd.read(keep_path)))
        for e in ([] if bad else secs["Ruled out"]):
            for i in cd.match_line(e["quote"], e["where"], lines) or []:
                kept.setdefault(i, []).append(e)
    wants, rul, replaced = [], [], []
    for i in sorted(final):
        place, src, entries = final[i]
        if place == "Wants":
            wants.append(src["entry"])
        elif place == "Replaced":
            replaced.append(src["entry"])
            continue
        entries = [dict(e, terms=list(e["terms"])) for e in entries]
        others = [e for d in (a.get(i), b.get(i)) if d for e in d["ruled"]] + kept.get(i, [])
        others = [e for e in others if all(e is not x for x in entries)]
        for e in others:
            # another sort's Terms go to the entry they share most with, the first on a tie
            low = {t.lower() for t in e["terms"]}
            to = max(entries, key=lambda x: len(low & {t.lower() for t in x["terms"]}), default=None)
            if to is None:
                break
            seen = {t.lower() for x in entries for t in x["terms"]}
            to["terms"] += [t for t in dict.fromkeys(e["terms"]) if t.lower() not in seen]
        rul += entries
    out = [f"# What stands: {app}", "", "## Wants"]
    out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})' for e in wants]
    out += ["", "## Ruled out"]
    for e in rul:
        out += [f'- {e["what"]}: "{e["quote"]}" ({e["where"]})', f"  Terms: {', '.join(e['terms'])}"]
    out += ["", "## Replaced"]
    out += [f'- "{e["quote"]}" ({e["where"]}): by "{e["by"][0]}" ({e["by"][1]})' for e in replaced]
    return "\n".join(out) + "\n"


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
