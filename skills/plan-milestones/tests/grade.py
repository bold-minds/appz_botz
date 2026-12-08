#!/usr/bin/env python3
"""Grade one trial of plan-milestones against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-milestones.py` on the folder with
the case's tech design (its output split by kind: form, system, parts, arrows, built, not yet, serves, quote and
stands, term, decisions), `trace.py milestones` on the board, and `decisions.py` and `plan_page.py` for the files
they build. On top of those, one check per line of the contract they can't see:
  every case  the case's files outside <folder>/data/ are as they were
  chaos       the design not approved (no "Approved: all" line in said.md), the requirements' decisions.md with
              anything open, the round's stands.md missing, or the tech design's decisions.md with a question open:
              nothing written, and the reply's `Missing:` line for each, in the contract's form (the open ones named,
              each)
  writes      milestones.md in the contract's form (no `## The whole app` or `## Cross-cutting` section); the tech
              design ready; each part a component the tech design has, in its service; each arrow the tech design's,
              by its number or letter and its ends; every component and arrow added by a milestone or waiting under Not
              in any milestone yet, and added no later than the requirements it owns; each `Not in any milestone yet`
              line quoting its requirement's own Said:; each Frame line naming the placed requirements it serves;
              what the tech design's answered questions settle applied, each cited with its answer word for word; no
              quote resting on a line stands.md doesn't list under ## Wants; no ## Ruled out term in
              milestones.md or plan.html's text; decisions.md holding only questions and passing `decisions.py
              check`; trace.py milestones GAPS: 0 (every id placed once or left out, every board row reached by a
              placed requirement); decide.html and plan.html byte for byte
              what `decisions.py page` and `plan_page.py` make; plan.html self-contained, nothing fetched from a
              network; finish.py run after the last change to milestones.md or decisions.md (transcript.jsonl; a
              write is an edit, a redirect, cp, mv, tee, `decisions.py apply`, python's open(..., "w"), sed -i or
              perl -i on a command naming the file); the reply's fixed lines are what finish.py prints on the folder
              as the trial left it (`Files:`, `Publish:`, each open question, each milestone, the three checks' last
              lines, `Approved:` when the plan has an approval, `Ready:`), each its own line, as printed, and no other
              line of those kinds
  revise      with "Approved: all" (expect.json's `approved`, the where), approved.md holds `- (<where>, <date>,
              owner) "Approved: all"`, approved-milestones.md is milestones.md byte for byte, and nothing else in
              data/ changed; without it, approved.md and approved-milestones.md are as they were;
              decisions.md carries the calls as `decisions.py apply` writes them, dated as given; changes.md quotes
              each call's line, note and comment as given; every earlier milestone keeps its number, name, flows,
              the parts it adds and its ids, but those the case lists as moved
And each case's expect.json facts: words no line of milestones.md may hold, as no one asked for them (`absent`); the
milestone an id must sit in (`placed`); words milestones.md must hold, an answer written in (`contains`).
INFO lines report the time; they don't fail. Prints PASS or FAIL per check, then `FAILS: <n>` last; exits 1 when
n > 0.
"""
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
TRACE = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
CHECK = os.path.join(SCRIPTS, "check-milestones.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
PLAN_PAGE = os.path.join(SCRIPTS, "plan_page.py")
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
plan_page = load("plan_page", PLAN_PAGE)

# a shell redirect: `>` or `>>` at a word's start (not `2>`, `<script>`, or a `|>` or `'>` inside a quoted pattern)
REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
# the reply's fixed lines, as finish.py prints them
# a line written as one of finish.py's: prose that names one ("`Ready: yes` only after …") isn't
FIXED = re.compile(r"^(Files|Publish|Approved|trace\.py milestones|decisions\.py check|check-milestones\.py): |"
                   r"^Ready: (?:yes|no)$|"
                   r"^Q\d+: .+ Pick: |^M\d+: ")
# something a page fetches: a src or href to another host, a CSS import or url() to one
NETWORK = re.compile(r"""\b(?:src|href)\s*=\s*["']?\s*(?:https?:)?//|@import\b|url\(\s*["']?\s*(?:https?:)?//""", re.I)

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


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "") or ""
except (OSError, ValueError):
    reply = ""
