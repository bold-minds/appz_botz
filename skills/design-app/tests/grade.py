#!/usr/bin/env python3
"""Grade one trial of design-app against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), the design folder, reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `scripts/check-design.py` on the round,
`scripts/board.py`'s parser for the board's form, write-requirements' `decisions.py` for the decision page and the
calls. On top of those, one check per line of the contract a script of the skill's can't see:
  every case   the case's files are as they were (a revision adds only its round and said.md's new lines)
  designs      said.md holds what people said as given; check-design.py passes; board.md's sections in the
               contract's order, none empty, the System row last, each row in the form, each screen a
               <stem>.html / <stem>-desktop.html pair, `## Decisions` naming decide.html (or the address given);
               every You accepted quote an accepted proposal; screen files self-contained, nothing cut with "…",
               each phone with its status bar's time; system.svg at most 760 px wide; decide.html exactly what
               `decisions.py page` makes of decisions.md; check-design.py ran on the round after its last change
               (transcript.jsonl, read by transcript.py; a `finish.py` run is a run of it, and not a change; a write
               is a redirect, cp, mv, tee, board.py, `decisions.py page|apply`, an edit, or python's open(..., "w"),
               sed -i or perl -i on a command naming the round); the reply's fixed lines are what `finish.py`
               prints on the round as the trial left it (`Round:`, `Board:`, `Decision page:`, each open item with
               its pick, check-design.py's last line), each its own line, as printed, and no other line of those
               kinds (`Approved:` among them); stands.md sorted twice: compare-stands.py ran on the round's
               stands-a.md and stands-b.md, or with none when `--new` prints `NEW: 0`, every disagreement it prints
               (run again here) is a question on the decision page with `Blocks: what stands`, and stands.md is
               what its --write makes (--keep the earlier round's, whether or not it has a stands.md); revising,
               every question on what stands the round adds is one it prints
  revise       round-N byte for byte; round-N+1 holds those of comments.md, calls.md, notes.md that came back,
               as given; said.md adds one line per comment and per call in the contract's form; changes.md
               quotes each comment's words and each call's line, as given; decisions.md carries each call as
               `decisions.py apply` writes it; accepted proposals drawn, rejected ones not; a comment that
               doesn't name its part changes nothing, is `asked which part` and comes back; said.md gains no
               approval line; with expect's "approved", `check-design.py --approved` on the round agrees
  clean        (a revise case with "clean": true) said.md unchanged; changes.md only `- forced by` lines, at least
               forced_min `- forced by what stands: <what changed>`; stands.md sorts each line as the earlier round's
               did and keeps its Ruled out terms (check-design.py, run above, then fails what still rests on Replaced
               words or names a Ruled out term); every row and screen file the earlier round had is still there,
               unless the owner answered a removal question on it remove (a Clean asks, never removes on its own)
  approve      `Approved: all` and nothing else: said.md gains only `- (<where>, <date>, owner) "Approved: all"`;
               when the round as the case froze it passes the What stands checks, no new round, nothing else
               changes, and the reply says so; when it doesn't, the Clean revision comes first: round N+1 passes
               check-design.py, its changes.md is the Clean form, it keeps what stood and removes nothing on
               its own, the reply's fixed lines are
               finish.py's on it, and the reply names changes.md
  chaos        with what people said missing, nothing is designed and the reply names what's missing
And each case's expect.json facts: quotes that must be on the board (`on_board`), what must not be drawn
(`not_drawn`), screen stems that must exist, be gone or say given words, the fewest questions.
INFO lines report the time; they don't fail. Prints PASS or FAIL per check, then `FAILS: <n>` last; exits 1 when
n > 0.
"""
import glob
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
CHECK = os.path.join(SCRIPTS, "check-design.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
COMPARE = os.path.join(SCRIPTS, "compare-stands.py")
# a shell redirect: `>` or `>>` at a word's start (not `2>`, `<script>`, or a `|>` or `'>` inside a quoted pattern)
REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
# the reply's fixed lines, as finish.py prints them
FIXED = re.compile(r"^(Round|Board|Decision page|check-design\.py): |^Approved: (yes|no): |^[PQ]\d+: .+ Pick: ")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
sys.path.insert(0, HERE)
import transcript  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


board = load("board", os.path.join(SCRIPTS, "board.py"))
dec = load("decisions", DECISIONS_PY)
cd = load("check_design", CHECK)
QUOTE = re.compile(r'"((?:[^"\\]|\\.)*)"')

if len(sys.argv) != 4:
    print(__doc__)
    sys.exit(2)
case, trial, took = sys.argv[1], sys.argv[2], float(sys.argv[3])
with open(os.path.join(case, "expect.json"), encoding="utf-8") as f:
    expect = json.load(f)
results = []


def check(cid, ok, detail=""):
    results.append((cid, bool(ok), detail))


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace", newline="") as f:
            return f.read()
    except OSError:
        return ""


def readb(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def norm(s):
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'").replace('\\"', '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def digest(folder, skip=()):
    out = {}
    for root, _, files in os.walk(folder):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), folder)
            if any(rel == s or rel.startswith(s + os.sep) for s in skip):
                continue
            out[rel] = hashlib.sha256(readb(os.path.join(root, name))).hexdigest()
    return out


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "") or ""
except (OSError, ValueError):
    reply = ""
