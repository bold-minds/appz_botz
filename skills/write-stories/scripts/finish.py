#!/usr/bin/env python3
"""Finish a milestone's stories: run every check in order, build the decision page, and print the reply's fixed lines.

Usage: python3 finish.py <folder> <plan folder> <N> <requirements folder> <design round>
  folder:              holds the stories, `<NN>-<action>.md`, and decisions.md
  plan folder:         holds data/milestones.md, from plan-milestones
  N:                   the milestone the stories are for
  requirements folder: holds data/requirements.md, from write-requirements
  design round:        <design folder>/round-<k>/, the approved round, holding board.md, stands.md and screens/

Runs, in order, each as its own command would:
  check-milestones.py --approved <plan folder>   plan-milestones' own: the owner's approval stands for the plan as it
                                                 is now; anything but `Approved: yes` is a FAIL
  check-story.py <folder> <plan folder> <N> <requirements folder> <design round>
  trace.py scenarios --requirements <requirements folder>/data/requirements.md --stories <folder>
                     --milestones <plan folder>/data/milestones.md --milestone <N>
  decisions.py check <folder>/decisions.md
  decisions.py page <folder>/decisions.md <folder>/decide.html
  stories_page.py <folder> <plan folder> <N> <requirements folder> <design round> <folder>/stories.html
                                                 the page the owner reads and comments on, built every run
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Files: <folder>/
  Publish: stories.html; decide.html with the db capability   when decisions.md holds anything open;
  Publish: stories.html; nothing to decide                    when it holds nothing open
  <NN>: <title> — <n> scenarios                  one per story of milestone N in the folder, in file order
  <P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>   one per open item in decisions.md, in file order
  trace.py scenarios: <its last line>
  check-story.py: <its last line>
  Ready: yes | no                    yes only when every check passes and nothing in decisions.md is open
The folder is printed as given. Exits 1 when a check's last line isn't `GAPS: 0` or `FAILS: 0`, or a step fails.
It is the last thing run: after any change to a story or decisions.md, run it again.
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
CHECK_PY = os.path.join(HERE, "check-story.py")
APPROVED_PY = os.path.join(HERE, "..", "..", "plan-milestones", "scripts", "check-milestones.py")
PAGE_PY = os.path.join(HERE, "stories_page.py")
PUBLISH = "Publish: stories.html; decide.html with the db capability"
NOTHING = "Publish: stories.html; nothing to decide"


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


def items(path):
    """Every proposal and question in decisions.md, in file order; [] when it can't be read."""
    try:
        with open(path, encoding="utf-8") as f:
            d = load("decisions", DECISIONS_PY).parse(f.read())
    except OSError:
        return []
    return d["proposals"] + d["questions"]


def stories(folder, plan, n):
    """`<NN>: <title> — <n> scenarios` for each story of milestone n, as check-story.py reads them."""
    try:
        with open(os.path.join(plan, "data", "milestones.md"), encoding="utf-8") as f:
            ms = f.read()
    except OSError:
        return []
    found = load("check_story", CHECK_PY).milestone_stories(folder, ms, n)
    return [f"{name.split('-', 1)[0]}: {title} — {count} scenarios" for name, title, count in found]


def finish(folder, plan, n, req_folder, rnd):
    """(the lines to print, whether every step passed)."""
    # the folder as the caller gave it; run from inside it (`.`, `..`), it says nothing to the caller, so its full path
    shown = folder if os.path.normpath(folder) not in (".", "..") and not folder.startswith(("./", "../")) \
        else os.path.abspath(folder)
    shown = shown if shown.endswith("/") else shown + "/"
    decisions = os.path.join(folder, "decisions.md")
    rnd = rnd.rstrip("/") or "/"
    fails, lasts, ok = [], {}, True
    # the plan's approval stands for the plan as it is, as plan-milestones judges it, not approved.md alone
    code, lines = run(APPROVED_PY, "--approved", plan)
    if code != 0 or not lines or not lines[-1].startswith("Approved: yes"):
        fails.append(f"FAIL check-milestones.py --approved: {lines[-1] if lines else 'no output'}")
        ok = False
    for name, script, args, passed in (
            ("check-story.py", CHECK_PY, [folder, plan, str(n), req_folder, rnd], "FAILS: 0"),
            ("trace.py scenarios", TRACE_PY,
             ["scenarios", "--requirements", os.path.join(req_folder, "data", "requirements.md"), "--stories", folder,
              "--milestones", os.path.join(plan, "data", "milestones.md"), "--milestone", str(n)], "GAPS: 0"),
            ("decisions.py check", DECISIONS_PY, ["check", decisions], "FAILS: 0"),
            ("decisions.py page", DECISIONS_PY, ["page", decisions, os.path.join(folder, "decide.html")], None)):
        code, lines = run(script, *args)
        last = lines[-1] if lines else "no output"
        if passed is None:
            # the page's FAILs are decisions.md's form, which decisions.py check reports; only a crash is its own
            if code not in (0, 1):
                fails.append(f"FAIL {name}: {last}")
                ok = False
            continue
        fails += [f"FAIL {name}: {l[5:] if l.startswith('FAIL ') else l}" for l in lines[:-1]
                  if l.startswith(("FAIL ", "GAP ", "ERROR"))]
        if code != 0 or last != passed:
            ok = False
            if not lines or not last.startswith(("FAILS: ", "GAPS: ")):
                fails.append(f"FAIL {name}: {last}")
        lasts[name] = f"{name}: {last}"
    code, lines = run(PAGE_PY, folder, plan, str(n), req_folder, rnd, os.path.join(folder, "stories.html"))
    if code != 0:
        fails.append(f"FAIL stories_page.py: {lines[-1] if lines else 'no output'}")
        ok = False
    opened = [i for i in items(decisions) if i.get("Status") == "open"]
    out = fails + [f"Files: {shown}", PUBLISH if opened else NOTHING] + stories(folder, plan, n)
    out += [f"{i['id']}: {i.get('Proposal') or i.get('Question', '')} Pick: {i.get('Pick', '')}" for i in opened]
    out += [lasts["trace.py scenarios"], lasts["check-story.py"], "Ready: yes" if ok and not opened else "Ready: no"]
    return out, ok


if __name__ == "__main__":
    if len(sys.argv) != 6 or not sys.argv[3].isdigit():
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5])
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
