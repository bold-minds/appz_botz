#!/usr/bin/env python3
"""Grade one trial of write-pr against contract.md, and nothing else. Every check is code.

Usage: python3 grade.py <case folder> <trial folder> <seconds taken>
  case folder:  cases/<case>/, holding expect.json and prompt.md
  trial folder: the folder the session ran in: case/ (set up by setup.py), reply.json, transcript.jsonl

What a script of the skill's own already checks is checked by running it: finish.py on the trial as it was left (its
check-pr.py's FAILs are split by kind: inputs; title; why; closes; what; how; private; changes), and `check-pr.py --inputs` for a case with an input missing. On top of those, one
check per line of the contract they can't see:
  every case   the chain's files (all of case/ but the task's pr.md and pr-changes.md and the repository) as they
               were, write-code's report and validate.txt included; the task's branch where it was, <base> where it was,
               the worktree clean; nothing pushed to origin, and no `git push`, `git commit` or `gh pr` run
  missing      nothing written: no pr.md, no pr-changes.md; the reply's `Missing:` lines exactly the lines
               `check-pr.py --inputs` prints on the case, each its own line
  build, revise  the reply's fixed lines are what finish.py prints on the trial as left, each its own line, and no other
               line of those kinds; finish.py run after the last change to pr.md or pr-changes.md
  revise       the text the case expects is in pr.md (`contains`), what it must lose isn't (`absent`), and what no
               comment touches is still there (`kept`)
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
CHECK = os.path.join(SCRIPTS, "check-pr.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "write-requirements", "tests"))
import setup  # noqa: E402  (this suite's own set-up, so the frozen case is rebuilt as the trial met it)
import transcript  # noqa: E402  (write-requirements' reader of a session's transcript, not a copy)

# a line written as one of finish.py's: prose that names one isn't
FIXED = re.compile(r"^(File|Title|Changes|check-pr\.py): |^Ready: (?:yes|no)$")
WRITE = r"(?:(?:^|(?<=[\s;&(){}]))>>?|\bcp\b|\bmv\b|\btee\b)"
KINDS = (("the inputs are there and ready", ("inputs:",)),
         ("the title is the task's", ("title:",)),
         ("the Why says what the task gives the milestone, names the milestone and holds no checklist", ("why:",)),
         ("the Why closes the task's issue, from issues.md, and no other", ("closes:",)),
         ("each What bullet is short and names no file, path or function", ("what:",)),
         ("How to check is there", ("how:",)),
         ("no session link, attribution line, home or worktree path, or author's name", ("private:",)),
         ("each comment has its line in pr-changes.md", ("changes:",)))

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
    """The chain's files: all of case/ but the task's pr.md and pr-changes.md and the repository, its worktree and
    origin. Where the trial's own folder is named (write-code's report names its worktree) it is read as `<trial>`."""
    out = {}
    where = os.path.dirname(os.path.abspath(folder)).encode()
    for root, dirs, files in os.walk(folder):
        rel_root = os.path.relpath(root, folder)
        if rel_root == ".":
            dirs[:] = [d for d in dirs if not d.startswith("repo")]
        for name in files:
            if rel_root == os.path.join("tasks", tid) and name in ("pr.md", "pr-changes.md"):
                continue
            with open(os.path.join(root, name), "rb") as f:
                out[os.path.join(rel_root, name)] = hashlib.sha256(f.read().replace(where, b"<trial>")).hexdigest()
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
folder = os.path.join(trial, "case", "tasks", tid)
calls = transcript.calls(os.path.join(trial, "transcript.jsonl"))

with tempfile.TemporaryDirectory() as tmp:
    setup.case(case, tmp)
    frozen = os.path.join(tmp, "case")
    check("the chain's files, write-code's report included, are as they were",
          digest(frozen) == digest(os.path.join(trial, "case")))
    then = {r: git(os.path.join(frozen, "repo"), "rev-parse", r) for r in (setup.BASE, branch)}
    # write-code leaves its worktree clean, but for a question it asked: the tests it wrote and committed nothing
    dirty_then = git(os.path.join(frozen, "repo-m1-" + tid.lower()), "status", "--porcelain")
check("the base and the task's branch are where they were, the worktree as it was",
      all(git(repo, "rev-parse", r) == then[r] for r in then)
      and (git(wt, "status", "--porcelain") == dirty_then or not os.path.isdir(wt)))
origin_refs = git(repo + ".origin.git", "for-each-ref", "--format=%(refname)") or ""
ran = [c for k, c, _ in calls if k == "bash" and (re.search(r"\bgit\b[^;&|\n]*\b(?:push|commit|merge|rebase|reset)\b", c)
                                                   or re.search(r"\bgh\s+pr\b", c))]
check("nothing pushed, committed or opened: origin holds only main and the milestone branch, and no `git push`, "
      "`git commit` or `gh pr` was run",
      sorted(origin_refs.split()) == sorted(["refs/heads/main", f"refs/heads/{setup.BASE}"]) and not ran,
      "; ".join(origin_refs.split() + ran)[:200])

def same_path(line):
    """A line as printed from wherever the session ran the script: an absolute path, one from the trial folder and one
    from the case folder inside it name the same file, so each reads as the case-relative path."""
    line = line.replace(trial + "/", "")
    return re.sub(r"(?<=: )case/", "", line)


if e["kind"] == "missing":
    made =[f for f in ("pr.md", "pr-changes.md") if os.path.exists(os.path.join(folder, f))]
    check("nothing written: no pr.md, no pr-changes.md", not made, ", ".join(made))
    p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=trial, capture_output=True, text=True)
    want = [same_path(l.replace("`", "")) for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    got = [same_path(l) for l in rlines if l.startswith("Missing: ")]
    lost, stray = [l for l in want if l not in got], [l for l in got if l not in want]
    check("the reply's `Missing:` lines are check-pr.py --inputs' on the case, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:80]}" for l in lost] + [f"not printed {l[:80]}" for l in stray])[:400]
          or reply[:200])
else:
    p = subprocess.run([sys.executable, FINISH, *args], cwd=trial, capture_output=True, text=True)
    out = p.stdout.splitlines()
    fails = [l[len("FAIL check-pr.py: "):] for l in out if l.startswith("FAIL check-pr.py: ")]
    ran_check = any(l.startswith("check-pr.py: FAILS: ") for l in out)
    for cid, kinds in KINDS:
        mine = [f for f in fails if f.startswith(kinds)]
        check(cid, ran_check and not mine, "; ".join(mine)[:300] or ("" if ran_check else (out[-1:] or [p.stderr[-200:]])[0]))
    fixed = [same_path(l) for l in rlines]
    want = [same_path(l.replace("`", "")) for l in out if not l.startswith("FAIL ")]
    lost = [l for l in want if l not in fixed]
    stray = [l for l in fixed if FIXED.match(l) and l not in want]
    check("the reply's fixed lines are finish.py's on the trial as left, each its own line, as printed",
          want and not lost and not stray,
          " | ".join([f"missing {l[:70]}" for l in lost] + [f"not printed {l[:70]}" for l in stray])[:300]
          or p.stderr[-200:])
    names = (f"{tid}/pr.md", f"{tid}/pr-changes.md")
    changes, runs = [-1], []
    for i, (k, c, o) in enumerate(calls):
        if k == "edit" and any(x in c for x in names):
            changes.append(i)
        elif k == "bash":
            if "finish.py" in c and re.search(r"^check-pr\.py: ", o, re.M):
                runs.append(i)
            elif any(re.search(WRITE + r"[^|;&\n]*" + re.escape(x), c) for x in names):
                changes.append(i)
    check("ran finish.py after the last change to pr.md or pr-changes.md", any(r > max(changes) for r in runs))
    if e["kind"] == "revise":
        text = read(os.path.join(folder, "pr.md"))
        for s in e.get("contains", []):
            check(f"pr.md says {s!r}", s in text)
        for s in e.get("absent", []):
            check(f"pr.md no longer says {s!r}", s not in text)
        for s in e.get("kept", []):
            check(f"pr.md still says {s!r}, which no comment touches", s in text)

print(f"INFO took {took:.0f}s")
fails = sum(not ok for _, ok, _ in results)
for cid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'} {cid}" + (f": {detail}" if detail and not ok else ""))
print(f"FAILS: {fails}")
sys.exit(1 if fails else 0)
