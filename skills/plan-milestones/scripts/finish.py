#!/usr/bin/env python3
"""Finish the plan: run every check in order, build the plan page and the decision page, and print the reply's fixed
lines.

Usage: python3 finish.py <folder> <round> <requirements folder> <system folder> [--app-colour <#hex>]
  folder:              holds data/milestones.md and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding board.md and stands.md
  requirements folder: holds data/requirements.md, from write-requirements
  system folder:       holds data/system.md, the tech design, from design-system

Runs, in order, each as its own command would:
  trace.py milestones --design <round>/board.md --requirements <requirements folder>/data/requirements.md
                      --milestones <folder>/data/milestones.md
  decisions.py check <folder>/data/decisions.md
  decisions.py page <folder>/data/decisions.md <folder>/data/decide.html
  plan_page.py <folder>/data/milestones.md <folder>/data/plan.html
  check-milestones.py <folder> <round> <requirements folder> <system folder>
  check-milestones.py --approved <folder>       only when data/approved.md is there
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Files: <folder>/data/
  Publish: plan.html; decide.html with the db capability    when decisions.md holds an open question;
  Publish: plan.html; nothing to decide                     when it holds none
  Q<n>: <Question> Pick: <Pick>                             one per open question in decisions.md, in file order
  M<n>: <name> — <flow-name>, <flow-name>, …                one per milestone in milestones.md, in order
  trace.py milestones: <its last line>
  decisions.py check: <its last line>
  check-milestones.py: <its last line>
  Approved: yes: … | Approved: no: …  the line `check-milestones.py --approved` prints, only when data/approved.md
                                      is there: whether the owner's approval stands for the plan as it is now
  Ready: yes | no                     yes only when every check passes and no question in decisions.md is open
The folder is printed as given. Exits 1 when a check's last line isn't `GAPS: 0` or `FAILS: 0`, or a step fails.
It is the last thing run: after any change to data/milestones.md or data/decisions.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
PLAN_PAGE = os.path.join(HERE, "plan_page.py")
CHECK_PY = os.path.join(HERE, "check-milestones.py")
PUBLISH = "Publish: plan.html; decide.html with the db capability"
NOTHING = "Publish: plan.html; nothing to decide"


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


def questions(path):
    """Every question in decisions.md, in file order; [] when it can't be read."""
    try:
        with open(path, encoding="utf-8") as f:
            return load("decisions", DECISIONS_PY).parse(f.read())["questions"]
    except OSError:
        return []


def milestones(path):
    """`M<n>: <name> — <flow>, <flow>` for each milestone in milestones.md, as plan_page.py reads it."""
    try:
        with open(path, encoding="utf-8") as f:
            plan = load("plan_page", PLAN_PAGE).parse(f.read())
    except OSError:
        return []
    return [f"M{m['n']}: {m['name']} — {', '.join(f['name'] for f in m['flows'])}".rstrip()
            for m in plan["milestones"]]


def finish(folder, rnd, req_folder, sys_folder, colour=None):
    """(the lines to print, whether every step passed)."""
    # the folder as the caller gave it; run from inside it (`.`, `..`), it says nothing to the caller, so its full path
    shown = folder if os.path.normpath(folder) not in (".", "..") and not folder.startswith(("./", "../")) \
        else os.path.abspath(folder)
    shown = shown if shown.endswith("/") else shown + "/"
    data = os.path.join(folder, "data")
    ms, decisions = os.path.join(data, "milestones.md"), os.path.join(data, "decisions.md")
    rnd = rnd.rstrip("/") or "/"
    fails, lasts, ok = [], [], True
    for name, script, args, passed in (
            ("trace.py milestones", TRACE_PY,
             ["milestones", "--design", os.path.join(rnd, "board.md"),
              "--requirements", os.path.join(req_folder, "data", "requirements.md"), "--milestones", ms], "GAPS: 0"),
            ("decisions.py check", DECISIONS_PY, ["check", decisions], "FAILS: 0"),
            ("decisions.py page", DECISIONS_PY, ["page", decisions, os.path.join(data, "decide.html")], None),
            ("plan_page.py", PLAN_PAGE, [ms, os.path.join(data, "plan.html")] + (["--app-colour", colour] if colour else []),
             None),
            ("check-milestones.py", CHECK_PY, [folder, rnd, req_folder, sys_folder], "FAILS: 0")):
        code, lines = run(script, *args)
        last = lines[-1] if lines else "no output"
        if passed is None:
            # decide.html's FAILs are decisions.md's form, which decisions.py check reports; only a crash is its own.
            # plan_page.py fails when it can't build the page.
            if (name == "plan_page.py" and code != 0) or code not in (0, 1):
                fails.append(f"FAIL {name}: {last}")
                ok = False
            continue
        fails += [f"FAIL {name}: {l[5:] if l.startswith('FAIL ') else l}" for l in lines[:-1]
                  if l.startswith(("FAIL ", "GAP ", "ERROR"))]
        if code != 0 or last != passed:
            ok = False
            if not lines or not last.startswith(("FAILS: ", "GAPS: ")):
                fails.append(f"FAIL {name}: {last}")
        lasts.append(f"{name}: {last}")
    opened = [q for q in questions(decisions) if q.get("Status") == "open"]
    out = fails + [f"Files: {shown}data/", PUBLISH if opened else NOTHING]
    out += [f"{q['id']}: {q.get('Question', '')} Pick: {q.get('Pick', '')}" for q in opened]
    out += milestones(ms) + lasts
    if os.path.isfile(os.path.join(data, "approved.md")):  # whether the owner's approval stands for the plan as it is
        code, lines = run(CHECK_PY, "--approved", folder)
        out.append(lines[-1] if lines and lines[-1].startswith("Approved: ")
                   else f"Approved: no: check-milestones.py --approved: {lines[-1] if lines else 'no output'}")
    out.append("Ready: yes" if ok and not opened else "Ready: no")
    return out, ok


if __name__ == "__main__":
    args = sys.argv[1:]
    colour = None
    if "--app-colour" in args:
        i = args.index("--app-colour")
        colour = args[i + 1] if i + 1 < len(args) else None
        args = args[:i] + args[i + 2:]
    if len(args) != 4 or (colour is None and "--app-colour" in sys.argv):
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(*args, colour=colour)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