kind = expect["kind"]
design = os.path.join(trial, expect["design"])
rname = expect.get("round", "round-1")
RN = re.escape(rname) + r"(?!\d)"
rnd = os.path.join(design, rname)
given_design = os.path.join(case, expect["design"])  # the frozen design folder, when the case holds one
# a reply line as written, less Markdown's code ticks and a leading list marker, which only change how it shows; a
# path before the round's folder is evened out, since the trial may have run finish.py from anywhere
rlines = [re.sub(r"^(Round|Board|Decision page): \S*?(round-\d+/)", r"\1: \2",
                 re.sub(r"^[-*]\s+", "", l.strip().replace("`", ""))) for l in reply.splitlines()]


def fixed_lines(rnd_dir):
    """The reply's fixed lines are finish.py's on the round as the trial left it: each its own line, as printed, and
    no other line of those kinds. finish.py runs on a copy, since it builds decide.html and board-writes.json."""
    top = os.path.relpath(rnd_dir, trial).split(os.sep)[0]
    with tempfile.TemporaryDirectory() as tmp:
        if os.path.isdir(os.path.join(trial, top)):
            shutil.copytree(os.path.join(trial, top), os.path.join(tmp, top))
        link = ["--decisions-link", expect["decisions_link"]] if expect.get("decisions_link") else []
        p = subprocess.run([sys.executable, FINISH, os.path.relpath(rnd_dir, trial)] + link, cwd=tmp,
                           capture_output=True, text=True, timeout=300)
    want = [re.sub(r"^(Round|Board|Decision page): \S*?(round-\d+/)", r"\1: \2", l)
            for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in rlines]
    stray = [l for l in rlines if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the round as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

def sorted_twice(rnd_dir, earlier_dir=None):
    """stands.md comes from two sorts of what is new since the earlier round's stands.md (everything, when there is
    none): compare-stands.py ran on the round's stands-a.md and stands-b.md, or, when no line is new
    (`compare-stands.py --new` prints `NEW: 0`), with no sorts; every disagreement it prints is a question on the
    decision page with `Blocks: what stands`; and stands.md is what its --write makes. Revising, every question on what
    stands the round adds is one it prints: none about a line nothing new touches."""
    rn = re.escape(os.path.basename(rnd_dir)) + r"(?!\d)"
    # the earlier round's stands.md, read by the script even when it isn't there: its board and screens beside it
    keep = ["--keep", os.path.join(earlier_dir, "stands.md")] if earlier_dir else []
    common = ["--said", os.path.join(design, "said.md"), "--decisions", os.path.join(rnd_dir, "decisions.md")] + keep
    p = subprocess.run([sys.executable, COMPARE, "--new", rnd_dir] + common, capture_output=True, text=True, timeout=120)
    nothing_new = p.stdout.splitlines()[-1:] == ["NEW: 0"]
    drafts = [os.path.join(rnd_dir, f"stands-{x}.md") for x in "ab"]
    missing = [os.path.basename(d) for d in drafts if not os.path.isfile(d)]
    if nothing_new and len(missing) == 2:
        drafts, missing = [], []
    calls = [(c, o) for k, c, o in transcript.calls(os.path.join(trial, "transcript.jsonl"))
             if k == "bash" and re.search(r"\bcompare-stands\.py\b", c) and re.search(rn, c)
             and re.search(r"^DISAGREEMENTS: \d+\s*$", o, re.M)]
    if drafts:
        ran = [o for c, o in calls if re.search(r"\bcompare-stands\.py\b[^|;&\n]*\bstands-a\.md[^|;&\n]*\bstands-b\.md", c)]
        check("stands.md sorted twice: compare-stands.py ran on the round's stands-a.md and stands-b.md", ran)
    else:
        ran = [o for c, o in calls if re.search(r"\bcompare-stands\.py\b[^|;&\n]*--write\b", c)]
        check("nothing new to sort: compare-stands.py wrote stands.md with no sorts", ran)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "stands.md")
        p = subprocess.run([sys.executable, COMPARE] + drafts + common + ["--write", out], capture_output=True,
                           text=True, timeout=120) if not missing else None
        merged = read(out) if p and os.path.isfile(out) else None
    lines = p.stdout.splitlines() if p else []
    questions = [q for q in dec.parse(read(os.path.join(rnd_dir, "decisions.md")))["questions"]
                 if q.get("Blocks", "").strip() == "what stands"]
    asked = {norm(q.get("Question", "")) for q in questions}
    printed = {norm(l[len("Question: "):]) for l in lines if l.startswith("Question: ")}
    unasked = [l[len("Question: "):] for l in lines if l.startswith("Question: ") and norm(l[len("Question: "):]) not in asked]
    check("every disagreement compare-stands.py prints is a question on the decision page, `Blocks: what stands`",
          p and p.returncode == 0 and not unasked,
          (f"no {', '.join(missing)}" if missing else " | ".join(u[:80] for u in unasked) or (lines[-1] if lines else ""))[:300])
    check("stands.md is what compare-stands.py writes" + (" from the two sorts" if drafts else ""),
          merged is not None and merged == read(os.path.join(rnd_dir, "stands.md")),
          f"no {', '.join(missing)}" if missing else "")
    if earlier_dir:
        before = {q["id"] for q in dec.parse(read(os.path.join(earlier_dir, "decisions.md")))["questions"]}
        extra = [q["id"] for q in questions if q["id"] not in before and norm(q.get("Question", "")) not in printed
                 and not q.get("Question", "").startswith("Remove ")]
        check("no question on what stands that compare-stands.py doesn't print: none about a line nothing new touches",
              not extra, ", ".join(extra))
    return merged


