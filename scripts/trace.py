#!/usr/bin/env python3
"""Trace coverage along the appz chain: design part -> requirement -> milestone -> scenario -> test.

Usage:
  trace.py requirements --design <board.md or index> --requirements <file>
  trace.py milestones   --design <board.md or index> --requirements <file> --milestones <file>
  trace.py scenarios    --requirements <file> --stories <folder or file>... [--milestones <file> --milestone <N>]
  trace.py tests        --map <milestone design>... --stories <folder or file>... [--repo <dir>] [--results <file>]
  trace.py full         --design <board.md or index> --requirements <file> --milestones <file>
                        --stories <folder or file>... --map <milestone design>... --repo <dir> [--results <file>]
Prints one line per gap (`GAP <stage>: ...`), then `GAPS: <n>`. Exits 1 on any gap, 2 when an input can't be read.

Input formats:
- Design board (design-app's `round-<N>/board.md`, `# Board: <app>`): each `### <n>. <name>` row with a
  `Phone: screens/<stem>.html` line is a design part at `screens/<stem>.html`. A row with no `Phone:` line (an
  older round's System row, `Diagram: system.svg`, from before how the app runs moved to design-system) is not a
  part: no requirement is built from it. Every part is named by a `From:` line
  and every `From:` line names a part, for example ``From: screens/feed.html (8. One feed)``. A board has no
  Look-only.
- Design index (the older form): a `## Interface` section, one part per list line or table row: its name and its path or link,
  for example ``- Shelf: `screens.html#shelf` `` or ``- Add: `round-1/add.md` ``. A route (`/loans`) or a link
  counts as a path. A `## Look-only` section, in the design index or the requirements file, lists parts no
  requirement builds because they are look only, one per line, each with its path.
- Requirements: each requirement starts a line with its id, as `**A1. <sentence>.**` (or `- R1: <sentence>`).
  `From: <path>` lines under it name the design parts it comes from. A part is named when its path appears whole;
  when several parts share one path, the part's name must appear too.
- Milestones: `## Milestone N: <name>` sections, each with `Requirements: <ids>`, a `Flows:` block
  (``- `send-and-reply`: <sentence>``), a `Parts:` block (``- adds `store`: <what>`` or ``- changes `server`: <what>``;
  a part the tech design names sits in its service, ``- adds `store` in `server`: <what>``, and is that service's)
  and an optional `Arrows:` block (``- adds `cli` -> `server`: <label>``, or with the tech design's number or letter,
  ``- adds (1) `cli` -> `server`: <label>``). Each part is added once, and changed only by a milestone at or after
  the one adding it. On the older design index `## The whole app` has `Parts:`, `Arrows:` and `Outside edges:`
  blocks in the same forms without adds/changes, and is required; on a board it isn't read or required: the whole
  app is design-system's system.md, which plan-milestones' check-milestones.py holds each milestone's parts and
  arrows to. Milestone 1's `Frame:` lines are
  the app's own: none is required here (plan-milestones' check-milestones.py checks their form, each naming the ids
  it serves). `## Not in any milestone yet` lists ids. On a board, every row is reached by a requirement placed in a
  milestone, and no `## Cross-cutting` table is read or required (owner, December 7th, 2026: "remove it";
  check-milestones.py fails one). On the older design index, a flow naming the part, or every requirement that
  builds it waiting under Not in any milestone yet, also reaches it, and `## Cross-cutting` is still a required
  table: concern | owner (`Milestone N`, a milestone that exists) | how; one row per concern the app has, no fixed
  list and no `N/A` row. Older milestones files (a fixed Frame, `N/A` rows, a Cross-cutting table) still read for
  `scenarios --milestones`.
- Stories: Markdown files named `<number>-<action>.md` with a numbered `## Scenarios` list; scenario 2 of story 03
  is `03-2`. Each scenario line names its requirement ids (write-stories ends each with `(A<n>, A<n>)`, or with
  `(accepted P<n>, <date>)` for a proposal the owner accepted). Other `.md` files beside them (decisions.md,
  changes.md, what came back) hold no `## Scenarios` and are not stories. A requirement no behaviour can show (a goal
  or a constraint with no action) is covered, in `scenarios`, by a line `- <id>: <why>` under `## Shown by the whole
  milestone` in any of those files (write-stories keeps it in `whole.md`) as well as by a scenario naming it.
- Milestone design (the map): a `## Scenario → test` section, one line per scenario:
  ``- `03-2` behavior `03-2` `` (kind `unit`, `behavior`, `e2e` or `chaos`; the last field is the test's name in the
  repo: a behavior test is a Gherkin scenario in a `.feature` file named by its scenario id, `03-2`, a unit, e2e or
  chaos test the name of its Go function or spec).
- Repo: test files are those whose path has `test`, `tests`, `spec`, `e2e`, `flow(s)` or `feature(s)` as a word. A
  mapped test is there when its name is a whole word in one, or a test file is named after it; that file carries the
  scenario id.
- Results: `go test -json` or `go test -v` output, or one passing test name per line (`PASS <name>` counts too).
"""
import argparse
import json
import os
import re
import sys

