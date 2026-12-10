#!/usr/bin/env python3
"""Grade one trial of design-system against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-system.py` on the folder (its output
split by kind: form, levels, rests, tech, endpoints, one part, names, diagram, tested, quote and stands, term,
decisions), and
`decisions.py` and `system_page.py` for the files they build. On top of those, one check per line of the contract they
can't see:
  every case  the case's files outside <folder>/data/ are as they were
  chaos       the design unapproved (`check-design.py --approved` says no) or the requirements' decisions.md with
              anything open: nothing written, and the reply's `Missing:` line for each, in the contract's form (the
              open ones named, each)
  writes      system.md in the contract's form; the levels (Level 1 numbered, a Level 2 for each service, lettered,
              each Level 1 arrow carried by its number); every line resting on requirement ids, a question, the
              owner's words or a default; every line of ## For the tech design honoured; each service other parts
              call with its API from design-api (data/api-<service>.md), passing design-api's check-api.py, no API
              of a service no one calls, no endpoint named in system.md; each rule in one component;
              arrows joining boxes of their level, data kept in components; each level's drawing SVG, no Mermaid,
              drawing every box and marking every arrow its level names, and no other; the test layers unit, behavior
              and e2e; no quote resting on a line stands.md doesn't list under ## Wants; no ## Ruled out term in
              system.md, a drawing, system.html or decisions.md; decisions.md only questions, each one a line rests
              on, passing `decisions.py check`; decide.html and system.html byte for byte what `decisions.py page` and
              `system_page.py` make; system.html self-contained, nothing fetched from a network; finish.py run after
              the last change to system.md, a drawing (level-<…>.svg), an API (api-<…>.md) or decisions.md
              (transcript.jsonl; a write is
              an edit, a redirect, cp, mv, tee, `decisions.py apply`, python's open(..., "w"), sed -i or perl -i on a
              command naming the file); the reply's fixed lines are what finish.py prints on the folder as the trial
              left it (`Files:`, `Publish:`, each open question, each service with its components, the check's last
              line, `Ready:`), each its own line, as printed, and no other line of those kinds
  revise      decisions.md carries the calls as `decisions.py apply` writes them, dated as given; changes.md quotes
              each call's line, note and comment as given
And each case's expect.json facts: words no line of system.md may hold, as no one asked for them (`absent`); for each
group of words, an open question in decisions.md whose Question holds one of them: a hard-to-undo choice asked, not
taken as a default (`asked`); words system.md must hold, an answer written in (`contains`); the component that must
own an id (`owned`); components that must still be there (`parts`).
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
CHECK = os.path.join(SCRIPTS, "check-system.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
SYSTEM_PAGE = os.path.join(SCRIPTS, "system_page.py")
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
page_mod = load("system_page", SYSTEM_PAGE)

# a shell redirect: `>` or `>>` at a word's start (not `2>`, `<script>`, or a `|>` or `'>` inside a quoted pattern)
REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
# the reply's fixed lines, as finish.py prints them; a part's line is matched against finish.py's own
# a line written as one of finish.py's: prose that names one ("`Ready: yes` only after …") isn't
FIXED = re.compile(r"^(Files|Publish|check-system\.py): |^Ready: (?:yes|no)$|^Q\d+: .+ Pick: ")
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
        else:
            line = (f"{rnd_rel}/: the owner's approval in said.md, as check-design.py --approved finds it; the owner "
                    f"approves the design first")
            form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(line) + "$")
            check(f"the reply's line: `Missing: {line}`", any(form.match(l) for l in missing),
                  " | ".join(missing)[:200] or reply[:200])
else:
    md_path = os.path.join(data, "system.md")
    md = read(md_path)

    # check-system.py's own output, split by contract line
    p = subprocess.run([sys.executable, CHECK, os.path.join(trial, folder), os.path.join(trial, rnd_rel),
                        os.path.join(trial, req_rel)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    ran = bool(out) and re.match(r"^FAILS: \d+$", out[-1])
    fails = [l[5:] for l in out if l.startswith("FAIL ")]
    for cid, kinds in (("system.md is in the contract's form", ("form:",)),
                       ("drawn in levels: Level 1 numbered, a Level 2 for each service, lettered, each number carried",
                        ("levels:",)),
                       ("every line rests on requirement ids, a question or a default", ("rests:",)),
                       ("every line of ## For the tech design is honoured", ("tech:",)),
                       ("each service other parts call has its API from design-api, passing design-api's check, and "
                        "system.md names no endpoint", ("endpoints:",)),
                       ("each rule sits in exactly one component", ("one part:",)),
                       ("arrows join boxes of their level and data is kept in components", ("names:",)),
                       ("each level's drawing is hand-drawn SVG drawing every box and arrow it names, and no other",
                        ("diagram:",)),
                       ("tests are unit, behavior and e2e, chaos and perf only where a requirement asks",
                        ("tested:",)),
                       ("no quote rests on a line stands.md doesn't list under ## Wants", ("quote:", "stands:")),
                       ("no ## Ruled out term in system.md, a drawing, system.html or decisions.md", ("term:",)),
                       ("decisions.md holds only questions, each one a line rests on, in its form", ("decisions:",))):
        mine = [f for f in fails if f.startswith(kinds)]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))

    d = dec.parse(read(os.path.join(data, "decisions.md")))
    with tempfile.TemporaryDirectory() as tmp:
        dec.page(d, os.path.join(tmp, "decide.html"))
        check("decide.html is byte for byte what decisions.py page makes of decisions.md",
              readb(os.path.join(tmp, "decide.html")) == readb(os.path.join(data, "decide.html")))
        built = subprocess.run([sys.executable, SYSTEM_PAGE, md_path, os.path.join(tmp, "system.html")],
                               capture_output=True, text=True)
        check("system.html is byte for byte what system_page.py makes of system.md and its drawings",
              built.returncode == 0 and readb(os.path.join(tmp, "system.html")) == readb(os.path.join(data,
                                                                                                    "system.html")),
              built.stderr[-200:])
    page = read(os.path.join(data, "system.html"))
    fetch = NETWORK.findall(page)
    check("system.html is self-contained: nothing fetched from a network", page and not fetch, " | ".join(fetch[:3]))

    # finish.py ran after the last change to what it reads
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    target = r"(system\.md|level-[\w-]+\.svg|api-[\w-]+\.md|decisions\.md)"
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
            if "finish.py" in c and re.search(r"^check-system\.py: ", o, re.M):
                runs.append((i, c.rfind("finish.py")))
    check("ran finish.py after the last change to system.md, a drawing or decisions.md",
          any(r > max(changes) for r in runs))

    # what comes back: finish.py's lines on the folder as the trial left it, run on a copy, since it builds pages
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, folder, rnd_rel, req_rel], cwd=tmp, capture_output=True, text=True)
    files = re.compile(r"^Files: (?:\S*/)?" + re.escape(f"{folder}/data/") + "$")
    fixed = [f"Files: {folder}/data/" if files.match(l) else l for l in rlines]
    want = [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the folder as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    # the case's facts
    low = md.lower()
    for words in expect.get("absent", []):
        # nobody said it, so it is never assumed: a line may name it only when it rests on the owner's question
        pat = re.compile(r"(?<!\w)" + re.escape(words.lower()) + r"(?!\w)")
        assumed = [l for l in low.splitlines() if pat.search(l) and not re.search(r"\bq\d+ picked\b", l)]
        check(f"no line of system.md says \"{words}\" unless it rests on a question: no one asked for it",
              not assumed, " | ".join(assumed)[:200])
    opened = [q.get("Question", "").lower() for q in d["questions"] if q.get("Status") == "open"]
    for group in expect.get("asked", []):
        check(f"an open question asks about \"{group[0]}\": a hard-to-undo choice, never a default",
              any(any(w.lower() in q for w in group) for q in opened), " | ".join(opened)[:200])
    for words in expect.get("contains", []):
        check(f"system.md says \"{words}\"", words.lower() in low)
    sysm = page_mod.parse(md)
    for rid, part in expect.get("owned", {}).items():
        where = [p["name"] for p in sysm["components"] if any(rid in o["ids"] for o in p["owns"])]
        check(f"{rid} is owned by `{part}`", where == [part], f"owned by {where}")
    names = [p["name"] for p in sysm["components"]]
    for part in expect.get("parts", []):
        check(f"the component `{part}` is still there", part in names, f"components: {names}")

    if kind == "revise":
        date = expect["date"]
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

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
