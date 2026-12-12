#!/usr/bin/env python3
"""Trace coverage along the appz chain: board row -> requirement -> milestone -> scenario.

Usage:
  trace.py requirements --design <board.md> --requirements <file>
  trace.py milestones   --design <board.md> --requirements <file> --milestones <file>
  trace.py scenarios    --requirements <file> --stories <folder or file>... --milestones <file> --milestone <N>
Prints one line per gap (`GAP <stage>: ...`), then `GAPS: <n>`. Exits 1 on any gap, 2 when an input can't be read.

Input formats:
- Design board (design-app's `round-<N>/board.md`): each `### <n>. <name>` row with a `Phone: screens/<stem>.html`
  line is a part at `screens/<stem>.html`. Every part is named by a `From:` line and every `From:` line names a
  part, for example ``From: screens/feed.html (8. One feed)``.
- Requirements (write-requirements' `data/requirements.md`): each requirement starts a line with its id,
  `**A1. <sentence>.**`, and its `From: <path>` lines name the board rows it comes from. A row is named when its path
  appears whole; when several rows share one path, the row's name must appear too. `## Not requirements yet` holds
  no requirement.
- Milestones (plan-milestones' `data/milestones.md`): `## Milestone N: <name>` sections, each with
  `Requirements: <ids>`, a `Flows:` block (``- `send-and-reply`: <sentence>``), a `Parts:` block (``- adds `store`:
  <what>`` or ``- changes `server`: <what>``; a part the tech design names sits in its service, ``- adds `store` in
  `server`: <what>``, and is that service's) and an optional `Arrows:` block (``- adds `cli` -> `server`: <label>``,
  or with the tech design's number or letter, ``- adds (1) `cli` -> `server`: <label>``). Each part is added once,
  and changed only by a milestone at or after the one adding it. `## Not in any milestone yet` lists ids. Every board
  row is reached by a requirement placed in a milestone. The whole app is design-system's system.md: plan-milestones'
  check-milestones.py holds each milestone's parts and arrows to it, and checks Milestone 1's `Frame:` lines.
- Stories (write-stories' folder): Markdown files named `<number>-<action>.md` with a numbered `## Scenarios` list;
  scenario 2 of story 03 is `03-2`. Each scenario ends with its requirement ids, `(A<n>, A<n>)`, or with
  `(accepted P<n>, <date>)` for a proposal the owner accepted. Other `.md` files beside them (decisions.md,
  changes.md, what came back) hold no `## Scenarios` and are not stories. A requirement no behaviour can show (a goal
  or a constraint with no action) is covered, in `scenarios`, by a line `- <id>: <why>` under `## Shown by the whole
  milestone` in any of those files (write-stories keeps it in `whole.md`) as well as by a scenario naming it.
"""
import argparse
import os
import re
import sys

ID_PAT = r"A\d+"
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "__pycache__", ".venv"}


class InputError(Exception):
    pass


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise InputError(f"cannot read {path}: {e}")


def sections(text, level=2):
    """Split into (heading, lines) by headings of this level; text before the first heading has heading ''."""
    out, head, cur = [], "", []
    mark = "#" * level + " "
    for line in text.split("\n"):
        if line.startswith(mark):
            out.append((head, cur))
            head, cur = line[len(mark):].strip(), []
        else:
            cur.append(line)
    out.append((head, cur))
    return out


def blocks(lines, names):
    """Lines under `Name:` headers (list lines that follow), by lower-case name."""
    out, cur = {}, None
    for line in lines:
        m = re.match(r"^\s*([A-Za-z][A-Za-z ]*):\s*$", line)
        if m and m.group(1).strip().lower() in names:
            cur = m.group(1).strip().lower()
            out.setdefault(cur, [])
        elif cur and re.match(r"^\s*[-*]\s+", line):
            out[cur].append(line)
        elif cur and line.strip() and not line.startswith((" ", "\t")):
            cur = None
    return out


# ---------- board ----------

BOARD_ROW = re.compile(r"^### (\d+)\. (.+?)\s*$")


