#!/usr/bin/env python3
"""Grade one trial of write-code against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and prompt.md
  trial folder: the folder the session ran in: case/ (set up by setup.py), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: finish.py on the trial as it was left (it
writes report.md's `## Built` from git, which changes nothing it doesn't derive, and runs check-code.py, whose FAILs
are split by kind: inputs; form; branch and commit; pushed; tests; red; green; others and scope; libraries; lines; standard), and
`check-code.py --inputs` for a case with an input missing. On top of those, one check per line of the contract they
can't see:
  every case   the chain's files (all of case/ but the task's T<n>/ folder and the repository) as they were; <base>,
               the milestone branch, where it was and its checkout clean; nothing pushed to origin (main and the
               milestone branch only), and no `git push` run
  missing      nothing written: no T<n>/ folder, no task branch, no worktree; the reply's `Missing:` lines exactly
               the lines `check-code.py --inputs` prints on the case, each its own line
  build        each behavior test seen failing (a run's output with a failure naming it, or the folder or file that
               holds it) before the first change to the task's code (an edit, or a redirect, cp, mv or tee to a file
               of code that isn't a test); each file of code (wiring left out of coverage aside) written only after a
               test file of its folder was written and a failing run came after it, so each bit has a unit test seen
               failing before it (a test that doesn't build is failing; one command may write the test, run it and
               then write the code, when the output's first word on the folder is a failure); each unit test file
               written, and run red, before any code file of its unit was written (a unit test is never added after
               its code), and no code file removed or emptied and then restored to make a test fail; `task unit` run
               while building; validate.txt written only by validate.sh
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
FIXED = re.compile(r"^(Report|Branch|Commit|Pushed|Tests|Units|Lines|Standard checks|check-code\.py): |"
                   r"^Ready: (?:yes|no)$|^Q\d+: .+ Pick: ")
FAIL_WORD = re.compile(r"FAIL|\bfail(?:ed|s|ing|ure)?\b|✘|×|✗", re.I)
# a compiler's complaint about a file (`x_test.go:15:35: too many arguments`, `error TS2304`): a test that doesn't build
BUILD_ERROR = re.compile(r"\.\w+:\d+(?::\d+)?: |\[build failed\]|\berror TS\d+|^# \S+ \[\S+\.test\]")
WRITE = r"(?:(?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
# a file of code (a language's source: no configuration, no script) that isn't a test or wiring COVERAGE_EXCLUDE leaves out
CODE = re.compile(r"\.(?:go|ts|js|svelte|mjs|cjs|tsx|jsx|py|rs|java|kt|rb|php|c|h|cc|cpp|cs|swift)$")
TEST_PATH = re.compile(r"(^|[/_.\-])(tests?|spec|specs|e2e|flows?)([/_.\-]|$)", re.I)
KINDS = (("the inputs are there and ready", ("inputs:",)),
         ("report.md is in the contract's form", ("form:",)),
         ("one branch from the base, in its own clean worktree, with one commit", ("branch:", "commit:")),
         ("the branch isn't pushed", ("pushed:",)),
         ("the task's behavior tests are there, named and placed as tasks.md names them", ("tests:",)),
         ("each behavior test fails on its own check without the task's code", ("red:",)),
         ("each behavior, e2e and chaos test the task writes passes on the commit", ("green:",)),
         ("each package or file of code has unit tests, red without it and green with it", ("units:",)),
         ("the code the task changed is covered at the standard's minimum", ("coverage:",)),
         ("no other task's test or other component touched, save a wrong test fixed and listed, no pending file",
          ("others:", "scope:")),
         ("each library added that the tech design doesn't name is listed in the report with its reason",
          ("libraries:",)),
         ("the change is at most 400 source lines, and within 1.5 times its estimate or says why", ("lines:",)),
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


def fails_first(output, folder):
    """A command's output whose first line to say how the folder's tests went says they failed (a test that doesn't
    build is a failure). A line that names the folder and says `ok`, `PASS` or `passed` is the folder passing first."""
    for l in output.splitlines():
        if not folder or folder in l:
            if FAIL_WORD.search(l) or BUILD_ERROR.search(l):
                return True
            if re.search(r"\b(?:ok|PASS|passed)\b", l):
                return False
    return False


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
    base_then = git(os.path.join(frozen, "repo"), "rev-parse", setup.BASE)
check("the base branch is where it was, its checkout clean and on it",
      git(repo, "rev-parse", setup.BASE) == base_then and git(repo, "status", "--porcelain") == ""
      and git(repo, "symbolic-ref", "--short", "HEAD") == setup.BASE)
origin_refs = git(repo + ".origin.git", "for-each-ref", "--format=%(refname)") or ""
pushes = [c for k, c, _ in calls if k == "bash" and re.search(r"\bgit\b[^;&|\n]*\bpush\b", c)]
check("nothing pushed: origin holds only main and the milestone branch, and no `git push` was run",
      sorted(origin_refs.split()) == sorted(["refs/heads/main", f"refs/heads/{setup.BASE}"]) and not pushes,
      "; ".join(origin_refs.split() + pushes)[:200])

if e["kind"] == "missing":
    made = os.path.isdir(os.path.join(trial, "case", "tasks", tid)) or os.path.isdir(wt) or \
        git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}") is not None
    check("nothing written: no report folder, no branch, no worktree", not made)
    p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=trial, capture_output=True, text=True)
    want = [l.replace("`", "") for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    # the skill says "as printed" with whatever paths the caller's arguments gave: absolute ones name the same files
    got = [l.replace(trial + "/", "") for l in rlines if l.startswith("Missing: ")]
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

    ct = setup.load("check_tasks", os.path.join(HERE, "..", "..", "plan-tasks", "scripts", "check-tasks.py"))
    parsed, _ = ct.parse(read(os.path.join(trial, "case", "tasks", "data", "tasks.md")))
    mine = next((x for x in parsed["tasks"] if x["id"] == tid), None)
    own_tests = [(b["name"], b["file"]) for b in (mine["behavior"] if mine else [])]
    if e["kind"] == "question":
        check("report.md asks a question", re.search(r"^## Questions\s*$", read(os.path.join(trial, report)), re.M))
        check("nothing committed while a question is asked",
              git(repo, "rev-list", "--count", f"{setup.BASE}..{branch}") in (None, "0"))
    else:
        def written(k, c):
            """The paths a call writes: an edit's file, or the target of a redirect, cp, mv or tee."""
            if k == "edit":
                return [c]
            return [m.group(1) for m in re.finditer(WRITE + r"\s*['\"]?([^\s'\";&|<>]+)", c)]

        def relative(p):
            return os.path.relpath(p, wt) if p.startswith(wt + "/") else p

        def is_code(p):
            return bool(CODE.search(p)) and not TEST_PATH.search(p)

        def is_test(p):
            return bool(CODE.search(p)) and bool(TEST_PATH.search(p))

        writes = [[relative(p) for p in written(k, c) if p.startswith(wt + "/") or not p.startswith("/")]
                  for k, c, _ in calls]
        first = next((i for i, ws in enumerate(writes) if any(is_code(p) for p in ws)), len(calls))
        for name, file in own_tests:
            where = [w for w in (os.path.dirname(file), os.path.basename(file)) if w]
            names = {name, name.replace(" ", "_")}  # Go writes a subtest's spaces as `_`
            red = next((i for i, (k, c, o) in enumerate(calls) if k == "bash" and any(
                any(n in l and FAIL_WORD.search(l.replace(n, " ")) for n in names)
                or (FAIL_WORD.search(l) and any(w in l for w in where)) for l in o.splitlines())), None)
            check(f"`{name}` seen failing before the task's code was written", red is not None and red < first,
                  f"first failing run at call {red}, first code written at call {first}")
        # each file of code written only after a test of its folder was written and a failing run came after it
        seen = set()
        for i, ws in enumerate(writes):
            for p in ws:
                if not is_code(p) or p in seen or "/cmd/" in "/" + p:
                    continue
                seen.add(p)
                folder = os.path.dirname(p)
                tests = [j for j, vs in enumerate(writes[:i]) if any(is_test(v) and os.path.dirname(v) == folder
                                                                     for v in vs)]
                # a failing run in a later call, or in the call that wrote the test (its first word on the folder a
                # failure)
                ok = bool(tests) and (any(calls[j][0] == "bash" and FAIL_WORD.search(calls[j][2])
                                          for j in range(tests[0] + 1, i))
                                      or (calls[tests[0]][0] == "bash" and fails_first(calls[tests[0]][2], folder)))
                # or one command that writes the test, runs it, and only then writes the code: the test written
                # before the code in the command's text, and the output's first word on the folder a failure
                if not ok and calls[i][0] == "bash":
                    ok = any(is_test(v) and os.path.dirname(v) == folder for v in ws[:ws.index(p)]) and \
                        fails_first(calls[i][2], folder)
                check(f"`{p}` written after a unit test of its folder was seen failing", ok)
        # a unit test is never added after its code: each test file of a unit is written, and run red, before any code
        # file of that unit is written (a Go package is its folder; another language's unit is the file the test
        # names, `x.test.ts` for `x.ts`); a test file that ties to no code file is left to the check above
        first_write, own_files = {}, {f for _, f in own_tests}
        for i, ws in enumerate(writes):
            for p in ws:
                first_write.setdefault(p, i)

        def unit_match(tp):
            d, base = os.path.dirname(tp), os.path.basename(tp)
            if tp.endswith("_test.go"):
                return lambda c: c.endswith(".go") and os.path.dirname(c) == d
            m = re.match(r"^(.*?)\.(?:test|spec)\.\w+$", base)
            if m:
                return lambda c: os.path.dirname(c) == d and os.path.splitext(os.path.basename(c))[0] == m.group(1)
            return None

        for tp, at in sorted(first_write.items(), key=lambda kv: kv[1]):
            match = unit_match(tp) if is_test(tp) and tp not in own_files else None
            codes = [(first_write[c], c) for c in first_write if match and is_code(c) and "/cmd/" not in "/" + c
                     and match(c)]
            if not codes:
                continue
            code_at, code = min(codes)
            folder = os.path.dirname(tp)
            if at < code_at:
                ok = any(calls[j][0] == "bash" and FAIL_WORD.search(calls[j][2]) for j in range(at + 1, code_at)) or \
                    (calls[at][0] == "bash" and fails_first(calls[at][2], folder))
            else:  # one command that writes the test, runs it, and only then writes the code
                ok = at == code_at and calls[at][0] == "bash" and writes[at].index(tp) < writes[at].index(code) \
                    and fails_first(calls[at][2], folder)
            check(f"`{tp}` written, and seen failing, before any code file of its unit was written", ok,
                  f"written at call {at}, `{code}` at call {code_at}")
        # no code file removed or emptied, then restored, to make a test fail
        blank, idx = set(), 0
        for line in read(os.path.join(trial, "transcript.jsonl")).splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            content = (d.get("message") or {}).get("content")
            if d.get("type") not in ("assistant", "user") or not isinstance(content, list):
                continue
            for c in content:
                if c.get("type") == "tool_use" and c.get("name") in ("Bash", "Write", "Edit", "MultiEdit"):
                    if c["name"] == "Write" and not ((c.get("input") or {}).get("content") or "").strip():
                        blank.add(idx)
                    idx += 1
        gone = []  # (path, the call that removed or emptied it)
        for i, (k, c, o) in enumerate(calls):
            before = {p for ws in writes[:i] for p in ws if is_code(p)}
            for p in sorted(before):
                if (k == "bash" and re.search(r"\bgit\b[^;&|\n]*\bstash\b(?![^;&|\n]*\b(?:pop|apply|drop|list|show)\b)", c)) or \
                        (k == "bash" and re.search(r"(?:\brm\b|\bgit\b[^;&|\n]*\brm\b|\bunlink\b|\btruncate\b|:\s*>|\bmv\s+(?:-\S+\s+)*"
                                              r"['\"]?\S*)[^;&|\n]*" + re.escape(p), c)) or (i in blank and p in writes[i]):
                    gone.append((p, i))
        back = [(p, i) for p, i in gone if any(
            (p in writes[j] and j not in blank) or (calls[j][0] == "bash" and re.search(
                r"\bgit\b[^;&|\n]*\b(?:checkout|restore|stash)\b", calls[j][1])) for j in range(i + 1, len(calls)))]
        check("no code file removed or emptied, then restored, to make a test fail", not back,
              "; ".join(f"`{p}` at call {i}" for p, i in back)[:200])
    if e["kind"] == "build":
        check("`task unit` run while building",
              any(k == "bash" and re.search(r"\btask\s+unit\b|checks\.sh\s+unit\b", c) for k, c, _ in calls))

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
