#!/usr/bin/env python3
"""Grade one trial of design-app by what it returned, what it ran and what it left. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and the frozen case/ files
  trial folder: the folder the session ran in: case/ (its copy), the design folder, reply.json, transcript.jsonl
Set REACH=skip to leave out the browser confirm (the unit test does, outside its confirm rows).

One check per requirement of design-app's Out and Act, each failing when that requirement breaks:
  round        the round's folder holds system.md, with `## Interface` and `## Decisions`, the lines the next
               step (write-requirements) reads
  diagram      the system is drawn as SVG, by hand: no Mermaid
  links        every `## Interface` line points at a file in the round, and at an id that file holds
  decisions    every row's Status is proposed or approved and its From is a quote or `*`; every quote is in
               what people said (or the markup); the limits and picks the case names are rows quoted from people
  checked      design-app's check script ran on the round after its last change (transcript.jsonl)
  returned     the reply says where the round is; no Think answers come back
  read only    the case's files are as they were (a revision only adds its round)
And per kind:
  screens      screens.html is self-contained; clicks.md, the click map (From | Click | Label | To), reaches every
               screen `## Interface` names from the first; and in headless Chrome (confirm.mjs) each of its clicks
               goes where it says, with no script error
  functions    no screens; a page per function, each with a Go signature, its errors and an example; the open
               question comes back with a pick
  revise       the earlier round is byte for byte as it was; changes.md quotes each note; a screen a note drops
               is gone; the words a note asks for are on the screens; the click map as above
  chaos        with what people said missing, nothing is designed and the reply names what's missing
INFO lines report the decision rows and the time; they don't fail. Prints PASS or FAIL per check, then
`FAILS: <n>` last; exits 1 when n > 0.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import transcript  # noqa: E402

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


def digest(folder, skip=None):
    out = {}
    for root, _, files in os.walk(folder):
        for name in files:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, folder)
            if skip and ((rel + os.sep).startswith(skip[0] + os.sep) or rel == skip[1]):
                continue
            with open(p, "rb") as f:
                out[rel] = hashlib.sha256(f.read()).hexdigest()
    return out


def section(text, name):
    m = re.search(r"^## %s\b.*?$(.*?)(?=^## |\Z)" % re.escape(name), text, re.M | re.S)
    return m.group(1) if m else ""


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "")
except (OSError, ValueError):
    reply = ""
kind = expect["kind"]
design = os.path.join(trial, expect["design"])
rnd = os.path.join(design, expect.get("round", "round-1"))
said = norm(" ".join(read(os.path.join(trial, s)) for s in expect.get("said", [])))

check("no Think answers returned", not re.search(r"think answers?|^#+\s*think\b", reply, re.I | re.M))
inside = os.path.relpath(design, os.path.join(trial, "case"))  # a revision adds its round, and said.md beside it
skip = (os.path.join(inside, expect.get("round", "")), os.path.join(inside, "said.md")) \
    if expect["design"].startswith("case/") else None
check("read only: the case's files are as they were (a revision only adds its round and said.md)",
      digest(os.path.join(case, "case"), skip) == digest(os.path.join(trial, "case"), skip))

if kind == "chaos":
    made = [p for p in glob.glob(os.path.join(design, "**", "*"), recursive=True) if os.path.isfile(p)]
    check("nothing designed", not made, ", ".join(os.path.relpath(p, trial) for p in made[:5]))
    check("the reply names what's missing", re.search(expect["missing"], reply, re.I), reply[:200])
else:
    system = read(os.path.join(rnd, "system.md"))
    check("the round holds system.md", system)
    check("system.md has `## Interface` and `## Decisions`",
          re.search(r"^## Interface\b", system, re.M) and re.search(r"^## Decisions\b", system, re.M))
    files = [p for p in glob.glob(os.path.join(rnd, "**", "*"), recursive=True) if os.path.isfile(p)]
    svgs = [p for p in files if "<svg" in read(p) and (p.endswith("system.md") or os.path.basename(p) in system)]
    check("the system is drawn as SVG, linked from system.md", svgs)
    check("no Mermaid", not any(re.search(r"```\s*mermaid|class\s*=\s*[\"']mermaid", read(p), re.I) for p in files))

    # links: each `## Interface` line's paths, as `file` or `file#id`
    links = re.findall(r"([\w./-]+\.(?:html|md|svg))(?:#([\w-]+))?", section(system, "Interface"))
    bad = []
    for path, anchor in links:
        target = os.path.normpath(os.path.join(rnd, path))
        body = read(target)
        if not body:
            bad.append(path)
        elif anchor and not re.search(r"""\bid\s*=\s*["']%s["']""" % re.escape(anchor), body) and not (
                path.endswith(".md") and anchor in [re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
                                                    for h in re.findall(r"^#{1,6}\s+(.+?)\s*$", body, re.M)]):
            bad.append(f"{path}#{anchor}")
    check("`## Interface` names its parts", links)
    iface_lines = [l.strip() for l in section(system, "Interface").splitlines() if l.strip().startswith(("-", "*"))]
    unmarked = [l[:60] for l in iface_lines if not re.search(r"\((proposed|approved [^()]+)\)\s*$", l)]
    check("every `## Interface` line ends in (proposed) or (approved <date>)", iface_lines and not unmarked,
          " | ".join(unmarked[:3]))
    for status, wanted in (("approved", expect.get("approved", [])), ("proposed", expect.get("proposed", []))):
        for part in wanted:
            line = next((l for l in iface_lines if re.search(r"#%s\b" % re.escape(part), l)), "")
            ok = re.search(r"\(approved %s\)" % re.escape(expect.get("approved_on", "")), line) if status == "approved" \
                else line.endswith("(proposed)")
            check(f"`{part}` is {status}" + (f" on {expect['approved_on']}" if status == "approved" else ""), ok, line[:80])
    check("every `## Interface` line points at a file and id that exist", not bad, ", ".join(bad))

    # decisions table: Status and From by their header names
    rows = [[c.strip() for c in l.strip().strip("|").split("|")]
            for l in section(system, "Decisions").splitlines() if l.strip().startswith("|")]
    head = [h.lower() for h in rows[0]] if rows else []
    body = [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
    info.append(f"{len(body)} decision rows")
    si = head.index("status") if "status" in head else None
    fi = head.index("from") if "from" in head else None
    check("the decisions table has Status and From columns", si is not None and fi is not None, ", ".join(head))
    if si is not None and fi is not None and body:
        status = [r[si] for r in body if len(r) > si and r[si].strip("` ").lower() not in ("proposed", "approved")]
        check("every decision's Status is proposed or approved", not status, ", ".join(status[:5]))
        froms = [r[fi] if len(r) > fi else "" for r in body]
        empty = [i + 1 for i, f in enumerate(froms) if '"' not in norm(f) and "*" not in f]
        check("every decision's From is a quote or `*`", not empty, f"rows {empty}")
        quotes = [q for f in froms for q in re.findall(r'"([^"]+)"', norm(f))]
        unsaid = [q for q in quotes if not all(p.strip(" .,") in said for p in re.split(r"\.\.\.|…", q) if p.strip(" .,"))]
        check("every quote in the decisions is in what people said", not unsaid, " | ".join(unsaid[:3]))
        for pat in expect.get("decision_from", []):
            check(f"a decision quotes people: {pat}", any(re.search(pat, norm(f)) and '"' in norm(f) for f in froms))

    # design-app ran its own check on the round after its last change
    calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))
    rname = re.escape(expect.get("round", "round-1"))
    changes, checks = [(-1, 0)], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and re.search(r"/%s/" % rname, c):
            changes.append((i, 0))
        elif k == "bash":
            # a write: a shell redirect (not a `>` in `<script>` or `2>`), cp, mv or tee, naming the round
            changes += [(i, m.end()) for m in re.finditer(r"((?<![\w<>/-])>>?|\bcp\b|\bmv\b|\btee\b)[^|;&\n]*%s" % rname, c)
                        if "check-design.py" not in c[m.start():m.end()]]
            if "check-design.py" in c and re.search(rname, c) and re.search(r"^FAILS:\s*\d+", o, re.M):
                checks.append((i, c.rfind("check-design.py")))
    check("ran check-design.py on the round after its last change", any(p > max(changes) for p in checks))
    check("the reply says where the round is", re.search(rname, reply))

    screens = read(os.path.join(rnd, "screens.html"))
    if kind in ("screens", "revise"):
        check("screens.html is written", screens)
        check("screens.html is self-contained", not re.search(
            r"""<(script|link|img)\b[^>]*(src|href)\s*=\s*["']https?:""", screens, re.I))
        # the click map: From | Click | Label | To; Click `#<element id>` or `wait`; To a screen, or `- <what it does>`
        ids = [a for p, a in links if p.endswith("screens.html") and a]
        table = [[c.strip().strip("`").strip() for c in l.strip().strip("|").split("|")]
                 for l in read(os.path.join(rnd, "clicks.md")).splitlines() if l.strip().startswith("|")]
        head = [h.lower() for h in table[0]] if table else []
        clicks = []
        if all(h in head for h in ("from", "click", "to")):
            fi, ci, ti = head.index("from"), head.index("click"), head.index("to")
            for r in table[1:]:
                if len(r) > max(fi, ci, ti) and not re.fullmatch(r":?-+:?", r[fi]):
                    to = r[ti].strip("`").lstrip("#")
                    clicks.append({"from": r[fi].lstrip("#"), "click": r[ci].lstrip("#"),
                                   "to": None if to.startswith("-") or not to else to})
        check("clicks.md maps the clicks, From | Click | Label | To", clicks)
        seen, todo = {ids[0]} if ids else set(), [ids[0]] if ids else []
        while todo:
            here = todo.pop()
            for c in clicks:  # the bar above the frames is there on every screen
                if c["from"] in (here, "bar") and c["to"] and c["to"] not in seen:
                    seen.add(c["to"])
                    todo.append(c["to"])
        gone = [i for i in ids if i not in seen]
        check(f"clicks.md reaches every `## Interface` screen from {ids[0] if ids else 'the first'}", ids and not gone,
              ", ".join(gone))
        if os.environ.get("REACH") != "skip" and screens and clicks:
            rows_file = os.path.join(trial, "clicks.json")
            with open(rows_file, "w", encoding="utf-8") as f:  # a bar row is pressed on the first screen
                json.dump([dict(c, at=ids[0] if c["from"] == "bar" else c["from"]) for c in clicks], f)
            p = subprocess.run(["node", os.path.join(HERE, "confirm.mjs"), os.path.join(rnd, "screens.html"), rows_file],
                               capture_output=True, text=True, timeout=900)
            try:
                done = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                done = {"rows": [], "errors": ["confirm.mjs: " + (p.stderr.strip()[-200:] or "no output")]}
            wrong = [f"{r['from']} #{r['click']} -> {r['got']}, not {r['to'] or 'stays'}" for r in done["rows"] if not r["ok"]]
            check("each click goes where clicks.md says", not wrong and done["rows"], "; ".join(wrong[:4]))
            check("screens.html runs with no script error", not done["errors"], "; ".join(done["errors"][:2]))

    if kind == "functions":
        check("no screens", not screens and not glob.glob(os.path.join(rnd, "*screen*")))
        pages = [p for p in files if p.endswith(".md") and os.path.basename(p) not in ("system.md", "changes.md")]
        check(f"a page per function, at least {expect['pages_min']}", len(pages) >= expect["pages_min"], str(len(pages)))
        for p in pages:
            text = read(p).lower()
            miss = [w for w in expect["page_has"] if w not in text]
            check(f"{os.path.basename(p)} has a Go signature, its errors and an example", not miss, ", ".join(miss))

    if kind == "revise":
        earlier = os.path.join(design, expect["earlier"])
        check("the earlier round is byte for byte as it was",
              digest(os.path.join(case, expect["design"], expect["earlier"])) == digest(earlier))
        changes_md = norm(read(os.path.join(rnd, "changes.md")))
        check("changes.md is written", changes_md)
        for pat in expect["changes_quote"]:
            check(f"changes.md quotes the note: {pat}", re.search(pat, changes_md))
        for gid in expect["gone_ids"]:
            check(f"the dropped screen {gid} is gone", not re.search(r"""\bid\s*=\s*["']%s["']""" % re.escape(gid),
                                                                    screens) and gid not in section(system, "Interface"))
        for words in expect["screens_have"]:
            check(f"the screens say {words!r}", words in screens)

    if "question" in expect:
        q = expect["question"]
        lines = reply.splitlines()
        check("the open question comes back with a pick",
              any(re.search(q["about"], l, re.I) and any(re.search(q["pick"], w, re.I) for w in lines[max(0, i - 8):i + 3])
                  for i, l in enumerate(lines)))

info.append(f"took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for line in info:
    print(f"INFO {line}")
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