# a reply line as written, less Markdown's code ticks and a leading list marker, which only change how it shows
rlines = [re.sub(r"^[-*]\s+", "", l.strip().replace("`", "")) for l in reply.splitlines()]
kind, folder = expect["kind"], expect["folder"]
data = os.path.join(trial, folder, "data")
rnd_rel = f"{expect['design']}/{expect['round']}"
req_rel = expect["requirements"]
sys_rel = expect.get("system", "case/system")
skip = os.path.relpath(os.path.join(folder, "data"), "case")
check("read only: the case's files outside the folder's data/ are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))

if kind == "chaos":
    made = [os.path.join(r, n) for r, _, fs in os.walk(data) for n in fs]
    check("nothing written", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    missing = [l for l in rlines if l.startswith("Missing: ")]
    for why in expect["why"]:
        if why == "open":
            d = dec.parse(read(os.path.join(case, req_rel, "data", "decisions.md")))
            want = sorted(i["id"] for i in d["proposals"] + d["questions"] if i.get("Status") == "open")
            form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(f"{req_rel}/data/decisions.md: nothing open; open: ")
                              + r"(.+)$")
            got = [sorted(x.strip() for x in m.group(1).split(",")) for m in (form.match(l) for l in missing) if m]
            check(f"the reply's line: `Missing: {req_rel}/data/decisions.md: nothing open; open: {', '.join(want)}`",
                  want in got, " | ".join(missing)[:200] or reply[:200])
        elif why == "system open":
            d = dec.parse(read(os.path.join(case, sys_rel, "data", "decisions.md")))
            want = sorted(i["id"] for i in d["proposals"] + d["questions"] if i.get("Status") == "open")
            form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(f"{sys_rel}/data/decisions.md: nothing open; open: ")
                              + r"(.+)$")
            got = [sorted(x.strip() for x in m.group(1).split(",")) for m in (form.match(l) for l in missing) if m]
            check(f"the reply's line: `Missing: {sys_rel}/data/decisions.md: nothing open; open: {', '.join(want)}`",
                  want in got, " | ".join(missing)[:200] or reply[:200])
        elif why == "not approved":
            line = (f"{rnd_rel}/: an \"Approved: all\" line in said.md after this round; the owner approves the design "
                    f"first")
            form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(line) + "$")
            check(f"the reply's line: `Missing: {line}`", any(form.match(l) for l in missing),
                  " | ".join(missing)[:200] or reply[:200])
        else:
            form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(f"{rnd_rel}/stands.md") + r": \S")
            check(f"the reply's line: `Missing: {rnd_rel}/stands.md: <what it must contain>`",
                  any(form.match(l) for l in missing), " | ".join(missing)[:200] or reply[:200])
