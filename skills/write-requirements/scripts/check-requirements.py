#!/usr/bin/env python3
"""Check write-requirements' output: the contract's checks on data/requirements.md against data/said.md and what
stands in the design round.

Usage: python3 check-requirements.py <folder> <round> [--since <earlier round>]
  folder: holds data/requirements.md and data/said.md
  round:  the approved design round, <design folder>/round-<N>/, holding stands.md; the design's said.md is beside it
  --since: the design round the requirements were last written from, <design folder>/round-<k>/, when the design
           has had a newer round since: each want new in what stands is checked to be said (`new:` below)

Fails:
  - said:   a `Said:` line not `Said: "<quote>" (<where>)`, or a quote not word for word in said.md on the line its
            where names (`(<where>)` as said.md gives it; `(accepted P<n>, <date>)` names the line
            `- (requirements decision page, <date>, owner, accepted P<n>|changed P<n>) "<sentence>"`);
  - source: a requirement with no `Said:` and no `From:` line;
  - ids:    a requirement line not `**A<n>. <sentence>.**`, an id used twice, or ids not rising in file order;
  - AI:     anything marked as added by AI: a line ending ` *`, `(default)`, "added by AI", "AI-added", a defaults
            section;
  - stands: no stands.md in the round, or one not in its form (design-app's `parse_stands`);
  - wants:  a requirement's `Said:` naming a line of the design's said.md (by its quote and where) that isn't under
            stands.md's `## Wants`, or that holds words a `## Replaced` entry lists for that line; lines added after
            the design (this skill's own decision page and comments) aren't in stands.md and aren't held to it;
  - tech:   a requirement's `Said:` quoting words stands.md keeps under `## For the tech design` (on the line its
            where names, holding those words or held in them): how the app is built or runs is no requirement;
  - terms:  a `## Ruled out` term, as a whole word or phrase whatever its case, in a requirement's sentence or in a
            quote on its `Said:` lines;
  - new:    with --since, a `## Wants` line of the round's stands.md that the earlier round's stands.md doesn't have
            under `## Wants` and no requirement's `Said:` quotes (on that said.md line, or on a line of the same words:
            one note given on two calls is one want); no stands.md in the earlier round.
Words are compared with spaces, curly quotes and case evened out, and the quote's own end punctuation dropped. What
stands is read with design-app's own `check-design.py` (its parse_stands, said_lines, lines_holding, sort_said,
tech_quotes, tech_words, ruled_terms and terms_in), never a copy.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
REQ = re.compile(r"^\*\*A(\d+)\. (.+)\.\*\*\s*$")
QUOTE = r'"((?:[^"\\]|\\.)*)"'
SAID_LINE = re.compile(r'(?:^|\s)Said: ' + QUOTE + r' \((.+)\)\s*$')
SAID_MD = re.compile(r'^- \((.+?)\) (".*)$')
ACCEPTED = re.compile(r"^accepted (P\d+), (.+)$", re.I)
AI_MARK = re.compile(r"(\s\*\s*$|\(default\)|added by ai|ai[- ]added|^#+\s*defaults?\b|^#+\s*lines added)", re.I)


def design_checker():
    spec = importlib.util.spec_from_file_location("check_design", CHECK_DESIGN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace('\\"', '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def said_lines(text):
    """[(where, [quotes])] for each `- (<where>) "<words>"` line of said.md, evened out."""
    out = []
    for line in text.splitlines():
        m = SAID_MD.match(line.strip())
        if m:
            out.append((norm(m.group(1)), [norm(q) for q in re.findall(QUOTE, m.group(2))]))
    return out


def found(quote, where, lines):
    q = norm(quote).strip(" .,;:!")
    a = ACCEPTED.match(norm(where))
    wheres = ({f"requirements decision page, {a.group(2)}, owner, accepted {a.group(1).lower()}",
               f"requirements decision page, {a.group(2)}, owner, changed {a.group(1).lower()}"} if a
              else {norm(where)})
    return bool(q) and any(w in wheres and any(q in s for s in qs) for w, qs in lines)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check_stands(rnd, reqs):
    """The stands checks: reqs is [(id, sentence, [(quote, where)])]. Returns FAIL lines."""
    p = os.path.join(rnd, "stands.md")
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(p):
        return [f"no stands.md in {rnd}: what stands, from design-app"]
    if not os.path.isfile(said_path):
        return [f"no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    cd = design_checker()
    text = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", text.lstrip().splitlines()[0] if text.strip() else "")
    secs, fails = cd.parse_stands(text, head.group(1) if head else "<app>")
    if fails:
        return fails
    lines = cd.said_lines(read(said_path))
    where_of, _ = cd.sort_said(secs, lines)  # stands.md's own misses are design-app's check to report
    low = [dict(l, where=l["where"].lower(), words=l["words"].lower()) for l in lines]
    replaced = [(i, cd.norm(e["quote"]).lower().strip(" .,;:!")) for e in secs["Replaced"]
                for i in (cd.match_line(e["quote"], e["where"], lines) or [])]
    tq = cd.tech_quotes(secs, lines)
    terms = cd.ruled_terms(secs)
    for rid, sentence, saids in reqs:
        for quote, where in saids:
            q = cd.norm(quote).lower().strip(" .,;:!")
            hits = cd.lines_holding(q, where.lower(), low)
            if not hits:
                continue  # a line added after the design, or a quote the said check has already failed
            got = set().union(*(where_of.get(i, set()) for i in hits))
            moot = any(i in hits and (rq in q or q in rq) for i, rq in replaced)
            if cd.tech_words(quote, hits, tq):
                fails.append(f"{rid}'s Said: quotes words stands.md keeps for the tech design: \"{quote[:60]}\": how "
                             "the app is built or runs is no requirement")
            elif moot or ("Replaced" in got and "Wants" not in got):
                fails.append(f"{rid}'s Said: rests on words stands.md lists under ## Replaced: \"{quote[:60]}\"")
            elif "Wants" not in got and "Ruled out" in got:
                fails.append(f"{rid}'s Said: quotes words stands.md lists under ## Ruled out: \"{quote[:60]}\"")
            elif "Wants" not in got:
                fails.append(f"{rid}'s Said: quotes a line that isn't under stands.md's ## Wants: \"{quote[:60]}\"")
        if terms:
            places = [("sentence", sentence)] + [("Said:", q) for q, _ in saids]
            found_terms = [(w, cd.terms_in(cd.norm(t), terms)) for w, t in places]
            found_terms = [(w, ts) for w, ts in found_terms if ts]
            if found_terms:
                fails.append(f"{rid} uses a Ruled out term: "
                             + "; ".join(f"{', '.join(ts)} in its {w}" for w, ts in found_terms))
    return fails


def wants_of(cd, rnd, lines):
    """(the round's stands.md Wants entries, each with the said.md lines it names), or None with no stands.md in form."""
    p = os.path.join(rnd, "stands.md")
    if not os.path.isfile(p):
        return None
    text = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", text.lstrip().splitlines()[0] if text.strip() else "")
    secs, bad = cd.parse_stands(text, head.group(1) if head else "<app>")
    return None if bad else [(e, cd.match_line(e["quote"], e["where"], lines) or []) for e in secs["Wants"]]


def check_new(rnd, since, reqs):
    """The new checks: each want new in the round's stands.md since the earlier round's is quoted by a Said:."""
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(said_path):
        return []  # the stands check has said so
    cd = design_checker()
    lines = cd.said_lines(read(said_path))
    now, then = wants_of(cd, rnd, lines), wants_of(cd, since, lines)
    if then is None:
        return [f"new: no stands.md in form in {since}: the round the requirements were written from"]
    if now is None:
        return []  # the stands check has said so
    before = {i for _, idx in then for i in idx}
    low = [dict(l, where=l["where"].lower(), words=l["words"].lower()) for l in lines]
    said = set()
    for _, _, saids in reqs:
        for quote, where in saids:
            for i in cd.lines_holding(cd.norm(quote).lower().strip(" .,;:!"), where.lower(), low):
                said |= {i, cd.norm(lines[i]["words"]).lower()}
    fails = []
    for e, idx in now:
        if not idx or any(i in before for i in idx):
            continue
        if not any(i in said or cd.norm(lines[i]["words"]).lower() in said for i in idx):
            fails.append(f"new: \"{e['quote'][:60]}\" ({e['where']}) stands under ## Wants since "
                         f"{os.path.basename(os.path.abspath(since))}/, and no requirement's Said: quotes it")
    return fails


def check(folder, rnd, since=None):
    fails = []
    texts = {}
    for name in ("requirements.md", "said.md"):
        try:
            texts[name] = read(os.path.join(folder, "data", name))
        except OSError:
            fails.append(f"no data/{name}")
    if fails:
        return fails
    req, lines = texts["requirements.md"], said_lines(texts["said.md"])

    reqs, cur, last = {}, None, 0
    for n, line in enumerate(req.splitlines(), 1):
        if AI_MARK.search(line):
            fails.append(f"line {n} is marked as added by AI: {line.strip()[:80]!r}")
        if line.startswith("#"):
            cur = None
            continue
        if line.startswith("**"):
            m = REQ.match(line)
            if not m:
                fails.append(f"line {n} isn't `**A<n>. <sentence>.**`: {line.strip()[:80]!r}")
                cur = None
                continue
            cur, num = f"A{m.group(1)}", int(m.group(1))
            if cur in reqs:
                fails.append(f"{cur} is used twice")
            elif num <= last:
                fails.append(f"{cur} comes after A{last}: ids rise in file order")
            last = num
            reqs[cur] = {"said": [], "from": 0, "sentence": m.group(2)}
            continue
        if cur and re.match(r"^From:\s*\S", line):
            reqs[cur]["from"] += 1
        if "Said:" in line:
            m = SAID_LINE.search(line)
            who = cur or f"line {n}"
            if not m:
                fails.append(f"{who}: `{line.strip()[:80]}` isn't `Said: \"<quote>\" (<where>)`")
                continue
            if cur and line.startswith("Said:"):
                reqs[cur]["said"].append((m.group(1), m.group(2)))
            if not found(m.group(1), m.group(2), lines):
                fails.append(f"{who} quotes {m.group(1)[:60]!r} ({m.group(2)[:50]}), which isn't word for word in "
                             f"said.md on that line")

    if not reqs:
        fails.append("requirements.md holds no `**A<n>. <sentence>.**` line")
    for rid, r in reqs.items():
        if not r["said"] and not r["from"]:
            fails.append(f"{rid} has no `Said:` or `From:` line")
    listed = [(rid, r["sentence"], r["said"]) for rid, r in reqs.items()]
    return fails + check_stands(rnd, listed) + (check_new(rnd, since, listed) if since else [])


if __name__ == "__main__":
    args = sys.argv[1:]
    since = None
    if len(args) == 4 and args[2] == "--since":
        since, args = args[3].rstrip("/"), args[:2]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    fails = check(args[0], args[1].rstrip("/"), since)
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