ID_PAT = r"[A-Z][A-Z0-9]*-\d+|[A-Z]{1,3}\d+"
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "__pycache__", ".venv"}
TEST_PATH = re.compile(r"(^|[/_.\-])(tests?|spec|specs|e2e|flows?|features?)([/_.\-]|$)", re.I)
TEST_KINDS = ("unit", "behavior", "e2e", "chaos")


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


# ---------- design index ----------

PATHLIKE = re.compile(r"^(https?://\S+|[\w.\-{}/~]*(/|#|\.[A-Za-z]{1,5}\b)[\w.\-{}/#~]*)$")


def part_key(path):
    if path.startswith("http") or path.startswith("/"):
        return path
    return path.rstrip("/").split("/")[-1]


def parse_part_line(line):
    text = line.strip()
    if text.startswith("|"):
        cells = [c.strip().strip("`").strip() for c in text.strip("|").split("|")]
        if not cells or set("".join(cells)) <= set("-: "):
            return None
        path = next((c for c in cells if PATHLIKE.match(c)), None)
        name = next((c for c in cells if c and not PATHLIKE.match(c)), "")
    else:
        text = re.sub(r"^[-*]\s+", "", text)
        ticks = [t for t in re.findall(r"`([^`]+)`", text) if PATHLIKE.match(t.strip())]
        if ticks:
            path = ticks[-1].strip()
        else:
            path = next((t.strip(".,;()") for t in text.split() if PATHLIKE.match(t.strip(".,;()"))), None)
        if not path:
            return None
        rest = text.replace(f"`{path}`", " ").replace(path, " ")
        chunks = [c.strip(" -*`") for c in rest.split(":")]
        name = next((c for c in chunks if c), "")
        name = re.split(r"[.;(]", name)[0].strip()[:40]  # a description after the path: keep its first words
    if not path:
        return None
    stem = re.split(r"[#]", path)[-1] if "#" in path else re.sub(r"\.[A-Za-z]{1,5}$", "", path.rstrip("/").split("/")[-1])
    names = {n for n in (name, stem) if n and len(n) >= 3}
    return {"name": name or stem, "path": path, "key": part_key(path), "names": names}


BOARD_ROW = re.compile(r"^### (\d+)\. (.+?)\s*$")


def is_board(text):
    return re.search(r"^# Board:", text, re.M) is not None or re.search(r"^Phone: screens/", text, re.M) is not None


def parse_board(text):
    """design-app's board.md: each `### <n>. <name>` row with `Phone: screens/<stem>.html` is a part at that path.
    A row with no `Phone:` line (an older round's System row) is no part: no requirement is built from it."""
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
            stem = re.sub(r"\.[A-Za-z]{1,5}$", "", path.split("/")[-1])
            parts.append({"name": f"{cur['n']}. {cur['name']}", "path": path, "key": part_key(path),
                          "names": {n for n in (cur["name"], stem) if len(n) >= 3}})
            cur = None
    for p in parts:
        p["shared"] = sum(q["key"] == p["key"] for q in parts) > 1
    return parts


def parse_design(text):
    if is_board(text):
        parts = parse_board(text)
        return bool(parts), parts
    parts = []
    found = False
    for head, lines in sections(text):
        if head.lower().startswith("interface"):
            found = True
            for line in lines:
                if re.match(r"^\s*([-*]\s+|\|)", line):
                    p = parse_part_line(line)
                    if p:
                        parts.append(p)
    keys = {}
    for p in parts:
        keys[p["key"]] = keys.get(p["key"], 0) + 1
    for p in parts:
        p["shared"] = keys[p["key"]] > 1
    return found, parts


