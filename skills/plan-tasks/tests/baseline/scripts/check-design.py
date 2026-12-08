"""Check a milestone design's form by command.

Usage: python3 check-design.py <milestone design> <requirements file>
  The design's sections, by their headings: ## Diagram, ## Parts, ## Arrows, ## Flows, ## Scenario → test, ## Tasks.
  Requirement ids are read from the requirements file's lines "**A7. ...**" or "- A7: ..." (ids such as A7 or REQ-7).
It fails:
  - more than 800 words, counting all but the diagram's block and the ## Scenario → test lines;
  - not exactly one ```mermaid block, or one outside ## Diagram; a diagram arrow with no label;
  - a ## Parts item not "- adds|changes `<part>`. Interface: <at least one `name`>. Rules: <text>";
  - a ## Arrows item not "- adds|changes `<from>` → `<to>`. Call: <text>. Data: <text>. Errors: <text>";
  - a ## Scenario → test line not "- `<story>-<scenario>` part|attach|flow `<test>`", or a scenario given twice;
  - a flow test in the map that is not a flow or a flow's variant under ## Flows;
  - a heading named for chaos, perf or load; a chaos or perf line under ## Flows that is not a variant indented
    under a flow; a variant naming no requirement id, or one not in the requirements file; a perf variant whose
    numbers are not in its requirement's text;
  - a ## Tasks item not "- `<T>` frame|part `<part>`|attach `<from>` → `<to>`: ... Tests: `...`. About <n> lines.
    After: ..."; a part or arrow a task names that is not under ## Parts or ## Arrows; an estimate over 300;
  - a test in the map that no task lists, or that more than one lists; a part or attach test listed by a task of
    another kind; a flow test listed by a task that is not the frame; no frame task when the milestone adds a part
    or an arrow, or has a flow test.
Prints each failing item, then "FAILS: <n>"; exits 1 when n > 0."""
import re
import sys

if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(2)
design, reqs = sys.argv[1], sys.argv[2]
text = open(design, encoding="utf-8").read().splitlines()
ID = r"[A-Z][A-Z0-9]*-\d+|[A-Z]{1,3}\d+"  # the same ids trace.py reads
req_text = {}
for line in open(reqs, encoding="utf-8"):
    m = re.match(rf"\s*(?:[-*]\s+)?\*\*({ID})\.\s*(.*)", line) or re.match(rf"\s*[-*]\s+({ID}):\s*(.*)", line)
    if m:
        req_text[m.group(1)] = m.group(2)

fails = []


def fail(msg):
    fails.append(msg)
    print("FAIL " + msg)


# Sections, and where the diagram's block sits.
sections, sec, fence, blocks = {}, None, False, []
words = 0
for n, line in enumerate(text, 1):
    if line.strip().startswith("```"):
        if not fence:
            blocks.append((n, line.strip()[3:].strip(), sec))
        fence = not fence
        if sec != "## Diagram":
            words += len(line.split())
        continue
    if fence:
        if sec == "## Diagram":
            sections.setdefault("diagram", []).append((n, line))
        else:
            words += len(line.split())
        continue
    if line.startswith("## "):
        sec = line.strip()
        sections.setdefault(sec, [])
        words += len(line.split())
        continue
    if sec:
        sections[sec].append((n, line))
    if sec != "## Scenario → test":
        words += len(re.sub(r"[`*#|>-]", " ", line).split())

print(f"words: {words} (the diagram and the scenario map left out)")
if words > 800:
    fail(f"the design is {words} words; the most is 800, the diagram and the scenario map left out")

for need in ("## Diagram", "## Parts", "## Arrows", "## Flows", "## Scenario → test", "## Tasks"):
    if need not in sections:
        fail(f"no {need} section")

mermaid = [b for b in blocks if b[1] == "mermaid"]
if len(mermaid) != 1:
    fail(f"{len(mermaid)} mermaid blocks; the design has exactly one diagram")
for n, lang, s in mermaid:
    if s != "## Diagram":
        fail(f"line {n}: the diagram sits under {s}, not ## Diagram")

