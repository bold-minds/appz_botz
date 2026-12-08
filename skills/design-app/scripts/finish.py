#!/usr/bin/env python3
"""Finish a design round: build what the caller publishes, run the round's check, and print the reply's fixed lines.

Usage: python3 finish.py <round folder> [--decisions-link <url>]
  round folder: <design folder>/round-<N>/, as check-design.py reads it.
  --decisions-link: the decision page's address, passed to board.py.

Runs, in order, each as its own command would:
  write-requirements' `decisions.py page <round>/decisions.md <round>/decide.html` (when decisions.md is there);
  `board.py <round>` (with --decisions-link when given);
  `check-design.py <round>`.
Prints what failed first, one `FAIL <script>: <what>` line each, then the reply's fixed lines:
  Round: <round>/
  Board: <round>/board-writes.json
  Decision page: <round>/decide.html
  <P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>     one per open item in decisions.md, in file order
  Approved: <yes|no>: <...>                             `check-design.py --approved <round>`'s line
  check-design.py: <its last line>
The round's path is printed as given. Exits 1 when a step fails or check-design.py's last line isn't `FAILS: 0`.
It is the last thing run on a round: after any change to the round or said.md, run it again.
"""
import contextlib
import importlib.util
import io
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD_PY = os.path.join(HERE, "board.py")
CHECK_PY = os.path.join(HERE, "check-design.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")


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


def open_items(path):
    spec = importlib.util.spec_from_file_location("decisions", DECISIONS_PY)
    dec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dec)
    with open(path, encoding="utf-8") as f:
        d = dec.parse(f.read())
    return [f"{i['id']}: {i.get('Proposal') or i.get('Question', '')} Pick: {i.get('Pick', '')}"
            for i in d["proposals"] + d["questions"] if i.get("Status") == "open"]


def finish(rnd, link=None):
    """(the lines to print, whether every step passed)."""
    shown = rnd if rnd.endswith("/") else rnd + "/"
    rnd = rnd.rstrip("/") or "/"
    fails, ok = [], True
    decisions = os.path.join(rnd, "decisions.md")
    if os.path.isfile(decisions):
        # its FAILs are decisions.md's form, which check-design.py reports too; only a crash is its own
        code, lines = run(DECISIONS_PY, "page", decisions, os.path.join(rnd, "decide.html"))
        if code not in (0, 1):
            fails.append(f"FAIL decisions.py page: {lines[-1] if lines else 'no output'}")
            ok = False
    code, lines = run(BOARD_PY, rnd, *(["--decisions-link", link] if link else []))
    if code != 0:
        last = lines[-1] if lines else "no output"
        fails.append(f"FAIL board.py: {last[5:] if last.startswith('FAIL ') else last}")
        ok = False
    code, lines = run(CHECK_PY, rnd)
    fails += [f"FAIL check-design.py: {l[5:]}" for l in lines if l.startswith("FAIL ")]
    last = lines[-1] if lines else "no output"
    ok = ok and code == 0 and last == "FAILS: 0"
    out = fails + [f"Round: {shown}", f"Board: {shown}board-writes.json", f"Decision page: {shown}decide.html"]
    out += open_items(decisions) if os.path.isfile(decisions) else []
    _, approved = run(CHECK_PY, "--approved", rnd)
    out.append(approved[-1] if approved else "Approved: no: check-design.py --approved printed nothing")
    out.append(f"check-design.py: {last}")
    return out, ok


def main(argv):
    args, link = [], None
    it = iter(argv)
    for a in it:
        if a == "--decisions-link":
            link = next(it, None)
            if link is None:
                return None
        elif a.startswith("-"):
            return None
        else:
            args.append(a)
    if len(args) != 1:
        return None
    return finish(args[0], link)


if __name__ == "__main__":
    done = main(sys.argv[1:])
    if done is None:
        print(__doc__)
        sys.exit(2)
    lines, ok = done
    print("\n".join(lines))
    sys.exit(0 if ok else 1)