def look_only_lines(*texts):
    out = []
    for text in texts:
        cur = False
        for line in text.split("\n"):
            m = re.match(r"^(#+)\s+(.*)", line)
            if m:
                cur = "look-only" in m.group(2).lower() or "look only" in m.group(2).lower()
            elif cur and line.strip():
                out.append(line)
    return out


def has_key(text, key):
    before = r"(?<![\w.\-/])" if key.startswith("/") or key.startswith("http") else r"(?<![\w.\-])"
    return re.search(before + re.escape(key) + r"(?![\w/#\-])", text) is not None


def has_word(text, word):
    return re.search(r"(?<![\w\-])" + re.escape(word) + r"(?![\w\-])", text, re.I) is not None


def names_part(text, part):
    if not has_key(text, part["key"]) and not has_key(text, part["path"]):
        return False
    return not part["shared"] or has_word(text, part["name"])  # parts sharing a path differ only by name


def mentions_part(text, part):
    return has_key(text, part["key"]) or any(has_word(text, n) for n in part["names"])


# ---------- requirements ----------

def parse_requirements(text):
    """Return {id: [From texts]} in file order."""
    bold = re.compile(r"^\s*(?:[-*]\s+)?\*\*(" + ID_PAT + r")[.:)]")
    plain = re.compile(r"^\s*(?:[-*]\s+)?(" + ID_PAT + r")(?:\s*\*)?(?:[:.]|\s|$)")
    use = bold if any(bold.match(l) for l in text.split("\n")) else plain
    skip = re.compile(r"^#+\s*(not requirements|reasons?\b|why\b|defaults? taken|lines added|added by ai|"
                      r"look.only|questions?\b)", re.I)
    reqs, cur, skipping = {}, None, False
    for line in text.split("\n"):
        if line.startswith("#"):
            cur, skipping = None, bool(skip.match(line))
            continue
        if skipping:
            continue
        m = use.match(line)
        if m:
            cur = m.group(1)
            if cur in reqs:
                cur = None  # a later mention (a reason list) is not a second requirement
            else:
                reqs[cur] = []
            continue
        f = re.match(r"^\s*(?:[-*]\s+)?From:\s*(.+)", line)
        if f and cur:
            reqs[cur].append(f.group(1))
    return reqs


# ---------- milestones ----------

def parse_milestones(text):
    ms, notyet, whole, cross = [], [], None, None
    for head, lines in sections(text):
        m = re.match(r"^Milestone\s+(\d+)\b[:.]?\s*(.*)", head)
        if m:
            b = blocks(lines, {"flows", "parts", "arrows", "frame"})
            ids = []
            for line in lines:
                r = re.match(r"^\s*Requirements:\s*(.*)", line)
                if r:
                    ids += re.findall(r"\b(" + ID_PAT + r")\b", r.group(1))
            ms.append({"n": int(m.group(1)), "name": m.group(2).strip(), "ids": ids,
                       "flows": b.get("flows", []), "parts": b.get("parts", []),
                       "arrows": b.get("arrows", []), "frame": b.get("frame"), "lines": lines})
        elif head.lower().startswith("not in any milestone"):
            for line in lines:
                found = re.search(r"\b(" + ID_PAT + r")\b", line)
                if found and re.match(r"^\s*([-*]\s+|\|)", line):
                    notyet.append(found.group(1))
        elif head.lower().startswith("the whole app"):
            whole = blocks(lines, {"parts", "arrows", "outside edges"})
        elif head.lower().startswith("cross-cutting"):
            cross = [l for l in lines if l.strip().startswith("|")]
    return ms, notyet, whole, cross


FLOW_LINE = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*:\s*(\S.*)$")
# a part, with the service it sits in when the tech design gives one: ``- adds `store` in `server`: <what>``
PART_LINE = re.compile(r"^\s*[-*]\s+(adds|changes)\s+`([^`]+)`(?:\s+in\s+`([^`]+)`)?\s*:\s*(\S.*)$")
# an arrow, with the tech design's number or letter when it gives one: ``- adds (1) `cli` -> `server`: <label>``
ARROW_LINE = re.compile(r"^\s*[-*]\s+(adds|changes)\s+(?:\(([0-9a-z]+)\)\s+)?`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:\s*"
                        r"(\S.*)$")
