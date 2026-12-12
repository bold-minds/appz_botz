#!/usr/bin/env python3
"""Set up a case's trial folder, the same every time; and, for the unit tests, a right trial of it.

  python3 setup.py case <case folder> <trial folder>    the case as a session meets it: <trial>/case/
  python3 setup.py right <case folder> <trial folder>   the case, then its work done right, by script

A case's <trial>/case/ is the frozen chain (fixtures/chain/: design, requirements, system, plan, stories, tasks), the
case's own case/ files laid over it, expect.json's `remove` paths taken out, and its git repository built at
case/repo/ from frozen trees (fixtures/repos/<tree>/, one per commit in expect.json's `commits`, with fixed names and
dates, so the same hashes every time): the first commit on `main`, the rest on the milestone branch `milestone/m1`,
which the task builds on; with a bare `case/repo.origin.git` both are pushed to as `origin`, so a push from the task
would land where the grader sees it.
A right trial does what the skill should, from fixtures/right/<case>/: the worktree and branch, the behavior tests
written and seen failing, each unit's test then its code, the commit of expect.json's `right_tree` (none for a
question), the report, `validate.sh` (or, for the unit tests, the frozen validate.txt of fixtures/right/<case>/, its
HEAD line the commit's id, read from git), finish.py; and writes reply.json and a transcript.jsonl of those steps.
"""
import atexit
import concurrent.futures
import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
SCRIPTS = os.path.join(HERE, "..", "scripts")
STANDARD = os.path.join(HERE, "..", "standard")
BASE = "milestone/m1"
ENV = {"GIT_AUTHOR_NAME": "Case", "GIT_AUTHOR_EMAIL": "case@example.com", "GIT_COMMITTER_NAME": "Case",
       "GIT_COMMITTER_EMAIL": "case@example.com", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def expect_of(case):
    with open(os.path.join(case, "expect.json"), encoding="utf-8") as f:
        return json.load(f)


def args_of(e):
    """check-code.py's and finish.py's arguments, relative to the trial folder."""
    return ["case/tasks", e["task"], "case/plan", str(e["milestone"]), "case/stories", "case/system",
            "case/requirements", "case/design/round-1", "case/repo", BASE]


def git(cwd, *args, when=None):
    env = {**os.environ, **ENV}
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=env).stdout


def commit_ids(repo, branch):
    """The commit ids a test expects, read from the trial's repository, never written into a test: a fixture repo's
    trees make them, so a change to a fixture changes them. Full ids: base, BASE's tip; head, the branch's tip; before,
    the branch's tip before its last commit or amend, from its reflog (on a revised right trial, the pushed commit the
    revise amended), or None when the branch has no earlier tip."""
    try:
        before = git(repo, "rev-parse", "--verify", "-q", f"{branch}@{{1}}").strip()
    except subprocess.CalledProcessError:
        before = None
    return {"base": git(repo, "rev-parse", BASE).strip(), "head": git(repo, "rev-parse", branch).strip(),
            "before": before}


def source_lines(repo, branch):
    """The lines a branch's one commit changes, as check-code.py counts them (its numstat, and its source() for the
    source lines), read from the trial's repository, never written into a test: a fixture repo's trees make them, so a
    change to a fixture changes them. files: {path: (added, removed)}, every changed file; added, removed and lines:
    the source lines'."""
    cc = load("check_code", os.path.join(SCRIPTS, "check-code.py"))
    head = git(repo, "rev-parse", branch).strip()
    std = cc.standard_files(cc.var(cc.show(repo, head, "Taskfile.yml"), "WEB_DIR", "web"))
    rows = cc.numstat(repo, f"{head}^", head)
    counted = [(a or 0, d or 0) for a, d, p in rows if cc.source(p, std)]
    added, removed = sum(a for a, _ in counted), sum(d for _, d in counted)
    return {"files": {p: (a, d) for a, d, p in rows}, "added": added, "removed": removed, "lines": added + removed}


def frozen_validate(src, wt, out):
    """The frozen validate.txt src written to out, its HEAD line the worktree's commit, as validate.sh writes it."""
    with open(src, encoding="utf-8") as f:
        v = f.read().splitlines()
    v[0] = "HEAD: " + git(wt, "rev-parse", "HEAD").strip()
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(v) + "\n")


def copy_tree(src, dest):
    """Make dest's tree src's, leaving its .git."""
    for name in os.listdir(dest):
        if name != ".git":
            p = os.path.join(dest, name)
            shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    shutil.copytree(src, dest, dirs_exist_ok=True)


