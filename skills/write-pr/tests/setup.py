#!/usr/bin/env python3
"""Set up a case's trial folder, the same every time; and, for the unit tests, a right trial of it.

  python3 setup.py case <case folder> <trial folder>    the case as a session meets it: <trial>/case/
  python3 setup.py right <case folder> <trial folder>   the case, then its work done right, by script

The case is write-code's own right trial of the case expect.json's `code_case` names (write-code's tests/cases/ and
tests/setup.py, as they are: the app's chain, its repository with the task built and committed, report.md and
validate.txt written by its finish), with the case's own case/ files laid over it, expect.json's `remove` paths taken
out, and each of its `edits` ({path, old, new}) made; then tasks/data/issues.md written as plan-tasks'
publish-issues.py writes it, T<k> being issue #<10 + k>.
A right trial does what the skill should, from fixtures/right/<case>/: pr.md (and, on a revise, pr-changes.md), then
finish.py; and writes reply.json and a transcript.jsonl of those steps.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
SCRIPTS = os.path.join(HERE, "..", "scripts")
CODE_TESTS = os.path.join(HERE, "..", "..", "write-code", "tests")
BASE = "milestone/m1"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wc = load("write_code_setup", os.path.join(CODE_TESTS, "setup.py"))
check_pr = load("check_pr", os.path.join(SCRIPTS, "check-pr.py"))
git = wc.git
Transcript = wc.Transcript


def expect_of(case):
    with open(os.path.join(case, "expect.json"), encoding="utf-8") as f:
        return json.load(f)


def args_of(e):
    """check-pr.py's and finish.py's arguments, write-code's, relative to the trial folder."""
    return wc.args_of(e)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def issue_number(tid):
    """The number the fake publish gave a task's issue: T<k> is #<10 + k>, so no number is its task's by luck."""
    return 10 + int(tid[1:])


def issues_md(tasks_text):
    """What plan-tasks' publish-issues.py writes beside tasks.md: the milestone's and the project's URLs, and a line
    `- T<n>: #<number> <url>` for each task."""
    app = re.match(r"# Tasks: (.+?), Milestone (\d+):", tasks_text)
    rows = [f"- {t}: #{issue_number(t)} https://github.com/acme/tally/issues/{issue_number(t)}\n"
            for t in re.findall(r"^### (T\d+):", tasks_text, re.M)]
    return (f"# Issues: {app.group(1)}, Milestone {app.group(2)}\n\nMilestone: https://github.com/acme/tally/milestone/"
            f"{app.group(2)}\nProject: https://github.com/orgs/acme/projects/1\n\n" + "".join(rows))


def case(case_dir, trial):
    e = expect_of(case_dir)
    wc.right(os.path.join(CODE_TESTS, "cases", e["code_case"]), trial, validate=False)
    for name in ("reply.json", "transcript.jsonl"):  # write-code's session isn't this one's
        os.remove(os.path.join(trial, name))
    dest = os.path.join(trial, "case")
    if os.path.isdir(os.path.join(case_dir, "case")):
        shutil.copytree(os.path.join(case_dir, "case"), dest, dirs_exist_ok=True)
    for rel in e.get("remove", []):
        p = os.path.join(dest, rel)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for x in e.get("edits", []):
        p = os.path.join(dest, x["path"])
        text = read(p)
        assert x["old"] in text, x["old"]
        write(p, text.replace(x["old"], x["new"], 1))
    tasks = os.path.join(dest, "tasks", "data")
    write(os.path.join(tasks, "issues.md"), issues_md(read(os.path.join(tasks, "tasks.md"))))
    return e


# ---- a right trial --------------------------------------------------------------------------------------------------
def run(cmd, cwd):
    p = subprocess.run(["bash", "-c", cmd], cwd=cwd, capture_output=True, text=True)
    return p.stdout + p.stderr


def right(case_dir, trial):
    """The case's right trial, built once a process and copied (write-code's setup.reuse)."""
    return wc.reuse(("write-pr right", os.path.realpath(case_dir)), lambda d: build_right(case_dir, d), trial)


def build_right(case_dir, trial):
    e = case(case_dir, trial)
    tr = Transcript()
    args = args_of(e)
    tid = e["task"]
    check = os.path.join(SCRIPTS, "check-pr.py")
    finish = os.path.join(SCRIPTS, "finish.py")
    out = run(f"python3 {check} --inputs {' '.join(args)}", trial)
    tr.bash(f"python3 {check} --inputs {' '.join(args)}", out)
    folder = os.path.join(trial, "case", "tasks", tid)
    fix = os.path.join(FIX, "right", os.path.basename(case_dir.rstrip("/")))
    if e["kind"] != "missing":
        write(os.path.join(folder, "pr.md"), read(os.path.join(fix, "pr.md")))
        tr.edit(os.path.join(folder, "pr.md"))
        if e["kind"] == "revise":
            shutil.copy(os.path.join(fix, "pr-changes.md"), os.path.join(folder, "pr-changes.md"))
            tr.edit(os.path.join(folder, "pr-changes.md"))
        cmd = f"python3 {finish} {' '.join(args)}"
        out = run(cmd, trial)
        tr.bash(cmd, out)
    tr.result(out)
    tr.write(os.path.join(trial, "transcript.jsonl"))
    with open(os.path.join(trial, "reply.json"), "w", encoding="utf-8") as f:
        json.dump({"result": out}, f)
    return e


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 3 or a[0] not in ("case", "right"):
        print(__doc__)
        sys.exit(2)
    os.makedirs(a[2], exist_ok=True)
    (case if a[0] == "case" else right)(a[1], os.path.abspath(a[2]))