WHOLE_PART = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*:\s*(\S.*)$")
WHOLE_ARROW = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:\s*(\S.*)$")


# ---------- stories and map ----------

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
                if line.strip().startswith("Defaults taken"):
                    break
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


MAP_LINE = re.compile(r"^\s*[-*]\s+`(\d+)-(\d+)`\s+(\S+)\s+`([^`]+)`")


def parse_map(path, gap):
    rows, found = [], False
    for head, lines in sections(read(path)):
        if re.match(r"^scenario\s*(→|->)\s*test", head, re.I):
            found = True
            for line in lines:
                if not re.match(r"^\s*[-*]\s+", line):
                    continue
                m = MAP_LINE.match(line)
                if not m:
                    gap(f"{path}: map line not in the form - `03-2` part `TestName`: {line.strip()[:100]}")
                    continue
                kind = m.group(3)
                if kind not in TEST_KINDS:
                    gap(f"{path}: `{m.group(1)}-{m.group(2)}` has kind `{kind}`, not unit, behavior, e2e or chaos")
                rows.append({"key": (int(m.group(1)), int(m.group(2))), "label": f"{m.group(1)}-{m.group(2)}",
                             "kind": kind, "test": m.group(4).strip(), "file": path})
    if not found:
        gap(f"{path} has no `## Scenario → test` section")
    return rows


def test_files(repo):
    out = []
    for d, dirs, fs in os.walk(repo):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(fs):
            full = os.path.join(d, f)
            rel = os.path.relpath(full, repo)
            if TEST_PATH.search(rel.replace(os.sep, "/")):
                try:
                    with open(full, encoding="utf-8") as fh:
                        out.append((rel, fh.read()))
                except (OSError, UnicodeDecodeError):
                    pass
    return out


def parse_results(text):
    passed = set()
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("{"):
            try:
                ev = json.loads(s)
            except ValueError:
                continue
            if ev.get("Action") == "pass" and ev.get("Test"):
                passed.add(ev["Test"])
            continue
        m = re.match(r"^---\s+PASS:\s+(\S+)", s) or re.match(r"^(?:PASS|ok|pass)\s+(\S+)$", s)
        if m:
            passed.add(m.group(1))
        elif re.match(r"^\S+$", s) and s not in ("PASS", "FAIL", "ok"):
            passed.add(s)
    return passed


# ---------- stages ----------

def stage_requirements(design_text, req_text, gap):
    found, parts = parse_design(design_text)
    board = is_board(design_text)
    if not found or not parts:
        gap("requirements", "the board has no `### <n>. <name>` row with a `Phone: screens/<stem>.html` line" if board
            else "the design index has no `## Interface` section listing its parts, each with its path")
        return parts
    reqs = parse_requirements(req_text)
    if not reqs:
        gap("requirements", "the requirements hold no line that starts with an id")
    froms = [f for fs in reqs.values() for f in fs]
    if board:  # every screen row is named by a From: line; every From: line names a screen row
        for p in parts:
            if not any(names_part(f, p) for f in froms):
                gap("requirements", f"board row {p['name']} (`{p['path']}`) is named by no requirement's From: line")
        for i, fs in reqs.items():
            for f in fs:
                if not any(names_part(f, p) for p in parts):
                    gap("requirements", f"{i}: `From: {f.strip()}` names no board row")
        return parts
    looks = look_only_lines(design_text, req_text)
    for p in parts:
        if not any(names_part(f, p) for f in froms) and not any(names_part(l, p) for l in looks):
            gap("requirements", f"design part {p['name']} (`{p['path']}`) is named by no requirement's From: line and is not under Look-only")
    return parts


