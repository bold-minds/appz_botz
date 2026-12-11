#!/usr/bin/env python3
"""Check a task's pr.md for what would mislead a reader if it were wrong: its title, the milestone and the issue it
closes, the length and form of each What bullet, and anything private. Its wording is the writer's.

Usage: python3 check-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                           <requirements folder> <round> <repo> <base>
       python3 check-pr.py --inputs <the same arguments>
  (the arguments are write-code's: the task it built, and the repo it built it in)

--inputs prints each `Missing:` line, or `Inputs: ready`; exits 1 while anything is missing. Missing: write-code's own
`Missing:` lines (its check-code.py --inputs); no report.md; write-code's check-code.py not at `FAILS: 0`; a question
open in the report; no commit; no <tasks folder>/data/issues.md (plan-tasks' publish-issues.py writes it) or none with
a line `- T<n>: #<number> <url>` for the task.

Otherwise reads <tasks folder>/T<n>/pr.md and prints each FAIL, one check per rule, each starting with its kind, then
`FAILS: <n>` last; exits 1 when n > 0:
  inputs:   each Missing: line
  title:    pr.md is there and its first line is `M<N> T<n>: <the task's name>` (`, part <k> of <m>` for a part)
  why:      `## Why` has a line of text (what this task gives the milestone), the line `Milestone: M<N> — <the
            milestone's name>`, and no checklist (the milestone's issues hold the tasks)
  closes:   `## Why` has one line `Closes #<N>`, N the task's issue in <tasks folder>/data/issues.md
  what:     `## What` has bullets; each at most 12 words, with no backticks, no file name or path (a word with a
            slash, or name.ext) and no function name (`f()`, camelCase, snake_case, `pkg.Func`)
  how:      `## How to check` has a line of text
  private:  no session link, no attribution line, no home-folder or worktree path, no name or email of a commit's
            author
  changes:  when comments.md is there, pr-changes.md has one line `- "<comment>": <what changed>` for each comment
  staff:    once the task's staff review is answered (<tasks folder>/T<n>/staff/findings.md, and address-review
            --staff's latest round, every block with a Kind and a Reply; or findings.md's `Nothing.`), pr.md has one
            line `Staff review: <k> findings, <f> fixed[, <q> kept as is][, <c> your call][, <l> later].` (or
            `Staff review: nothing found.`), its counts the round's Kinds, and a line `- <its Reply>` for each block
            whose Reply asks the owner (`Pick:`); with no findings.md, no `Staff review:` line
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_CODE = os.path.join(HERE, "..", "..", "write-code", "scripts", "check-code.py")
CHECK_TASKS = os.path.join(HERE, "..", "..", "plan-tasks", "scripts", "check-tasks.py")

MAX_WORDS = 12
SESSION = re.compile(r"claude\.ai/|session_[A-Za-z0-9]|Claude-Session|Co-Authored-By|Generated with|🤖", re.I)
HOME = re.compile(r"(?<![\w.])(?:/home/|/Users/|/root/|/tmp/|~/|[A-Za-z]:\\)")
CHECKBOX = re.compile(r"^\s*[-*] \[[ xX]\]")
CLOSES = re.compile(r"^Closes #(\d+)$")
ISSUE = re.compile(r"^- (T\d+): #(\d+) https://\S+$")
EXT = r"(?:go|py|md|js|jsx|ts|tsx|json|ya?ml|sh|toml|txt|html|css|sql|mod|sum|lock|cfg|ini|rs|rb|java|c|h)"
FILE = re.compile(rf"^[\w.@+-]*\w\.{EXT}$", re.I)
CODE_NAME = re.compile(r"\w\(\)|^[a-z]+[A-Z]\w*$|^\w+_\w+$|^[a-z]\w*\.[A-Z]\w*$")
STAFF = "Staff review: "
STAFF_WORDS = (("fix", "fixed"), ("question", "kept as is"), ("owner's call", "your call"), ("later", "later"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return p.returncode, p.stdout


def given(folder, *rest):
    return "/".join([folder.rstrip("/") or "/"] + list(rest))


# ---- the inputs -----------------------------------------------------------------------------------------------------
def inputs(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base):
    """write-code's `Missing:` lines; else what write-code's report must be for a PR to be written from it."""
    args = [tasks, tid, plan, str(n), stories, sys_folder, req_folder, rnd, repo, base]
    p = subprocess.run([sys.executable, CHECK_CODE, "--inputs", *args], capture_output=True, text=True)
    out = [l for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    if out:
        return out
    path = given(tasks, tid, "report.md")
    text = read(path)
    if text is None:
        return [f"Missing: {path}: write-code's report for {tid}"]
    p = subprocess.run([sys.executable, CHECK_CODE, *args], capture_output=True, text=True)
    # the caller pushes the branch to open (or revise) the PR, so a pushed branch is no fault here
    real = [l for l in p.stdout.splitlines() if l.startswith("FAIL ") and not l.startswith("FAIL pushed: ")]
    last = (p.stdout.splitlines() or ["no output"])[-1]
    if real or not last.startswith("FAILS: "):
        return [f"Missing: {path}: write-code's check passing; check-code.py prints FAILS: {len(real)}"
                if real else f"Missing: {path}: write-code's check passing; check-code.py prints {last}"]
    asked = re.findall(r"^- (Q\d+): ", text.split("\n## Questions", 1)[1].split("\n## ", 1)[0], re.M) \
        if "\n## Questions" in text else []
    if asked:
        return [f"Missing: {path}: no open question; open: {', '.join(asked)}"]
    if not re.search(r"^Commit: `[0-9a-f]{7,40}`", text, re.M):
        return [f"Missing: {path}: a commit; its ## Built says none"]
    where = given(tasks, "data", "issues.md")
    got = read(where)
    if got is None:
        return [f"Missing: {where}: the issue of each task, from plan-tasks' publish-issues.py"]
    if tid not in issues_of(got):
        return [f"Missing: {where}: a line `- {tid}: #<number> <url>` for {tid}"]
    return []


def issues_of(text):
    """{task id: issue number} from issues.md's lines `- T<n>: #<number> <url>`."""
    return {m.group(1): int(m.group(2)) for l in text.splitlines() if (m := ISSUE.match(l.rstrip()))}