def parse_board(text):
    """design-app's board.md: each `### <n>. <name>` row with `Phone: screens/<stem>.html` is a part at that path."""
    parts, cur = [], None
    for line in text.split("\n"):
        m = BOARD_ROW.match(line)
        if m:
            cur = {"n": m.group(1), "name": m.group(2)}
            continue
        if line.startswith("#"):
            cur = None
            continue
        if cur is None:
            continue
        found = re.match(r"^Phone:\s*(screens/[\w.\-]+\.html)\s*$", line)
        if found:
            path = found.group(1)
            parts.append({"name": f"{cur['n']}. {cur['name']}", "path": path, "key": path.split("/")[-1]})
            cur = None
    for p in parts:
        p["shared"] = sum(q["key"] == p["key"] for q in parts) > 1
    return parts


def has_key(text, key):
    return re.search(r"(?<![\w.\-])" + re.escape(key) + r"(?![\w/#\-])", text) is not None


def has_word(text, word):
    return re.search(r"(?<![\w\-])" + re.escape(word) + r"(?![\w\-])", text, re.I) is not None


def names_part(text, part):
    if not has_key(text, part["key"]) and not has_key(text, part["path"]):
        return False
    return not part["shared"] or has_word(text, part["name"])  # rows sharing a path differ only by name


# ---------- requirements ----------

REQ_LINE = re.compile(r"^\*\*(" + ID_PAT + r")\.")


def parse_requirements(text):
    """Return {id: [From texts]} in file order."""
    reqs, cur, skipping = {}, None, False
    for line in text.split("\n"):
        if line.startswith("#"):
            cur, skipping = None, re.match(r"^#+\s*not requirements", line, re.I) is not None
            continue
        if skipping:
            continue
        m = REQ_LINE.match(line)
        if m:
            cur = m.group(1)
            reqs.setdefault(cur, [])
            continue
        f = re.match(r"^From:\s*(.+)", line)
        if f and cur:
            reqs[cur].append(f.group(1))
    return reqs


# ---------- milestones ----------

def parse_milestones(text):
    """Return (milestones, ids under `## Not in any milestone yet`)."""
    ms, notyet = [], []
    for head, lines in sections(text):
        m = re.match(r"^Milestone\s+(\d+)\b[:.]?\s*(.*)", head)
        if m:
            b = blocks(lines, {"flows", "parts", "arrows"})
            ids = []
            for line in lines:
                r = re.match(r"^\s*Requirements:\s*(.*)", line)
                if r:
                    ids += re.findall(r"\b(" + ID_PAT + r")\b", r.group(1))
            ms.append({"n": int(m.group(1)), "name": m.group(2).strip(), "ids": ids,
                       "flows": b.get("flows", []), "parts": b.get("parts", []),
                       "arrows": b.get("arrows", []), "lines": lines})
        elif head.lower().startswith("not in any milestone"):
            for line in lines:
                found = re.search(r"\b(" + ID_PAT + r")\b", line)
                if found and re.match(r"^\s*([-*]\s+|\|)", line):
                    notyet.append(found.group(1))
    return ms, notyet


FLOW_LINE = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*:\s*(\S.*)$")
# a part, with the service it sits in when the tech design gives one: ``- adds `store` in `server`: <what>``
PART_LINE = re.compile(r"^\s*[-*]\s+(adds|changes)\s+`([^`]+)`(?:\s+in\s+`([^`]+)`)?\s*:\s*(\S.*)$")
# an arrow, with the tech design's number or letter when it gives one: ``- adds (1) `cli` -> `server`: <label>``
ARROW_LINE = re.compile(r"^\s*[-*]\s+(adds|changes)\s+(?:\(([0-9a-z]+)\)\s+)?`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:\s*"
                        r"(\S.*)$")


# ---------- stories ----------