def build_repo(dest, commits):
    """The first commit on main, the rest on the milestone branch (cut from main's tip), both pushed to origin."""
    os.makedirs(dest)
    git(dest, "init", "-q", "-b", "main")
    git(dest, "config", "user.name", ENV["GIT_AUTHOR_NAME"])  # the repo's git identity, which a commit uses
    git(dest, "config", "user.email", ENV["GIT_AUTHOR_EMAIL"])
    for i, (tree, subject) in enumerate(commits):
        if i == 1:
            git(dest, "switch", "-q", "-c", BASE)
        copy_tree(os.path.join(FIX, "repos", tree), dest)
        git(dest, "add", "-A")
        git(dest, "commit", "-q", "--allow-empty", "-m", subject, when=f"2026-12-09T09:{i:02d}:00+00:00")
    if len(commits) < 2:
        git(dest, "switch", "-q", "-c", BASE)
    origin = dest + ".origin.git"
    git(os.path.dirname(dest), "init", "-q", "--bare", "-b", "main", origin)
    git(dest, "remote", "add", "origin", origin)
    git(dest, "push", "-q", "origin", "main", BASE)
    git(dest, "fetch", "-q", "origin")


def copy_trial(src, dest):
    """A built trial folder copied to dest as if it were built there: every text file that names src's path (a git
    worktree's link, a remote's URL, a transcript) names dest's instead. A trial's folder is a fresh temporary one, so
    its path is in no file by chance; git's objects hold no paths and are copied as they are."""
    shutil.copytree(src, dest, symlinks=True, dirs_exist_ok=True)
    pairs = [(os.path.realpath(src), os.path.realpath(dest)), (os.path.abspath(src), os.path.abspath(dest))]
    old_paths = [old.encode() for old, _ in pairs]
    for root, dirs, files in os.walk(dest):
        if root.endswith(".git"):  # a repository's .git, or a bare one
            dirs[:] = [d for d in dirs if d != "objects"]
        for name in files:
            path = os.path.join(root, name)
            if os.path.islink(path):
                continue
            with open(path, "rb") as f:
                body = f.read()
            if not any(old in body for old in old_paths):
                continue
            for old, new in pairs:
                body = body.replace(old.encode(), new.encode())
            with open(path, "wb") as f:
                f.write(body)


_BUILT = {}  # key: (the built folder, what its build returned)
_BUILDING = threading.RLock()  # a build may reuse another's: address-review's case is write-pr's right


def reuse(key, build, trial):
    """build(trial) run once per process for key, in a folder of its own; each call copies that folder to trial (by
    copy_trial) and returns a copy of what build returned (which names no path). The unit tests build the same right
    trial many times; built once and copied, it is the same trial in a fraction of the time. A trial folder that
    already holds files is built in place, as it would be without this."""
    if os.path.isdir(trial) and os.listdir(trial):
        return build(trial)
    with _BUILDING:
        if key not in _BUILT:
            folder = tempfile.mkdtemp(prefix="trial-built-")
            atexit.register(shutil.rmtree, folder, True)
            _BUILT[key] = (folder, build(folder))
    folder, result = _BUILT[key]
    copy_trial(folder, trial)
    return copy.deepcopy(result)


def side_by_side(fn, items):
    """fn(item) for each item, run side by side on the machine's cores (each row of a table test works in a trial
    folder of its own); a list, in items' order, of (what fn returned, None) or (None, the exception it raised), so the
    test asserts each row in its own subTest as before."""
    def one(item):
        try:
            return fn(item), None
        except Exception as x:  # noqa: BLE001 - handed back to the row's own subTest
            return None, x
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    with concurrent.futures.ThreadPoolExecutor(max_workers=cores) as pool:
        return list(pool.map(one, items))


def case(case_dir, trial):
    e = expect_of(case_dir)
    dest = os.path.join(trial, "case")
    shutil.copytree(os.path.join(FIX, "chain"), dest)
    if os.path.isdir(os.path.join(case_dir, "case")):
        shutil.copytree(os.path.join(case_dir, "case"), dest, dirs_exist_ok=True)
    for rel in e.get("remove", []):
        p = os.path.join(dest, rel)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    build_repo(os.path.join(dest, "repo"), e["commits"])
    return e