# ---- the report -----------------------------------------------------------------------------------------------------
def report_of(text):
    """What the private check and the trial set-up read from write-code's report.md: the branch, its base, the worktree,
    the changed files, the lines against the estimate."""
    r = {"commit": None, "base": None, "branch": None, "rows": [], "lines": None, "estimate": None, "worktree": None}
    head = None
    for l in text.splitlines():
        if l.startswith("## "):
            head = l[3:].strip()
        elif head == "Built":
            if (m := re.match(r"^Branch: `([^`]+)` from `[^`]+` at `([0-9a-f]+)`", l)):
                r["branch"], r["base"] = m.group(1), m.group(2)
            elif (m := re.match(r"^Commit: `([0-9a-f]+)`", l)):
                r["commit"] = m.group(1)
            elif (m := re.match(r"^Worktree: `([^`]+)`", l)):
                r["worktree"] = m.group(1)
            elif (m := re.match(r"^- `([^`]+)`: (?:\+(\d+) -(\d+)|binary)$", l)):
                r["rows"].append((m.group(1), int(m.group(2) or 0), int(m.group(3) or 0)))
            elif (m := re.match(r"^Lines: (\d+) changed .*estimate about (\d+)$", l)):
                r["lines"], r["estimate"] = int(m.group(1)), int(m.group(2))
    return r


def authors(repo, base, branch):
    code, out = git(repo, "log", "--format=%an%n%ae%n%cn%n%ce", f"{base}..{branch}")
    return sorted({x.strip() for x in out.splitlines() if len(x.strip()) >= 3})


def sections(text):
    """pr.md's `## <heading>` sections: heading -> its lines."""
    out, cur = {}, None
    for l in text.splitlines():
        m = re.match(r"^## (.+?)\s*$", l)
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
        elif cur is not None:
            out[cur].append(l)
    return out