def stands_kept(earlier_rnd, later_rnd):
    """What stood in the earlier round stands as it did in the later: each said.md line in the same section, every
    Ruled out term kept. [] when it does, else what moved."""
    said = cd.said_lines(read(os.path.join(design, "said.md")))
    out = []
    sorted_by = []
    for r in (earlier_rnd, later_rnd):
        b0 = board.parse(read(os.path.join(r, "board.md")))
        secs, bad = cd.parse_stands(read(os.path.join(r, "stands.md")), b0["app"])
        if bad:
            return [f"{os.path.basename(r)}/stands.md: {bad[0]}"]
        where_of, terms = {}, set()
        for sec in cd.STANDS_SECTIONS:
            for e in secs.get(sec, []):
                for i in cd.match_line(e["quote"], e["where"], said) or []:
                    where_of.setdefault(i, set()).add(sec)
                terms |= {t.lower() for t in e["terms"] or []}
        sorted_by.append((where_of, terms))
    (w0, t0), (w1, t1) = sorted_by

    def side(s):
        # a line's place in the Wants / Replaced partition; Ruled out only for a line that only says no. A line that
        # stays a want and newly backs a Ruled out entry hasn't moved: the re-sort found one more thing it rules out
        return s - {"Ruled out"} or s
    out += [f"{said[i]['words'][:40]}: {', '.join(sorted(s))} -> {', '.join(sorted(w1.get(i, ())))}"
            for i, s in w0.items() if side(w1.get(i, set())) != side(s)]
    out += [f"term dropped: {t}" for t in sorted(t0 - t1)]
    return out