def story_files(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for d, dirs, fs in os.walk(p):
                dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
                files += [os.path.join(d, f) for f in sorted(fs) if f.endswith(".md")]
        elif os.path.isfile(p):
            files.append(p)
        else:
            raise InputError(f"cannot read {p}: no such file or folder")
    return files


def parse_stories(paths, gap):
    """Return {(story, scenario): (label, text)}."""
    scen, seen = {}, {}
    for f in story_files(paths):
        text = read(f)
        if not re.search(r"^## Scenarios\s*$", text, re.M):
            continue
        m = re.match(r"^(\d+)-", os.path.basename(f))
        if not m:
            gap(f"story {f} has no number at the start of its file name (`03-<action>.md`), so its scenarios can't be traced")
            continue
        sn = int(m.group(1))
        if sn in seen:
            gap(f"stories {seen[sn]} and {f} share the number {m.group(1)}")
            continue
        seen[sn] = f
        cur = None
        for head, lines in sections(text):
            if head != "Scenarios":
                continue
            for line in lines:
                n = re.match(r"^\s*(\d+)\.\s+(.*)", line)
                if n:
                    cur = (sn, int(n.group(1)))
                    scen[cur] = (f"{m.group(1)}-{n.group(1)}", n.group(2))
                elif cur and line.strip():
                    label, t = scen[cur]
                    scen[cur] = (label, t + " " + line.strip())
    return scen


WHOLE_HEAD = "Shown by the whole milestone"
WHOLE_LINE = re.compile(r"^\s*[-*]\s+(" + ID_PAT + r")\s*:\s*(\S.*)$")


def parse_whole(paths):
    """{id: reason} for each line `- <id>: <why>` under a `## Shown by the whole milestone` heading of any .md file in
    the stories: a requirement no behaviour can show, covered by that list instead of a scenario. A line with no reason
    is no coverage."""
    out = {}
    for f in story_files(paths):
        for head, lines in sections(read(f)):
            if head == WHOLE_HEAD:
                for line in lines:
                    m = WHOLE_LINE.match(line)
                    if m:
                        out.setdefault(m.group(1), m.group(2).strip())
    return out


# ---------- stages ----------

def stage_requirements(board_text, req_text, gap):
    """Every board row is named by a From: line; every From: line names a board row."""
    parts = parse_board(board_text)
    if not parts:
        gap("requirements", "the board has no `### <n>. <name>` row with a `Phone: screens/<stem>.html` line")
        return
    reqs = parse_requirements(req_text)
    if not reqs:
        gap("requirements", "the requirements hold no line that starts with an id")
    froms = [f for fs in reqs.values() for f in fs]
    for p in parts:
        if not any(names_part(f, p) for f in froms):
            gap("requirements", f"board row {p['name']} (`{p['path']}`) is named by no requirement's From: line")
    for i, fs in reqs.items():
        for f in fs:
            if not any(names_part(f, p) for p in parts):
                gap("requirements", f"{i}: `From: {f.strip()}` names no board row")


def stage_milestones(board_text, req_text, ms_text, gap):
    parts = parse_board(board_text)
    reqs = parse_requirements(req_text)
    ms, notyet = parse_milestones(ms_text)
    g = lambda msg: gap("milestones", msg)
    if not ms:
        g("the milestones file has no `## Milestone N: <name>` section")
        return
    numbers = [m["n"] for m in ms]
    if numbers != list(range(1, len(ms) + 1)):
        g(f"milestones are numbered {numbers}, not 1 to {len(ms)} in order")
    place = {}
    for m in ms:
        for i in m["ids"]:
            place.setdefault(i, []).append(f"Milestone {m['n']}")
    for i in notyet:
        place.setdefault(i, []).append("Not in any milestone yet")
    for i in reqs:
        if i not in place:
            g(f"requirement {i} is in no milestone and not under Not in any milestone yet")
        elif len(place[i]) > 1:
            g(f"requirement {i} is placed {len(place[i])} times: {', '.join(place[i])}")
    for i in place:
        if reqs and i not in reqs:
            g(f"{i} is in {', '.join(place[i])} but is not a requirement id")
    placed = {i for m in ms for i in m["ids"]}
    for p in parts:  # an approved board row is built: only a requirement placed in a milestone reaches it
        if not any(i in placed for i, fs in reqs.items() if any(names_part(f, p) for f in fs)):
            g(f"board row {p['name']} (`{p['path']}`) is reached by no requirement placed in a milestone")
    flow_names, added = {}, {}
    for m in sorted(ms, key=lambda x: x["n"]):
        if not m["flows"]:
            g(f"Milestone {m['n']} has no `Flows:` lines: name each flow it makes work")
        for l in m["flows"]:
            f = FLOW_LINE.match(l)
            if not f:
                g(f"Milestone {m['n']}: flow line not in the form - `name`: <sentence>: {l.strip()[:100]}")
            elif f.group(1) in flow_names:
                g(f"flow `{f.group(1)}` is named in Milestone {flow_names[f.group(1)]} and Milestone {m['n']}")
            else:
                flow_names[f.group(1)] = m["n"]
        if not m["parts"]:
            g(f"Milestone {m['n']} has no `Parts:` lines: name each part it adds or changes")
        for l in m["parts"]:
            p = PART_LINE.match(l)
            if not p:
                g(f"Milestone {m['n']}: part line not in the form - adds `part`: <what> (or changes): {l.strip()[:100]}")
                continue
            key = p.group(2) if not p.group(3) else f"{p.group(2)}` in `{p.group(3)}"  # a part is its service's
            if p.group(1) == "adds":
                if key in added:
                    g(f"part `{key}` is added in Milestone {added[key]} and again in Milestone {m['n']}")
                else:
                    added[key] = m["n"]
            elif key not in added:
                g(f"Milestone {m['n']} changes `{key}`, which no milestone up to it adds")
        for l in m["arrows"]:
            if not ARROW_LINE.match(l):
                g(f"Milestone {m['n']}: arrow line not in the form - adds `a` -> `b`: <what crosses>: {l.strip()[:100]}")


def stage_scenarios(req_text, story_paths, ms_text, milestone, gap):
    """Every id of the milestone is named by a scenario or listed under `## Shown by the whole milestone`. The ids
    come from the milestones file; req_text is read by the command line, not traced."""
    g = lambda msg: gap("scenarios", msg)
    ms, _ = parse_milestones(ms_text)
    chosen = [m for m in ms if m["n"] == milestone]
    if not chosen:
        g(f"the milestones file has no Milestone {milestone}")
    ids = [i for m in chosen for i in m["ids"]]
    scen = parse_stories(story_paths, g)
    if not scen:
        g("the stories hold no numbered scenario")
    whole = parse_whole(story_paths)
    for i in dict.fromkeys(ids):
        if i in whole:
            continue
        if not any(re.search(r"(?<![\w\-])" + re.escape(i) + r"(?![\w\-])", t) for _, t in scen.values()):
            g(f"requirement {i} is named by no scenario nor by the `## {WHOLE_HEAD}` list")
    return scen


def main(argv):
    ap = argparse.ArgumentParser(prog="trace.py", description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["requirements", "milestones", "scenarios"])
    ap.add_argument("--design")
    ap.add_argument("--requirements")
    ap.add_argument("--milestones")
    ap.add_argument("--milestone", type=int)
    ap.add_argument("--stories", nargs="+")
    a = ap.parse_args(argv)
    need = {"requirements": ["design", "requirements"], "milestones": ["design", "requirements", "milestones"],
            "scenarios": ["requirements", "stories", "milestones", "milestone"]}[a.stage]
    missing = [n for n in need if getattr(a, n) is None]
    if missing:
        print(f"ERROR: {a.stage} needs --" + ", --".join(missing))
        print(__doc__)
        return 2
    gaps = []

    def gap(stage, msg):
        gaps.append(msg)
        print(f"GAP {stage}: {msg}")

    try:
        design = read(a.design) if a.design else None
        req = read(a.requirements)
        ms = read(a.milestones) if a.milestones else None
        if a.stage == "requirements":
            stage_requirements(design, req, gap)
        elif a.stage == "milestones":
            stage_milestones(design, req, ms, gap)
        else:
            stage_scenarios(req, a.stories, ms, a.milestone, gap)
    except InputError as e:
        print(f"ERROR: {e}")
        return 2
    print(f"GAPS: {len(gaps)}")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
