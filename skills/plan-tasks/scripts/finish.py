#!/usr/bin/env python3
"""Finish a milestone's tasks: build the pages, run every check in order, and print the reply's fixed lines.

Usage: python3 finish.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
                         [--app-colour #hex]
  folder:              holds data/tasks.md (and data/decisions.md, when there are questions)
  plan folder:         holds data/milestones.md, from plan-milestones, approved
  N:                   the milestone the tasks are for
  stories folder:      the stories, from write-stories
  system folder:       holds data/system.md, from design-system
  requirements folder: holds data/requirements.md, from write-requirements
  round:               the approved design round, <design folder>/round-<k>/

Runs, in order, each as its own command would:
  decisions.py check <folder>/data/decisions.md            when decisions.md is there
  decisions.py page <folder>/data/decisions.md <folder>/data/decide.html
  tasks_page.py <folder>/data/tasks.md <folder>/data/tasks.html --stories <stories folder>
  check-tasks.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round>
  check-tasks.py --approved <folder>                       only when data/approved.md is there
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Files: <folder>/data/
  Publish: tasks.html; decide.html with the db capability   when decisions.md holds an open question;
  Publish: tasks.html; nothing to decide                     when it holds none, or isn't there
  Q<n>: <Question> Pick: <Pick>                              one per open question, in file order
  T<n>: <skeleton | <NN>-<n>, …: <short name>[, part <k> of <m>]> — about <n> lines, <k> tests, waits on <…>
                                                             one per task, in order
  Scenarios: <n> in <k> tasks                                the scenarios whose behavior tests pass, and the
                                                             tasks they pass in
  check-tasks.py: <its last line>
  Approved: yes: … | Approved: no: …  the line `check-tasks.py --approved` prints, only when data/approved.md is
                                     there: whether the owner's approval stands for tasks.md as it is now
  Ready: yes | no                    yes only when every check passes and no question is open
The folder is printed as given. Exits 1 when a check's last line isn't `FAILS: 0`, or a step fails.
It is the last thing run: after any change to tasks.md or decisions.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
CHECK_PY = os.path.join(HERE, "check-tasks.py")
PAGE_PY = os.path.join(HERE, "tasks_page.py")
PUBLISH = "Publish: tasks.html; decide.html with the db capability"
NOTHING = "Publish: tasks.html; nothing to decide"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(script, *args):
    """Run a script as its own command would, in this process: (exit code, its output lines)."""
    out, argv, code = io.StringIO(), sys.argv, 0
    sys.argv = [script, *args]
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            runpy.run_path(script, run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if isinstance(e.code, str):
            out.write(e.code + "\n")
    except Exception as e:  # a script that crashes fails its step, with the error as its last line
        out.write(f"{type(e).__name__}: {e}\n")
        code = 1
    finally:
        sys.argv = argv
    return code, out.getvalue().splitlines()


def task_lines(path):
    """One line per task, and the count of scenarios and the tasks they pass in, as check-tasks.py reads tasks.md."""
    try:
        with open(path, encoding="utf-8") as f:
            t, _ = load("check_tasks", CHECK_PY).parse(f.read())
    except OSError:
        return [], None
    out = []
    for x in t["tasks"]:
        lines = f"about {x['lines']} lines" if x["lines"] is not None else "no estimate"
        k = len(x["tests"])
        out.append(f"{x['id']}: {x['head']} — {lines}, {k} test{'s' if k != 1 else ''}, waits on "
                   f"{', '.join(x['waits']) or 'nothing'}")
    passing = {b["for"]: x["id"] for x in t["tasks"] for b in x["behavior"] if b["for"] != "skeleton" and not b["until"]}
    return out, f"Scenarios: {len(passing)} in {len(set(passing.values()))} tasks"


def finish(folder, plan, n, stories, sys_folder, req_folder, rnd, colour=None):
    """(the lines to print, whether every step passed)."""
    shown = folder if os.path.normpath(folder) not in (".", "..") and not folder.startswith(("./", "../")) \
        else os.path.abspath(folder)
    shown = shown.rstrip("/") + "/data/"
    data = os.path.join(folder, "data")
    decisions = os.path.join(data, "decisions.md")
    fails, ok, opened = [], True, []
    if os.path.isfile(decisions):
        code, lines = run(DECISIONS_PY, "check", decisions)
        fails += [f"FAIL decisions.py check: {l[5:]}" for l in lines if l.startswith("FAIL ")]
        if code != 0:
            ok = False
        run(DECISIONS_PY, "page", decisions, os.path.join(data, "decide.html"))
        dec = load("decisions", DECISIONS_PY)
        with open(decisions, encoding="utf-8") as f:
            d = dec.parse(f.read())
        opened = [i for i in d["proposals"] + d["questions"] if i.get("Status", "open") == "open"]
    args = [os.path.join(data, "tasks.md"), os.path.join(data, "tasks.html"), "--stories", stories]
    code, lines = run(PAGE_PY, *(args + (["--app-colour", colour] if colour else [])))
    if code != 0:
        fails.append(f"FAIL tasks_page.py: {lines[-1] if lines else 'no output'}")
        ok = False
    code, lines = run(CHECK_PY, folder, plan, str(n), stories, sys_folder, req_folder, rnd)
    last = lines[-1] if lines else "no output"
    fails += [f"FAIL check-tasks.py: {l[5:]}" for l in lines if l.startswith("FAIL ")]
    if code != 0 or last != "FAILS: 0":
        ok = False
        if not last.startswith("FAILS: "):
            fails.append(f"FAIL check-tasks.py: {last}")
    tasks, scen = task_lines(os.path.join(data, "tasks.md"))
    out = fails + [f"Files: {shown}", PUBLISH if opened else NOTHING]
    out += [f"{i['id']}: {i.get('Question') or i.get('Proposal', '')} Pick: {i.get('Pick', '')}" for i in opened]
    out += tasks + ([scen] if scen else []) + [f"check-tasks.py: {last}"]
    if os.path.isfile(os.path.join(data, "approved.md")):  # whether the owner's approval stands for tasks.md as it is
        code, lines = run(CHECK_PY, "--approved", folder)
        out.append(lines[-1] if lines and lines[-1].startswith("Approved: ")
                   else f"Approved: no: check-tasks.py --approved: {lines[-1] if lines else 'no output'}")
    out.append("Ready: yes" if ok and not opened else "Ready: no")
    return out, ok


if __name__ == "__main__":
    a, colour = sys.argv[1:], None
    if "--app-colour" in a:
        i = a.index("--app-colour")
        colour, a = (a[i + 1] if i + 1 < len(a) else ""), a[:i] + a[i + 2:]
    if len(a) != 7 or not a[2].isdigit():
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(a[0], a[1], int(a[2]), a[3], a[4], a[5], a[6].rstrip("/") or "/", colour)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