def stage_milestones(design_text, req_text, ms_text, gap):
    _, parts = parse_design(design_text)
    board = is_board(design_text)
    reqs = parse_requirements(req_text)
    ms, notyet, whole, cross = parse_milestones(ms_text)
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
    deferred = set(notyet)
    for p in parts:
        by_req = [i for i, fs in reqs.items() if any(names_part(f, p) for f in fs)]
        if any(i in placed for i in by_req):
            continue
        if board:  # an approved board row is built: only a requirement placed in a milestone reaches it
            g(f"board row {p['name']} (`{p['path']}`) is reached by no requirement placed in a milestone")
            continue
        if any(mentions_part(FLOW_LINE.match(l).group(2), p) for m in ms for l in m["flows"] if FLOW_LINE.match(l)):
            continue
        if by_req and all(i in deferred for i in by_req):
            continue  # every requirement that builds it waits under Not in any milestone yet
        g(f"design part {p['name']} (`{p['path']}`) is reached by no milestone's flow or requirement")
    flow_names = {}
    added, arrows_added = {}, set()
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
            a = ARROW_LINE.match(l)
            if not a:
                g(f"Milestone {m['n']}: arrow line not in the form - adds `a` -> `b`: <what crosses>: {l.strip()[:100]}")
            elif a.group(1) == "adds":
                arrows_added.add((a.group(3), a.group(4)))
    if board:
        pass  # on a board the whole app is the tech design's (design-system's system.md): plan-milestones'
        # check-milestones.py holds each milestone's parts and arrows to it, and fails a `## The whole app` left in
    elif whole is None:
        g("no `## The whole app` section with its parts, arrows and outside edges")
    else:
        wparts, edges = set(), set()
        for l in whole.get("parts", []):
            w = WHOLE_PART.match(l)
            if w:
                wparts.add(w.group(1))
            else:
                g(f"The whole app: part line not in the form - `part`: <what>: {l.strip()[:100]}")
        for l in whole.get("outside edges", []):
            w = WHOLE_PART.match(l)
            if w:
                edges.add(w.group(1))
            else:
                g(f"The whole app: outside edge line not in the form - `name`: <what>: {l.strip()[:100]}")
        if not wparts:
            g("The whole app has no `Parts:` lines")
        for p in sorted(wparts - set(added)):
            g(f"whole-app part `{p}` is added by no milestone")
        for p in sorted(set(added) - wparts):
            g(f"Milestone {added[p]} adds `{p}`, which is not a part of the whole app")
        warrows = set()
        for l in whole.get("arrows", []):
            w = WHOLE_ARROW.match(l)
            if not w:
                g(f"The whole app: arrow line not in the form - `a` -> `b`: <label>: {l.strip()[:100]}")
                continue
            warrows.add((w.group(1), w.group(2)))
            for end in (w.group(1), w.group(2)):
                if end not in wparts and end not in edges:
                    g(f"whole-app arrow `{w.group(1)}` -> `{w.group(2)}` ends at `{end}`, which is no part or outside edge")
        for a in sorted(warrows - arrows_added):
            g(f"whole-app arrow `{a[0]}` -> `{a[1]}` is added by no milestone")
        for a in sorted(arrows_added - warrows):
            g(f"a milestone adds arrow `{a[0]}` -> `{a[1]}`, which is not in the whole app")
    if board:
        return  # an approved board's plan has no Cross-cutting table: check-milestones.py fails one
    if cross is None:
        g("no `## Cross-cutting` table")
    else:
        rows = []
        for l in cross:
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if not cells or set("".join(cells)) <= set("-: ") or cells[0].lower() in ("concern", "what"):
                continue
            rows.append(cells)
        if not rows:
            g("`## Cross-cutting` has no row: one per concern the app has, each owned by a milestone")
        for c in rows:  # no fixed list: each row there is owned by a milestone that exists, and none is N/A
            k = c[0].strip("`*")
            owner = c[1].strip("`* ") if len(c) > 1 else ""
            o = re.match(r"^Milestone\s+(\d+)$", owner)
            if o and int(o.group(1)) in numbers:
                continue
            if owner.upper().strip(".") in ("N/A", "NA", "NONE", "-", ""):
                g(f"Cross-cutting `{k}` is owned by `{owner or 'no one'}`: a concern the app doesn't have is no row")
                continue
            g(f"Cross-cutting `{k}` is owned by `{owner}`: give a milestone that exists")