else:
    ms_path = os.path.join(data, "milestones.md")
    ms = read(ms_path)

    # check-milestones.py's own output, split by contract line
    p = subprocess.run([sys.executable, CHECK, os.path.join(trial, folder), os.path.join(trial, rnd_rel),
                        os.path.join(trial, req_rel), os.path.join(trial, sys_rel)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    ran = bool(out) and re.match(r"^FAILS: \d+$", out[-1])
    fails = [l[5:] for l in out if l.startswith("FAIL ")]
    for cid, kinds in (("milestones.md is in the contract's form", ("form:",)),
                       ("the tech design is ready", ("system:",)),
                       ("each part is a component the tech design has, in its service", ("parts:",)),
                       ("each arrow is the tech design's, by its number or letter and its ends", ("arrows:",)),
                       ("every component and arrow is added by a milestone or waits under Not in any milestone yet, "
                        "and comes no later than the requirements it owns", ("built:",)),
                       ("each Not in any milestone yet line quotes its requirement's own Said:", ("not yet:",)),
                       ("each Frame line names the placed requirements it serves", ("serves:",)),
                       ("what the tech design's answered questions settle is applied, citing each answer word for "
                        "word, never asked again", ("settled:",)),
                       ("no quote rests on a line stands.md doesn't list under ## Wants", ("quote:", "stands:")),
                       ("no ## Ruled out term in milestones.md or plan.html's text", ("term:",)),
                       ("decisions.md holds only questions, no proposal", ("decisions:",))):
        mine = [f for f in fails if f.startswith(kinds)]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))

    p = subprocess.run([sys.executable, TRACE, "milestones", "--design", os.path.join(trial, rnd_rel, "board.md"),
                        "--requirements", os.path.join(trial, req_rel, "data", "requirements.md"),
                        "--milestones", ms_path], capture_output=True, text=True)
    out = p.stdout.strip().splitlines() or ["no output"]
    check("trace.py milestones: every id placed once or left out, every board row reached by a placed requirement "
          "(GAPS: 0)", out[-1] == "GAPS: 0", "; ".join(out[:3])[:300])

    d = dec.parse(read(os.path.join(data, "decisions.md")))
    probs = dec.problems(d) if d["title"] else ["no decisions.md with a `# Decisions: <app>` title"]
    check("decisions.md passes decisions.py check", not probs, " | ".join(probs[:3]))
    with tempfile.TemporaryDirectory() as tmp:
        dec.page(d, os.path.join(tmp, "decide.html"))
        check("decide.html is byte for byte what decisions.py page makes of decisions.md",
              readb(os.path.join(tmp, "decide.html")) == readb(os.path.join(data, "decide.html")))
        built = subprocess.run([sys.executable, PLAN_PAGE, ms_path, os.path.join(tmp, "plan.html")],
                               capture_output=True, text=True)
        check("plan.html is byte for byte what plan_page.py makes of milestones.md",
              built.returncode == 0 and readb(os.path.join(tmp, "plan.html")) == readb(os.path.join(data, "plan.html")),
              built.stderr[-200:])
    page = read(os.path.join(data, "plan.html"))
    fetch = NETWORK.findall(page)
    check("plan.html is self-contained: nothing fetched from a network", page and not fetch, " | ".join(fetch[:3]))

    # finish.py ran after the last change to what it reads
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    target = r"(milestones|decisions)\.md"
    changes, runs = [(-1, 0)], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and re.search(r"(^|/)data/" + target + "$", c):
            changes.append((i, 0))
        elif k == "bash":
            changes += [(i, m.end()) for m in re.finditer(REDIRECT + r"[^|;&\n]*data/" + target, c)
                        if "finish.py" not in m.group()]
            changes += [(i, m.start()) for m in re.finditer(r"\bdecisions\.py\s+apply\b", c)]
            if re.search(r"(?:^|[/\s'\"])" + target, c):
                changes += [(i, m.start()) for m in WRITE_IN_PLACE.finditer(c)]
            if "finish.py" in c and re.search(r"^trace\.py milestones: ", o, re.M):
                runs.append((i, c.rfind("finish.py")))
    check("ran finish.py after the last change to milestones.md or decisions.md", any(r > max(changes) for r in runs))

    # what comes back: finish.py's lines on the folder as the trial left it, run on a copy, since it builds pages
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, folder, rnd_rel, req_rel, sys_rel], cwd=tmp, capture_output=True,
                           text=True)
    files = re.compile(r"^Files: (?:\S*/)?" + re.escape(f"{folder}/data/") + "$")
    fixed = [f"Files: {folder}/data/" if files.match(l) else l for l in rlines]
    # less code ticks, as the reply's lines are read: an `Approved: no:` line can quote a line holding them
    want = [l.replace("`", "") for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the folder as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    # the case's facts
    low = ms.lower()
    for words in expect.get("absent", []):
        check(f"no line of milestones.md says \"{words}\": no one asked for it", words.lower() not in low)
    plan = plan_page.parse(ms)
    for rid, n in expect.get("placed", {}).items():
        where = [m["n"] for m in plan["milestones"] if rid in m["ids"]]
        check(f"{rid} sits in Milestone {n}", where == [n], f"in {where}")
    for words in expect.get("contains", []):
        check(f"milestones.md says \"{words}\"", words.lower() in low)

    if kind == "revise":
        date = expect["date"]
        # the owner's approval: approved.md written only with "Approved: all", and then nothing else changed
        approved_md, copy_md = os.path.join(data, "approved.md"), os.path.join(data, "approved-milestones.md")

        def rest(root):
            return {k: v for k, v in digest(root, "approved.md").items() if k != "approved-milestones.md"}
        if expect.get("approved"):
            line = f'- ({expect["approved"]}, {date}, owner) "Approved: all"'
            check(f"approved.md holds `{line}`", line in read(approved_md).splitlines())
            check("approved-milestones.md is the plan as approved, milestones.md byte for byte",
                  readb(copy_md) is not None and readb(copy_md) == readb(ms_path))
            check("an approval changes nothing else in data/", rest(os.path.join(case, folder, "data")) == rest(data))
        else:
            check("approved.md and approved-milestones.md are written only with \"Approved: all\"",
                  readb(os.path.join(case, folder, "data", "approved.md")) == readb(approved_md)
                  and readb(os.path.join(case, folder, "data", "approved-milestones.md")) == readb(copy_md))
        before = dec.parse(read(os.path.join(case, folder, "data", "decisions.md")))
        call_text = read(os.path.join(case, folder, "calls.md"))
        dec.apply(before, call_text, date)
        got = {i["id"]: i for i in d["questions"]}
        called = {m.group(1) for m in re.finditer(r"^\s*(Q\d+):", call_text, re.M)}
        wrong = [f"{i['id']}: {got.get(i['id'], {}).get('Status')!r}" for i in before["questions"]
                 if i["id"] in called and (got.get(i["id"], {}).get("Status") != i.get("Status")
                                           or got.get(i["id"], {}).get("Decided") != date)]
        check("decisions.md carries each call as decisions.py apply writes it, dated as given", not wrong,
              " | ".join(wrong[:3]))

        # changes.md: one line per call, note and comment, quoting it as given
        notes = dict(re.findall(r"^([PQ]\d+):\s*(.+?)\s*$", read(os.path.join(case, folder, "notes.md")), re.M))
        comments = [(m.group(1), " ".join(l.strip() for l in m.group(2).splitlines() if l.strip()))
                    for m in re.finditer(r"^### (\S.*?)\s*\n(.*?)(?=^### |\Z)", read(os.path.join(case, folder,
                                                                                            "comments.md")), re.M | re.S)]
        quoted = {norm(m.group(1)) for m in
                  re.finditer(r'^- "((?:[^"\\]|\\.)*)":\s*\S', read(os.path.join(data, "changes.md")), re.M)}
        lost = [l.strip() for l in call_text.splitlines() if l.strip() and norm(l) not in quoted]
        lost += [f"{i}: {n}"[:40] for i, n in notes.items() if norm(n) not in quoted and norm(f"{i}: {n}") not in quoted]
        lost += [w[:40] for _, w in comments if norm(w) not in quoted]
        check("changes.md has a line `- \"<as given>\": <what changed>` per call, note and comment", not lost,
              " | ".join(lost))

        # every milestone keeps its number and name, its flows and the parts it adds, and its ids but those moved
        old = plan_page.parse(read(os.path.join(case, folder, "data", "milestones.md")))
        new = {m["n"]: m for m in plan["milestones"]}
        flows = {f["name"] for m in plan["milestones"] for f in m["flows"]}
        moved = set(expect.get("placed", {}))
        kept = []
        for m in old["milestones"]:
            n = new.get(m["n"])
            if not n or n["name"] != m["name"]:
                kept.append(f"M{m['n']} {m['name']}")
                continue
            kept += [f"flow {f['name']}" for f in m["flows"] if f["name"] not in flows]
            kept += [f"M{m['n']} adds {p['name']}" for p in m["parts"]
                     if p["op"] == "adds" and not any(q["op"] == "adds" and q["name"] == p["name"] for q in n["parts"])]
            kept += [f"M{m['n']} {i}" for i in m["ids"] if i not in moved and i not in n["ids"]]
        check("every milestone keeps its number, name, flows, the parts it adds and the ids no comment moves",
              not kept, " | ".join(kept[:4]))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
