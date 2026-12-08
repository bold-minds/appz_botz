"""Check build-task's Think answers, and the task's tests, by command.

Usage: python3 check-answers.py <answers file> <tests file> <base branch> <worktree> <milestone design> <task id>
  answers: one line per ## Think question, in this form only
           <question> <verdict>: «<quote>» (<where>); «<quote>» (<where>)
           verdict: Yes | No | Not reached | Changed <a few words>
           Every other word is a quote, so an answer claims only what its quotes show.
           where:   <path>:<line> | <saved file>: `<command>`   (either may end ", <test name>")
           A quote is one whole line of that file, or of the command's output; a saved file
           holds the command's whole output with the command as its first line, for example
           { echo '<command>'; <command>; } > out.txt 2>&1; cat out.txt
           The last question's answer quotes «FAILS: 0», this check's own final line; its where
           names a saved file that exists and starts with this check's command: python running
           check-answers.py with this run's six arguments.
  tests:   one name per line, the tests this task adds.
  design:  the milestone design: its ## Scenario → test map and its ## Tasks line for the task.
It fails, on the answers: any text outside the form; any quote that isn't a whole line found where it says; any
added test missing from the first two answers; in the scenario-check answer, any added test whose lines (a where
ending ", <test>") come before every scenario's story line, or after the story line ("<n>. ..." in story file
"<story>-....md") of a scenario the map does not give that test; any changed file missing from the scope answer;
a design-change answer quoting no ## Tasks line or no output line; and a last answer not in its form.
It fails, on the work: an added test the task's Tests: list does not hold; a listed test not added; an added test
whose file does not carry each scenario id the map gives it; a changed line inside another task's test; and, for a
task other than the frame, a changed file holding a flow test.
Paths are tried beside the answers file, in the worktree, then as given.
Prints each check and what it found, then "FAILS: <n>"; exits 1 when n > 0."""
import os
import re
import shlex
import subprocess
import sys

if len(sys.argv) != 7:
    print(__doc__)
    sys.exit(2)
answers_path, tests_path, base, wt, design_path, task_id = sys.argv[1:7]
skill = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SKILL.md")
here = os.path.dirname(os.path.abspath(answers_path))
fails = []


def fail(msg):
    fails.append(msg)
    print("FAIL: " + msg)


def norm(s):
    return " ".join(s.split())


def questions():
    out, inside = [], False
    for line in open(skill, encoding="utf-8"):
        if line.startswith("## "):
            inside = line.strip() == "## Think"
        elif inside and line.startswith("- "):
            out.append(line[2:].strip())
    return out


def resolve(p):
    for c in (os.path.join(here, p), os.path.join(wt, p), p):
        if os.path.isfile(c):
            return c
    return None


# ---- the design: the map and the task ------------------------------------------------------------------------------
dpath = resolve(design_path) or design_path
design_lines = open(dpath, encoding="utf-8").read().splitlines()
sec, mp, task_line, task_kind = None, {}, None, None
for line in design_lines:
    if line.startswith("## "):
        sec = line.strip()
        continue
    if sec == "## Scenario → test":
        m = re.match(r"^\s*-\s+`(\d+-\d+)`\s+(part|attach|flow)\s+`([^`]+)`", line)
        if m:
            mp.setdefault(m.group(3), {"kind": m.group(2), "ids": set()})["ids"].add(m.group(1))
    if sec == "## Tasks":
        m = re.match(r"^\s*-\s+`([^`]+)`\s+(frame|part|attach)\b", line)
        if m and m.group(1) == task_id:
            task_line, task_kind = line, m.group(2)
if task_line is None:
    fail(f"no task `{task_id}` under ## Tasks in {design_path}")
    listed = set()
else:
    t = re.search(r"\bTests:(.*?)(?=\bAbout\s+\d|\bAfter:|$)", task_line)
    listed = set(re.findall(r"`([^`]+)`", t.group(1) if t else ""))

