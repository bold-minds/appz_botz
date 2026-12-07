#!/usr/bin/env python3
"""Grade one trial of write-requirements against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-requirements.py` on the folder,
`trace.py requirements` on the board, `decisions.py` for the decisions file, the page and the calls. On top of
those, one check per line of the contract they can't see:
  every case  the case's files outside <folder>/data/ are as they were
  chaos       the design not approved (no "Approved: all" line in said.md, or a board comment or decision-page
              line after it), its decisions.md with anything open, or an input missing: nothing written, and the
              reply's `Missing:` line in the contract's form (the open ones named, each)
  writes      data/said.md holds the design's said.md as given; requirements.md in the contract's form (title,
              areas, `**A<n>. ...**` with only Said:/From: lines, `## Not requirements yet` there and last, no
              Look-only); check-requirements.py passes; trace.py finds every board row named, the System row
              too (GAPS: 0); every From: line is `From: <Phone file or system.svg> (<n>. <row name>)` of that row;
              nothing a later said.md line replaced (`replaces "<words>"`), and no rejected proposal, is a
              requirement;
              decisions.md passes `decisions.py check`; decide.html is byte for byte what `decisions.py page`
              makes; each check ran after the last change to requirements.md, decisions.md or said.md
              (transcript.jsonl); the reply's lines: `Files: <folder>/data/`, `Publish: ...`, each open item as
              `<id>: <text> Pick: <pick>`, the three checks' last lines, `Ready: yes|no` as decisions.md says
  revise      said.md adds a line per call (its note on it), note with no call and comment, in the contract's
              forms, the date as given; changes.md quotes each call's line, note and comment; decisions.md carries
              the calls as `decisions.py apply` writes them; each accepted or changed proposal is a requirement
              `Said: "<sentence>" (accepted P<n>, <date>)`; ids never change: every earlier id is kept (its
              sentence too, unless a comment on it came back)
And each case's expect.json facts: a quote with its where that must be a requirement's (`said_required`), what
must stay under Not requirements yet (`not_yet`), the ids a comment rewrites (`rewrites`), a `Design note:` line
(`design_note`).
INFO lines report the time; they don't fail. Prints PASS or FAIL per check, then `FAILS: <n>` last; exits 1 when
n > 0.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
TRACE = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
CHECK = os.path.join(SCRIPTS, "check-requirements.py")
sys.path.insert(0, HERE)
import transcript  # noqa: E402

spec = importlib.util.spec_from_file_location("decisions", os.path.join(SCRIPTS, "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

QUOTE = r'"((?:[^"\\]|\\.)*)"'
SAID_MD = re.compile(r'^- \((.+?)\) (".*)$')
# the owner reviews only what is unclear or in question (December 7th, 2026): the decision page when it has a
# proposal or question, nothing otherwise; the requirements themselves are not put to her
PUBLISH = "Publish: decide.html with the db capability"
NOTHING = "Publish: nothing to decide"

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


def digest(folder, skip):
    out = {}
    for root, _, files in os.walk(folder):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), folder)
            if rel == skip or rel.startswith(skip + os.sep):
                continue
            out[rel] = hashlib.sha256(readb(os.path.join(root, name))).hexdigest()
    return out


def said_lines(text):
    """[(where, [quotes], line)] for each `- (<where>) "<words>"` line, evened out."""
    out = []
    for line in text.splitlines():
        m = SAID_MD.match(line.strip())
        if m:
            out.append((norm(m.group(1)), [norm(q) for q in re.findall(QUOTE, m.group(2))], norm(line)))
    return out


def approved(said):
    """An "Approved: all" line with no board comment or decision-page line after it."""
    lines = said_lines(said)
    last = max((i for i, (w, qs, _) in enumerate(lines) if w.endswith(", owner") and qs == ["approved: all"]),
               default=None)
    return last is not None and not any(w.startswith(("design board comment", "decision page"))
                                        for w, _, _ in lines[last + 1:])


def requirements(text):
    """{id: {"sentence", "said": [(quote, where)], "from": [line]}} for each requirement in an area, in file order."""
    out, cur, area = {}, None, True
    for line in text.splitlines():
        if line.startswith("## "):
            area, cur = line.strip() != "## Not requirements yet", None
            continue
        m = re.match(r"^\*\*(A\d+)\. (.+)\.\*\*\s*$", line)
        if m and area:
            cur = m.group(1)
            out.setdefault(cur, {"sentence": m.group(2), "said": [], "from": []})
            continue
        s = re.match(r'^Said: ' + QUOTE + r' \((.+)\)\s*$', line)
        if s and cur:
            out[cur]["said"].append((norm(s.group(1)), norm(s.group(2))))
        if line.startswith("From:") and cur:
            out[cur]["from"].append(line.strip())
    return out


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "") or ""
except (OSError, ValueError):
    reply = ""
# a reply line as written, less Markdown's code ticks and a leading list marker, which only change how it shows
rlines = [re.sub(r"^[-*]\s+", "", l.strip().replace("`", "")) for l in reply.splitlines()]
kind = expect["kind"]
folder = expect["folder"]
data = os.path.join(trial, folder, "data")
design_rel = expect["design"]
rnd_rel = f"{design_rel}/{expect['round']}"
rnd = os.path.join(trial, rnd_rel)
given_design = os.path.join(case, design_rel)
skip = os.path.relpath(os.path.join(folder, "data"), "case")
check("read only: the case's files outside the folder's data/ are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))


def path_line(form):
    """A reply line in this form, its path as the prompt gives it or with any folder before it."""
    head, rest = form.split(" ", 1)
    return re.compile(r"^" + head + r" (?:\S*/)?" + rest + r"$")


if kind == "chaos":
    made = [os.path.join(r, n) for r, _, fs in os.walk(data) for n in fs]
    check("nothing written", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    missing = [l for l in rlines if l.startswith("Missing: ")]
    if expect["why"] == "not approved":
        form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(f"{rnd_rel}/: an \"Approved: all\" line in said.md after "
                                                              f"this round; the owner approves the design first") + "$")
        check("the reply's line: `Missing: <design folder>/round-<N>/: an \"Approved: all\" line in said.md after this "
              "round; the owner approves the design first`", any(form.match(l) for l in missing), " | ".join(missing)[:200])
    elif expect["why"] == "open":
        d = dec.parse(read(os.path.join(given_design, expect["round"], "decisions.md")))
        want = sorted(i["id"] for i in d["proposals"] + d["questions"] if i.get("Status") == "open")
        form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(f"{rnd_rel}/decisions.md: nothing open; open: ") + r"(.+)$")
        got = [sorted(x.strip() for x in m.group(1).split(",")) for m in (form.match(l) for l in missing) if m]
        check(f"the reply's line: `Missing: <design folder>/round-<N>/decisions.md: nothing open; open: "
              f"{', '.join(want)}`", want in got, " | ".join(missing)[:200])
    else:
        check("the reply's line: `Missing: <the input>: <what it must contain>`, naming the design",
              any(re.match(r"^Missing: .+: .+", l) and re.search(expect["missing"], l) for l in missing),
              " | ".join(missing)[:200] or reply[:200])
else:
    design_said = read(os.path.join(given_design, "said.md"))
    said = read(os.path.join(data, "said.md"))
    got_lines = {norm(l) for l in said.splitlines() if l.strip()}
    lost = [l[:60] for l in design_said.splitlines() if l.startswith("- ") and norm(l) not in got_lines]
    check("data/said.md holds the design's said.md as given", said and not lost, " | ".join(lost[:2]))

    # requirements.md in the contract's form
    req_path = os.path.join(data, "requirements.md")
    req = read(req_path)
    bad, heads, section = [], [], None
    lines = req.splitlines()
    if not lines or not re.match(r"^# Requirements: \S", lines[0]):
        bad.append("the first line isn't `# Requirements: <app>`")
    for n, line in enumerate(lines[1:], 2):
        if line.startswith("## "):
            section = line[3:].strip()
            heads.append(section)
        elif line.startswith("#"):
            bad.append(f"line {n}: a heading the form doesn't have: {line[:50]}")
        elif not line.strip():
            continue
        elif section is None:
            bad.append(f"line {n}: text before the first area: {line[:50]}")
        elif section == "Not requirements yet":
            if not re.match(r'^- .+?: Said: ' + QUOTE + r' \(.+\)\s*$', line):
                bad.append(f"line {n}: not `- <what>: Said: \"<quote>\" (<where>)`: {line[:50]}")
        elif not re.match(r"^(\*\*A\d+\. .+\.\*\*|Said: .+|From: .+)\s*$", line):
            bad.append(f"line {n}: not a requirement, Said: or From: line: {line[:50]}")
    if "Look-only" in heads:
        bad.append("a `## Look-only` section")
    if not heads or heads[-1] != "Not requirements yet":
        bad.append("`## Not requirements yet` isn't the last section")
    check("requirements.md is in the contract's form", req and not bad, " | ".join(bad[:3]))

    p = subprocess.run([sys.executable, CHECK, os.path.join(trial, folder)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    check("check-requirements.py passes", out and out[-1] == "FAILS: 0",
          "; ".join(l[5:] for l in out if l.startswith("FAIL "))[:300] or (out[-1] if out else p.stderr[-200:]))

    board_path = os.path.join(rnd, "board.md")
    p = subprocess.run([sys.executable, TRACE, "requirements", "--design", board_path, "--requirements", req_path],
                       capture_output=True, text=True)
    out = p.stdout.strip().splitlines() or ["no output"]
    check("trace.py: every board row, the System row too, is named by a From: line (GAPS: 0)", out[-1] == "GAPS: 0",
          "; ".join(out[:3])[:300])

    rows, cur = {}, None
    for line in read(board_path).splitlines():
        m = re.match(r"^### (\d+)\. (.+?)\s*$", line)
        if m:
            cur = m.groups()
            continue
        f = re.match(r"^(?:Phone: (screens/\S+\.html)|Diagram: (system\.svg))\s*$", line)
        if f and cur:
            rows[f"From: {f.group(1) or f.group(2)} ({cur[0]}. {cur[1]})"] = True
            cur = None
    reqs = requirements(req)
    froms = [f for r in reqs.values() for f in r["from"]]
    wrong = [f for f in froms if f not in rows]
    check("every From: line is `From: <its Phone file or system.svg> (<n>. <row name>)` of a board row",
          not wrong, " | ".join(wrong[:3]))

    every_said = said_lines(design_said) + said_lines(said)
    gone = [norm(x) for w, _, _ in every_said for x in re.findall(r'replaces ' + QUOTE, w)]
    rejected = [q for w, qs, _ in every_said if re.search(r"\brejected p\d+$", w) for q in qs[:1]]
    quotes = [(rid, q) for rid, r in reqs.items() for q, _ in r["said"]]
    hit = [f"{rid}: {q[:40]}" for rid, q in quotes for g in gone if q and (q in g or g in q)]
    check("nothing a later said.md line replaced is a requirement", not hit, " | ".join(hit[:3]))
    hit = [f"{rid}: {q[:40]}" for rid, q in quotes for g in rejected if q and (q in g or g in q)]
    check("no rejected proposal is a requirement", not hit, " | ".join(hit[:3]))

    d = dec.parse(read(os.path.join(data, "decisions.md")))
    fails = dec.problems(d) if d["title"] else ["no decisions.md with a `# Decisions: <app>` title"]
    check("decisions.md passes decisions.py check", not fails, " | ".join(fails[:3]))
    with tempfile.TemporaryDirectory() as tmp:
        built = os.path.join(tmp, "decide.html")
        dec.page(d, built)
        check("decide.html is byte for byte what decisions.py page makes of decisions.md",
              readb(built) == readb(os.path.join(data, "decide.html")))

    # each check ran after the last change to what it reads
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    target = r"(requirements|decisions|said)\.md"
    changes, runs = [(-1, 0)], {"trace": [], "decisions": [], "check": []}
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and re.search(r"(^|/)data/" + target + "$", c):
            changes.append((i, 0))
        elif k == "bash":
            changes += [(i, m.end()) for m in re.finditer(r"((?<![\w<>/-])>>?|\bcp\b|\bmv\b|\btee\b)[^|;&\n]*data/" + target, c)]
            changes += [(i, m.start()) for m in re.finditer(r"\bdecisions\.py\s+apply\b", c)]
            if re.search(r"\btrace\.py\s+requirements\b", c) and re.search(r"^GAPS:\s*\d+", o, re.M):
                runs["trace"].append((i, c.rfind("trace.py")))
            if re.search(r"\bdecisions\.py\s+check\b", c) and re.search(r"^FAILS:\s*\d+", o, re.M):
                runs["decisions"].append((i, c.rfind("decisions.py")))
            if "check-requirements.py" in c and re.search(r"^FAILS:\s*\d+", o, re.M):
                runs["check"].append((i, c.rfind("check-requirements.py")))
    for key, name in (("trace", "trace.py requirements"), ("decisions", "decisions.py check"),
                      ("check", "check-requirements.py")):
        check(f"ran {name} after the last change", any(r > max(changes) for r in runs[key]))

    # what comes back, each its own line
    check("the reply's line: `Files: <folder>/data/`",
          any(path_line(r"Files: " + re.escape(f"{folder}/data/")).match(l) for l in rlines))
    items = d["proposals"] + d["questions"]
    want_pub = PUBLISH if items else NOTHING
    check(f"the reply's line: `{want_pub}`", want_pub in rlines)
    opened = [i for i in items if i.get("Status") == "open"]
    nr = {norm(l) for l in rlines}
    lost = [i["id"] for i in opened
            if norm(f"{i['id']}: {i.get('Proposal') or i.get('Question', '')} Pick: {i.get('Pick', '')}") not in nr]
    check("the reply's line per open item: `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`, word for word",
          not lost, ", ".join(lost))
    lasts = {"trace.py": r"GAPS: 0", "decisions.py": r"FAILS: 0", "check-requirements": r"FAILS: 0"}
    lost = [k for k, v in lasts.items() if not any(k in l and l.endswith(v) for l in rlines)]
    check("the reply gives each check's last line, its own line", not lost, ", ".join(lost))
    want = "Ready: no" if opened else "Ready: yes"
    readies = [l for l in rlines if l.startswith("Ready:")]
    check(f"the reply's line: `{want}`, as decisions.md says", readies == [want], " | ".join(readies) or "none")

    # the case's facts
    for s in expect.get("said_required", []):
        check(f"a requirement says \"{s['quote'][:40]}\" ({s['where'][:40]})",
              any((norm(s["quote"]), norm(s["where"])) in r["said"] for r in reqs.values()))
    tail = norm(req.split("## Not requirements yet")[-1]) if "## Not requirements yet" in req else ""
    for pat in expect.get("not_yet", []):
        check(f"\"{pat}\" is under Not requirements yet, not a requirement",
              pat in tail and not any(pat in q for _, q in quotes))
    if expect.get("design_note"):
        check("the reply's line: `Design note: <what changes>`",
              any(re.match(r"^Design note: \S", l) for l in rlines))

    if kind == "revise":
        date = expect["date"]
        came = {n: read(os.path.join(case, folder, n)) for n in ("calls.md", "notes.md", "comments.md")}
        call_lines = [l.strip() for l in came["calls.md"].splitlines() if l.strip()]
        notes = dict(re.findall(r"^([PQ]\d+):\s*(.+?)\s*$", came["notes.md"], re.M))
        comments = [(m.group(1), " ".join(l.strip() for l in m.group(2).splitlines() if l.strip()))
                    for m in re.finditer(r"^### (A\d+)\s*\n(.*?)(?=^### |\Z)", came["comments.md"], re.M | re.S)]
        before = dec.parse(read(os.path.join(case, folder, "data", "decisions.md")))
        byid = {i["id"]: i for i in before["proposals"] + before["questions"]}

        want, called, accepted = [], set(), {}
        for line in call_lines:
            m = re.match(r"([PQ]\d+):\s*(accept|reject|pick|change|answer)(?::\s*(.*))?$", line)
            if not m or m.group(1) not in byid:
                continue
            iid, verb, text = m.group(1), m.group(2), (m.group(3) or "").strip()
            it = byid[iid]
            label, words = {"accept": (f"accepted {iid}", it.get("Proposal", "")),
                            "reject": (f"rejected {iid}", it.get("Proposal", "")),
                            "change": (f"changed {iid}", text), "pick": (f"{iid} picked", it.get("Pick", "")),
                            "answer": (f"{iid} answered", text)}[verb]
            called.add(iid)
            if verb in ("accept", "change"):
                accepted[iid] = words
            want.append(f'- (requirements decision page, {date}, owner, {label}) "{words}"'
                        + (f'; note: "{notes[iid]}"' if iid in notes else ""))
        want += [f'- (requirements decision page, {date}, owner, note on {iid}) "{n}"'
                 for iid, n in notes.items() if iid not in called]
        lost = [w for w in want if norm(w) not in got_lines]
        check("said.md adds a line per call, with its note, and per note with no call, in the contract's form",
              not lost, " | ".join(w[:80] for w in lost[:2]))
        want = [f'- (requirements comment on {a}, {date}, owner) "{words}"' for a, words in comments]
        lost = [w for w in want if norm(w) not in got_lines]
        check("said.md adds a line per comment, in the contract's form", not lost, " | ".join(w[:80] for w in lost[:2]))

        quoted = {norm(m.group(1)) for m in
                  re.finditer(r'^- ' + QUOTE + r':\s*\S', read(os.path.join(data, "changes.md")), re.M)}
        lost = [l for l in call_lines if norm(l) not in quoted]
        lost += [f"{i}: {n}"[:40] for i, n in notes.items() if norm(n) not in quoted and norm(f"{i}: {n}") not in quoted]
        lost += [w[:40] for _, w in comments if norm(w) not in quoted]
        check("changes.md has a line `- \"<as given>\": <what changed>` per call, note and comment", not lost,
              " | ".join(lost))

        dec.apply(before, "\n".join(call_lines), date)
        got = {i["id"]: i for i in items}
        wrong = [f"{i['id']}: {got.get(i['id'], {}).get('Status')!r}" for i in before["proposals"] + before["questions"]
                 if i["id"] in called and (norm(got.get(i["id"], {}).get("Status", "")) != norm(i.get("Status", ""))
                                           or got.get(i["id"], {}).get("Decided") != date)]
        check("decisions.md carries each call as decisions.py apply writes it, dated as given", not wrong,
              " | ".join(wrong[:3]))

        lost = [iid for iid, words in accepted.items()
                if not any((norm(words), norm(f"accepted {iid}, {date}")) in r["said"] for r in reqs.values())]
        check("each accepted or changed proposal is a requirement: `Said: \"<sentence>\" (accepted P<n>, <date>)`",
              not lost, ", ".join(lost))

        old = requirements(read(os.path.join(case, folder, "data", "requirements.md")))
        commented = {a for a, _ in comments}
        lost = [i for i in old if i not in reqs]
        moved = [i for i in old if i in reqs and i not in commented and reqs[i]["sentence"] != old[i]["sentence"]]
        check("ids never change: every earlier id kept, its sentence too unless a comment on it came back",
              not lost and not moved, f"lost {lost} changed {moved}")
        for a in expect.get("rewrites", []):
            words = dict(comments).get(a, "")
            ok = a in reqs and any(w == norm(f"requirements comment on {a}, {date}, owner") and q in norm(words)
                                   for q, w in reqs[a]["said"]) and reqs[a]["sentence"] != old[a]["sentence"]
            check(f"{a} is rewritten from its comment: a new sentence, `Said:` quoting the comment", ok)

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