# ---- a right trial --------------------------------------------------------------------------------------------------
class Transcript:
    """A transcript.jsonl in the form a session writes (claude -p --output-format stream-json --verbose)."""

    def __init__(self):
        self.lines, self.n = [], 0

    def bash(self, command, output=""):
        self.n += 1
        tid = f"t{self.n}"
        self.lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": command}}]}})
        self.lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": tid, "content": output}]}})

    def edit(self, path, content="// written\n"):
        self.n += 1
        self.lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{self.n}", "name": "Write", "input": {"file_path": path,
                                                                               "content": content}}]}})

    def result(self, text):
        self.lines.append({"type": "result", "result": text})

    def write(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(x) + "\n" for x in self.lines))


def run(cmd, cwd):
    p = subprocess.run(["bash", "-c", cmd], cwd=cwd, capture_output=True, text=True)
    return p.stdout + p.stderr


def report_entries(path):
    """The fixture report's behavior tests and units: ({name: entry}, {name: entry})."""
    cc = load("check_code", os.path.join(SCRIPTS, "check-code.py"))
    with open(path, encoding="utf-8") as f:
        r, _ = cc.parse_report(f.read())
    return {x["name"]: x for x in r["tests"]}, {x["name"]: x for x in r["units"]}


def right(case_dir, trial, validate=True, hook=None):
    """The case's work done right. validate=False puts the frozen validate.txt in place of a run (unit tests). hook,
    when given, is called with the repository's path after the case is set up and before the work starts, to change
    what the task builds on. Without a hook, the same case's right trial is built once a process and copied (reuse)."""
    if hook is None:
        key = ("write-code right", os.path.realpath(case_dir), validate)
        return reuse(key, lambda d: build_right(case_dir, d, validate), trial)
    return build_right(case_dir, trial, validate, hook)


def build_right(case_dir, trial, validate=True, hook=None):
    e = case(case_dir, trial)
    if hook:
        hook(os.path.join(trial, "case", "repo"))
    tr = Transcript()
    args = args_of(e)
    tid, n = e["task"], e["milestone"]
    fix = os.path.join(FIX, "right", os.path.basename(case_dir.rstrip("/")))
    check = os.path.join(SCRIPTS, "check-code.py")
    tr.bash(f"python3 {check} --inputs {' '.join(args)}", run(f"python3 {check} --inputs {' '.join(args)}", trial))
    if e["kind"] == "missing":
        out = run(f"python3 {check} --inputs {' '.join(args)}", trial)
        tr.result(out)
        tr.write(os.path.join(trial, "transcript.jsonl"))
        with open(os.path.join(trial, "reply.json"), "w", encoding="utf-8") as f:
            json.dump({"result": out}, f)
        return e
    repo = os.path.join(trial, "case", "repo")
    wt = f"{repo}-m{n}-{tid.lower()}"
    cmd = f"git -C {repo} worktree add -b task/m{n}-{tid.lower()} {wt} {BASE}"
    tr.bash(cmd, run(cmd, trial))
    report = os.path.join(trial, "case", "tasks", tid, "report.md")
    os.makedirs(os.path.dirname(report), exist_ok=True)
    tests, units = report_entries(os.path.join(fix, "report.md"))
    if e["kind"] == "build":
        tree = os.path.join(FIX, "repos", e["right_tree"])
        for f in e.get("setup", []):  # the module file, before anything can be run
            tr.edit(os.path.join(wt, f))
        if e.get("foundation"):
            tr.bash(f"bash {os.path.join(STANDARD, 'install.sh')} {wt}", "added  Taskfile.yml")
        for f in e["test_files"]:  # the behavior tests first, each seen failing
            tr.edit(os.path.join(wt, f))
        for name, x in tests.items():
            tr.bash(x["command"], f"{x['red']}\nFAIL\n")
        for u in e["units"]:  # then, unit by unit, its test, seen failing, and its code
            for f in u["tests"]:
                tr.edit(os.path.join(wt, f))
            tr.bash(units[u["unit"]]["command"], f"{units[u['unit']]['red']}\nFAIL\n")
            for f in u["code"]:
                tr.edit(os.path.join(wt, f))
            tr.bash(units[u["unit"]]["command"], f"{units[u['unit']]['green']}\nPASS\n")
        for f in e.get("other_code", []):
            tr.edit(os.path.join(wt, f))
        copy_tree(tree, wt)
        tr.bash("task unit", "🎉 All checks passed.")
        for name, x in tests.items():
            tr.bash(x["command"], run(x["command"], wt))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", e["subject"], when="2026-12-09T11:00:00+00:00")
        tr.bash(f'git -C {wt} add -A && git -C {wt} commit -m "{e["subject"]}"', "")
        out = os.path.join(trial, "case", "tasks", tid, "validate.txt")
        if validate:
            cmd = f"bash {os.path.join(SCRIPTS, 'validate.sh')} {wt} {out}"
            tr.bash(cmd, run(cmd, trial))
        else:
            frozen_validate(os.path.join(fix, "validate.txt"), wt, out)
            tr.bash(f"bash {os.path.join(SCRIPTS, 'validate.sh')} {wt} {out}", "Exit: 0")
    else:  # a question: the tests written, run, passing before any code; nothing committed
        for f in e.get("test_files", []):
            os.makedirs(os.path.dirname(os.path.join(wt, f)), exist_ok=True)
            shutil.copy(os.path.join(fix, os.path.basename(f)), os.path.join(wt, f))
            tr.edit(os.path.join(wt, f))
        for x in tests.values():
            tr.bash(x["command"], run(x["command"], wt))
    shutil.copy(os.path.join(fix, "report.md"), report)
    tr.edit(report)
    if os.path.isfile(os.path.join(fix, "components.md")):  # the task's map, in its folder beside the report
        shutil.copy(os.path.join(fix, "components.md"), os.path.join(os.path.dirname(report), "components.md"))
        tr.edit(os.path.join(os.path.dirname(report), "components.md"))
    cmd = f"python3 {os.path.join(SCRIPTS, 'finish.py')} {' '.join(args)}"
    out = run(cmd, trial)
    tr.bash(cmd, out)
    tr.result(out)
    tr.write(os.path.join(trial, "transcript.jsonl"))
    with open(os.path.join(trial, "reply.json"), "w", encoding="utf-8") as f:
        json.dump({"result": out}, f)
    return e