VERDICT = re.compile(r"(Yes|No|Not reached|Changed (?:[^:«\s]+ ?){1,8}):\s*")
WHERE_LINE = re.compile(r"^([^\s:`,]+):(\d+)(?:, .+)?$")
WHERE_SAVED = re.compile(r"^([^\s:`,]+): `(.+)`(?:, .+)?$")


def items(rest, n):
    """Parse «quote» (where) items separated by "; ". Returns [(quote, where)] or None on a form break."""
    out, i = [], 0
    while True:
        while i < len(rest) and rest[i] == " ":
            i += 1
        if not rest.startswith("«", i):
            fail(f"line {n}: text outside the form: {rest[i:i + 80]!r}")
            return None
        j = rest.find("»", i + 1)
        if j < 0:
            fail(f"line {n}: a quote with no closing »")
            return None
        quote = rest[i + 1:j]
        i = j + 1
        while i < len(rest) and rest[i] == " ":
            i += 1
        if not rest.startswith("(", i):
            fail(f"line {n}: a quote with no (where) after it: «{quote[:60]}»")
            return None
        depth, k, tick = 0, i, False
        while k < len(rest):
            ch = rest[k]
            if ch == "`":
                tick = not tick
            elif not tick and ch == "(":
                depth += 1
            elif not tick and ch == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        if k >= len(rest):
            fail(f"line {n}: a (where) with no closing )")
            return None
        out.append((quote, rest[i + 1:k]))
        i = k + 1
        if rest[i:].strip() == "":
            return out
        if rest[i:].lstrip().startswith(";"):
            i = rest.index(";", i) + 1
            continue
        fail(f"line {n}: text outside the form: {rest[i:i + 80]!r}")
        return None


def whole(quote, line):
    return norm(quote) != "" and norm(quote) == norm(line)


def check_quote(quote, where, n):
    if not norm(quote):
        return fail(f"line {n}: an empty quote")
    m = WHERE_LINE.match(where)
    if m:
        f = resolve(m.group(1))
        if not f:
            return fail(f"line {n}: no file {m.group(1)}")
        lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
        ln = int(m.group(2))
        if 1 <= ln <= len(lines) and whole(quote, lines[ln - 1]):
            return print(f"ok {where}")
        hits = [str(x + 1) for x, l in enumerate(lines) if whole(quote, l)]
        part = [str(x + 1) for x, l in enumerate(lines) if norm(quote) in norm(l)]
        why = f"the whole line is on {','.join(hits)}" if hits else (f"only part of line {','.join(part)}" if part else "not in the file")
        return fail(f"line {n}: not the whole line {where} ({why}): «{quote[:60]}»")
    m = WHERE_SAVED.match(where)
    if m:
        f = resolve(m.group(1))
        if not f:
            return fail(f"line {n}: no saved file {m.group(1)}")
        lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
        if not lines or norm(lines[0]) != norm(m.group(2)):
            return fail(f"line {n}: {m.group(1)}'s first line is not the command `{m.group(2)}`")
        if not any(whole(quote, l) for l in lines[1:]):
            return fail(f"line {n}: not a whole line of the output saved in {m.group(1)}: «{quote[:60]}»")
        return print(f"ok {m.group(1)} (output of its command)")
    fail(f"line {n}: where not in a known form: ({where})")


def this_check(cmd):
    """True when cmd is python running check-answers.py with this run's six arguments, nothing else."""
    try:
        toks = shlex.split(cmd)
    except ValueError:
        return False
    name = os.path.basename
    if not toks or not name(toks[0]).startswith("python"):
        return False
    i = 1
    while i < len(toks) and toks[i].startswith("-"):  # python's own flags, such as -I
        i += 1
    a = toks[i + 1:]
    return i < len(toks) and name(toks[i]) == "check-answers.py" and len(a) == 6 \
        and name(a[0]) == name(answers_path) and name(a[1]) == name(tests_path) \
        and a[2] == base and name(a[3].rstrip("/")) == name(wt.rstrip("/")) \
        and name(a[4]) == name(design_path) and a[5] == task_id


