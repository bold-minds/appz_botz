#!/usr/bin/env python3
"""Check a task pull request's staff review: facts, not prose. The findings posted as one review before the owner was
asked, each answered by address-review's round, the fixes pushed, the pull request ready and the owner asked.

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
            ``- `<file>:<line>`: <why>``, ``- `<file>`: <why>`` or `- <why>`, one a line, or the one line `Nothing.`)
  review:   no review on the pull request carrying `<!-- staff-review: review -->`, or more than one; with an App
            configured, one not by the App; not on findings.md's commit; a finding not on it exactly once (a line
            comment at its file and line, or a line of the review's body), its words not findings.md's, or a mark
            for no finding
  order:    the owner asked for a review, or the pull request marked ready, before the staff review was posted
  replies:  a finding without exactly one reply carrying its address-review marker
  round:    with findings: no round of address-review --staff; each FAIL its check-review.py --staff prints
  head:     a finding sorted fix, and the pull request's head still the commit the review was on
  ready:    the pull request still a draft; with an App, the owner's review not requested
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
CHECK_REVIEW = os.path.join(SKILLS, "address-review", "scripts", "check-review.py")
CHECK_STORY = os.path.join(SKILLS, "write-stories", "scripts", "check-story.py")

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


def diff_lines(repo, base, sha):
    """{path: the lines on the right side of the diff's hunks}: where GitHub takes a line comment."""
    _, text = git(repo, "diff", f"{base}...{sha}")
    out, path, n = {}, None, 0
    for l in text.splitlines():
        if l.startswith("+++ "):
            path = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("@@"):
            n = int(re.match(r"@@ -\S+ \+(\d+)", l).group(1))
        elif path and not l.startswith(("---", "\\")) and l[:1] in (" ", "+"):
            out.setdefault(path, set()).add(n)
            n += 1
    return out


def on_line(f, lines):
    return bool(f["path"] and f["line"] and f["line"] in lines.get(f["path"], set()))


# ---- GitHub ---------------------------------------------------------------------------------------------------------
def me():
    """The signed-in gh user, read without the App's token: the owner who reviews."""
    p = subprocess.run(["gh", "api", "/user"], capture_output=True, text=True)
    if p.returncode != 0:
        raise cr.GitHubError(((p.stderr or p.stdout).strip().splitlines() or ["gh failed"])[0][:200])
    return json.loads(p.stdout)["login"]


def staff_reviews(gh, number):
    return [v for v in gh.pages(f"/pulls/{number}/reviews") if cr.STAFF_REVIEW in (v.get("body") or "")]


def posted_findings(gh, number, review):
    """{k: [(kind, path, line, text)]} of the review's marks: its line comments and its body's lines."""
    out = {}
    for c in gh.pages(f"/pulls/{number}/comments"):
        m = cr.STAFF.search(c.get("body") or "")
        if m and c.get("pull_request_review_id") == review["id"] and not c.get("in_reply_to_id"):
            out.setdefault(int(m.group(1)), []).append(("line", c.get("path"), c.get("line"),
                                                        plain(cr.STAFF.sub("", c["body"]))))
    for l in (review.get("body") or "").splitlines():
        m = cr.STAFF.search(l)
        if m:
            text = plain(cr.STAFF.sub("", l))
            out.setdefault(int(m.group(1)), []).append(("body", None, None, text[2:] if text.startswith("- ") else text))
    return out


def events(gh, number):
    return gh.pages(f"/issues/{number}/events")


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
    fails = []
    head, found, bad = parse_findings(read(os.path.join(folder_of(a), "findings.md")))
    if read(os.path.join(folder_of(a), "findings.md")) is None:
        bad = [f"findings: no {given(a[0], a[1], 'staff', 'findings.md')}: run brief.py, then the reviewer"]
    fails += bad
    gh = cr.GitHub(a[10])
    pr = gh.pull(branch_of(a))
    s.update(pr=pr, gh=gh, findings=found)
    reviews = staff_reviews(gh, pr["number"])
    if len(reviews) != 1:
        fails.append(f"review: {len(reviews)} reviews carry `{cr.STAFF_REVIEW}`, not one: run post-findings.py")
        return fails
    review = s["review"] = reviews[0]
    if gh.bot and (review.get("user") or {}).get("login") != gh.bot:
        fails.append(f"review: the staff review is by {(review.get('user') or {}).get('login')}, not the App")
    if head and review.get("commit_id") != head["sha"]:
        fails.append(f"review: the staff review is on {str(review.get('commit_id'))[:12]}, not findings.md's "
                     f"{head['sha'][:12]}")
    if not bad:
        lines = diff_lines(a[8], a[9], head["sha"]) if head else {}
        got = posted_findings(gh, pr["number"], review)
        for f in found:
            mine = got.get(f["k"], [])
            want = ("line", f["path"], f["line"], f["why"]) if on_line(f, lines) else \
                ("body", None, None, plain(where(f) + f["why"]))
            if mine != [want]:
                fails.append(f"review: finding {f['k']} is on the pull request as {mine[:2]}, not once as "
                             f"{want[0]} `{want[3][:50]}`")
        for k in sorted(set(got) - {f["k"] for f in found}):
            fails.append(f"review: the mark of finding {k}, which findings.md doesn't hold")
    # the order: the staff review before the owner is asked
    owner = s["owner"] = me()
    evs = events(gh, pr["number"])
    asked = [e for e in evs if e.get("event") == "review_requested"
             and (e.get("requested_reviewer") or {}).get("login") == owner]
    readied = [e for e in evs if e.get("event") == "ready_for_review"]
    for name, e in (("the owner was asked for a review", asked), ("the pull request was marked ready", readied)):
        if e and min(x["created_at"] for x in e) < (review.get("submitted_at") or ""):
            fails.append(f"order: {name} before the staff review was posted")
    # the round
    keys = [f"staff-{f['k']}" for f in found]
    if keys:
        ls, _, talk = gh.comments(pr["number"])
        replies = cr.replies_of(ls, talk)
        s["replied"] = sum(1 for k in keys if len(replies.get(k, [])) == 1)
        for k in keys:
            if len(replies.get(k, [])) != 1:
                fails.append(f"replies: `{k}` has {len(replies.get(k, []))} replies, not one")
        rounds = [x for x in cr.rounds(a[0], a[1]) if cr.is_staff_round(x[1])]
        if not rounds:
            fails.append(f"round: no round of address-review --staff in {given(a[0], a[1])}/")
        else:
            s["round"] = rounds[-1]
            p = subprocess.run([sys.executable, CHECK_REVIEW, *staff_args(a)], capture_output=True, text=True)
            out = p.stdout.splitlines()
            fails += [f"round: {l[5:]}" for l in out if l.startswith("FAIL ")]
            if not out or not out[-1].startswith("FAILS: "):
                fails.append(f"round: check-review.py --staff: {(p.stderr.strip().splitlines() or ['no output'])[-1]}")
            blocks, _, _ = cr.parse_review(read(os.path.join(rounds[-1][1], "review.md")))
            s["fixes"] = [k for k in keys if blocks.get(k, {}).get("Kind") == "fix"]
            if s["fixes"] and pr["head"]["sha"] == review.get("commit_id"):
                fails.append(f"head: {len(s['fixes'])} findings are fixes, and the pull request's head is still "
                             f"{pr['head']['sha'][:12]}, the commit the review was on")
    # ready
    if pr.get("draft"):
        fails.append("ready: the pull request is still a draft: run open-pr.py --ready")
    if gh.bot and not asked:
        fails.append(f"ready: {owner}'s review isn't requested: run open-pr.py --ready")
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
