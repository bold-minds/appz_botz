#!/usr/bin/env python3
"""Finish one service's API: build the decision page, run the check, and print the reply's fixed lines.

Usage: python3 finish.py <folder> <service> <round> <requirements folder>
  folder:              the system folder: data/system.md, data/decisions.md and the API, data/api-<service>.md
  service:             the Level 1 service the API is of, as system.md names it
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md
  requirements folder: holds data/requirements.md, from write-requirements

Runs, in order, each as its own command would:
  decisions.py page <folder>/data/decisions.md <folder>/data/decide.html     (when decisions.md is there)
  check-api.py <folder> <service> <round> <requirements folder>
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  File: <folder>/data/api-<service>.md
  Q<n>: <Question> Pick: <Pick>             one per open question in decisions.md a rule of the API rests on, in
                                            file order
  <component>: <its endpoints, comma-separated>    one per component the API's endpoints are under, in order
  check-api.py: <its last line>
  Ready: yes | no                           yes only when the check passes and no question the API rests on is open
The folder is printed as given. Exits 1 when the check's last line isn't `FAILS: 0`, or a step fails.
It is the last thing run: after any change to the API or data/decisions.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import re
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
CHECK_PY = os.path.join(HERE, "check-api.py")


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


def finish(folder, service, rnd, req_folder):
    """(the lines to print, whether every step passed)."""
    # the folder as the caller gave it; run from inside it (`.`, `..`), it says nothing to the caller, so its full path
    shown = folder if os.path.normpath(folder) not in (".", "..") and not folder.startswith(("./", "../")) \
        else os.path.abspath(folder)
    shown = shown if shown.endswith("/") else shown + "/"
    data = os.path.join(folder, "data")
    ca = load("check_api", CHECK_PY)
    name = ca.api_name(service)
    decisions = os.path.join(data, "decisions.md")
    fails, ok = [], True
    if os.path.isfile(decisions):
        code, lines = run(DECISIONS_PY, "page", decisions, os.path.join(data, "decide.html"))
        if code not in (0, 1):  # decide.html's FAILs are decisions.md's form, design-system's check to report
            fails.append(f"FAIL decisions.py page: {lines[-1] if lines else 'no output'}")
            ok = False
    code, lines = run(CHECK_PY, folder, service, rnd.rstrip("/") or "/", req_folder)
    last = lines[-1] if lines else "no output"
    fails += [f"FAIL check-api.py: {l[5:]}" for l in lines[:-1] if l.startswith("FAIL ")]
    if code != 0 or last != "FAILS: 0":
        ok = False
        if not last.startswith("FAILS: "):
            fails.append(f"FAIL check-api.py: {last}")
    api, questions = None, []
    try:
        with open(os.path.join(data, name), encoding="utf-8") as f:
            api, _ = ca.parse(f.read())
    except OSError:
        pass
    try:
        with open(decisions, encoding="utf-8") as f:
            questions = load("decisions", DECISIONS_PY).parse(f.read())["questions"]
    except OSError:
        pass
    rests = {m.group(1) for _, r in (ca.refs(api) if api else []) for m in re.finditer(r"\b(Q\d+) ", r + " ")}
    opened = [q for q in questions if q.get("Status") == "open" and q["id"] in rests]
    out = fails + [f"File: {shown}data/{name}"]
    out += [f"{q['id']}: {q.get('Question', '')} Pick: {q.get('Pick', '')}" for q in opened]
    out += [f"{c['name']}: {', '.join(ep['name'] for ep in c['endpoints'])}" for c in (api["components"] if api else [])]
    out += [f"check-api.py: {last}", "Ready: yes" if ok and not opened else "Ready: no"]
    return out, ok


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) != 4:
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(*args)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
