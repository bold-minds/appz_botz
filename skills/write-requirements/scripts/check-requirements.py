#!/usr/bin/env python3
"""Check write-requirements' output: the contract's four checks on data/requirements.md against data/said.md.

Usage: python3 check-requirements.py <folder>
  folder: holds data/requirements.md and data/said.md

Fails:
  - said:   a `Said:` line not `Said: "<quote>" (<where>)`, or a quote not word for word in said.md on the line its
            where names (`(<where>)` as said.md gives it; `(accepted P<n>, <date>)` names the line
            `- (requirements decision page, <date>, owner, accepted P<n>|changed P<n>) "<sentence>"`);
  - source: a requirement with no `Said:` and no `From:` line;
  - ids:    a requirement line not `**A<n>. <sentence>.**`, an id used twice, or ids not rising in file order;
  - AI:     anything marked as added by AI: a line ending ` *`, `(default)`, "added by AI", "AI-added", a defaults
            section.
Words are compared with spaces, curly quotes and case evened out, and the quote's own end punctuation dropped.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import os
import re
import sys

REQ = re.compile(r"^\*\*A(\d+)\. (.+)\.\*\*\s*$")
QUOTE = r'"((?:[^"\\]|\\.)*)"'
SAID_LINE = re.compile(r'(?:^|\s)Said: ' + QUOTE + r' \((.+)\)\s*$')
SAID_MD = re.compile(r'^- \((.+?)\) (".*)$')
ACCEPTED = re.compile(r"^accepted (P\d+), (.+)$", re.I)
AI_MARK = re.compile(r"(\s\*\s*$|\(default\)|added by ai|ai[- ]added|^#+\s*defaults?\b|^#+\s*lines added)", re.I)


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace('\\"', '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def said_lines(text):
    """[(where, [quotes])] for each `- (<where>) "<words>"` line of said.md, evened out."""
    out = []
    for line in text.splitlines():
        m = SAID_MD.match(line.strip())
        if m:
            out.append((norm(m.group(1)), [norm(q) for q in re.findall(QUOTE, m.group(2))]))
    return out


def found(quote, where, lines):
    q = norm(quote).strip(" .,;:!")
    a = ACCEPTED.match(norm(where))
    wheres = ({f"requirements decision page, {a.group(2)}, owner, accepted {a.group(1).lower()}",
               f"requirements decision page, {a.group(2)}, owner, changed {a.group(1).lower()}"} if a
              else {norm(where)})
    return bool(q) and any(w in wheres and any(q in s for s in qs) for w, qs in lines)


def check(folder):
    fails = []
    texts = {}
    for name in ("requirements.md", "said.md"):
        try:
            with open(os.path.join(folder, "data", name), encoding="utf-8") as f:
                texts[name] = f.read()
        except OSError:
            fails.append(f"no data/{name}")
    if fails:
        return fails
    req, lines = texts["requirements.md"], said_lines(texts["said.md"])

    reqs, cur, last = {}, None, 0
    for n, line in enumerate(req.splitlines(), 1):
        if AI_MARK.search(line):
            fails.append(f"line {n} is marked as added by AI: {line.strip()[:80]!r}")
        if line.startswith("#"):
            cur = None
            continue
        if line.startswith("**"):
            m = REQ.match(line)
            if not m:
                fails.append(f"line {n} isn't `**A<n>. <sentence>.**`: {line.strip()[:80]!r}")
                cur = None
                continue
            cur, num = f"A{m.group(1)}", int(m.group(1))
            if cur in reqs:
                fails.append(f"{cur} is used twice")
            elif num <= last:
                fails.append(f"{cur} comes after A{last}: ids rise in file order")
            last = num
            reqs[cur] = {"said": 0, "from": 0}
            continue
        if cur and re.match(r"^From:\s*\S", line):
            reqs[cur]["from"] += 1
        if "Said:" in line:
            m = SAID_LINE.search(line)
            who = cur or f"line {n}"
            if not m:
                fails.append(f"{who}: `{line.strip()[:80]}` isn't `Said: \"<quote>\" (<where>)`")
                continue
            if cur and line.startswith("Said:"):
                reqs[cur]["said"] += 1
            if not found(m.group(1), m.group(2), lines):
                fails.append(f"{who} quotes {m.group(1)[:60]!r} ({m.group(2)[:50]}), which isn't word for word in "
                             f"said.md on that line")

    if not reqs:
        fails.append("requirements.md holds no `**A<n>. <sentence>.**` line")
    for rid, r in reqs.items():
        if not r["said"] and not r["from"]:
            fails.append(f"{rid} has no `Said:` or `From:` line")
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