def named(t, line):
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(t) + r"(?![A-Za-z0-9_])", line) is not None


qs = questions()
lines = [l for l in open(answers_path, encoding="utf-8").read().splitlines() if l.strip()]
print("## one line per question, in the form, each quote a whole line where it says")
print(f"{len(lines)} answer lines, {len(qs)} questions")
if len(lines) != len(qs):
    fail(f"answers file has {len(lines)} lines, not {len(qs)}")
at, quotes_on, items_on = {}, {}, {}
for n, line in enumerate(lines, 1):
    q = next((q for q in qs if line.startswith(q)), None)
    if q is None:
        fail(f"line {n} starts with no question: {line[:60]!r}")
        continue
    if q in at:
        fail(f"line {n} repeats a question: {q}")
    at[q] = n
    rest = line[len(q):].lstrip()
    v = VERDICT.match(rest)
    if not v:
        fail(f"line {n}: no verdict (Yes, No, Not reached or Changed <what>) then ':' after the question")
        continue
    print(f"line {n}: {q} {v.group(1)}")
    got = items(rest[v.end():], n) or []
    quotes_on[n] = {norm(qu) for qu, _ in got}
    items_on[n] = got
    if q == qs[-1]:
        # quotes this check's own final line, which exists only once this run prints it;
        # its saved file already holds the command as its first line while this run writes to it
        m = WHERE_SAVED.match(got[0][1]) if len(got) == 1 else None
        if not (m and norm(got[0][0]) == "FAILS: 0" and this_check(m.group(2))):
            fail(f"line {n}: the last answer must be one quote, «FAILS: 0» (<saved file>: `<python running this check with this run's six arguments>`)")
            continue
        f = resolve(m.group(1))
        first = open(f, encoding="utf-8", errors="replace").readline() if f else ""
        if not f:
            fail(f"line {n}: no saved file {m.group(1)} (save this check with its command as the first line)")
        elif norm(first) != norm(m.group(2)):
            fail(f"line {n}: {m.group(1)}'s first line is not the command `{m.group(2)}`")
        else:
            print(f"ok {m.group(1)} (holds this check's command; its last line is this run's output)")
        continue
    for quote, where in got:
        check_quote(quote, where, n)
for q in qs:
    if q not in at:
        fail(f"no line for: {q}")


def under(where, heading):
    """True when where is <path>:<line> and that line sits under the given heading."""
    m = WHERE_LINE.match(where)
    f = resolve(m.group(1)) if m else None
    if not f:
        return False
    head = None
    for x, l in enumerate(open(f, encoding="utf-8", errors="replace").read().splitlines(), 1):
        if l.startswith("## "):
            head = l.strip()
        if x == int(m.group(2)):
            return head == heading
    return False


def q_with(word):
    return next((at[q] for q in qs if word in q.lower() and q in at), None)


print("## the design-change answer quotes this task's ## Tasks line and an output line")
change = q_with("design change")
if change:
    got = items_on.get(change, [])
    if not any(under(w, "## Tasks") for _, w in got):
        fail(f"line {change}: quotes no line from the design's ## Tasks")
    elif not any(WHERE_SAVED.match(w) for _, w in got):
        fail(f"line {change}: quotes no output line measuring the task's numbers")
    else:
        print(f"line {change}: has a ## Tasks line and an output line")

added = [t.strip() for t in open(tests_path, encoding="utf-8") if t.strip()]
print("## every test this task adds, in the first two answers")
serve, chk = at.get(qs[0]), at.get(qs[1])
for t in added:
    hit = [n for n, l in enumerate(lines, 1) if named(t, l)]
    print(f"{t}: lines {' '.join(map(str, hit))}")
    if serve not in hit:
        fail(f"{t} not in the answer on listed tests")
    if chk not in hit:
        fail(f"{t} not in the check-its-scenario answer")

