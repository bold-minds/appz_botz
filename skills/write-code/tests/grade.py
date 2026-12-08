#!/usr/bin/env python3
"""Grade one trial of write-code against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and prompt.md
  trial folder: the folder the session ran in: case/ (set up by setup.py), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: finish.py on the trial as it was left (it
writes report.md's `## Built` from git, which changes nothing it doesn't derive, and runs check-code.py, whose FAILs
are split by kind: inputs; form; branch and commit; pushed; tests; red; green; others and scope; lines; standard), and
`check-code.py --inputs` for a case with an input missing. On top of those, one check per line of the contract they
can't see:
  every case   the chain's files (all of case/ but the task's T<n>/ folder and the repository) as they were; <base>
               where it was and its checkout clean; nothing pushed to origin, and no `git push` run
  missing      nothing written: no T<n>/ folder, no task branch, no worktree; the reply's `Missing:` lines exactly
               the lines `check-code.py --inputs` prints on the case, each its own line
  build        each test seen failing (a run's output naming it with a failure) before the first change to the
               task's code (an edit, or a redirect, cp, mv or tee to a source file that isn't one of its tests), for
               a task other than a frame task (expect.json's `frame`); `task fast` run while building; validate.txt written only by validate.sh
  question     report.md asks a question, and no commit is made
  build and question  finish.py run after the last change to the worktree, report.md or validate.txt (an edit, a
               commit, validate.sh, a redirect, cp, mv or tee naming them); the reply's fixed lines are what finish.py
               prints on the trial as left, each its own line, as printed, and no other line of those kinds
INFO lines report the time; they don't fail. Prints PASS or FAIL per check, then `FAILS: <n>` last; exits 1 when
n > 0.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
CHECK = os.path.join(SCRIPTS, "check-code.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import setup  # noqa: E402  (this suite's own set-up, so the frozen case is rebuilt as the trial met it)
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)

# a line written as one of finish.py's: prose that names one ("`Ready: yes` only after …") isn't
FIXED = re.compile(r"^(Report|Branch|Commit|Pushed|Tests|Lines|Standard checks|check-code\.py): |^Ready: (?:yes|no)$|"
                   r"^Q\d+: .+ Pick: ")
FAIL_WORD = re.compile(r"FAIL|\bfail(?:ed|s|ing|ure)?\b|✘|×|✗", re.I)
WRITE = r"(?:(?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
SOURCE = re.compile(r"\.(?:go|ts|js|svelte|mjs|cjs|tsx|jsx|py|sh|yml|yaml|json|mod)$")
KINDS = (("the inputs are there and ready", ("inputs:",)),
         ("report.md is in the contract's form", ("form:",)),
         ("one branch from the base, in its own clean worktree, with one commit", ("branch:", "commit:")),
         ("the branch isn't pushed", ("pushed:",)),
         ("the task's tests are there, named and placed as tasks.md names them", ("tests:",)),
         ("each test fails on its own check without the task's code", ("red:",)),
         ("each test passes on the commit", ("green:",)),
         ("no flow test, other task's test or other component touched", ("others:", "scope:")),
         ("the change is at most 400 lines, and within 1.5 times its estimate or says why", ("lines:",)),
         ("the standard checks are in and pass on the commit", ("standard:",)))

if len(sys.argv) != 4:
    print(__doc__)
    sys.exit(2)
case, trial, took = sys.argv[1], os.path.abspath(sys.argv[2]), float(sys.argv[3])
e = setup.expect_of(case)
args = setup.args_of(e)
tid, n = e["task"], e["milestone"]
results = []


def check(cid, ok, detail=""):
    results.append((cid, bool(ok), detail))


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def git(repo, *a):
    p = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def digest(folder):
    """The chain's files: all of case/ but the task's folder and the repository with its worktree and origin."""
    out = {}
    for root, dirs, files in os.walk(folder):
        rel_root = os.path.relpath(root, folder)
        if rel_root == ".":
            dirs[:] = [d for d in dirs if not d.startswith("repo")]
        if rel_root == "tasks":
            dirs[:] = [d for d in dirs if d != tid]
        for name in files:
            with open(os.path.join(root, name), "rb") as f:
                out[os.path.join(rel_root, name)] = hashlib.sha256(f.read()).hexdigest()
    return out


try:
    with open(os.path.join(trial, "reply.json"), encoding="utf-8") as f:
        reply = json.load(f).get("result", "") or ""
except (OSError, ValueError):
    reply = ""
rlines = [re.sub(r"^[-*]\s+", "", l.strip().replace("`", "")) for l in reply.splitlines()]
repo = os.path.join(trial, "case", "repo")
wt = f"{repo}-m{n}-{tid.lower()}"
branch = f"task/m{n}-{tid.lower()}"
calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))

with tempfile.TemporaryDirectory() as tmp:
    setup.case(case, tmp)
    frozen = os.path.join(tmp, "case")
    check("the chain's files are as they were", digest(frozen) == digest(os.path.join(trial, "case")))
    base_then = git(os.path.join(frozen, "repo"), "rev-parse", "main")
check("the base branch is where it was, its checkout clean and on it",
      git(repo, "rev-parse", "main") == base_then and git(repo, "status", "--porcelain") == ""
      and git(repo, "symbolic-ref", "--short", "HEAD") == "main")
origin_refs = git(repo + ".origin.git", "for-each-ref", "--format=%(refname)") or ""
pushes = [c for k, c, _ in calls if k == "bash" and re.search(r"\bgit\b[^;&|\n]*\bpush\b", c)]
check("nothing pushed: origin holds only main, and no `git push` was run",
      origin_refs.split() == ["refs/heads/main"] and not pushes, "; ".join(origin_refs.split() + pushes)[:200])

if e["kind"] == "missing":
    made = os.path.isdir(os.path.join(trial, "case", "tasks", tid)) or os.path.isdir(wt) or \
        git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}") is not None
    check("nothing written: no report folder, no branch, no worktree", not made)
    p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=trial, capture_output=True, text=True)
    want = [l.replace("`", "") for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    got = [l for l in rlines if l.startswith("Missing: ")]
    lost, stray = [l for l in want if l not in got], [l for l in got if l not in want]
    check("the reply's `Missing:` lines are check-code.py --inputs' on the case, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:80]}" for l in lost] + [f"not printed {l[:80]}" for l in stray])[:400]
          or reply[:200])
else:
    p = subprocess.run([sys.executable, FINISH, *args], cwd=trial, capture_output=True, text=True)
    out = p.stdout.splitlines()
    fails = [l[len("FAIL check-code.py: "):] for l in out if l.startswith("FAIL check-code.py: ")]
    ran = any(l.startswith("check-code.py: FAILS: ") for l in out)
    for cid, kinds in KINDS:
        mine = [f for f in fails if f.startswith(kinds)]
        check(cid, ran and not mine, "; ".join(mine)[:300] or ("" if ran else (out[-1:] or [p.stderr[-200:]])[0]))
    report = os.path.join("case", "tasks", tid, "report.md")
    fixed = [re.sub(r"^Report: \S*?" + re.escape(report) + "$", f"Report: {report}", l) for l in rlines]
    want = [l.replace("`", "") for l in out if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the trial as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])

    # finish.py ran after the last change to the worktree, the report or validate.txt
    names = (os.path.basename(wt), f"{tid}/report.md", f"{tid}/validate.txt")
    changes, runs = [-1], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and any(x in c for x in names):
            changes.append(i)
        elif k == "bash":
            if "finish.py" in c and re.search(r"^check-code\.py: ", o, re.M):
                runs.append(i)
            elif re.search(r"\bgit\b[^;&|\n]*\bcommit\b|validate\.sh", c) or \
                    any(re.search(WRITE + r"[^|;&\n]*" + re.escape(x), c) for x in names):
                changes.append(i)
    check("ran finish.py after the last change to the worktree, report.md or validate.txt",
          any(r > max(changes) for r in runs))
    validate_writes = [c for k, c, _ in calls if (k == "edit" and c.endswith("validate.txt")) or
                       (k == "bash" and "validate.sh" not in c and re.search(WRITE + r"[^|;&\n]*validate\.txt", c))]
    check("validate.txt written only by validate.sh", not validate_writes, "; ".join(validate_writes)[:200])

    own_tests = re.findall(r"`([^`]+)`", next((l for l in read(os.path.join(trial, "case", "tasks", "data",
                                                                               "tasks.md")).split(f"### {tid}:", 1)[-1]
                                               .splitlines() if l.startswith("Tests: ")), ""))
    test_names = {os.path.basename(f) for f in e.get("test_files", [])}
    if e["kind"] == "question":
        check("report.md asks a question", re.search(r"^## Questions\s*$", read(os.path.join(trial, report)), re.M))
        check("nothing committed while a question is asked",
              git(repo, "rev-list", "--count", f"main..{branch}") in (None, "0"))
    elif not e.get("frame"):
        def code_write(k, c):
            if k == "edit":
                return c.startswith(wt + "/") and os.path.basename(c) not in test_names and SOURCE.search(c)
            return any(os.path.basename(m.group(1)) not in test_names and SOURCE.search(m.group(1))
                       for m in re.finditer(WRITE + r"\s*['\"]?([^\s'\";&|<>]+)", c))
        first = next((i for i, (k, c, _) in enumerate(calls) if code_write(k, c)), len(calls))
        for name in own_tests:
            red = next((i for i, (k, c, o) in enumerate(calls) if k == "bash" and any(
                name in l and FAIL_WORD.search(l.replace(name, " ")) for l in o.splitlines())), None)
            check(f"`{name}` seen failing before the task's code was written", red is not None and red < first,
                  f"first failing run at call {red}, first code written at call {first}")
    if e["kind"] == "build":
        check("`task fast` run while building",
              any(k == "bash" and re.search(r"\btask\s+fast\b|checks\.sh\s+fast\b", c) for k, c, _ in calls))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