def code_like(word):
    """A word of a What bullet that names a file, a path or a function."""
    w = word.strip(".,;:!?()[]\"'")
    if re.fullmatch(r"[A-Z/]+", w):  # CI/CD
        return None
    if "/" in w and not w.startswith(("http:", "https:")):
        return "a path"
    if FILE.match(w):
        return "a file name"
    if CODE_NAME.search(word.strip(".,;:!?\"'")):
        return "a function name"
    return None


def staff_summary(tasks, tid):
    """The task's staff review as its description carries it: (`Staff review: …` line, [each question's line]); None
    with no staff review (no findings.md) or one not answered yet (a block of its round with no Kind or Reply)."""
    folder = os.path.join(tasks, tid)
    found = read(os.path.join(folder, "staff", "findings.md"))
    if found is None:
        return None
    if [l.strip() for l in found.splitlines()[1:] if l.strip()] == ["Nothing."]:
        return f"{STAFF}nothing found.", []
    rounds = []
    for name in os.listdir(folder):
        m = re.fullmatch(r"review-(\d+)", name)
        data = read(os.path.join(folder, name, "review.json")) if m else None
        if data and json.loads(data).get("staff"):
            rounds.append((int(m.group(1)), name))
    if not rounds:
        return None
    blocks, cur = [], None
    for l in (read(os.path.join(folder, max(rounds)[1], "review.md")) or "").splitlines():
        if l.startswith("## "):
            cur = {}
            blocks.append(cur)
        elif cur is not None and (m := re.match(r"^(Kind|Reply): ?(.*)$", l)):
            cur[m.group(1)] = m.group(2).strip()
    if not blocks or any(not b.get("Kind") or not b.get("Reply") for b in blocks):
        return None
    kinds = [b["Kind"] for b in blocks]
    parts = [f"{len(kinds)} finding{'' if len(kinds) == 1 else 's'}"] + \
        [f"{kinds.count(k)} {w}" for k, w in STAFF_WORDS if kinds.count(k)]
    return STAFF + ", ".join(parts) + ".", [f"- {b['Reply']}" for b in blocks if "Pick:" in b["Reply"]]


def staff_fails(text, want):
    """The staff: FAILs of a description `text` against staff_summary's `want`."""
    lines = [l.rstrip() for l in text.splitlines()]
    have = [l for l in lines if l.startswith(STAFF)]
    if want is None:
        return [f"staff: a `{STAFF}` line, and no answered staff review behind it"] if have else []
    line, questions = want
    if have != [line]:
        return [f"staff: {'no line' if not have else '`' + have[0][:60] + '`, not'} `{line}`, the staff round's "
                f"counts"]
    return [f"staff: no line `{q[:60]}`, the staff round's question for the owner" for q in questions
            if q not in lines]