print(f"## the tests this task adds are the ones task {task_id} lists")
for t in added:
    if t not in listed:
        fail(f"{t} is added, but task {task_id}'s Tests: does not list it; write only the task's listed tests")
for t in sorted(listed):
    if t not in added:
        fail(f"task {task_id} lists {t}, but it is not in the tests file of what this task adds")

# In the check-its-scenario answer, a test's lines (a where ending ", <test>") sit after the story line of the
# scenario they check (a quote from story file "<story>-....md" starting "<n>. "): one the map gives that test.
print("## each test beside a scenario the map gives it")
cur = None
for qu, wh in items_on.get(chk, []):
    path = wh.split(":")[0]
    m = re.match(r"\s*(\d+)\.\s", qu)
    s = re.match(r"(\d+)-", os.path.basename(path))
    if path.endswith(".md") and m and s:
        cur = f"{s.group(1)}-{m.group(1)}"
        continue
    t = wh.rsplit(", ", 1)[1].strip() if ", " in wh else None
    if t not in added:
        continue
    if cur is None:
        fail(f"{t}'s lines come before every scenario's story line in the check-its-scenario answer")
        continue
    ids = mp.get(t, {}).get("ids", set())
    if not ids:
        print(f"note: the map gives no scenario to {t}")
    elif cur not in ids:
        fail(f"{t} sits beside scenario {cur}'s story line, but the map gives it {', '.join(sorted(ids))}")
    else:
        print(f"ok {t} beside scenario {cur}")

git = lambda *a: subprocess.run(["git", "-C", wt, *a], capture_output=True, text=True).stdout
changed = sorted({f for f in git("diff", "--name-only", base).split("\n") + git("ls-files", "--others", "--exclude-standard").split("\n") if f})


def content(f):
    p = os.path.join(wt, f)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else ""


print("## each added test's file carries its scenario ids")
for t in added:
    holders = [f for f in changed if named(t, content(f))]
    ids = mp.get(t, {}).get("ids", set())
    if not holders:
        fail(f"{t}: no changed file holds it")
        continue
    for i in sorted(ids):
        if not any(re.search(r"(?<![\w-])" + re.escape(i) + r"(?![\w])", content(f)) for f in holders):
            fail(f"{t}: its file ({holders[0]}) does not carry its scenario id {i}")

print("## no other task's test and, outside the frame, no flow script changed")
others = {t for t in mp if t not in listed}
flows = {t for t, v in mp.items() if v["kind"] == "flow"}
pending = os.environ.get("FLOWS_PENDING", "flows-pending.txt")
for f in changed:
    diff = git("diff", "-U0", base, "--", f)
    hunks = [l for l in diff.split("\n") if l.startswith(("+", "-", "@@")) and not l.startswith(("+++", "---"))]
    body = "\n".join(hunks) if diff else content(f)
    if f == pending:
        # the pending list: a task takes a flow's line off once the flow passes; only the frame adds lines
        added_lines = [l for l in hunks if l.startswith("+")] if diff else body.split("\n")
        if task_kind != "frame" and any(l.strip("+ ") for l in added_lines):
            fail(f"{f}: lines added; only the frame lists red flows, a task only takes a passing flow's line off")
        continue
    for t in sorted(others):
        if named(t, body):
            fail(f"{f}: a changed line in or naming {t}, a test this task does not list; return the change to the caller")
    if task_kind != "frame":
        for t in sorted(flows):
            if named(t, content(f)):
                fail(f"{f}: holds flow test {t}, and only the frame writes flow scripts; return the change to the caller")

print("## every file this task changes, quoted in the scope answer")
scope = q_with("only what")
for f in changed:
    if scope and f in quotes_on.get(scope, set()):
        print(f"{f}: quoted on line {scope}")
    else:
        fail(f"{f} not quoted in the scope answer")

print(f"FAILS: {len(fails)}")
sys.exit(1 if fails else 0)