def stage_scenarios(req_text, story_paths, ms_text, milestone, gap):
    g = lambda msg: gap("scenarios", msg)
    reqs = parse_requirements(req_text)
    ids = list(reqs)
    if ms_text is not None:
        ms, _, _, _ = parse_milestones(ms_text)
        chosen = [m for m in ms if milestone is None or m["n"] == milestone]
        if milestone is not None and not chosen:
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


def stage_tests(map_paths, story_paths, repo, results, gap, scen=None):
    g = lambda msg: gap("tests", msg)
    if scen is None:
        scen = parse_stories(story_paths, g)
    rows = []
    for p in map_paths:
        rows += parse_map(p, g)
    by_key = {}
    for r in rows:
        by_key.setdefault(r["key"], []).append(r)
    for k in sorted(scen):
        label = scen[k][0]
        n = len(by_key.get(k, []))
        if n == 0:
            g(f"scenario {label} has no test in the Scenario → test map")
        elif n > 1:
            g(f"scenario {label} has {n} tests in the map: " + ", ".join(f"`{r['test']}`" for r in by_key[k]))
    for k in sorted(by_key):
        if k not in scen:
            g(f"the map names scenario {by_key[k][0]['label']}, which no story holds")
    files = test_files(repo) if repo else None
    passed = parse_results(read(results)) if results else None
    for r in rows:
        if files is not None:
            word = re.compile(r"(?<![\w\-])" + re.escape(r["test"]) + r"(?![\w\-])")
            hits = [(rel, t) for rel, t in files
                    if word.search(t) or os.path.splitext(os.path.basename(rel))[0] == r["test"]]
            if not hits:
                g(f"mapped test `{r['test']}` for {r['label']} is not in the repo's test files")
            else:
                sid = re.compile(r"(?<![\w\-])0*" + str(r["key"][0]) + "-" + str(r["key"][1]) + r"(?![\w])")
                if not any(sid.search(t) for _, t in hits):
                    g(f"test `{r['test']}` is in {hits[0][0]} but no file holding it carries its scenario id {r['label']}")
        if passed is not None:
            if not any(p == r["test"] or p.endswith("/" + r["test"]) for p in passed):
                g(f"mapped test `{r['test']}` for {r['label']} did not pass in {results}")


def main(argv):
    ap = argparse.ArgumentParser(prog="trace.py", description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["requirements", "milestones", "scenarios", "tests", "full"])
    ap.add_argument("--design")
    ap.add_argument("--requirements")
    ap.add_argument("--milestones")
    ap.add_argument("--milestone", type=int)
    ap.add_argument("--stories", nargs="+")
    ap.add_argument("--map", nargs="+")
    ap.add_argument("--repo")
    ap.add_argument("--results")
    a = ap.parse_args(argv)
    need = {"requirements": ["design", "requirements"], "milestones": ["design", "requirements", "milestones"],
            "scenarios": ["requirements", "stories"], "tests": ["map", "stories"],
            "full": ["design", "requirements", "milestones", "stories", "map", "repo"]}[a.stage]
    missing = [n for n in need if not getattr(a, n)]
    if a.stage == "scenarios" and a.milestone is not None and not a.milestones:
        missing.append("milestones (with --milestone)")
    if missing:
        print(f"ERROR: {a.stage} needs --" + ", --".join(missing))
        print(__doc__)
        return 2
    gaps = []

    def gap(stage, msg):
        gaps.append(msg)
        print(f"GAP {stage}: {msg}")

    try:
        if a.repo and not os.path.isdir(a.repo):
            raise InputError(f"cannot read {a.repo}: not a folder")
        design = read(a.design) if a.design else None
        req = read(a.requirements) if a.requirements else None
        ms = read(a.milestones) if a.milestones else None
        if a.stage in ("requirements", "full"):
            stage_requirements(design, req, gap)
        if a.stage in ("milestones", "full"):
            stage_milestones(design, req, ms, gap)
        scen = None
        if a.stage in ("scenarios", "full"):
            scen = stage_scenarios(req, a.stories, ms, a.milestone, gap)
        if a.stage in ("tests", "full"):
            stage_tests(a.map, a.stories, a.repo, a.results, gap, scen=None if a.stage == "tests" else scen)
    except InputError as e:
        print(f"ERROR: {e}")
        return 2
    print(f"GAPS: {len(gaps)}")
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
