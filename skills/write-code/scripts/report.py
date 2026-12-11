#!/usr/bin/env python3
"""Make a task's report.md ready to fill with the edit tool: write-code never writes the file whole, since a tool hook
may refuse a write to a file named report.md.

Usage: python3 report.py <tasks folder> T<n>
  When <tasks folder>/T<n>/report.md isn't there: writes its title, `# Code: <app>, Milestone <N>, T<n>: <heading>`
  from tasks.md, and its empty sections: `## Behavior tests`, or, for the last stage's e2e task, `## Behavior tests`
  holding `none`, `## E2E tests` and `## Chaos tests`; then `## Unit tests`.
  Revising (T<n>/fixes.md is there) and the report has no `## Fixes`: adds that heading where the form puts it, before
  `## Note`, `## Questions` and `## Built`, keeping every other line.
  Otherwise changes nothing.
Prints `Report: <tasks folder>/T<n>/report.md` and what it did (`written`, `## Fixes added`, `unchanged`); exits 1
when tasks.md or the task isn't there.
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ready(tasks, tid):
    cc = load("check_code", os.path.join(HERE, "check-code.py"))
    ct = load("check_tasks", cc.CHECK_TASKS)
    try:
        t, task = cc.the_task(ct, cc.read(os.path.join(tasks, "data", "tasks.md")), tid)
    except OSError:
        return None, f"no {os.path.join(tasks, 'data', 'tasks.md')}"
    if task is None:
        return None, f"no ### {tid}: in tasks.md"
    path = os.path.join(tasks, tid, "report.md")
    if not os.path.isfile(path):
        heads = (["## Behavior tests\nnone", "## E2E tests", "## Chaos tests"] if task["e2e_task"]
                 else ["## Behavior tests"]) + ["## Unit tests"]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Code: {t['app']}, Milestone {t['n']}, {tid}: {task['head']}\n\n" + "\n\n".join(heads) + "\n")
        return path, "written"
    fx, _ = cc.fixes_of(tasks, tid)
    text = cc.read(path)
    if fx is None or re.search(r"^## Fixes\s*$", text, re.M):
        return path, "unchanged"
    at = re.search(r"^## (?:Note|Questions|Built)\s*$", text, re.M)
    text = (text[:at.start()] + "## Fixes\n\n" + text[at.start():]) if at else text.rstrip("\n") + "\n\n## Fixes\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path, "## Fixes added"


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2 or not re.fullmatch(r"T\d+", a[1]):
        print(__doc__)
        sys.exit(2)
    path, what = ready(*a)
    if path is None:
        print(f"FAIL report: {what}")
        sys.exit(1)
    print(f"Report: {a[0].rstrip('/')}/{a[1]}/report.md: {what}")