def check(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base):
    args =[tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base]
    missing = inputs(*args)
    if missing:
        return [f"inputs: {l[len('Missing: '):]}" for l in missing]
    fails = []
    ct = load("check_tasks", CHECK_TASKS)
    parsed, _ = ct.parse(read(given(tasks, "data", "tasks.md")))
    task = next(x for x in parsed["tasks"] if x["id"] == tid)
    rep = report_of(read(given(tasks, tid, "report.md")))

    path = given(tasks, tid, "pr.md")
    text = read(path)
    if text is None:
        return [f"title: {path} isn't there"]
    lines = text.splitlines()

    # title
    want = f"M{n} {tid}: {task['name']}" + (f", part {task['part'][0]} of {task['part'][1]}" if task["part"] else "")
    if not lines or lines[0] != want:
        fails.append(f"title: `{(lines[0] if lines else '')[:90]}`, not `{want}`")

    secs = sections(text)

    # why: a line, the milestone's line and no checklist; closes: the task's issue
    why = secs.get("Why")
    if why is None:
        fails.append("why: there is no `## Why` section")
    else:
        plain = [l for l in why if l.strip() and not l.startswith(("Milestone: ", "Closes ")) and not CHECKBOX.match(l)]
        if not plain:
            fails.append("why: `## Why` has no line saying what this task gives the milestone")
        if any(CHECKBOX.match(l) for l in why):
            fails.append("why: a checklist of tasks; the milestone's issues hold the tasks, not the description")
        line = f"Milestone: M{n} — {parsed['name']}"
        if line not in [l.rstrip() for l in why]:
            fails.append(f"why: no line `{line}`")
        want_issue = issues_of(read(given(tasks, "data", "issues.md"))).get(tid)
        closes = [m.group(1) for l in why if (m := CLOSES.match(l.rstrip()))]
        if not closes:
            fails.append(f"closes: no line `Closes #{want_issue}`, {tid}'s issue")
        elif closes != [str(want_issue)]:
            fails.append(f"closes: `Closes #{', #'.join(closes)}`, but {tid}'s issue is #{want_issue}")

    # what
    what = secs.get("What")
    if what is None:
        fails.append("what: there is no `## What` section")
    else:
        bullets = [l[2:].strip() for l in what if l.startswith("- ")]
        if not bullets:
            fails.append("what: `## What` has no bullet")
        for b in bullets:
            if len(b.split()) > MAX_WORDS:
                fails.append(f"what: {len(b.split())} words, at most {MAX_WORDS}: {b[:60]}")
            if "`" in b:
                fails.append(f"what: backticks (a file, path or function name?): {b[:60]}")
                continue
            for w in b.split():
                if (k := code_like(w)):
                    fails.append(f"what: `{w}` is {k}; say what the change does, not where: {b[:50]}")
                    break

    # how to check
    how = secs.get("How to check")
    if how is not None:  # the staff review's line and its questions close the body; they don't say how to check
        how = how[:next((i for i, l in enumerate(how) if l.startswith(STAFF)), len(how))]
    if how is None or not any(l.strip() for l in how):
        fails.append("how: there is no `## How to check` section with a line of text")

    # private
    bad = []
    if SESSION.search(text):
        bad.append(f"a session link or attribution line ({SESSION.search(text).group(0)!r})")
    if HOME.search(text) or (rep["worktree"] and rep["worktree"] in text):
        bad.append("a home-folder or worktree path")
    for who in authors(repo, rep["base"], rep["branch"]):
        if re.search(r"(?<![\w.@-])" + re.escape(who) + r"(?![\w@-])", text):
            bad.append(f"the commit author's name or email {who!r}")
    fails += [f"private: pr.md holds {b}: public repos carry none" for b in bad]

    # changes
    comments = read(given(tasks, tid, "comments.md"))
    if comments is not None:
        got = read(given(tasks, tid, "pr-changes.md"))
        if got is None:
            fails.append(f"changes: comments.md is there and {given(tasks, tid, 'pr-changes.md')} isn't")
        else:
            want = [l.strip() for l in comments.splitlines() if l.strip()]
            have = [l.rstrip() for l in got.splitlines() if l.strip()]
            for w in want:
                if not any(l.startswith(f'- "{w}": ') and len(l) > len(w) + 6 for l in have):
                    fails.append(f"changes: no line `- \"{w[:50]}\": <what changed>` in pr-changes.md")
            for l in have:
                if not any(l.startswith(f'- "{w}": ') for w in want):
                    fails.append(f"changes: a line of pr-changes.md for no comment: {l[:60]}")

    # staff: the staff review's one line, once it is answered
    want = staff_summary(tasks, tid)
    if want is not None or read(given(tasks, tid, "staff", "findings.md")) is None:
        fails += staff_fails(text, want)
    return fails


def main(a):
    if a[:1] == ["--inputs"]:
        if len(a) != 11 or not a[4].isdigit():
            print(__doc__)
            return 2
        lines = inputs(a[1], a[2], a[3], int(a[4]), a[5], a[6], a[7], a[8].rstrip("/") or "/", a[9], a[10])
        print("\n".join(lines) if lines else "Inputs: ready")
        return 1 if lines else 0
    if len(a) != 10 or not a[3].isdigit():
        print(__doc__)
        return 2
    fails = check(a[0], a[1], a[2], int(a[3]), a[4], a[5], a[6], a[7].rstrip("/") or "/", a[8], a[9])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