EDGE = re.compile(r"(<?[-.=]{2,}[->ox]?)")
for n, line in sections.get("diagram", []):
    t = line.strip()
    if not t or t.startswith(("%%", "flowchart", "graph", "subgraph", "end", "classDef", "class ", "style ", "direction")):
        continue
    if not re.search(r"--|==|-\.", t):
        continue
    labelled = re.search(r"(--|==|-\.)[^|]*\|[^|]+\|", t) or re.search(r"(--|==|-\.)\s*[^->=.|\s][^>]*?(-->|==>|\.->|---)", t)
    if not labelled:
        fail(f"line {n}: a diagram arrow with no label saying what crosses it: {t[:80]}")


def items(name):
    """The list items of a section: (line no, text, indent), continuation lines joined."""
    out = []
    for n, line in sections.get(name, []):
        m = re.match(r"^(\s*)[-*]\s+(.*)", line)
        if m:
            out.append([n, m.group(2).strip(), len(m.group(1))])
        elif line.strip() and out and not line.startswith("#"):
            out[-1][1] += " " + line.strip()
    return out


parts = {}
for n, t, ind in items("## Parts"):
    m = re.match(r"(adds|changes)\s+`([^`]+)`", t)
    if not m:
        fail(f"line {n}: a part not in the form \"adds|changes `<part>`. Interface: ... Rules: ...\": {t[:80]}")
        continue
    name = m.group(2)
    parts[name] = m.group(1)
    i = re.search(r"\bInterface:(.*?)(\bRules:|$)", t)
    if not i or not re.search(r"`[^`]+`", i.group(1)):
        fail(f"line {n}: part {name} gives no interface (Interface: with at least one `name`)")
    r = re.search(r"\bRules:\s*(\S.*)", t)
    if not r:
        fail(f"line {n}: part {name} has no Rules: (say \"Rules: none, it passes <what> along\" when it owns none)")

arrows, adds_arrow = set(), False
for n, t, ind in items("## Arrows"):
    m = re.match(r"(?:adds|changes)\s+`([^`]+)`\s*(?:→|->)\s*`([^`]+)`", t)
    if not m:
        fail(f"line {n}: an arrow not in the form \"adds|changes `<from>` → `<to>`. Call: ... Data: ... Errors: ...\": {t[:80]}")
        continue
    arrows.add((m.group(1), m.group(2)))
    adds_arrow = adds_arrow or t.startswith("adds")
    for label in ("Call", "Data", "Errors"):
        v = re.search(rf"\b{label}:\s*(.*?)(?=\b(?:Call|Data|Errors):|$)", t)
        if not v or not v.group(1).strip(" .;"):
            fail(f"line {n}: arrow {m.group(1)} → {m.group(2)} does not say {label}: what crosses it")

# Chaos and perf live only as variants of flows.
for n, line in enumerate(text, 1):
    if re.match(r"^#{1,6}\s.*\b(chaos|perf|performance|load)\b", line, re.I):
        fail(f"line {n}: a heading for chaos, perf or load; they are variants inside the flows: {line.strip()}")

flow_names, cur_flow = set(), None
for n, t, ind in items("## Flows"):
    kind = re.match(r"(chaos|perf)\b", t, re.I)
    names = re.findall(r"`([^`]+)`", t)
    if not kind:
        if ind == 0:
            cur_flow = names[0] if names else None
            if cur_flow:
                flow_names.update(names)  # the flow's name, and its test's name in the repo when that differs
            else:
                fail(f"line {n}: a flow with no `name`: {t[:80]}")
        continue
    k = kind.group(1).lower()
    if ind == 0 or cur_flow is None:
        fail(f"line {n}: a {k} line not indented under a flow; {k} is a variant of a flow: {t[:80]}")
        continue
    flow_names.update(names)
    ids = re.findall(rf"\b({ID})\b", re.sub(r"`[^`]*`", " ", t))
    if not ids:
        fail(f"line {n}: {k} variant names no requirement id; only a requirement can ask for it: {t[:80]}")
        continue
    for i in ids:
        if i not in req_text:
            fail(f"line {n}: {k} variant names {i}, which is not in the requirements")
    if k == "perf":
        nums = re.findall(r"\b\d+(?:\.\d+)?\b", re.sub(rf"\b(?:{ID})\b|`[^`]*`", " ", t))
        rt = " ".join(req_text.get(i, "") for i in ids)
        if not nums:
            fail(f"line {n}: perf variant gives no number from its requirement: {t[:80]}")
        for x in nums:
            if not re.search(rf"(?<![\d.]){re.escape(x)}(?![\d])", rt):
                fail(f"line {n}: perf variant's number {x} is not in {', '.join(ids)}'s text; a design does not invent bounds")

