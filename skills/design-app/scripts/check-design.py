#!/usr/bin/env python3
"""Check a design round against the contract's checks.

Usage: python3 check-design.py <round folder>
  round folder: <design folder>/round-<N>/, holding board.md, screens/, system.svg, decisions.md and
  board-writes.json. What people said is read from <design folder>/said.md.

Fails:
  - a screen row whose phone or computer file is missing, or 14,000 characters or more;
  - no System row, or its system.svg missing, not SVG, or holding Mermaid;
  - a file in screens/ that no row names;
  - a quote on a row's trace line, or in Your calls, that isn't in said.md (whitespace and \\" aside);
  - rows not numbered 1 up with no gaps;
  - decisions.md failing write-requirements' `decisions.py check`;
  - board-writes.json not what scripts/board.py makes from board.md (the title and decisions link are
    taken as the file gives them), or an embed whose html doesn't match its file by hash.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
MAX_CHARS = 14000
QUOTE = re.compile(r'"((?:[^"\\]|\\.)*)"')
# SVG: an <svg> root after an optional XML declaration and comments, closed at the end (no XML parser: no entities)
SVG_START = re.compile(r'\s*(<\?xml[^>]*\?>\s*)?(<!--.*?-->\s*)*<svg\b[^>]*xmlns="http://www\.w3\.org/2000/svg"', re.S)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


board = load("board", os.path.join(HERE, "board.py"))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def norm(s):
    return " ".join(s.replace('\\"', '"').split())


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def check_files(rnd, b):
    fails, named = [], set()
    rows = [r for s in b["sections"] for r in s["rows"]]
    for r in rows:
        if r["diagram"]:
            continue
        for kind in ("phone", "computer"):
            f = r[kind]
            if not f:
                fails.append(f"row {r['n']} has no `{kind.capitalize()}:` file")
                continue
            named.add(os.path.normpath(f))
            p = os.path.join(rnd, f)
            if not os.path.isfile(p):
                fails.append(f"row {r['n']}'s {kind} file {f} doesn't exist")
            elif len(read(p)) >= MAX_CHARS:
                fails.append(f"row {r['n']}'s {kind} file {f} is {len(read(p)):,} characters, not under {MAX_CHARS:,}")
    sys_rows = [r for r in rows if r["diagram"]]
    if not sys_rows:
        fails.append("board.md has no System row with a `Diagram:` line")
    for r in sys_rows:
        p = os.path.join(rnd, r["diagram"])
        if not os.path.isfile(p):
            fails.append(f"row {r['n']}'s diagram {r['diagram']} doesn't exist")
            continue
        text = read(p)
        if not (SVG_START.match(text) and text.rstrip().endswith("</svg>")):
            fails.append(f"row {r['n']}'s diagram {r['diagram']} isn't SVG")
        if re.search(r"mermaid", text, re.I):
            fails.append(f"row {r['n']}'s diagram {r['diagram']} holds Mermaid")
    scr = os.path.join(rnd, "screens")
    if os.path.isdir(scr):
        for f in sorted(os.listdir(scr)):
            if os.path.normpath(os.path.join("screens", f)) not in named:
                fails.append(f"screens/{f} is in no row")
    return fails


def check_quotes(rnd, b):
    said_path = os.path.join(os.path.dirname(os.path.abspath(rnd)), "said.md")
    if not os.path.isfile(said_path):
        return [f"no said.md beside {os.path.basename(os.path.abspath(rnd))}/"]
    said = norm(read(said_path))
    fails = []
    for c in b["calls"]:
        if not re.search(r': "(?:[^"\\]|\\.)*"\s*$', c):
            fails.append(f"Your calls line doesn't end with the owner's words in quotes: {c[:60]}")
        for q in QUOTE.findall(c):
            if norm(q) not in said:
                fails.append(f"Your calls quotes words not in said.md: \"{q[:60]}\"")
    for s in b["sections"]:
        for r in s["rows"]:
            for t in r["traces"]:
                if not QUOTE.search(t.partition(": ")[2]):
                    fails.append(f"row {r['n']} has a trace line with no quote: {t[:60]}")
                for q in QUOTE.findall(t.partition(": ")[2]):
                    if norm(q) not in said:
                        fails.append(f"row {r['n']} quotes words not in said.md: \"{q[:60]}\"")
    return fails


def check_numbers(b):
    ns = [r["n"] for s in b["sections"] for r in s["rows"]]
    if ns != list(range(1, len(ns) + 1)):
        return [f"rows are numbered {ns}, not 1 up with no gaps"]
    return []


def check_decisions(rnd):
    p = os.path.join(rnd, "decisions.md")
    if not os.path.isfile(p):
        return ["no decisions.md"]
    dec = load("decisions", DECISIONS_PY)
    return [f"decisions.md: {x}" for x in dec.problems(dec.parse(read(p)))]


def check_writes(rnd):
    p = os.path.join(rnd, "board-writes.json")
    if not os.path.isfile(p):
        return ["no board-writes.json"]
    try:
        ops = json.loads(read(p))
        got = {o["path"]: o["data"] for o in ops if o.get("op") == "set"}
        if len(got) != len(ops):
            return ["board-writes.json holds an op that isn't {\"op\": \"set\", \"path\", \"data\"}"]
    except (ValueError, TypeError, KeyError, AttributeError):
        return ["board-writes.json isn't a JSON list of {\"op\": \"set\", \"path\", \"data\"}"]
    meta = got.get("board/meta") or {}
    link = (got.get("elements/decisions") or {}).get("text", "")
    link = link[len(board.DECISIONS_HEAD):] if link.startswith(board.DECISIONS_HEAD) else None
    try:
        want_ops, src = board.build(rnd, link, meta.get("title"))
    except board.BoardError as e:
        return [f"board-writes.json can't be checked: {e}"]
    except OSError:
        return []  # a row's file is missing: check_files has said so
    want = {o["path"]: o["data"] for o in want_ops}
    fails = []
    for path, data in want.items():
        if path not in got:
            fails.append(f"board-writes.json lacks {path}" + (f" ({src[path]})" if path in src else ""))
        elif path in src:
            if sha(got[path].get("html", "")) != sha(data["html"]):
                fails.append(f"board-writes.json: {path}'s html doesn't match {src[path]} by hash")
            elif got[path] != data:
                fails.append(f"board-writes.json: {path} isn't where or as board.md puts it")
        elif got[path] != data:
            fails.append(f"board-writes.json: {path} doesn't match board.md")
    for path in got:
        if path not in want:
            fails.append(f"board-writes.json has {path}, which board.md doesn't give")
    return fails


def check(rnd):
    p = os.path.join(rnd, "board.md")
    if not os.path.isfile(p):
        return [f"no board.md in {rnd}"]
    try:
        b = board.parse(read(p))
    except board.BoardError as e:
        return [str(e)]
    return (check_files(rnd, b) + check_quotes(rnd, b) + check_numbers(b)
            + check_decisions(rnd) + check_writes(rnd))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    fails = check(sys.argv[1].rstrip("/"))
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
