#!/usr/bin/env python3
"""Check a task pull request's staff review: facts, not prose. The findings and their handling stay in the task's
folder, never on the pull request; each finding answered by address-review's round, the fixes pushed, the round's one
summary line in the description, then the pull request ready and the owner asked.

Usage: python3 check-staff.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                              <requirements folder> <round> <repo> <base> <owner>/<name>
  (write-code's ten arguments, then the app's GitHub repository)

Reads <tasks folder>/T<n>/staff/findings.md, the round of address-review --staff (<tasks folder>/T<n>/review-<r>/,
its review.json saying "staff": true), and GitHub through `gh`, as the App when one is configured (write-pr's
app_token.py); the owner is the signed-in gh user, read without the App's token.

Prints each FAIL, one per broken fact, each starting with its kind, then `FAILS: <n>` last; exits 1 when n > 0:
  inputs:   write-code's Missing: lines; report.md with no commit; no pr.md; no line for the task in issues.md; no
            open pull request from task/m<N>-t<n>
  findings: no findings.md, or one not in its form (`# Findings: M<N> T<n>, pull request #<pr>, on <sha>`, then
            ``- `<file>:<line>`: <why>``, ``- `<file>`: <why>`` or `- <why>`, one a line, or the one line `Nothing.`),
            or for another task or pull request
  off:      on the pull request, a review or comment carrying staff-review's marks (`<!-- staff-review: … -->`), a
            reply to a finding (`<!-- address-review: staff-<k> -->`), or, with an App, a comment by the App that
            answers none of the owner's comments: findings stay off the pull request
  replies:  a finding with no Reply recorded in the round's review.md
  round:    with findings: no round of address-review --staff; each FAIL its check-review.py --staff prints
  head:     a finding sorted fix, and the pull request's head still the commit findings.md is on
  summary:  the description without write-pr's staff line matching the round's counts (`Staff review: <k> findings,
            <f> fixed…`, or `Staff review: nothing found.`), or without a line for each question to the owner; the
            round not answered yet
  ready:    the pull request still a draft; with an App, the owner's review not requested
  order:    the pull request marked ready, or the owner asked, before its head's commit was made (before the round's
            fixes)
"""
import datetime
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
CHECK_REVIEW = os.path.join(SKILLS, "address-review", "scripts", "check-review.py")
CHECK_STORY = os.path.join(SKILLS, "write-stories", "scripts", "check-story.py")
CHECK_PR = os.path.join(SKILLS, "write-pr", "scripts", "check-pr.py")

HEAD = re.compile(r"^# Findings: M(\d+) (T\d+), pull request #(\d+), on ([0-9a-f]{40})$")
FINDING = re.compile(r"^- (?:`([^`:]+?)(?::(\d+))?`: )?(\S.*)$")
NOTHING = "Nothing."
QUESTION = "What would a Staff Software Engineer reviewing this PR find weird or wrong?"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", CHECK_REVIEW)
read, git, given, plain = cr.read, cr.git, cr.given, cr.plain


def args_of(argv):
    """write-code's ten arguments and the repository, or None for a usage error."""
    a = list(argv)
    if len(a) != 11 or not a[3].isdigit() or a[10].count("/") != 1 or not re.fullmatch(r"T\d+", a[1]):
        return None
    a[7] = a[7].rstrip("/") or "/"
    return a


def staff_args(a):
    """address-review's arguments for the round of findings."""
    return a[:11] + ["--staff"]


def folder_of(a):
    return os.path.join(a[0], a[1], "staff")


def branch_of(a):
    return f"task/m{a[3]}-{a[1].lower()}"


