#!/usr/bin/env python3
"""Finish the requirements: run every check in order, build the decision page, and print the reply's fixed lines.

Usage: python3 finish.py <folder> <round> [--since <earlier round>]
  folder: holds data/requirements.md, data/decisions.md and data/said.md
  round:  the approved design round, <design folder>/round-<N>/, holding board.md and stands.md
  --since: the design round the requirements were last written from, when the design has a newer one; passed to
           check-requirements.py

Runs, in order, each as its own command would:
  trace.py requirements --design <round>/board.md --requirements <folder>/data/requirements.md
  decisions.py check <folder>/data/decisions.md
  decisions.py page <folder>/data/decisions.md <folder>/data/decide.html
  check-requirements.py <folder> <round> [--since <earlier round>]
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Files: <folder>/data/
  Publish: decide.html with the db capability      when decisions.md holds any proposal or question;
  Publish: nothing to decide                       when it holds none
  <P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>  one per open item in decisions.md, in file order
  trace.py requirements: <its last line>
  decisions.py check: <its last line>
  check-requirements.py: <its last line>
  Ready: yes | no                                  yes only when nothing in decisions.md is open
The folder is printed as given. Exits 1 when a check's last line isn't `GAPS: 0` or `FAILS: 0`, or a step fails.
It is the last thing run: after any change to data/requirements.md, data/decisions.md or data/said.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
DECISIONS_PY = os.path.join(HERE, "decisions.py")
CHECK_PY = os.path.join(HERE, "check-requirements.py")
PUBLISH = "Publish: decide.html with the db capability"
NOTHING = "Publish: nothing to decide"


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
    spec = importlib.util.spec_from_file_location("decisions", DECISIONS_PY)
    dec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dec)
    try:
        with open(path, encoding="utf-8") as f:
            d = dec.parse(f.read())
    except OSError:
        return []
    return d["proposals"] + d["questions"]


def finish(folder, rnd, since=None):
    """(the lines to print, whether every step passed)."""
    shown = folder if folder.endswith("/") else folder + "/"
    data = os.path.join(folder, "data")
    req, decisions = os.path.join(data, "requirements.md"), os.path.join(data, "decisions.md")
    fails, lasts, ok = [], [], True
    for name, script, args, passed in (
            ("trace.py requirements", TRACE_PY,
             ["requirements", "--design", os.path.join(rnd, "board.md"), "--requirements", req], "GAPS: 0"),
            ("decisions.py check", DECISIONS_PY, ["check", decisions], "FAILS: 0"),
            ("decisions.py page", DECISIONS_PY, ["page", decisions, os.path.join(data, "decide.html")], None),
            ("check-requirements.py", CHECK_PY, [folder, rnd.rstrip("/") or "/"] + (["--since", since] if since else []),
             "FAILS: 0")):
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
        lasts.append(f"{name}: {last}")
    every = items(decisions)
    opened = [i for i in every if i.get("Status") == "open"]
    out = fails + [f"Files: {shown}data/", PUBLISH if every else NOTHING]
    out += [f"{i['id']}: {i.get('Proposal') or i.get('Question', '')} Pick: {i.get('Pick', '')}" for i in opened]
    out += lasts + ["Ready: no" if opened else "Ready: yes"]
    return out, ok


if __name__ == "__main__":
    args, since = sys.argv[1:], None
    if len(args) == 4 and args[2] == "--since":
        since, args = args[3], args[:2]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(args[0], args[1], since)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
