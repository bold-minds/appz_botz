#!/usr/bin/env python3
"""Finish a task's PR text: run check-pr.py and print the reply's fixed lines.

Usage: python3 finish.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                         <requirements folder> <round> <repo> <base>
  (the arguments are check-pr.py's, and write-code's)

When an input is missing (check-pr.py --inputs): prints its `Missing:` lines, exits 1.
Otherwise prints what failed first, one `FAIL check-pr.py: <what>` line each, then:
  File: <tasks folder>/T<n>/pr.md
  Title: <the first line of pr.md>
  Changes: <tasks folder>/T<n>/pr-changes.md                 only when comments.md is there
  check-pr.py: <its last line>
  Ready: yes | no                                            yes only when every check passes
The tasks folder is printed as given. Exits 1 when a check fails.
It is the last thing run: after any change to pr.md or pr-changes.md, run it again.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_PY = os.path.join(HERE, "check-pr.py")


def finish(args):
    tasks, tid = args[0], args[1]
    p = subprocess.run([sys.executable, CHECK_PY, "--inputs", *args], capture_output=True, text=True)
    if p.returncode != 0:
        return [l for l in p.stdout.splitlines() if l.startswith("Missing: ")] or [p.stdout.strip()[-200:]], False
    shown = tasks if os.path.normpath(tasks) not in (".", "..") and not tasks.startswith(("./", "../")) \
        else os.path.abspath(tasks)
    shown = shown.rstrip("/")
    p = subprocess.run([sys.executable, CHECK_PY, *args], capture_output=True, text=True)
    lines = p.stdout.splitlines()
    last = lines[-1] if lines else "no output"
    out = [f"FAIL check-pr.py: {l[5:]}" for l in lines if l.startswith("FAIL ")]
    if not last.startswith("FAILS: "):
        out.append(f"FAIL check-pr.py: {(p.stderr.strip().splitlines() or [last])[-1]}")
    try:
        with open(os.path.join(tasks, tid, "pr.md"), encoding="utf-8") as f:
            title = f.readline().rstrip("\n")
    except OSError:
        title = ""
    out.append(f"File: {shown}/{tid}/pr.md")
    out.append(f"Title: {title}")
    if os.path.isfile(os.path.join(tasks, tid, "comments.md")):
        out.append(f"Changes: {shown}/{tid}/pr-changes.md")
    ok = p.returncode == 0 and last == "FAILS: 0"
    out += [f"check-pr.py: {last}", "Ready: yes" if ok else "Ready: no"]
    return out, ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 10 or not a[3].isdigit():
        print(__doc__)
        sys.exit(2)
    a[7] = a[7].rstrip("/") or "/"
    lines, ok = finish(a)
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
