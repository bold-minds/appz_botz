#!/usr/bin/env python3
"""Finish the system design: build the system page and the decision page, run the check, and print the reply's
fixed lines.

Usage: python3 finish.py <folder> <round> <requirements folder> [--app-colour <#hex>] [--ids <A<n>,A<n>,...>]
  folder:              holds data/system.md, its drawings (data/level-1.svg, data/level-2-<service>.svg), each API
                       design-api wrote (data/api-<service>.md) and data/decisions.md
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md
  requirements folder: holds data/requirements.md, from write-requirements
  --ids:               the requirements added or changed since the system was written; passed to check-system.py

Runs, in order, each as its own command would:
  decisions.py page <folder>/data/decisions.md <folder>/data/decide.html
  system_page.py <folder>/data/system.md <folder>/data/system.html
  check-system.py <folder> <round> <requirements folder>
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Files: <folder>/data/
  Publish: system.html; decide.html with the db capability    when decisions.md holds an open question;
  Publish: system.html; nothing to decide                     when it holds none
  Q<n>: <Question> Pick: <Pick>                               one per open question in decisions.md, in file order
  <service>: <its components, comma-separated>                one per Level 2 in system.md, in order
  check-system.py: <its last line>
  Ready: yes | no                     yes only when the check passes and no question in decisions.md is open
The folder is printed as given. Exits 1 when the check's last line isn't `FAILS: 0`, or a step fails.
It is the last thing run: after any change to data/system.md, a drawing, an API or data/decisions.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
SYSTEM_PAGE = os.path.join(HERE, "system_page.py")
CHECK_PY = os.path.join(HERE, "check-system.py")
PUBLISH = "Publish: system.html; decide.html with the db capability"
NOTHING = "Publish: system.html; nothing to decide"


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


def parts(path):
    """`<service>: <its components>` for each Level 2 in system.md, as system_page.py reads it."""
    try:
        with open(path, encoding="utf-8") as f:
            sysm = load("system_page", SYSTEM_PAGE).parse(f.read())
    except OSError:
        return []
    return [f"{lv['service']}: {', '.join(c['name'] for c in lv['components'])}" for lv in sysm["levels"]]


def finish(folder, rnd, req_folder, colour=None, ids=None):
    """(the lines to print, whether every step passed)."""
    # the folder as the caller gave it; run from inside it (`.`, `..`), it says nothing to the caller, so its full path
    shown = folder if os.path.normpath(folder) not in (".", "..") and not folder.startswith(("./", "../")) \
        else os.path.abspath(folder)
    shown = shown if shown.endswith("/") else shown + "/"
    data = os.path.join(folder, "data")
    md, decisions = os.path.join(data, "system.md"), os.path.join(data, "decisions.md")
    rnd = rnd.rstrip("/") or "/"
    fails, lasts, ok = [], [], True
    for name, script, args, passed in (
            ("decisions.py page", DECISIONS_PY, ["page", decisions, os.path.join(data, "decide.html")], None),
            ("system_page.py", SYSTEM_PAGE, [md, os.path.join(data, "system.html")]
             + (["--app-colour", colour] if colour else []), None),
            ("check-system.py", CHECK_PY, [folder, rnd, req_folder] + (["--ids", ids] if ids else []), "FAILS: 0")):
        code, lines = run(script, *args)
        last = lines[-1] if lines else "no output"
        if passed is None:
            # decide.html's FAILs are decisions.md's form, which check-system.py reports; only a crash is its own.
            # system_page.py fails when it can't build the page.
            if (name == "system_page.py" and code != 0) or code not in (0, 1):
                fails.append(f"FAIL {name}: {last}")
                ok = False
            continue
        fails += [f"FAIL {name}: {l[5:]}" for l in lines[:-1] if l.startswith("FAIL ")]
        if code != 0 or last != passed:
            ok = False
            if not lines or not last.startswith("FAILS: "):
                fails.append(f"FAIL {name}: {last}")
        lasts.append(f"{name}: {last}")
    opened = [q for q in questions(decisions) if q.get("Status") == "open"]
    out = fails + [f"Files: {shown}data/", PUBLISH if opened else NOTHING]
    out += [f"{q['id']}: {q.get('Question', '')} Pick: {q.get('Pick', '')}" for q in opened]
    out += parts(md) + lasts + ["Ready: yes" if ok and not opened else "Ready: no"]
    return out, ok


if __name__ == "__main__":
    args = sys.argv[1:]
    opts = {}
    for flag in ("--app-colour", "--ids"):
        if flag in args:
            i = args.index(flag)
            opts[flag] = args[i + 1] if i + 1 < len(args) else None
            args = args[:i] + args[i + 2:]
    if len(args) != 3 or None in opts.values():
        print(__doc__)
        sys.exit(2)
    lines, ok = finish(*args, colour=opts.get("--app-colour"), ids=opts.get("--ids"))
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
