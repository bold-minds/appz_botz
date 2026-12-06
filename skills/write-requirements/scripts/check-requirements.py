#!/usr/bin/env python3
"""Check write-requirements' output for what the next step reads.

Usage: python3 check-requirements.py <folder>
  folder: holds data/requirements.md, data/said.md and data/decisions.md

Fails:
  - a file missing; no `## Look-only` or `## Not requirements yet` section;
  - a requirement line not `**A<n>. <sentence>.**`, or an id used twice;
  - a requirement with no `Said:` and no `From:` line;
  - a `Said:` quote not found in said.md, unless it is `(accepted P<n>, <date>)` and P<n> is accepted with
    those words (or changed to them) on that date;
  - an accepted or changed proposal no requirement quotes;
  - anything marked as added by AI: a line ending ` *`, `(default)`, "added by AI", "AI-added", a defaults section;
  - a question answered with a question back (an answer ending `?`), which must be open again.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import os
import re
import sys

REQ = re.compile(r"^\*\*(A\d+)\. (.+)\.\*\*\s*$")
SAID = re.compile(r'Said:\s*"([^"]+)"\s*\(([^)]*)\)')
ACCEPTED = re.compile(r"^accepted (P\d+), (.+)$")
AI_MARK = re.compile(r"(\s\*\s*$|\(default\)|added by ai|ai[- ]added|^#+\s*defaults?\b|^#+\s*lines added)", re.I)


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().strip(".,;:!").lower()


def read(path, fails):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        fails.append(f"no {path}")
        return None


def proposals(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^### (P\d+|Q\d+)\s*$", line)
        if m:
            cur = out.setdefault(m.group(1), {})
        elif line.startswith("#"):
            cur = None
        elif cur is not None and ": " in line:
            k, v = line.split(": ", 1)
            cur[k.strip()] = v.strip()
    return out


def check(folder):
    fails = []
    data = os.path.join(folder, "data")
    req = read(os.path.join(data, "requirements.md"), fails)
    said = read(os.path.join(data, "said.md"), fails)
    dec = read(os.path.join(data, "decisions.md"), fails)
    if req is None or said is None or dec is None:
        return fails
    said_n = norm(said)
    items = proposals(dec)

    heads = [h.strip().lower() for h in re.findall(r"^## (.+)$", req, re.M)]
    for need in ("look-only", "not requirements yet"):
        if need not in heads:
            fails.append(f"requirements.md has no `## {need.capitalize()}` section")

    for n, line in enumerate(req.splitlines(), 1):
        if AI_MARK.search(line):
            fails.append(f"line {n} is marked as added by AI: {line.strip()[:80]!r}")

    reqs, cur, section, quoted = {}, None, "", set()
    for n, line in enumerate(req.splitlines(), 1):
        if line.startswith("## "):
            section, cur = line[3:].strip().lower(), None
            continue
        if line.startswith("**"):
            m = REQ.match(line)
            if not m:
                fails.append(f"line {n} isn't `**A<n>. <sentence>.**`: {line.strip()[:80]!r}")
                cur = None
                continue
            if m.group(1) in reqs:
                fails.append(f"{m.group(1)} is used twice")
            cur = m.group(1)
            reqs[cur] = {"said": 0, "from": 0}
            continue
        if re.match(r"^\s*(?:[-*]\s+)?From:\s*\S", line) and cur:
            reqs[cur]["from"] += 1
        for q, where in SAID.findall(line):
            if cur and section not in ("look-only", "not requirements yet"):
                reqs[cur]["said"] += 1
            who = cur or f"line {n}"
            a = ACCEPTED.match(where.strip())
            if a:
                pid, date = a.group(1), a.group(2).strip()
                p = items.get(pid)
                st = (p or {}).get("Status", "")
                words = p.get("Proposal", "") if st == "accepted" else st[len("changed: "):] if st.startswith("changed: ") else None
                if p is None or words is None:
                    fails.append(f"{who} quotes {pid}, which isn't accepted or changed in decisions.md")
                elif norm(words) != norm(q):
                    fails.append(f"{who} quotes {pid} in words other than those accepted: {q[:60]!r}")
                elif p.get("Decided", "").strip() != date:
                    fails.append(f"{who} gives {pid} the date {date!r}, not its Decided date {p.get('Decided', '')!r}")
                else:
                    quoted.add(pid)
            elif not where.strip():
                fails.append(f"{who} quotes {q[:60]!r} with no place it was said")
            elif norm(q) not in said_n:
                fails.append(f"{who} quotes {q[:60]!r}, which isn't in what people said")

    if not reqs:
        fails.append("requirements.md holds no `**A<n>. <sentence>.**` line")
    for rid, r in reqs.items():
        if not r["said"] and not r["from"]:
            fails.append(f"{rid} has no `Said:` or `From:` line")
    for pid, p in items.items():
        st = p.get("Status", "")
        if pid.startswith("P") and (st == "accepted" or st.startswith("changed: ")) and pid not in quoted:
            fails.append(f"{pid} is {st.split(':')[0]} but no requirement quotes it")
        if pid.startswith("Q") and st.startswith("answered: ") and st.rstrip().endswith("?"):
            fails.append(f"{pid} was answered with a question back; set it open again with options and a pick")
    return fails


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    fails = check(sys.argv[1])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