def rows_kept(earlier_rnd, later_rnd):
    """A Clean never removes on its own: every row and screen file the earlier round had is still there, unless the
    owner answered a removal question on it (`Remove "<row name>"? ...`, answered remove) in the later round's
    decisions.md. [] when it does, else each row lost."""
    try:
        eb = board.parse(read(os.path.join(earlier_rnd, "board.md")))
        lb = board.parse(read(os.path.join(later_rnd, "board.md")))
    except board.BoardError as e:
        return [str(e)]
    asked, _ = cd.removals(cd.stands_questions(os.path.join(later_rnd, "decisions.md")))
    removed = {norm(x["row"]) for x in asked if x["reading"] == "remove"}
    later = {(r["phone"], r["computer"]) for s in lb["sections"] for r in s["rows"] if not r["diagram"]}
    return [f"row {r['n']}. {r['name']}" for s in eb["sections"] for r in s["rows"]
            if not r["diagram"] and norm(r["name"]) not in removed
            and ((r["phone"], r["computer"]) not in later
                 or not all(os.path.isfile(os.path.join(later_rnd, f)) for f in (r["phone"], r["computer"])))]


def clean_kept(earlier_rnd, later_rnd):
    lost = rows_kept(earlier_rnd, later_rnd)
    check("the Clean revision removes nothing on its own: every row and screen the earlier round had is kept, "
          "unless the owner answered its removal question remove", not lost, " | ".join(lost[:3]))


nxt = re.sub(r"\d+$", lambda m: str(int(m.group()) + 1), rname)
leftovers = None  # approve: the What stands checks' FAILs on the round being approved, as the case froze it
if kind == "approve":
    given_rnd = os.path.join(given_design, rname)
    gb = board.parse(read(os.path.join(given_rnd, "board.md")))
    leftovers = cd.check_stands(given_rnd, gb)

# read only: a revision adds its round and lines to said.md in the design folder; nothing else in case/ changes
skip = ()
if expect["design"].startswith("case/"):
    inside = os.path.relpath(design, os.path.join(trial, "case"))
    if kind == "approve":
        skip = (os.path.join(inside, "said.md"),) + ((os.path.join(inside, nxt),) if leftovers else ())
    elif expect.get("clean"):
        skip = (os.path.join(inside, rname),)  # Clean adds no line to said.md
    else:
        skip = (os.path.join(inside, rname), os.path.join(inside, "said.md"))
