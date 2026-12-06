#!/usr/bin/env python3
"""Check the parts of a design round the next step reads.

Usage: python3 check-design.py <round folder>
  round folder: <design folder>/round-<N>/, holding system.md and the interface files.
  What people said is read from <design folder>/said.md, the markup from every
  <design folder>/round-*/markup.md.

Fails:
  - no system.md, or no `## Interface` lines in it;
  - an `## Interface` line that doesn't point at `<file>#<id>`, a file not in the round,
    or an id that file doesn't hold (an `id="..."`, or a markdown heading's anchor), or that
    doesn't end in `(proposed)` or `(approved <date>)`;
  - no `## Decisions` table with Status and From columns; a row whose Status isn't
    `proposed` or `approved`; a row whose From isn't `*` alone or `"<quote>" (<where>)`, several joined by `;`;
  - a quote in a From, or a note quoted in changes.md, that isn't in said.md or the markup.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import glob
import os
import re
import sys


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def norm(s):
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("…", "...")):
        s = s.replace(a, b)
    return " ".join(s.lower().split())


def section(text, name):
    m = re.search(r"^## %s\s*$(.*?)(?=^## |\Z)" % re.escape(name), text, re.M | re.S)
    return m.group(1) if m else None


def slug(heading):
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def holds_id(path, ident):
    text = read(path)
    if re.search(r"""\bid\s*=\s*["']%s["']""" % re.escape(ident), text):
        return True
    if path.endswith(".md"):
        return any(slug(h) == ident for h in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M))
    return False


def in_sources(q, sources):
    parts = [p.strip(" .,;:") for p in norm(q).split("...")]
    parts = [p for p in parts if p]
    return bool(parts) and all(p in sources for p in parts)


FROM = re.compile(r'"[^"]+"\s*\([^()]+\)(\s*;\s*"[^"]+"\s*\([^()]+\))*')


def check(round_dir):
    fails = []
    design = os.path.dirname(os.path.abspath(round_dir.rstrip("/")))
    said_path = os.path.join(design, "said.md")
    if not os.path.isfile(said_path):
        fails.append(f"no said.md in {design}")
    sources = norm(read(said_path) if os.path.isfile(said_path) else "")
    markup = ""
    for m in sorted(glob.glob(os.path.join(design, "round-*", "markup.md"))):
        markup += "\n" + read(m)
    sources += " " + norm(markup)

    sysmd = os.path.join(round_dir, "system.md")
    if not os.path.isfile(sysmd):
        return fails + [f"no system.md in {round_dir}"]
    text = read(sysmd)

    iface = section(text, "Interface")
    lines = [l.strip() for l in (iface or "").splitlines() if re.match(r"\s*[-*]\s", l)]
    if not lines:
        fails.append("system.md has no `## Interface` lines")
    for l in lines:
        m = re.search(r"([\w./-]+\.(?:html|md))#([\w-]+)", l)
        if not m:
            fails.append(f"Interface line points at no <file>#<id>: {l[:80]}")
            continue
        if not re.search(r"\((proposed|approved [^()]+)\)\s*$", l):
            fails.append(f"Interface line doesn't end in (proposed) or (approved <date>): {l[:80]}")
        f, ident = m.groups()
        path = os.path.join(round_dir, f)
        if not os.path.isfile(path):
            fails.append(f"Interface line names {f}, not a file in the round")
        elif not holds_id(path, ident):
            fails.append(f"Interface line names {f}#{ident}, and {f} holds no id {ident!r}")

    dec = section(text, "Decisions") or ""
    rows = [l.strip() for l in dec.splitlines() if l.strip().startswith("|")]
    hdr = [c.strip().lower() for c in rows[0].strip("|").split("|")] if rows else []
    if "status" not in hdr or "from" not in hdr:
        fails.append("system.md has no `## Decisions` table with Status and From columns")
    else:
        si, fi = hdr.index("status"), hdr.index("from")
        for r in rows[1:]:
            cells = [c.strip() for c in r.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            name = cells[0][:50]
            if len(cells) != len(hdr):
                fails.append(f"Decisions row '{name}' has {len(cells)} cells, the header {len(hdr)}")
                continue
            if cells[si] not in ("proposed", "approved"):
                fails.append(f"Decisions row '{name}': Status {cells[si]!r} isn't proposed or approved")
            frm = cells[fi].replace("“", '"').replace("”", '"')
            if frm == "*":
                continue
            if not FROM.fullmatch(frm):
                fails.append(f"Decisions row '{name}': From isn't `*` or \"<quote>\" (<where>): {frm[:60]}")
                continue
            for q in re.findall(r'"([^"]+)"', frm):
                if not in_sources(q, sources):
                    fails.append(f"Decisions row '{name}': quote not in what people said or the markup: \"{q[:60]}\"")

    ch = os.path.join(round_dir, "changes.md")
    if os.path.isfile(ch):
        for l in read(ch).splitlines():
            m = re.match(r'\s*[-*]\s+[\"“]([^\"”]+)[\"”]', l)
            if m and not in_sources(m.group(1), norm(markup)):
                fails.append(f"changes.md quotes a note not in the markup: \"{m.group(1)[:60]}\"")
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
