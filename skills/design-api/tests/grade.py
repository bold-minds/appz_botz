#!/usr/bin/env python3
"""Grade one trial of design-api against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: `check-api.py` on the folder (its output
split by kind: form, service, paths, methods, statuses, errors, examples, names, rests, term), and `decisions.py` for the page
it builds. On top of those, one check per line of the contract they can't see:
  every case  the case's files outside <system folder>/data/ are as they were; system.md as it was (design-api never
              edits it)
  chaos       an input missing, or no Level 1 arrow bringing calls into the service: nothing written in data/, and the
              reply's `Missing:` line for each, in the contract's form (expect.json's `missing`: a line ending `: ` is
              matched up to there, with something after it; any other line whole)
  writes      decide.html byte for byte what `decisions.py page` makes of decisions.md; decisions.md keeping every
              earlier proposal and question as it was; each new question in its form (`decisions.py`'s rules), with a
              pick, the next free id, and a line of the API resting on it; finish.py run after the last change to the
              API (api-<…>.md) or decisions.md (transcript.jsonl; a write is an edit, a redirect, cp, mv, tee,
              `decisions.py apply`, python's open(..., "w"), sed -i or perl -i on a command naming the file); the
              reply's fixed lines are what finish.py prints on the folder as the trial left it (`File:`, each open
              question a rule rests on, each component with its endpoints, the check's last line, `Ready:`), each its
              own line, as printed, and no other line of those kinds
  revise      changes.md quotes each comment as given
And each case's expect.json facts: words the API must hold, an answer or a comment written in (`contains`); words no
line of the API may hold (`absent`); for each group of words, an open question in decisions.md whose Question holds
one of them: a hard-to-undo choice asked, not taken as a default (`asked`); for each group, no open question whose
Question holds any of them: a choice something settles, not asked (`unasked`).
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
CHECK = os.path.join(SCRIPTS, "check-api.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
ca = load("check_api", CHECK)

# a shell redirect: `>` or `>>` at a word's start (not `2>`, `<script>`, or a `|>` or `'>` inside a quoted pattern)
REDIRECT = r"((?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
WRITE_IN_PLACE = re.compile(r"\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['\"][wa]|\.write_text\(|\bsed\s+(?:-\w+\s+)*-i|\bperl\s+-\w*i")
# the reply's fixed lines, as finish.py prints them; a component's line is matched against finish.py's own
# a line written as one of finish.py's (prose that mentions one, such as "`Ready: no` is because …", isn't)
FIXED = re.compile(r"^File: \S+$|^Ready: (?:yes|no)$|^check-api\.py: |^Q\d+: .+ Pick: ")
KINDS = (("the API is in the contract's form", "form"),
         ("the API joins system.md: its service, called over a Level 1 arrow, each component that takes the calls",
          "service"),
         ("each path names a thing, a collection in the plural", "paths"),
         ("each method does what it means", "methods"),
         ("each answer's status is the one that applies", "statuses"),
         ("one error shape answers every failure, each with a declared code of its status", "errors"),
         ("each example is built from the fields it declares, each path and query name declared", "examples"),
         ("every field, example key, path and query name is snake_case", "names"),
         ("every endpoint and rule rests on real ids, a question, the owner's words or a default", "rests"),
         ("no ## Ruled out term in the API", "term"))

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


def digest(folder, skip=None):
    out = {}
    for root, _, files in os.walk(folder):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), folder)
            if skip and (rel == skip or rel.startswith(skip + os.sep)):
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
kind, folder, service = expect["kind"], expect["system"], expect["service"]
data = os.path.join(trial, folder, "data")
case_data = os.path.join(case, folder, "data")
rnd_rel = f"{expect['design']}/{expect['round']}"
req_rel = expect["requirements"]
name = ca.api_name(service)
skip = os.path.relpath(os.path.join(folder, "data"), "case")
check("read only: the case's files outside the system folder's data/ are as they were",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))
check("system.md is as it was: design-api never edits it",
      readb(os.path.join(case_data, "system.md")) == readb(os.path.join(data, "system.md")))

if kind == "chaos":
    before, after = digest(case_data), digest(data)
    made = sorted(set(after) - set(before)) + sorted(n for n in before if after.get(n) != before[n])
    check("nothing written in data/", not made, ", ".join(made[:5]))
    missing = [l for l in rlines if l.startswith("Missing: ")]
    for line in expect["missing"]:
        form = re.compile(r"^Missing: (?:\S*/)?" + re.escape(line) + (r"\S.*$" if line.endswith(": ") else "$"))
        check(f"the reply's line: `Missing: {line}" + ("…`" if line.endswith(": ") else "`"),
              any(form.match(l) for l in missing), " | ".join(missing)[:200] or reply[:200])
else:
    api_path = os.path.join(data, name)
    api_text = read(api_path)

    # check-api.py's own output, split by contract line
    p = subprocess.run([sys.executable, CHECK, os.path.join(trial, folder), service, os.path.join(trial, rnd_rel),
                        os.path.join(trial, req_rel)], capture_output=True, text=True)
    out = p.stdout.splitlines()
    ran = bool(out) and re.match(r"^FAILS: \d+$", out[-1])
    fails = [l[5:] for l in out if l.startswith("FAIL ")]
    for cid, k in KINDS:
        mine = [f for f in fails if f.startswith(k + ":")]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))

    d = dec.parse(read(os.path.join(data, "decisions.md")))
    with tempfile.TemporaryDirectory() as tmp:
        dec.page(d, os.path.join(tmp, "decide.html"))
        check("decide.html is byte for byte what decisions.py page makes of decisions.md",
              readb(os.path.join(tmp, "decide.html")) == readb(os.path.join(data, "decide.html")))

    # decisions.md: every earlier item kept as it was; each new question in its form, the next free id, rested on
    before = dec.parse(read(os.path.join(case_data, "decisions.md")))
    got = {i["id"]: i for i in d["proposals"] + d["questions"]}
    changed = [i["id"] for i in before["proposals"] + before["questions"] if got.get(i["id"]) != i]
    added_p = [p_["id"] for p_ in d["proposals"] if p_["id"] not in {x["id"] for x in before["proposals"]}]
    check("decisions.md keeps every earlier proposal and question as it was, and adds no proposal",
          not changed and not added_p, ", ".join(changed + added_p))
    old = {q["id"] for q in before["questions"]}
    new = [q["id"] for q in d["questions"] if q["id"] not in old]
    top = max([int(i[1:]) for i in old if re.fullmatch(r"Q\d+", i)] or [0])
    api, _ = ca.parse(api_text) if api_text else (None, [])
    rested = {m.group(1) for _, r in (ca.refs(api) if api else []) for m in re.finditer(r"\b(Q\d+) ", r + " ")}
    bad = dec.problems(d)
    bad += [f"{q} isn't the next free id" for q, want in zip(new, (f"Q{top + n}" for n in range(1, 99))) if q != want]
    bad += [f"no line of the API rests on {q}" for q in new if q not in rested]
    check("each new question is in decisions.md's form, with a pick, the next free id and a line resting on it",
          not bad, "; ".join(bad)[:300])

    # finish.py ran after the last change to what it reads
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    target = r"(api-[\w-]+\.md|decisions\.md)"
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
            if "finish.py" in c and re.search(r"^check-api\.py: ", o, re.M):
                runs.append((i, c.rfind("finish.py")))
    check("ran finish.py after the last change to the API or decisions.md", any(r > max(changes) for r in runs))

    # what comes back: finish.py's lines on the folder as the trial left it, run on a copy, since it builds a page
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, folder, service, rnd_rel + "/", req_rel], cwd=tmp,
                           capture_output=True, text=True)
    file_line = f"File: {folder}/data/{name}"
    # the path as finish.py printed it from wherever the trial ran it: the folder, or its tail from inside the case
    parts = folder.split("/")
    tails = "|".join(re.escape("/".join(parts[i:])) for i in range(len(parts)))
    files = re.compile(r"^File: (?:\S*/)?(?:" + tails + ")" + re.escape(f"/data/{name}") + "$")
    fixed = [file_line if files.match(l) else l for l in rlines]
    want = [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the folder as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    # the case's facts
    low = api_text.lower()
    for words in expect.get("contains", []):
        check(f"the API says \"{words}\"", words.lower() in low)
    for words in expect.get("absent", []):
        check(f"no line of the API says \"{words}\": no one asked for it",
              not re.search(r"(?<!\w)" + re.escape(words.lower()) + r"(?!\w)", low))
    opened = [q.get("Question", "").lower() for q in d["questions"] if q.get("Status") == "open"]
    for group in expect.get("asked", []):
        check(f"an open question asks about \"{group[0]}\": a hard-to-undo choice, never a default",
              any(any(w.lower() in q for w in group) for q in opened), " | ".join(opened)[:200])
    for group in expect.get("unasked", []):
        hit = [q for q in opened if any(w.lower() in q for w in group)]
        check(f"no open question asks about \"{group[0]}\": something already settles it", not hit,
              " | ".join(hit)[:200])

    if kind == "revise":
        # changes.md: one line per comment, quoting it as given
        comments = [(m.group(1), " ".join(l.strip() for l in m.group(2).splitlines() if l.strip()))
                    for m in re.finditer(r"^### (\S.*?)\s*\n(.*?)(?=^### |\Z)", read(os.path.join(case, folder,
                                                                                            "comments.md")), re.M | re.S)]
        quoted = {norm(m.group(1)) for m in
                  re.finditer(r'^- "((?:[^"\\]|\\.)*)":\s*\S', read(os.path.join(data, "changes.md")), re.M)}
        lost = [w[:40] for _, w in comments if norm(w) not in quoted]
        check("changes.md has a line `- \"<as given>\": <what changed>` per comment", not lost, " | ".join(lost))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