# ---- findings.md ----------------------------------------------------------------------------------------------------
def parse_findings(text):
    """findings.md: ({n, tid, pr, sha}, [{k, path, line, why}], FAILs)."""
    lines = [l.rstrip() for l in (text or "").splitlines() if l.strip()]
    m = HEAD.match(lines[0]) if lines else None
    if not m:
        return None, [], ["findings: the first line isn't `# Findings: M<N> T<n>, pull request #<pr>, on <sha>`"]
    head = {"n": int(m.group(1)), "tid": m.group(2), "pr": int(m.group(3)), "sha": m.group(4)}
    body = lines[1:]
    if body == [NOTHING]:
        return head, [], []
    out, fails = [], []
    for l in body:
        f = FINDING.match(l)
        if not f:
            fails.append(f"findings: a line not ``- `<file>:<line>`: <why>``, ``- `<file>`: <why>``, `- <why>` or "
                         f"`{NOTHING}` alone: {l[:60]}")
            continue
        out.append({"k": len(out) + 1, "path": f.group(1), "line": int(f.group(2)) if f.group(2) else None,
                    "why": plain(f.group(3))})
    if not out and not fails:
        fails.append(f"findings: no finding and no `{NOTHING}`")
    return head, out, fails


def where(f):
    if not f["path"]:
        return ""
    return f"`{f['path']}{':' + str(f['line']) if f['line'] else ''}`: "


# ---- GitHub ---------------------------------------------------------------------------------------------------------
def events(gh, number):
    return gh.pages(f"/issues/{number}/events")


