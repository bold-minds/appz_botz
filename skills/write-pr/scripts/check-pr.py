#!/usr/bin/env python3
"""Check a task's pr.md for what would mislead a reviewer if it were wrong: its numbers, tests, components, files and
anything private. Its sections and wording are the writer's.

Usage: python3 check-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                           <requirements folder> <round> <repo> <base>
       python3 check-pr.py --inputs <the same arguments>
  (the arguments are write-code's: the task it built, and the repo it built it in)

--inputs prints each `Missing:` line, or `Inputs: ready`; exits 1 while anything is missing. Missing: write-code's own
`Missing:` lines (its check-code.py --inputs); no report.md; write-code's check-code.py not at `FAILS: 0`; a question
open in the report; no commit.

Otherwise reads <tasks folder>/T<n>/pr.md and prints each FAIL, one check per rule, each starting with its kind, then
`FAILS: <n>` last; exits 1 when n > 0:
  inputs:      each Missing: line
  report:      the report's `## Built` is the branch as it stands: its commit is the branch's tip, its files and lines
               are git's against the base it names
  title:       pr.md is there and its first line is `M<N> T<n>: <the task's name>` (`, part <k> of <m>` for a part)
  numbers:     the changed lines and the estimate are said and are the report's, 400 is said as the limit; any
               `<k> behavior tests` or `<j> units` said are the report's counts
  tests:       each behavior test of the report is named on a line with the scenario tasks.md gives it, each e2e test
               with its flow, each chaos test with its scenario; each unit by path
  components:  each component the task names is mentioned
  claims:      each file or folder named in backticks (outside Not in this PR) is one the diff changes
  private:     no session link, no attribution line, no home-folder or worktree path, no name or email of a commit's
               author
  changes:     when comments.md is there, pr-changes.md has one line `- "<comment>": <what changed>` for each comment
"""
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_CODE = os.path.join(HERE, "..", "..", "write-code", "scripts", "check-code.py")
CHECK_TASKS = os.path.join(HERE, "..", "..", "plan-tasks", "scripts", "check-tasks.py")

LIMIT = 400  # the owner, November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"
NOT = "Not in this PR"
SESSION = re.compile(r"claude\.ai/|session_[A-Za-z0-9]|Claude-Session|Co-Authored-By|Generated with|🤖", re.I)
HOME = re.compile(r"(?<![\w.])(?:/home/|/Users/|/root/|/tmp/|~/|[A-Za-z]:\\)")
PATHLIKE = re.compile(r"^(?:[\w.@+-]+/)+[\w.@+-]*$|^[\w.+-]+\.[a-z][a-z0-9]{0,5}$")  # a name.ext, never pkg.Func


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
    last = (p.stdout.splitlines() or ["no output"])[-1]
    if last != "FAILS: 0":
        return [f"Missing: {path}: write-code's check passing; check-code.py prints {last}"]
    asked = re.findall(r"^- (Q\d+): ", text.split("\n## Questions", 1)[1].split("\n## ", 1)[0], re.M) \
        if "\n## Questions" in text else []
    if asked:
        return [f"Missing: {path}: no open question; open: {', '.join(asked)}"]
    if not re.search(r"^Commit: `[0-9a-f]{7,40}`", text, re.M):
        return [f"Missing: {path}: a commit; its ## Built says none"]
    return []


# ---- the report -----------------------------------------------------------------------------------------------------
def report_of(text):
    """What pr.md's numbers rest on, from write-code's report.md: tests, units, note, built."""
    r = {"tests": [], "late": [], "units": [], "note": False, "commit": None, "base": None, "branch": None, "rows": [],
         "lines": None, "estimate": None, "worktree": None}
    head = None
    for l in text.splitlines():
        if l.startswith("## "):
            head = l[3:].strip()
            r["note"] = r["note"] or head == "Note"
            continue
        m = re.match(r"^- `([^`]+)`: ", l)
        if m and head == "Behavior tests":
            r["tests"].append(m.group(1))
        elif m and head in ("E2E tests", "Chaos tests"):
            r["late"].append(m.group(1))
        elif m and head == "Unit tests" and m.group(1) != "none":
            r["units"].append(m.group(1))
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


def diff_rows(repo, base, branch):
    code, out = git(repo, "diff", "--numstat", f"{base}..{branch}")
    rows = []
    for l in out.splitlines():
        a, d, p = l.split("\t", 2)
        rows.append((p, int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0))
    return sorted(rows)


def authors(repo, base, branch):
    code, out = git(repo, "log", "--format=%an%n%ae%n%cn%n%ce", f"{base}..{branch}")
    return sorted({x.strip() for x in out.splitlines() if len(x.strip()) >= 3})


