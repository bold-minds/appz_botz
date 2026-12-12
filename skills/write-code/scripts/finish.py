#!/usr/bin/env python3
"""Finish a task: write report.md's `## Built` from git and validate.txt, run check-code.py, and print the reply's
fixed lines.

Usage: python3 finish.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                         <requirements folder> <round> <repo> <base>
  (the arguments are check-code.py's)

When an input is missing (check-code.py --inputs): prints its `Missing:` lines, writes nothing, exits 1.
Otherwise writes `## Built` and below in <tasks folder>/T<n>/report.md (the branch and its base, the worktree, the
commit, whether it is pushed, each changed file, the source lines changed against the estimate, the standard checks'
result), runs check-code.py, and prints what failed first, one `FAIL check-code.py: <what>` line each, then:
  Report: <tasks folder>/T<n>/report.md
  Branch: task/m<N>-t<n> in <worktree>, from <base> at <short sha>     or  Branch: none
  Commit: <short sha> <subject>                                        or  Commit: none
  Pushed: no | yes
  Tests: <k>: <test>, <test>                                           the task's behavior and e2e tests
  Units: <k>: <path>, <path>                                           the units of code its unit tests cover, or
                                                                       Units: none
  Lines: <n> changed in source, estimate about <e>                     source lines as check-code.py's source() counts
                                                                       them; `; noted` added when the report has a note
  Standard checks: passed on <short sha> | failed on <short sha> | not run
  Fixes: <k>: <key>, <key>, on <short sha>                             revising only (T<n>/fixes.md is there): the
                                                                       fixes, and the pushed commit they were asked on
  Q<n>: <question> Pick: <pick>                                        one per question, in the report's order
  check-code.py: <its last line>
  Ready: yes | no                     yes only when every check passes and no question is asked
The tasks folder is printed as given. Exits 1 when a check fails or a question is asked.
It is the last thing run: after any change to the report, the worktree or validate.txt, run it again.
"""
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_PY = os.path.join(HERE, "check-code.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cc = load("check_code", CHECK_PY)


def state(tasks, tid, n, repo, base, task):
    """What git and validate.txt say of the task: a dict, and the `## Built` lines."""
    b = cc.branch_name(n, tid)
    s = {"branch": None, "worktree": None, "base_sha": None, "commit": None, "subject": None, "pushed": False,
         "rows": [], "lines": None, "added": 0, "removed": 0, "validate": "not run", "validate_sha": None}
    tip = cc.git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{base}")[1].strip()
    code, head = cc.git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{b}")
    if code == 0:
        head = head.strip()
        s["branch"] = b
        count = int(cc.git(repo, "rev-list", "--count", f"{base}..{b}")[1].strip() or 0)
        s["base_sha"] = cc.git(repo, "rev-parse", f"{head}^")[1].strip() if count == 1 else \
            cc.git(repo, "merge-base", head, base)[1].strip() or tip
        if count:
            s["commit"], s["subject"] = head, cc.git(repo, "log", "-1", "--format=%s", head)[1].strip()
            web = cc.var(cc.show(repo, head, "Taskfile.yml"), "WEB_DIR", "web")
            std = cc.standard_files(web)
            s["rows"] = cc.numstat(repo, s["base_sha"], head)
            counted = [(a or 0, d or 0) for a, d, p in s["rows"] if cc.source(p, std)]
            s["added"], s["removed"] = sum(a for a, _ in counted), sum(d for _, d in counted)
            s["lines"] = s["added"] + s["removed"]
        s["pushed"] = cc.pushed(repo, b, head, count) is not None
        for block in cc.git(repo, "worktree", "list", "--porcelain")[1].split("\n\n"):
            if f"branch refs/heads/{b}" in block.splitlines():
                s["worktree"] = block.splitlines()[0][len("worktree "):]
    try:
        with open(os.path.join(tasks, tid, "validate.txt"), encoding="utf-8") as f:
            v = cc.ANSI.sub("", f.read()).splitlines()
        sha = v[0][len("HEAD: "):] if v and v[0].startswith("HEAD: ") else ""
        failed = [int(m.group(1)) for l in v for m in [re.search(r"Failed:\s+(\d+)", l)] if m]
        ok = v and v[-1] == "Exit: 0" and failed and failed[-1] == 0 and "Clean: yes" in v[:3]
        s["validate"], s["validate_sha"] = ("passed" if ok else "failed"), sha
    except OSError:
        pass
    est = task["lines"] if task else None
    built = ["## Built",
             f"Branch: `{b}` from `{base}` at `{s['base_sha']}`" if s["branch"] else "Branch: none",
             f"Worktree: `{s['worktree']}`" if s["worktree"] else "Worktree: none",
             f"Commit: `{s['commit']}` {s['subject']}" if s["commit"] else "Commit: none",
             f"Pushed: {'yes' if s['pushed'] else 'no'}",
             "Files:"]
    built += [f"- `{p}`: " + ("binary" if a is None else f"+{a} -{d}") for a, d, p in s["rows"]] or ["- none"]
    if s["lines"] is not None:
        built.append(f"Lines: {s['lines']} changed in source (+{s['added']} -{s['removed']}), less tests, test data and "
                     f"mocks, the standard's own files and README.md; estimate about {est}")
    else:
        built.append(f"Lines: none changed in source; estimate about {est}")
    built.append(f"Standard checks: `task validate` on `{s['validate_sha']}`: {s['validate']}, in validate.txt"
                 if s["validate_sha"] else "Standard checks: not run")
    return s, built


def write_built(path, built):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    keep = re.split(r"^## Built\s*$", text, maxsplit=1, flags=re.M)[0].rstrip("\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(keep + "\n\n" + "\n".join(built) + "\n")


def finish(args):
    tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base = args
    missing = cc.inputs(tasks, tid, plan, n, stories, sys_folder, req_folder, rnd, repo, base)
    if missing:
        return missing, False
    shown = tasks if os.path.normpath(tasks) not in (".", "..") and not tasks.startswith(("./", "../")) \
        else os.path.abspath(tasks)
    shown = shown.rstrip("/")
    ct = load("check_tasks", cc.CHECK_TASKS)
    with open(os.path.join(tasks, "data", "tasks.md"), encoding="utf-8") as f:
        _, task = cc.the_task(ct, f.read(), tid)
    report = os.path.join(tasks, tid, "report.md")
    s, built = state(tasks, tid, n, repo, base, task)
    r = {"note": "", "questions": [], "units": []}
    if os.path.isfile(report):
        write_built(report, built)
        with open(report, encoding="utf-8") as f:
            r, _ = cc.parse_report(f.read())
    p = subprocess.run([sys.executable, CHECK_PY, tasks, tid, plan, str(n), stories, sys_folder, req_folder, rnd,
                        repo, base], capture_output=True, text=True)
    lines = p.stdout.splitlines()
    last = lines[-1] if lines else "no output"
    out = [f"FAIL check-code.py: {l[5:]}" for l in lines if l.startswith("FAIL ")]
    if not last.startswith("FAILS: "):
        out.append(f"FAIL check-code.py: {(p.stderr.strip().splitlines() or [last])[-1]}")
    out.append(f"Report: {shown}/{tid}/report.md")
    out.append(f"Branch: {s['branch']} in {s['worktree']}, from {base} at {s['base_sha'][:12]}" if s["branch"]
               else "Branch: none")
    out.append(f"Commit: {s['commit'][:12]} {s['subject']}" if s["commit"] else "Commit: none")
    out.append(f"Pushed: {'yes' if s['pushed'] else 'no'}")
    tests = task["tests"] if task else []
    out.append(f"Tests: {len(tests)}: {', '.join(tests)}" if tests else "Tests: none")
    units = [u["name"] for u in r["units"]]
    out.append(f"Units: {len(units)}: {', '.join(units)}" if units else "Units: none")
    out.append(f"Lines: {s['lines'] or 0} changed in source, estimate about {task['lines'] if task else '?'}"
               + ("; noted" if r["note"] else ""))
    out.append(f"Standard checks: {s['validate']} on {s['validate_sha'][:12]}" if s["validate_sha"]
               else "Standard checks: not run")
    fx, _ = cc.fixes_of(tasks, tid)
    if fx is not None:
        keys = [k for k, _ in fx["fixes"]]
        out.append(f"Fixes: {len(keys)}: {', '.join(keys) or 'none'}, on {(fx['sha'] or 'no commit')[:12]}")
    out += [f"{q}: {text} Pick: {pick}" for q, text, pick in r["questions"]]
    ok = p.returncode == 0 and last == "FAILS: 0"
    out += [f"check-code.py: {last}", "Ready: yes" if ok and not r["questions"] else "Ready: no"]
    return out, ok and not r["questions"]


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 10 or not a[3].isdigit():
        print(__doc__)
        sys.exit(2)
    a[3] = int(a[3])
    a[7] = a[7].rstrip("/") or "/"
    lines, ok = finish(a)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