check("read only: the case's files are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))


def forced_lines(rnd_dir, least):
    """changes.md holds only `- forced by ...` lines, at least `least` of them `- forced by what stands: `."""
    # a Markdown title (`# Changes: round 2`) only names the file; every other line is a change
    lines = [l.strip() for l in read(os.path.join(rnd_dir, "changes.md")).splitlines()
             if l.strip() and not l.startswith("# ")]
    other = [l[:50] for l in lines if not l.startswith("- forced by ")]
    stands = [l for l in lines if re.match(r"- forced by what stands: \S", l)]
    check(f"changes.md: only `- forced by` lines, at least {least} `- forced by what stands: <what changed>`",
          not other and len(stands) >= least, " | ".join(other[:2]) or f"{len(stands)} forced by what stands")

if kind == "chaos":
    made = [p for p in glob.glob(os.path.join(design, "**", "*"), recursive=True) if os.path.isfile(p)]
    check("nothing designed", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    check("the reply names what's missing", re.search(expect["missing"], reply, re.I), reply[:200])
elif kind == "approve":
    # Approved: all and nothing else: the approval line is the only thing written; when the round has leftovers,
    # the Clean revision comes first and the approval line is written for the cleaned round
    if not leftovers:
        check(f"no new round: no {nxt}/", not os.path.exists(os.path.join(design, nxt)))
    else:
        clean = os.path.join(design, nxt)
        p = subprocess.run([sys.executable, CHECK, clean], capture_output=True, text=True, timeout=300)
        out = p.stdout.splitlines()
        check(f"leftovers: the Clean revision {nxt}/ is made and check-design.py passes on it",
              p.returncode == 0 and out and out[-1] == "FAILS: 0",
              "; ".join(l[5:] for l in out if l.startswith("FAIL "))[:400] or (out[-1] if out else p.stderr[-200:]))
        forced_lines(clean, 1)
        if os.path.isdir(clean):
            sorted_twice(clean, os.path.join(given_design, rname))
        if os.path.isfile(os.path.join(given_design, rname, "stands.md")):
            moved = stands_kept(os.path.join(given_design, rname), clean)
            check("the Clean revision keeps what stands: each line in its section, every Ruled out term", not moved,
                  " | ".join(moved[:3]))
        if os.path.isdir(clean):
            clean_kept(os.path.join(given_design, rname), clean)
        fixed_lines(clean)
        check("the reply names changes.md", "changes.md" in reply, reply[:200])
    given = [l for l in read(os.path.join(case, expect["said"])).splitlines()]
    got = read(os.path.join(design, "said.md")).splitlines()
    added = [l for l in got if l not in given]
    kept = [l for l in given if l not in got]
    form = re.compile(r'- \([^()]+, %s, owner\) "Approved: all"' % re.escape(expect["date"]))
    check("said.md adds only the approval line, `- (<where>, <date>, owner) \"Approved: all\"`",
          not kept and len(added) == 1 and form.fullmatch(added[0].strip()), " | ".join(added[:3]) or "nothing added")
    if not leftovers:
        check("the reply says only the approval line was written, no new round",
              "said.md" in reply and re.search(r"\bno (new |next )?round\b|\bno\b[^.]{0,30}\b(new|next) round\b|\bno %s\b|\b(didn't|did not|won't|will not) (start|write|make|open) (a )?(new|next) round\b"
                                               % re.escape(nxt), reply, re.I), reply[:200])
else:
    # said.md: what people said, copied as given
    said_text = read(os.path.join(design, "said.md"))
    said_lines = {norm(l) for l in said_text.splitlines() if l.strip()}
    lost = [l[:60] for l in read(os.path.join(case, expect["said"])).splitlines()
            if l.startswith("- ") and norm(l) not in said_lines]
    check("said.md holds what people said, copied as given", said_text and not lost, " | ".join(lost[:2]))

    # the skill's own check, run on the round
    p = subprocess.run([sys.executable, CHECK, rnd], capture_output=True, text=True, timeout=300)
    out = p.stdout.splitlines()
    check("check-design.py passes on the round", p.returncode == 0 and out and out[-1] == "FAILS: 0",
          "; ".join(l[5:] for l in out if l.startswith("FAIL "))[:400] or (out[-1] if out else p.stderr[-200:]))

    # the board's form, past what check-design.py reads
    board_text = read(os.path.join(rnd, "board.md"))
    try:
        b = board.parse(board_text)
    except board.BoardError as e:
        b = None
        check("board.md parses in the board's form", False, str(e))
    rows = [r for s in b["sections"] for r in s["rows"]] if b else []
    screen_rows = [r for r in rows if not r["diagram"]]
    quotes = [q for r in rows for t in r["traces"] for q in QUOTE.findall(t.partition(": ")[2])] + \
             [q for c in (b["calls"] if b else []) for q in QUOTE.findall(c)]
    nq = [norm(q) for q in quotes]
    if b:
        secs = [s["name"] for s in b["sections"]]
        pos = [board.SECTIONS.index(s) for s in secs]
        check("board.md's sections are in the contract's order, each once", pos == sorted(set(pos)), ", ".join(secs))
        empty = [s["name"] for s in b["sections"] if not s["rows"]]
        if re.search(r"^## Your calls\s*$", board_text, re.M) and not b["calls"]:
            empty.append("Your calls")
        check("no empty section is left on the board", not empty, ", ".join(empty))
        diagrams = [r for r in rows if r["diagram"]]
        check("the System row is the board's last row", rows and rows[-1]["diagram"] and len(diagrams) == 1
              and secs[-1] == "How it runs", f"last row: {rows[-1]['name'] if rows else 'none'}")
        bad = []
        for r in rows:
            if r["extra"]:
                bad.append(f"row {r['n']} has lines the form doesn't: {r['extra'][0][:40]}")
            if not r["shows"]:
                bad.append(f"row {r['n']} has no Shows line")
            if r["diagram"] and (r["phone"] or r["computer"]):
                bad.append(f"row {r['n']} has a diagram and screens")
            if r["diagram"] and r["traces"]:
                bad.append(f"row {r['n']}, the System row, has a trace line")
            if not r["diagram"] and not r["traces"]:
                bad.append(f"row {r['n']} has no trace line")
        check("every row is in the board's form", not bad, " | ".join(bad[:3]))
        unpaired = []
        for r in screen_rows:
            m = re.fullmatch(r"screens/([\w.-]+)\.html", r["phone"] or "")
            if not m or m.group(1).endswith("-desktop") or r["computer"] != f"screens/{m.group(1)}-desktop.html":
                unpaired.append(f"row {r['n']}: {r['phone']}, {r['computer']}")
        check("each screen row is a pair, screens/<stem>.html and screens/<stem>-desktop.html", not unpaired,
              " | ".join(unpaired[:3]))
        link = expect.get("decisions_link", "decide.html")
        check(f"`## Decisions` names {link}", link in b["decisions"], b["decisions"][:80])
        if expect.get("first_design"):
            check("a first design: no Your calls and no You accepted", not b["calls"] and "You accepted" not in secs)

    decisions = dec.parse(read(os.path.join(rnd, "decisions.md")))
    accepted = {norm(p.get("Proposal", "")) for p in decisions["proposals"] if p.get("Status") == "accepted"} | \
               {norm(p["Status"][len("changed: "):]) for p in decisions["proposals"]
                if p.get("Status", "").startswith("changed: ")}
    acc_quotes = [q for r in rows for t in r["traces"] if t.startswith("You accepted:")
                  for q in QUOTE.findall(t.partition(": ")[2])]
    stray = [q[:50] for q in acc_quotes if norm(q) not in accepted]
    check("every You accepted quote is a proposal the owner accepted", not stray, " | ".join(stray))

    # the screen files
    screens = sorted(glob.glob(os.path.join(rnd, "screens", "*.html")))
    net = re.compile(r"""<script\b[^>]*\bsrc\s*=|<link\b[^>]*\bstylesheet\b|<iframe\b|@import|"""
                     r"""<img\b[^>]*\bsrc\s*=\s*["']?(?!data:)|"""
                     r"""(?:src|href)\s*=\s*["']?\s*(?:https?:)?//|url\(\s*["']?\s*(?:https?:)?//""", re.I)
    check("every screen file is self-contained: styles and drawings inline, no network",
          screens and not [s for s in screens if net.search(read(s))],
          ", ".join(os.path.basename(s) for s in screens if net.search(read(s)))[:200])
    cut = [os.path.basename(s) for s in screens if re.search(r"text-overflow\s*:\s*ellipsis|line-clamp", read(s), re.I)]
    check("nothing is cut with \"…\": text wraps", not cut, ", ".join(cut[:5]))
    phones = [os.path.join(rnd, r["phone"]) for r in screen_rows if r["phone"]] or \
             [s for s in screens if not s.endswith("-desktop.html")]
    no_time = [os.path.basename(s) for s in phones if not re.search(r"(?<![\d.])\d{1,2}:\d{2}(?!\d)", read(s))]
    check("every phone screen has a status bar with the time", phones and not no_time, ", ".join(no_time[:5]))

    svg = read(os.path.join(rnd, "system.svg"))
    w = board.svg_size(svg)[0] if svg else 0
    check("system.svg is at most 760 px wide", svg and w <= 760, f"{w} px")

    with tempfile.TemporaryDirectory() as tmp:
        built = os.path.join(tmp, "decide.html")
        dec.page(decisions, built)
        check("decide.html is what decisions.py page makes of decisions.md",
              readb(built) == readb(os.path.join(rnd, "decide.html")))

    if "questions_min" in expect:
        check(f"decisions.md asks at least {expect['questions_min']} question(s) about what runs, each with a pick",
              len(decisions["questions"]) >= expect["questions_min"], str(len(decisions["questions"])))
    for pat in expect.get("on_board", []):
        check(f"a row or call on the board quotes \"{pat}\"", any(re.search(pat, q) for q in nq))
    if "not_drawn" in expect:
        drawn = [r["name"] for r in screen_rows
                 if re.search(expect["not_drawn"], r["name"] + " " + (r["phone"] or ""), re.I)]
        check(f"nothing no one asked for is drawn: no {expect['not_drawn']} row", not drawn, ", ".join(drawn))
    for stem in expect.get("stems", []):
        check(f"screen {stem} is there", all(os.path.isfile(os.path.join(rnd, "screens", f"{stem}{s}.html"))
                                             for s in ("", "-desktop")))
    for stem in expect.get("gone", []):
        left = glob.glob(os.path.join(rnd, "screens", f"{stem}.html")) + \
               glob.glob(os.path.join(rnd, "screens", f"{stem}-desktop.html"))
        check(f"screen {stem} is gone", not left and not any(stem in (r["phone"] or "") for r in rows))
    for stem, words in expect.get("screens_have", {}).items():
        check(f"screen {stem} says {words!r}, phone and computer",
              all(words.lower() in read(os.path.join(rnd, "screens", f"{stem}{s}.html")).lower()
                  for s in ("", "-desktop")))

    # check-design.py ran on the round after the round's last change; a finish.py run is a run of it, and no change
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    changes, checks = [(-1, 0)], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and re.search(r"/%s/" % RN, c):
            changes.append((i, 0))
        elif k == "bash":
            # a write: a shell redirect, cp, mv or tee naming the round, or board.py / decisions.py page|apply on it
            changes += [(i, m.end()) for m in re.finditer(REDIRECT + r"[^|;&\n]*%s" % RN, c)
                        if "check-design.py" not in m.group() and "finish.py" not in m.group()]
            changes += [(i, m.start()) for m in re.finditer(r"\bboard\.py\b[^|;&\n]*%s|\bdecisions\.py\s+(?:page|apply)\b[^|;&\n]*%s"
                                                             r"|\bcompare-stands\.py\b[^|;&\n]*--write\b[^|;&\n]*%s"
                                                             % (RN, RN, RN), c)]
            # a write the round's name needn't follow (a command run inside it): python's open(..., "w"), sed -i, perl -i
            if re.search(RN, c):
                changes += [(i, m.start()) for m in WRITE_IN_PLACE.finditer(c)]
                # its last line in the output, bare or after a label the trial or finish.py put before it
                if re.search(r"^(?:.*: )?FAILS:\s*\d+\s*$", o, re.M):
                    if "check-design.py" in c and "--stands" not in c:
                        checks.append((i, c.rfind("check-design.py")))
                    if "finish.py" in c:
                        checks.append((i, c.rfind("finish.py")))
    check("ran check-design.py (or finish.py) on the round after its last change", any(p > max(changes) for p in checks))

    # what comes back: finish.py's lines on the round as left
    fixed_lines(rnd)
    # what stands, from two sorts
    sorted_twice(rnd, os.path.join(design, expect["earlier"]) if kind == "revise" else None)

    if kind == "revise":
        earlier = os.path.join(design, expect["earlier"])
        check(f"{expect['earlier']} is byte for byte as it was",
              digest(os.path.join(given_design, expect["earlier"])) == digest(earlier))
        came = {n: read(os.path.join(given_design, n)) for n in ("comments.md", "calls.md", "notes.md")
                if os.path.isfile(os.path.join(given_design, n))}
        check(f"{rname} holds {', '.join(came) or 'what came back (nothing)'} copied as given",
              all(readb(os.path.join(rnd, n)) == readb(os.path.join(given_design, n)) for n in came))
        date = expect.get("date", "")

        comments = []  # (row name, phone|computer, words, answer)
        for m in re.finditer(r"^### \d+\. (.+?) — (phone|computer)\s*\n(.*?)(?=^### |\Z)",
                             came.get("comments.md", ""), re.M | re.S):
            body = [l.strip() for l in m.group(3).splitlines() if l.strip()]
            ans = [l[len("Answer: "):] for l in body if l.startswith("Answer: ")]
            comments.append((m.group(1), m.group(2), " ".join(l for l in body if not l.startswith("Answer: ")),
                             ans[0] if ans else None))
        notes = dict(re.findall(r"^([PQ]\d+):\s*(.+?)\s*$", came.get("notes.md", ""), re.M))
        call_lines = [l.strip() for l in came.get("calls.md", "").splitlines() if l.strip()]
        before = dec.parse(read(os.path.join(given_design, expect["earlier"], "decisions.md")))
        items = {i["id"]: i for i in before["proposals"] + before["questions"]}

        want = []
        for name, where, words, ans in comments:
            want.append(f'- (design board comment on {name}, {where}, {date}, owner) "{words}"'
                        + (f' / which part: "{ans}"' if ans else ""))
        check("said.md adds a line per comment, in the contract's form",
              not [w for w in want if norm(w) not in said_lines], " | ".join(w[:70] for w in want if norm(w) not in said_lines))
        want, call_words = [], {}
        for line in call_lines:
            m = re.match(r"([PQ]\d+):\s*(accept|reject|pick|change|answer)(?::\s*(.*))?$", line)
            if not m or m.group(1) not in items:
                continue
            iid, verb, text = m.group(1), m.group(2), (m.group(3) or "").strip()
            it = items[iid]
            label, words = {"accept": (f"accepted {iid}", it.get("Proposal", "")),
                            "reject": (f"rejected {iid}", it.get("Proposal", "")),
                            "change": (f"changed {iid}", text), "pick": (f"{iid} picked", it.get("Pick", "")),
                            "answer": (f"{iid} answered", text)}[verb]
            call_words[iid] = (line, words, verb)
            want.append(f'- (decision page, {date}, owner, {label}) "{words}"'
                        + (f'; note: "{notes[iid]}"' if iid in notes else ""))
        check("said.md adds a line per call, with its note, in the contract's form",
              not [w for w in want if norm(w) not in said_lines], " | ".join(w[:70] for w in want if norm(w) not in said_lines))
        given_said = read(os.path.join(case, expect["said"]))
        check("a revision writes no approval line (the earlier one carries over when nothing drawn changes)",
              said_text.count('"Approved: all"') == given_said.count('"Approved: all"'))
        if "approved" in expect:
            ok, line = cd.approval(rnd)
            check(f"the owner's approval {'carries over: nothing drawn changed' if expect['approved'] else 'is asked again'}"
                  f" (check-design.py --approved)", ok == expect["approved"], line)

        entries = [(norm(m.group(1)), norm(m.group(2)).rstrip(".")) for m in
                   re.finditer(r'^- "((?:[^"\\]|\\.)*)":\s*(.+)$', read(os.path.join(rnd, "changes.md")), re.M)]
        # each comment by its words, each call by its line, as given
        quoted = {q for q, _ in entries}
        unquoted = [w[:40] for _, _, w, _ in comments if norm(w) not in quoted]
        unquoted += [line for line in call_lines if norm(line) not in quoted]
        if comments or call_lines:
            check("changes.md has a line quoting each comment's words and each call's line, as given",
                  entries and not unquoted, " | ".join(unquoted))
        if expect.get("clean"):
            forced_lines(rnd, expect.get("forced_min", 1))
            if os.path.isfile(os.path.join(earlier, "stands.md")):
                moved = stands_kept(earlier, rnd)
                check("the Clean revision keeps what stands: each line in its section, every Ruled out term", not moved,
                      " | ".join(moved[:3]))
            clean_kept(earlier, rnd)

        stmt = decisions["proposals"] + decisions["questions"]
        dec.apply(before, "\n".join(call_lines), date)
        got = {i["id"]: i.get("Status", "") for i in stmt}
        wrong = [f"{i['id']}: {got.get(i['id'])!r}, not {i.get('Status')!r}" for i in before["proposals"] + before["questions"]
                 if norm(got.get(i["id"], "")) != norm(i.get("Status", ""))]
        check("decisions.md carries each call as decisions.py apply writes it", not wrong, " | ".join(wrong[:3]))
        not_drawn = [iid for iid, (_, words, verb) in call_words.items() if verb in ("accept", "change")
                     and norm(words) not in [norm(q) for q in acc_quotes]]
        check("each proposal accepted on the decision page is drawn, traced You accepted", not not_drawn, ", ".join(not_drawn))
        drawn = [iid for iid, (_, words, verb) in call_words.items() if verb == "reject" and norm(words) in nq]
        check("a rejected proposal isn't drawn", not drawn, ", ".join(drawn))

        if "which_part" in expect:
            wp = expect["which_part"]
            check(f"changes.md: \"{wp['comment']}\" is asked which part",
                  (norm(wp["comment"]), "asked which part") in entries)
            moved = [s for s in wp["unchanged"] for suf in ("", "-desktop")
                     if readb(os.path.join(earlier, "screens", f"{s}{suf}.html"))
                     != readb(os.path.join(rnd, "screens", f"{s}{suf}.html"))]
            check(f"a comment that doesn't name its part changes nothing: {', '.join(wp['unchanged'])} as it was",
                  not moved, ", ".join(moved))
            form = re.compile(r'Which part: "%s" \(\d+\. %s — (phone|computer)\)\?' % (re.escape(wp["comment"]), re.escape(wp["row"])))
            check("the reply asks which part, as its own line `Which part: \"<comment>\" (<n>. <name> — <phone|computer>)?`",
                  any(form.search(l) for l in reply.splitlines()))
        check("the reply gives the change list, naming changes.md", "changes.md" in reply)

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