def when(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def off(gh, number):
    """The FAILs of anything of the staff review on the pull request."""
    lines, reviews, talk = gh.comments(number)
    fails = []
    for v in reviews:
        if "<!-- staff-review: " in (v.get("body") or ""):
            fails.append(f"off: review {v['id']} carries staff-review's marks: findings stay off the pull request")
    for c in lines + talk:
        body = c.get("body") or ""
        keys = cr.MARKED.findall(body)
        if cr.STAFF.search(body) or any(cr.is_finding(k) for k in keys):
            fails.append(f"off: comment {c['id']} holds a finding or its reply: findings stay off the pull request")
        elif gh.bot and (c.get("user") or {}).get("login") == gh.bot and not keys:
            fails.append(f"off: comment {c['id']} by the App answers none of the owner's comments: findings stay off "
                         f"the pull request")
    return fails


# ---- the check ------------------------------------------------------------------------------------------------------
def inputs(a):
    """The Missing: lines of the task and its pull request."""
    p = subprocess.run([sys.executable, cr.CHECK_CODE, "--inputs", *a[:10]], capture_output=True, text=True)
    out = [l for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    if out:
        return out
    tasks, tid = a[0], a[1]
    if not re.search(r"^Commit: `[0-9a-f]{7,40}`", read(os.path.join(tasks, tid, "report.md")) or "", re.M):
        out.append(f"Missing: {given(tasks, tid, 'report.md')}: write-code's report, its ## Built naming a commit")
    if read(os.path.join(tasks, tid, "pr.md")) is None:
        out.append(f"Missing: {given(tasks, tid, 'pr.md')}: write-pr's pull request text")
    if cr.task_issue(tasks, tid) is None:
        out.append(f"Missing: {given(tasks, 'data', 'issues.md')}: a line `- {tid}: #<number> <url>` for {tid}")
    if out:
        return out
    try:
        if cr.GitHub(a[10]).pull(branch_of(a)) is None:
            out.append(f"Missing: {a[10]}: an open pull request from {branch_of(a)}")
    except cr.GitHubError as e:
        out.append(f"Missing: {a[10]}: gh reading it: {e}")
    return out


def check(a, s=None):
    """Every FAIL; s, when given, gathers what finish.py prints."""
    s = {} if s is None else s
    missing = inputs(a)
    if missing:
        return [f"inputs: {l[len('Missing: '):]}" for l in missing]
    text = read(os.path.join(folder_of(a), "findings.md"))
    head, found, bad = parse_findings(text)
    if text is None:
        bad = [f"findings: no {given(a[0], a[1], 'staff', 'findings.md')}: run brief.py, then the reviewer"]
    gh = cr.GitHub(a[10])
    pr = gh.pull(branch_of(a))
    if head and not bad and (head["n"], head["tid"], head["pr"]) != (int(a[3]), a[1], pr["number"]):
        bad = [f"findings: findings.md is for M{head['n']} {head['tid']} #{head['pr']}, not M{a[3]} {a[1]} "
               f"#{pr['number']}"]
    fails = list(bad)
    s.update(pr=pr, gh=gh, findings=found, head=None if bad else head)
    fails += off(gh, pr["number"])
    # the round: every finding answered in it, its reply recorded there
    keys = [f"staff-{f['k']}" for f in found]
    if keys:
        rounds = [x for x in cr.rounds(a[0], a[1]) if cr.is_staff_round(x[1])]
        if not rounds:
            fails.append(f"round: no round of address-review --staff in {given(a[0], a[1])}/")
        else:
            s["round"] = rounds[-1]
            blocks, _, _ = cr.parse_review(read(os.path.join(rounds[-1][1], "review.md")))
            s["replied"] = sum(1 for k in keys if blocks.get(k, {}).get("Reply"))
            s["asks"] = [(k, blocks[k]["Reply"]) for k in keys if "Pick:" in blocks.get(k, {}).get("Reply", "")]
            fails += [f"replies: `{k}` has no Reply recorded in review.md" for k in keys
                      if not blocks.get(k, {}).get("Reply")]
            p = subprocess.run([sys.executable, CHECK_REVIEW, *staff_args(a)], capture_output=True, text=True)
            out = p.stdout.splitlines()
            fails += [f"round: {l[5:]}" for l in out if l.startswith("FAIL ")]
            if not out or not out[-1].startswith("FAILS: "):
                fails.append(f"round: check-review.py --staff: {(p.stderr.strip().splitlines() or ['no output'])[-1]}")
            fixes = [k for k in keys if blocks.get(k, {}).get("Kind") == "fix"]
            if fixes and head and pr["head"]["sha"] == head["sha"]:
                fails.append(f"head: {len(fixes)} findings are fixes, and the pull request's head is still "
                             f"{pr['head']['sha'][:12]}, the commit findings.md is on")
    # the summary: write-pr's one line in the description, from the round
    if not bad:
        want = load("check_pr", CHECK_PR).staff_summary(a[0], a[1])
        if want is None:
            fails.append("summary: the staff round isn't answered yet: a Kind and a Reply in each block")
        else:
            body = pr.get("body") or ""
            got = [f"summary: {f[len('staff: '):]}" for f in load("check_pr", CHECK_PR).staff_fails(body, want)]
            fails += got
            s["summary"] = want[0] if not got else None
    # ready, and the owner asked only after the round's last commit
    owner = s["owner"] = cr.me()
    evs = events(gh, pr["number"])
    asked = [e for e in evs if e.get("event") == "review_requested"
             and (e.get("requested_reviewer") or {}).get("login") == owner]
    readied = [e for e in evs if e.get("event") == "ready_for_review"]
    if pr.get("draft"):
        fails.append("ready: the pull request is still a draft: run open-pr.py --ready")
    if gh.bot and not asked:
        fails.append(f"ready: {owner}'s review isn't requested: run open-pr.py --ready")
    made = git(a[8], "log", "-1", "--format=%cI", pr["head"]["sha"])[1].strip()
    for name, e in (("the pull request was marked ready", readied), ("the owner was asked", asked)):
        if e and made and when(max(x["created_at"] for x in e)) < when(made):
            fails.append(f"order: {name} before {pr['head']['sha'][:12]}, the pull request's head, was made")
    s["asked"] = bool(asked)
    return fails


def main(argv):
    a = args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    try:
        fails = check(a)
    except cr.GitHubError as e:
        fails = [f"github: {e}"]
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