def without_not(text):
    """pr.md less its `Not in this PR` section: what it doesn't change may be named there."""
    out, skip = [], False
    for l in text.splitlines():
        if l.startswith("#"):
            skip = l.lstrip("# ").strip().lower() == NOT.lower()
        if not skip:
            out.append(l)
    return "\n".join(out)


def check(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base):
    args = [tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base]
    missing = inputs(*args)
    if missing:
        return [f"inputs: {l[len('Missing: '):]}" for l in missing]
    fails = []
    ct = load("check_tasks", CHECK_TASKS)
    parsed, _ = ct.parse(read(given(tasks, "data", "tasks.md")))
    task = next(x for x in parsed["tasks"] if x["id"] == tid)
    rep = report_of(read(given(tasks, tid, "report.md")))

    # report: it is the branch as it stands
    code, tip = git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{rep['branch']}")
    if code != 0 or not tip.strip().startswith(rep["commit"] or "-"):
        return [f"report: the report's commit {(rep['commit'] or '?')[:12]} isn't the tip of {rep['branch']}: "
                "write-code's report is stale"]
    rows = diff_rows(repo, rep["base"], rep["branch"])
    if rows != sorted(rep["rows"]):
        fails.append("report: the report's files and lines aren't git's against its base: write-code's report is stale")
    changed = {p for p, _, _ in rows}

    path = given(tasks, tid, "pr.md")
    text = read(path)
    if text is None:
        return fails + [f"title: {path} isn't there"]
    lines = text.splitlines()

    # title
    want = f"M{n} {tid}: {task['name']}" + (f", part {task['part'][0]} of {task['part'][1]}" if task["part"] else "")
    if not lines or lines[0] != want:
        fails.append(f"title: `{(lines[0] if lines else '')[:90]}`, not `{want}`")

    # numbers
    said = [int(x) for x in re.findall(r"\b(\d+) changed lines?\b", text)]
    if not said or any(x != rep["lines"] for x in said):
        fails.append(f"numbers: the changed lines are {rep['lines']}; pr.md says {said or 'none'} (`<n> changed lines`)")
    est = [int(x) for x in re.findall(r"\bestimate(?: of)?(?: about)? (\d+)\b", text)]
    if not est or any(x != rep["estimate"] for x in est):
        fails.append(f"numbers: the estimate is {rep['estimate']}; pr.md says {est or 'none'} (`estimate about <e>`)")
    if not re.search(rf"\b{LIMIT}\b", text):
        fails.append(f"numbers: the limit, {LIMIT}, isn't said")
    for word, got, real in (("behavior tests?", re.findall(r"\b(\d+) behavior tests?\b", text), len(rep["tests"])),
                            ("units?", re.findall(r"\b(\d+) units?\b", text), len(rep["units"]))):
        if any(int(x) != real for x in got):
            fails.append(f"numbers: the report has {real} {word.rstrip('?s')}s; pr.md says {got}")

    # tests
    for b in task["behavior"]:
        if b["name"] in rep["tests"] and not any(f"`{b['name']}`" in l and re.search(
                r"(?<![\w-])" + re.escape(b["for"]) + r"(?![\w-])", l.replace(f"`{b['name']}`", "")) for l in lines):
            fails.append(f"tests: behavior test `{b['name']}` isn't named with its scenario, {b['for']}, on one line")
    for kind, name, what in [("e2e", b["name"], b["flow"]) for b in task["e2e"]] + \
            [("chaos", b["name"], b["for"]) for b in task["chaos"]]:
        if name in rep["late"] and not any(f"`{name}`" in l and re.search(
                r"(?<![\w-])" + re.escape(what) + r"(?![\w-])", l.replace(f"`{name}`", "")) for l in lines):
            fails.append(f"tests: {kind} test `{name}` isn't named with its {'flow' if kind == 'e2e' else 'scenario'}, "
                         f"{what}, on one line")
    for u in rep["units"]:
        if f"`{u}`" not in text:
            fails.append(f"tests: unit `{u}` isn't named")

    # components
    for service, comp in task["comps"]:
        if f"**{comp}**" not in text and f"`{comp}`" not in text:
            fails.append(f"components: `{comp}` in `{service}`, which the task names, isn't mentioned (in bold or "
                         "backticks)")

    # claims
    for tok in dict.fromkeys(re.findall(r"`([^`\n]+)`", without_not(text))):
        if " " in tok or tok.startswith(("/", "-", "http")) or not PATHLIKE.match(tok):
            continue
        t = tok.rstrip("/")
        if not (t in changed or any(c.startswith(t + "/") for c in changed)
                or ("/" not in t and any(os.path.basename(c) == t for c in changed))):
            fails.append(f"claims: `{tok}` isn't a file or folder the diff changes: say it under {NOT}, or cut it")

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