REVISE_KEYS = {"key1": "line-101", "key2": "chat-1"}


def revise(trial, e, keys=None, validate=False):
    """A right revise on a right trial of the scenario case (T2): its branch pushed, as for its pull request; the
    review's fixes listed in fixes.md (fixtures/right/revise/, `{key1}` and `{key2}` from `keys`); each made, test
    first, in the tree fixtures/repos/added-fixed/, kept in the one commit; the report's `## Fixes`; validate.txt (the
    frozen one, its HEAD the new commit, unless validate); finish.py. Returns finish.py's output."""
    keys = keys or REVISE_KEYS
    fix = os.path.join(FIX, "right", "revise")
    tid, n = e["task"], e["milestone"]
    repo = os.path.join(trial, "case", "repo")
    wt = f"{repo}-m{n}-{tid.lower()}"
    folder = os.path.join(trial, "case", "tasks", tid)
    git(repo, "push", "-q", "origin", f"task/m{n}-{tid.lower()}")  # the caller's push, for the pull request
    pushed = git(wt, "rev-parse", "HEAD").strip()
    with open(os.path.join(fix, "fixes.md"), encoding="utf-8") as f:
        text = f.read().format_map({**keys, "pushed": pushed})
    with open(os.path.join(folder, "fixes.md"), "w", encoding="utf-8") as f:
        f.write(text)
    copy_tree(os.path.join(FIX, "repos", "added-fixed"), wt)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "--amend", "--no-edit", when="2026-12-11T11:00:00+00:00")
    subprocess.run([sys.executable, os.path.join(SCRIPTS, "report.py"), os.path.join(trial, "case", "tasks"), tid],
                   check=True, capture_output=True)
    with open(os.path.join(fix, "built-fixes.md"), encoding="utf-8") as f:
        lines = f.read().format_map(keys)
    report = os.path.join(folder, "report.md")
    with open(report, encoding="utf-8") as f:
        text = f.read()
    with open(report, "w", encoding="utf-8") as f:
        f.write(text.replace("## Fixes\n", "## Fixes\n" + lines, 1))
    out = os.path.join(folder, "validate.txt")
    if validate:
        run(f"bash {os.path.join(SCRIPTS, 'validate.sh')} {wt} {out}", trial)
    else:
        frozen_validate(os.path.join(FIX, "right", "scenario-foundation-merged", "validate.txt"), wt, out)
    return run(f"python3 {os.path.join(SCRIPTS, 'finish.py')} {' '.join(args_of(e))}", trial)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 3 or a[0] not in ("case", "right"):
        print(__doc__)
        sys.exit(2)
    os.makedirs(a[2], exist_ok=True)
    (case if a[0] == "case" else right)(a[1], os.path.abspath(a[2]))
