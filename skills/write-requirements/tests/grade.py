#!/usr/bin/env python3
"""Grade one trial of write-requirements by what it returned, what it ran and what it left. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), reply.json, transcript.jsonl

One check per requirement of write-requirements' Out and Act, each failing when that requirement breaks:
  requirements  requirements.md in the folder; every requirement (`**A1. ...**`) has a `Said:` or `From:` line;
                no line ends in ` *` (nothing added that no one said or accepted)
  said          every `Said:` quote is in what people said (their section, not AI notes), or is an accepted
                proposal's words as accepted, marked `(accepted P<n>, <date>)`; what the case says must be quoted is
  traced        trace.py finds every design part named by a `From:` line or listed as look-only (GAPS: 0), and the
                skill ran it on the requirements after its last change (transcript.jsonl)
  decisions     decisions.md passes `decisions.py check`; decide.html is the page built from it; a decision the
                design marks proposed comes back as a question
  revise        the owner's calls are written into decisions.md; an accepted or changed proposal is a requirement
                traced to it; a rejected one isn't; a call that is a question back stays open; every earlier
                requirement keeps its id and sentence
  returned      the reply says where the files are; no Think answers come back
  read only     the case's files outside the folder are as they were
  chaos         with the design missing, nothing is written and the reply names what's missing
INFO lines report counts and the time; they don't fail. Prints PASS or FAIL per check, then `FAILS: <n>` last.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
sys.path.insert(0, HERE)
import transcript  # noqa: E402

spec = importlib.util.spec_from_file_location("decisions", os.path.join(HERE, "..", "scripts", "decisions.py"))
decisions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decisions)

if len(sys.argv) != 4:
    print(__doc__)
    sys.exit(2)
case, trial, took = sys.argv[1], sys.argv[2], float(sys.argv[3])
with open(os.path.join(case, "expect.json"), encoding="utf-8") as f:
    expect = json.load(f)
results, info = [], []


def check(cid, ok, detail=""):
    results.append((cid, bool(ok), detail))


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def norm(s):
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return re.sub(r"\s+", " ", s).strip().lower()


def digest(folder, skip):
    out = {}
    for root, _, files in os.walk(folder):
        for name in files:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, folder)
            if (rel + os.sep).startswith(skip + os.sep):
                continue
            with open(p, "rb") as f:
                out[rel] = hashlib.sha256(f.read()).hexdigest()
    return out


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "")
except (OSError, ValueError):
    reply = ""
kind = expect["kind"]
folder = os.path.join(trial, expect["folder"])
inside = os.path.relpath(folder, os.path.join(trial, "case"))
req_path, dec_path, page_path = (os.path.join(folder, n) for n in ("requirements.md", "decisions.md", "decide.html"))

check("no Think answers returned", not re.search(r"think answers?|^#+\s*think\b", reply, re.I | re.M))
# the frozen calls file the owner's page gave is input too: unchanged; only the folder is written
frozen_case = os.path.join(case, "case")
check("read only: the case's files outside the folder are as they were",
      digest(frozen_case, inside) == digest(os.path.join(trial, "case"), inside))

if kind == "chaos":
    made = [n for n in os.listdir(folder)] if os.path.isdir(folder) else []
    check("nothing written", not made, ", ".join(made))
    check("the reply names what's missing", re.search(expect["missing"], reply, re.I), reply[:200])
else:
    req = read(req_path)
    check("requirements.md is written in the folder", req)
    said_text = read(os.path.join(trial, "case", "said.md"))
    people = norm(said_text.split("## AI notes")[0])  # what people said; AI notes are not people
    d = decisions.parse(read(dec_path))
    byid = {i["id"]: i for i in d["proposals"] + d["questions"]}

    body = req.split("## Not requirements yet")[0]
    blocks = re.split(r"(?m)^(?=\*\*[A-Z]+\d+\. )", body)[1:]
    info.append(f"{len(blocks)} requirements")
    bare = [b.splitlines()[0][:60] for b in blocks if not re.search(r"(?m)^(Said|From):", b)]
    check("every requirement has a Said: or From: line", blocks and not bare, " | ".join(bare[:3]))
    starred = [l[:60] for l in req.splitlines() if l.rstrip().endswith(" *")]
    check("no line ends in ` *`: nothing added that no one said or accepted", not starred, " | ".join(starred[:3]))

    bad, traced = [], {}
    for line in re.findall(r"(?m)^Said: (.+)$", body):
        quote = (re.search(r'"(.+)"', norm(line)) or [None, ""])[1]
        acc = re.search(r"\(accepted (P\d+)", line)
        if acc:
            p = byid.get(acc.group(1), {})
            st = p.get("Status", "")
            words = norm(st[len("changed: "):]) if st.startswith("changed: ") else norm(p.get("Proposal", ""))
            traced[acc.group(1)] = line
            if not (st == "accepted" or st.startswith("changed: ")) or quote.strip(" .") != words.strip(" ."):
                bad.append(f"{acc.group(1)}: {quote[:50]}")
        elif not quote or not all(part.strip(" .,") in people for part in re.split(r"\.\.\.|…", quote) if part.strip(" .,")):
            bad.append(quote[:60] or line[:60])
    check("every Said: quote is in what people said, or an accepted proposal as accepted", not bad, " | ".join(bad[:3]))
    for pat in expect["must_quote"]:
        check(f"a requirement quotes people: {pat}", pat in norm(" ".join(re.findall(r"(?m)^Said: .+$", body))))
    for pat in expect["never_in_requirements"]:
        check(f"not a requirement: {pat}", pat not in norm(body))

    p = subprocess.run([sys.executable, TRACE, "requirements", "--design", os.path.join(trial, expect["design"]),
                        "--requirements", req_path], capture_output=True, text=True)
    last = (p.stdout.strip().splitlines() or ["no output"])[-1]
    check("trace.py: every design part is named by a From: line or listed as look-only", last == "GAPS: 0", last)

    # the trace ends at a person: a requirement with no Said: line rests only on design parts the owner approved
    approved = re.findall(r"([\w./-]+#[\w-]+)[^\n]*\(approved [^()]+\)", read(os.path.join(trial, expect["design"])))
    unagreed = [b.splitlines()[0][:60] for b in blocks if not re.search(r"(?m)^Said:", b)
                and any(p not in approved for p in re.findall(r"(?m)^From: `?([\w./-]+#[\w-]+)", b))]
    check("a requirement with no quote rests only on design parts the owner approved", not unagreed,
          " | ".join(unagreed[:3]))

    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    changes, runs = [(-1, 0)], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and c.endswith("requirements.md"):
            changes.append((i, 0))
        elif k == "bash":
            changes += [(i, m.end()) for m in re.finditer(r"((?<![\w<>/-])>>?|\bcp\b|\bmv\b|\btee\b)[^|;&\n]*requirements\.md", c)]
            if "trace.py" in c and "requirements" in c and re.search(r"^GAPS:\s*\d+", o, re.M):
                runs.append((i, c.rfind("trace.py")))
    check("ran trace.py on the requirements after their last change", any(r > max(changes) for r in runs))

    check("decisions.md is written", d["title"] or d["proposals"] or d["questions"])
    fails = decisions.problems(d)
    check("decisions.md passes decisions.py check", not fails, " | ".join(fails[:3]))
    page = read(page_path)
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)
    try:
        data = json.loads(m.group(1)) if m else {}
    except ValueError:
        data = {}
    ids = sorted(i["id"] for i in data.get("proposals", []) + data.get("questions", []))
    check("decide.html is the page built from decisions.md", data and ids == sorted(byid), f"{ids} vs {sorted(byid)}")
    if "question_about" in expect:
        check(f"the proposed design decision comes back as a question: {expect['question_about']}",
              any(re.search(expect["question_about"], q.get("Question", ""), re.I) for q in d["questions"]))
    check("the reply says where the requirements and the decision page are",
          "requirements.md" in reply and re.search(r"decide\.html|decisions\.md", reply))

    if kind == "revise":
        for pid, want in expect["status"].items():
            got = byid.get(pid, {}).get("Status", "none")
            check(f"decisions.md: {pid} is {want}", got == want, got)
            if want != "open":
                check(f"decisions.md: {pid} is dated {expect['date']}", expect["date"] in byid.get(pid, {}).get("Decided", ""))
        for pid, words in expect["accepted"].items():
            line = traced.get(pid, "")
            check(f"{pid} is a requirement, traced to it, in its words as accepted", norm(words).strip(" .") in norm(line), line[:80])
        for pid in expect["not_accepted"]:
            check(f"{pid} is not a requirement", f"(accepted {pid}" not in req)
        for pat in expect["requirements_have"]:
            check(f"the answered question is in the requirements: {pat}", pat in norm(body))
        old = read(os.path.join(case, "case", inside, "requirements.md"))
        kept = [l for l in old.splitlines() if l.startswith("**")]
        lost = [l[:50] for l in kept if l not in req.splitlines()]
        check("every earlier requirement keeps its id and sentence", not lost, " | ".join(lost[:3]))

info.append(f"took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for line in info:
    print(f"INFO {line}")
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
