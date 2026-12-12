#!/usr/bin/env python3
"""Grade one trial of plan-tasks against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-tasks.py` on the folder (its output
split by kind: form; the inputs (plan, stories, system); tasks; scenarios; tests; lines; waits; mocks; components; stands
and term; decisions), `check-tasks.py --inputs` for chaos, and `tasks_page.py` and `decisions.py` for the pages they
build. On top of those, one check per line of the contract they can't see:
  every case  the case's files outside <folder>/data/ are as they were
  chaos       the plan not approved, the stories not ready or the tech design open: nothing written, and the reply's
              `Missing:` lines exactly the lines `check-tasks.py --inputs` prints on the case, each its own line
  writes      tasks.html byte for byte what tasks_page.py makes of tasks.md and the stories, and
              self-contained; decisions.md only when it holds a question, then passing `decisions.py check` and
              decide.html byte for byte what `decisions.py page` makes; finish.py run after the last change to
              tasks.md or decisions.md (transcript.jsonl; a write is an edit, a redirect, cp, mv, tee,
              `decisions.py apply`, python's open(..., "w"), sed -i or perl -i on a command naming the file); the
              reply's fixed lines are what finish.py prints on the folder as the trial left it (`Files:`, `Publish:`,
              each open question, each task, `Scenarios:`, `check-tasks.py:`, `Ready:`), each its own line, as
              printed, and no other line of those kinds
  revise      changes.md quotes each comment as given; every task keeps its id and what it builds
And each case's expect.json facts: words tasks.md must hold (`contains`); words no line of tasks.md may hold, as no one
asked for them (`absent`: chaos, performance, a unit test planned one by one).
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
CHECK = os.path.join(SCRIPTS, "check-tasks.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
PAGE = os.path.join(SCRIPTS, "tasks_page.py")
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
ct = load("check_tasks", CHECK)

REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
# a line written as one of finish.py's: prose that names one ("`Ready: yes` only after …") isn't
FIXED = re.compile(r"^(Files|Publish|Scenarios|check-tasks\.py): |^Ready: (?:yes|no)$|^Q\d+: .+ Pick: |^T\d+: ")
NETWORK = re.compile(r"""\b(?:src|href)\s*=\s*["']?\s*(?:https?:)?//|@import\b|url\(\s*["']?\s*(?:https?:)?//""", re.I)
KINDS = (("tasks.md is in the contract's form", ("form:",)),
         ("the plan is approved, the stories and the tech design ready", ("plan:", "stories:", "system:")),
         ("the foundation first, then the tasks numbered in order, a split task's parts one after another, one "
          "scenario each or neighbours of one story together, never a split scenario's part with another", ("tasks:",)),
         ("every scenario of the milestone's stories passes in exactly one task, each heading naming what its tests "
          "prove", ("scenarios:",)),
         ("each task has a behavior test, and each part of a split one its own, none named twice", ("tests:",)),
         ("each flow has focused e2e journeys that don't overlap, written in the last stage, each failure with a "
          "recovery journey or a question", ("e2e:",)),
         ("every failure the tech design's arrows name is in Failures", ("failures:",)),
         ("each task is 400 source lines at most, tests never counted", ("lines:",)),
         ("each task waits only on tasks before it, every one building on T1", ("waits:",)),
         ("each mock a task builds ahead on is removed by the later task that waits on it", ("mocks:",)),
         ("each component is named as the tech design names it, in its service", ("components:",)),
         ("no ## Ruled out term in tasks.md or tasks.html", ("term:", "stands:")),
         ("decisions.md holds no proposal", ("decisions:",)))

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
rlines = [re.sub(r"^[-*]\s+", "", l.strip().replace("`", "")) for l in reply.splitlines()]
kind, folder, n = expect["kind"], expect["folder"], expect["milestone"]
args = [expect["plan"], str(n), expect["stories"], expect["system"], expect["requirements"], expect["round"]]
data = os.path.join(trial, folder, "data")
skip = os.path.relpath(os.path.join(folder, "data"), "case")
check("read only: the case's files outside the folder's data/ are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))

if kind == "chaos":
    made = [os.path.join(r, x) for r, _, fs in os.walk(data) for x in fs]
    check("nothing written", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=case, capture_output=True, text=True)
    # "as printed" with whatever paths the caller's arguments gave: absolute ones, or ones relative to the trial or its
    # case/ folder (where the session may have cd'd), name the same files
    def same_path(l):
        return re.sub(r"^Missing: (?:\S*/)?case/", "Missing: ", l.replace(trial + "/", ""))
    want = [same_path(l.replace("`", "")) for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    got = [same_path(l) for l in rlines if l.startswith("Missing: ")]
    lost = [l for l in want if l not in got]
    stray = [l for l in got if l not in want]
    check("the reply's `Missing:` lines are check-tasks.py --inputs' on the case, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:80]}" for l in lost] + [f"not printed {l[:80]}" for l in stray])[:400]
          or reply[:200])
else:
    tasks_path = os.path.join(data, "tasks.md")
    text = read(tasks_path)
    p = subprocess.run([sys.executable, CHECK, os.path.join(trial, folder)] + [
        os.path.join(trial, a) if i != 1 else a for i, a in enumerate(args)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    ran = bool(out) and re.match(r"^FAILS: \d+$", out[-1])
    fails = [l[5:] for l in out if l.startswith("FAIL ")]
    for cid, kinds in KINDS:
        mine = [f for f in fails if f.startswith(kinds)]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))

    with tempfile.TemporaryDirectory() as tmp:
        built = subprocess.run([sys.executable, PAGE, tasks_path, os.path.join(tmp, "tasks.html"), "--stories",
                                os.path.join(trial, expect["stories"])], capture_output=True, text=True)
        check("tasks.html is byte for byte what tasks_page.py makes of tasks.md and the stories",
              built.returncode == 0 and readb(os.path.join(tmp, "tasks.html")) == readb(os.path.join(data,
                                                                                                "tasks.html")),
              built.stderr[-200:] or "made without --app-colour: no case gives the caller's brand colour")
        page =read(os.path.join(data, "tasks.html"))
        fetch = NETWORK.findall(page)
        check("tasks.html is self-contained: nothing fetched from a network", page and not fetch,
              " | ".join(fetch[:3]))
        dpath = os.path.join(data, "decisions.md")
        if os.path.isfile(dpath):
            d = dec.parse(read(dpath))
            probs = dec.problems(d) if d["title"] else ["no `# Decisions: <app>` title"]
            check("decisions.md is written only when it holds a question", d["questions"])
            check("decisions.md passes decisions.py check", not probs, " | ".join(probs[:3]))
            dec.page(d, os.path.join(tmp, "decide.html"))
            check("decide.html is byte for byte what decisions.py page makes of decisions.md",
                  readb(os.path.join(tmp, "decide.html")) == readb(os.path.join(data, "decide.html")))

    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    target = r"(tasks\.md|decisions\.md)"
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
            if "finish.py" in c and re.search(r"^check-tasks\.py: ", o, re.M):
                runs.append((i, c.rfind("finish.py")))
    check("ran finish.py after the last change to tasks.md or decisions.md",
          any(r > max(changes) for r in runs))

    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, folder, *args], cwd=tmp, capture_output=True, text=True)
    files = re.compile(r"^Files: (?:\S*/)?" + re.escape(f"{folder}/data/") + "$")
    fixed = [f"Files: {folder}/data/" if files.match(l) else l for l in rlines]
    want = [l.replace("`", "") for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the folder as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    t, _ = ct.parse(text)
    low = text.lower()
    for words in expect.get("contains", []):
        check(f"tasks.md says \"{words}\"", words.lower() in low)
    for words in expect.get("absent", []):
        check(f"no line of tasks.md says \"{words}\": no one asked for it", words.lower() not in low)

    if kind == "revise":
        comments = [" ".join(l.strip() for l in m.group(2).splitlines() if l.strip())
                    for m in re.finditer(r"^### (\S.*?)\s*\n(.*?)(?=^### |\Z)",
                                         read(os.path.join(case, folder, "comments.md")), re.M | re.S)]
        # a line is `- "<words>": <what changed>`; quotes inside the words may be escaped or not, so a line is found by
        # its start, not by where the first closing quote falls
        lines = [norm(l) for l in read(os.path.join(data, "changes.md")).splitlines()]
        lost = [w[:40] for w in comments if not any(re.match(re.escape(f'- "{norm(w)}":') + r"\s*\S", l)
                                                    for l in lines)]
        check("changes.md has a line `- \"<as given>\": <what changed>` per comment", not lost, " | ".join(lost))
        old, _ = ct.parse(read(os.path.join(case, folder, "data", "tasks.md")))
        new = {x["id"]: x["head"] for x in t["tasks"]}
        moved = [f"{x['id']} {x['head']}" for x in old["tasks"] if new.get(x["id"]) != x["head"]]
        check("every task keeps its id and what it builds", not moved, " | ".join(moved[:3]))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
