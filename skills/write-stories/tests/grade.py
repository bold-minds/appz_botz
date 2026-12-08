#!/usr/bin/env python3
"""Grade one trial of write-stories against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-story.py` on the folder (its output
split by kind: form, ids, design, number, marks, quote and stands, term), `trace.py scenarios` on the milestone, and
`decisions.py` for the file and the page it builds. On top of those, one check per line of the contract they can't
see:
  every case  the case's files outside <folder>/, and the came-back files in it, are as they were
  chaos       the plan not approved (no "Approved: all" line in its data/approved.md) or the requirements not ready
              (anything open in their decisions.md): nothing written, and the reply's `Missing:` line for each,
              naming the input
  writes      every story in the contract's form, its scenarios tracing only the milestone's ids or a proposal the owner
              accepted on its date, its Design: a screen row of the board, no number no requirement or screen gives,
              no ` *` or Defaults taken, no Ruled out term, no quote on a Replaced line, every When an action and
              never only a look, every Given concrete, no two scenarios with one Given and one When, `whole.md` in its
              form (check-story.py); trace.py scenarios GAPS: 0 (every id of the milestone named by a scenario, or
              listed in `whole.md`); decisions.md passing `decisions.py
              check`; decide.html byte for byte what `decisions.py page` makes; stories.html byte for byte what
              `stories_page.py` makes; finish.py run after the last change to
              a story or decisions.md (transcript.jsonl; a write is an edit, a redirect, cp, mv, tee, `decisions.py
              apply`, python's open(..., "w"), sed -i or perl -i on a command naming the file); the reply's fixed lines
              are what finish.py prints on the folder as the trial left it (`Files:`, `Publish:`, each story, each open
              item, the two checks' last lines, `Ready:`), each its own line, as printed, and no other line of those
              kinds
  draft       stories numbered 01 up, each Changelog empty; every proposal and question in decisions.md open
  revise      decisions.md carries the calls as `decisions.py apply` writes them, dated as given; each proposal the
              calls accept traced `(accepted P<n>, <date>)` by a scenario; changes.md quotes each call's line, note and
              comment as given; every earlier story keeps its file name and every scenario number, a new scenario
              numbered after its story's highest; a story that changed has a new Changelog line, one that didn't has
              none, and earlier Changelog lines are kept
And each case's expect.json facts: words no story may hold, as no requirement or screen gives them (`absent`); words a
story or a scenario must hold, an answer or a comment written in (`contains`, by `<NN>` or `<NN>-<n>`); words some
story must hold, a screen's own data a scenario shows (`somewhere`); the ids `whole.md` lists, exactly (`whole`: the
requirements that are goals, which no behaviour shows), and the ids some scenario must name (`shown`: a requirement about
data being kept is shown by an action, so a scenario, never a `whole.md` line).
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
CHECK = os.path.join(SCRIPTS, "check-story.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
PAGE = os.path.join(SCRIPTS, "stories_page.py")
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
story = load("check_story", CHECK)
CAME_BACK = ("calls.md", "notes.md", "comments.md")

# a shell redirect: `>` or `>>` at a word's start (not `2>`, `<script>`, or a `|>` or `'>` inside a quoted pattern)
REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
TARGET = r"(\d\d+-[\w-]+\.md|decisions\.md)"
# the reply's fixed lines, as finish.py prints them
# a line written as one of finish.py's: prose that names one ("`Ready: yes` only after …") isn't
FIXED = re.compile(r"^(Files|Publish|trace\.py scenarios|check-story\.py): |^Ready: (?:yes|no)$|^[PQ]\d+: .+ Pick: |"
                   r"^\d\d+: .+ — \d+ scenarios$")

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


def stories_in(folder):
    """{file name: parsed story} for each story in the folder."""
    return {n: story.parse(read(os.path.join(folder, n))) for n in story.story_files(folder)}


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "") or ""
except (OSError, ValueError):
    reply = ""
# a reply line as written, less Markdown's code ticks and a leading list marker, which only change how it shows
rlines = [re.sub(r"^[-*]\s+", "", l.strip().replace("`", "")) for l in reply.splitlines()]
kind, folder = expect["kind"], expect["folder"]
out_dir = os.path.join(trial, folder)
rnd_rel = f"{expect['design']}/{expect['round']}"
req_rel, plan_rel, n = expect["requirements"], expect["plan"], expect["milestone"]
skip = os.path.relpath(folder, "case")
came = [c for c in CAME_BACK if os.path.isfile(os.path.join(case, folder, c))]
check("read only: the case's files outside the folder, and the came-back files in it, are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip)
      and all(readb(os.path.join(case, folder, c)) == readb(os.path.join(out_dir, c)) for c in came))

if kind == "chaos":
    made = [os.path.join(r, x) for r, _, fs in os.walk(out_dir) for x in fs]
    check("nothing written", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    missing = [l for l in rlines if l.startswith("Missing: ")]
    for why in expect["why"]:
        # `approval`: the plan not approved; `ready`: the requirements not ready
        path = f"{plan_rel}/data/approved.md" if why == "approval" else f"{req_rel}/data/requirements.md"
        form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(path) + r": \S")
        check(f"the reply's line: `Missing: {path}: <what it must contain>`", any(form.match(l) for l in missing),
              " | ".join(missing)[:200] or reply[:200])
else:
    # check-story.py's own output, split by contract line
    p = subprocess.run([sys.executable, CHECK, out_dir, os.path.join(trial, plan_rel), str(n),
                        os.path.join(trial, req_rel), os.path.join(trial, rnd_rel)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    ran = bool(out) and re.match(r"^FAILS: \d+$", out[-1])
    fails = [l[5:] for l in out if l.startswith("FAIL ")]
    for cid, kinds in (("one file per story, `<NN>-<action>.md`, each in the contract's form", ("form:",)),
                       ("every scenario traces the milestone's ids, or a proposal the owner accepted on its date",
                        ("ids:",)),
                       ("every Design: names a screen row of the board", ("design:",)),
                       ("no number no requirement or screen gives", ("number:",)),
                       ("no ` *` and no Defaults taken", ("marks:",)),
                       ("no quote rests on a line stands.md doesn't list under ## Wants", ("quote:", "stands:")),
                       ("no ## Ruled out term in a story", ("term:",)),
                       ("every When is something someone or something does, never only looking", ("action:",)),
                       ("no Then is only where things sit or how they look", ("layout:",)),
                       ("no scenario names a thing only a later milestone's plan lines name", ("later:",)),
                       ("every Given carries a number, a quoted text or a name from the design", ("concrete:",)),
                       ("no two scenarios share a Given and a When", ("duplicate:",)),
                       ("whole.md lists each requirement no behaviour shows with its id and a reason", ("whole:",))):
        mine = [x for x in fails if x.startswith(kinds)]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))

    p = subprocess.run([sys.executable, TRACE, "scenarios", "--requirements",
                        os.path.join(trial, req_rel, "data", "requirements.md"), "--stories", out_dir,
                        "--milestones", os.path.join(trial, plan_rel, "data", "milestones.md"), "--milestone", str(n)],
                       capture_output=True, text=True)
    out = p.stdout.strip().splitlines() or ["no output"]
    check("trace.py scenarios: every id of the milestone named by a scenario or listed as shown by the whole milestone "
          "(GAPS: 0)", out[-1] == "GAPS: 0", "; ".join(out[:3])[:300])
    if "whole" in expect:
        listed = set(re.findall(r"^- (A\d+): \S", read(os.path.join(out_dir, "whole.md")), re.M))
        check(f"whole.md lists exactly the requirements no behaviour shows: {', '.join(expect['whole'])}",
              listed == set(expect["whole"]), ", ".join(sorted(listed)) or "no whole.md")

    if "shown" in expect:  # a constraint an action can show (data kept) is a scenario, never a whole.md line
        traces = [tr for s in stories_in(out_dir).values() for _, _, tr, _ in s["scenarios"]]
        traced = set(re.findall(r"\bA\d+\b", " ".join(traces)))
        check(f"a scenario shows {', '.join(expect['shown'])}, not whole.md", set(expect["shown"]) <= traced,
              ", ".join(sorted(set(expect["shown"]) - traced)))

    d = dec.parse(read(os.path.join(out_dir, "decisions.md")))
    probs = dec.problems(d) if d["title"] else ["no decisions.md with a `# Decisions: <app>` title"]
    check("decisions.md passes decisions.py check", not probs, " | ".join(probs[:3]))
    with tempfile.TemporaryDirectory() as tmp:
        dec.page(d, os.path.join(tmp, "decide.html"))
        check("decide.html is byte for byte what decisions.py page makes of decisions.md",
              readb(os.path.join(tmp, "decide.html")) == readb(os.path.join(out_dir, "decide.html")))

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, PAGE, out_dir, os.path.join(trial, plan_rel), str(n),
                        os.path.join(trial, req_rel), os.path.join(trial, rnd_rel), os.path.join(tmp, "stories.html")],
                       capture_output=True, text=True)
        built = readb(os.path.join(tmp, "stories.html"))
        check("stories.html is byte for byte what stories_page.py makes of the stories",
              built is not None and built == readb(os.path.join(out_dir, "stories.html")))

    # finish.py ran after the last change to what it reads
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    changes, runs = [(-1, 0)], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and re.search(r"(^|/)" + TARGET + "$", c):
            changes.append((i, 0))
        elif k == "bash":
            changes += [(i, m.end()) for m in re.finditer(REDIRECT + r"[^|;&\n]*" + TARGET, c)
                        if "finish.py" not in m.group()]
            changes += [(i, m.start()) for m in re.finditer(r"\bdecisions\.py\s+apply\b", c)]
            if re.search(r"(?:^|[/\s'\"])" + TARGET, c):
                changes += [(i, m.start()) for m in WRITE_IN_PLACE.finditer(c)]
            if "finish.py" in c and re.search(r"^trace\.py scenarios: ", o, re.M):
                runs.append((i, c.rfind("finish.py")))
    check("ran finish.py after the last change to a story or decisions.md", any(r > max(changes) for r in runs))

    # what comes back: finish.py's lines on the folder as the trial left it, run on a copy, since it builds a page
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, folder, plan_rel, str(n), req_rel, rnd_rel], cwd=tmp,
                           capture_output=True, text=True)
    files = re.compile(r"^Files: (?:\S*/)?" + re.escape(f"{folder}/") + "$")
    fixed = [f"Files: {folder}/" if files.match(l) else l for l in rlines]
    want = [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the folder as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    now = stories_in(out_dir)
    texts = {name: read(os.path.join(out_dir, name)) for name in now}
    for words in expect.get("absent", []):
        hit = [name for name, t in texts.items() if words.lower() in t.lower()]
        check(f"no story says \"{words}\": no requirement or screen gives it", not hit, ", ".join(hit))
    for words in expect.get("somewhere", []):
        check(f"some story shows \"{words}\", a screen's own data", any(words.lower() in t.lower() for t in texts.values()))
    for where, words_list in expect.get("contains", {}).items():
        num, _, sc = where.partition("-")
        name = next((x for x in now if x.startswith(num + "-")), None)
        if sc:
            got = next((t for k, t, _, _ in now[name]["scenarios"] if k == int(sc)), "") if name else ""
        else:
            got = texts.get(name, "")
        for words in words_list:
            check(f"{'scenario ' + where if sc else 'story ' + where} says \"{words}\"", words.lower() in got.lower())

    if kind == "draft":
        names = sorted(now)
        nums = sorted(int(re.match(r"\d+", x).group()) for x in names)
        check("stories numbered 01 up, in a folder that had none", nums == list(range(1, len(nums) + 1)), str(nums))
        logged = [x for x in names if now[x]["changelog"]]
        check("every Changelog empty until a revision", not logged, ", ".join(logged))
        decided = [i["id"] for i in d["proposals"] + d["questions"] if i.get("Status") != "open"]
        check("nothing in decisions.md decided but by the owner", not decided, ", ".join(decided))

    if kind == "revise":
        date = expect["date"]
        before = dec.parse(read(os.path.join(case, folder, "decisions.md")))
        call_text = read(os.path.join(case, folder, "calls.md"))
        dec.apply(before, call_text, date)
        got = {i["id"]: i for i in d["proposals"] + d["questions"]}
        called = {m.group(1) for m in re.finditer(r"^\s*([PQ]\d+):", call_text, re.M)}
        wrong = [f"{i['id']}: {got.get(i['id'], {}).get('Status')!r}" for i in before["proposals"] + before["questions"]
                 if i["id"] in called and (got.get(i["id"], {}).get("Status") != i.get("Status")
                                           or got.get(i["id"], {}).get("Decided") != date)]
        check("decisions.md carries each call as decisions.py apply writes it, dated as given", not wrong,
              " | ".join(wrong[:3]))
        accepted = [i["id"] for i in before["proposals"] if i["id"] in called
                    and re.fullmatch(r"accepted|changed: .+", i.get("Status", ""))]
        traced = {tr for s in now.values() for _, _, tr, _ in s["scenarios"]}
        lost = [a for a in accepted if f"accepted {a}, {date}" not in traced]
        check("each proposal the owner accepted is a scenario traced `(accepted P<n>, <date>)`", not lost,
              ", ".join(lost))

        # changes.md: one line per call, note and comment, quoting it as given
        notes = dict(re.findall(r"^([PQ]\d+):\s*(.+?)\s*$", read(os.path.join(case, folder, "notes.md")), re.M))
        comments = [(m.group(1), " ".join(l.strip() for l in m.group(2).splitlines() if l.strip()))
                    for m in re.finditer(r"^### (\S.*?)\s*\n(.*?)(?=^### |\Z)",
                                         read(os.path.join(case, folder, "comments.md")), re.M | re.S)]
        quoted = {norm(m.group(1)) for m in
                  re.finditer(r'^- "((?:[^"\\]|\\.)*)":\s*\S', read(os.path.join(out_dir, "changes.md")), re.M)}
        lost = [l.strip() for l in call_text.splitlines() if l.strip() and norm(l) not in quoted]
        lost += [f"{i}: {x}"[:40] for i, x in notes.items() if norm(x) not in quoted and norm(f"{i}: {x}") not in quoted]
        lost += [w[:40] for _, w in comments if norm(w) not in quoted]
        check("changes.md has a line `- \"<as given>\": <what changed>` per call, note and comment", not lost,
              " | ".join(lost))

        # every story keeps its name and its scenario numbers; a changed story logs it, an unchanged one doesn't
        old = stories_in(os.path.join(case, folder))
        top = max([int(re.match(r"\d+", x).group()) for x in old] or [0])
        kept, logs = [], []
        for name, s in old.items():
            t = now.get(name)
            if not t:
                kept.append(f"{name} gone")
                continue
            was = {k: x for k, x, _, _ in s["scenarios"]}
            nums = [k for k, _, _, _ in t["scenarios"]]
            kept += [f"{name} scenario {k}" for k in was if k not in nums]
            kept += [f"{name} new scenario {k}" for k in nums if k not in was and k <= max(was or [0])]
            # an earlier scenario's words, unchanged, under another number: renumbered
            kept += [f"{name} scenario {j} renumbered {k}" for k, x, _, _ in t["scenarios"]
                     for j, y in was.items() if x == y and j != k]
            body = lambda x: (x["title"], x["shows"], x["design"] and x["design"][1], x["journey"],
                              [(k, y, tr) for k, y, tr, _ in x["scenarios"]])
            added = t["changelog"][len(s["changelog"]):]
            if t["changelog"][:len(s["changelog"])] != s["changelog"]:
                logs.append(f"{name}: an earlier Changelog line changed")
            if body(s) != body(t) and not added:
                logs.append(f"{name} changed with no new Changelog line")
            if body(s) == body(t) and added:
                logs.append(f"{name} unchanged but logged")
        kept += [f"new story {x}" for x in now if x not in old and int(re.match(r"\d+", x).group()) <= top]
        check("every earlier story keeps its name and scenario numbers; new ones are numbered on", not kept,
              " | ".join(kept[:4]))
        check("a changed story gets a new Changelog line, an unchanged one none", not logs, " | ".join(logs[:4]))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