MAP = re.compile(r"^-\s+`(\d+-\d+)`\s+(part|attach|flow)\s+`([^`]+)`\s*$")
mapped, seen = {}, {}
for n, line in sections.get("## Scenario → test", []):
    if not line.strip():
        continue
    m = MAP.match(line.strip())
    if not m:
        fail(f"line {n}: not in the form - `<story>-<scenario>` part|attach|flow `<test>`: {line.strip()[:80]}")
        continue
    sid, kind, test = m.groups()
    if sid in seen:
        fail(f"line {n}: scenario {sid} given twice (first on line {seen[sid]}); each scenario has exactly one test")
    seen[sid] = n
    if test in mapped and mapped[test] != kind:
        fail(f"line {n}: test {test} is given as {mapped[test]} and as {kind}")
    mapped[test] = kind
    if kind == "flow" and test not in flow_names:
        fail(f"line {n}: flow test {test} is not a flow or a flow's variant under ## Flows")

listed, frame = {}, False
TASK = re.compile(r"^`([^`]+)`\s+(frame|part|attach)\b(.*)$")
for n, t, ind in items("## Tasks"):
    m = TASK.match(t)
    if not m:
        fail(f"line {n}: a task not in the form \"`<T>` frame|part `<part>`|attach `<from>` → `<to>`: ...\": {t[:80]}")
        continue
    tid, kind, rest = m.groups()
    if kind == "frame":
        frame = True
    elif kind == "part":
        p = re.match(r"\s*`([^`]+)`", rest)
        if not p or p.group(1) not in parts:
            fail(f"line {n}: task {tid} builds a part not under ## Parts: {rest[:60]}")
    else:
        a = re.match(r"\s*`([^`]+)`\s*(?:→|->)\s*`([^`]+)`", rest)
        if not a or (a.group(1), a.group(2)) not in arrows:
            fail(f"line {n}: task {tid} attaches across an arrow not under ## Arrows: {rest[:60]}")
    est = re.search(r"\bAbout\s+(\d[\d,]*)\s+lines\b", t)
    if not est:
        fail(f"line {n}: task {tid} gives no estimate (About <n> lines, tests included)")
    elif int(est.group(1).replace(",", "")) > 300:
        fail(f"line {n}: task {tid} is about {est.group(1)} lines; the most is 300: split its part into smaller parts")
    if not re.search(r"\bAfter:", t):
        fail(f"line {n}: task {tid} does not say what it waits on (After: <tasks> or After: none)")
    tests = re.search(r"\bTests:(.*?)(?=\bAbout\s+\d|\bAfter:|$)", t)
    for test in re.findall(r"`([^`]+)`", tests.group(1) if tests else ""):
        if test in listed:
            fail(f"line {n}: test {test} is listed by {listed[test][0]} and {tid}; one task writes each test")
        listed[test] = (tid, kind)
        k = mapped.get(test)
        if k == "flow" and kind != "frame":
            fail(f"line {n}: flow test {test} is listed by {kind} task {tid}; the frame writes the flow scripts")
        if k in ("part", "attach") and k != kind:
            fail(f"line {n}: {k} test {test} is listed by {kind} task {tid}")

for test, kind in mapped.items():
    if test not in listed:
        fail(f"the {kind} test {test} in the scenario map is listed by no task")
if (any(v == "adds" for v in parts.values()) or adds_arrow or "flow" in mapped.values()) and not frame:
    fail("the milestone adds parts or arrows, or has flow scripts to write, but has no frame task")

print(f"FAILS: {len(fails)}")
sys.exit(1 if fails else 0)
