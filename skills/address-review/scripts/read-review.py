#!/usr/bin/env python3
"""Read the owner's review of a task's pull request, and any review feedback given in chat, into a review round:
every comment not yet answered, with its file, line, thread and the review's state. Reads only: nothing is posted.

Usage: python3 read-review.py [--inputs] <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                              <requirements folder> <round> <repo> <base> <owner>/<name> <skills repo> [--chat <file>]
       python3 read-review.py [--inputs] <the first eleven> --staff

--inputs prints each `Missing: <what>: <what it must be>` line, or `Inputs: ready`; exits 1 while anything is missing:
write-code's own Missing: lines (check-code.py --inputs); report.md with no commit in its `## Built`; no pr.md; no
line for the task in <tasks folder>/data/issues.md; the skills repo (not with --staff) not a git repository holding
skills/write-code/SKILL.md with a clean worktree; the chat file not in its form (`- <Month> <day>, <year>, <where>:
<the owner's words>`, one item a line), or a chat item whose <where> names a thread (`thread <comment id>` or
`line-<comment id>`) that isn't a line comment on the pull request; no open pull request from task/m<N>-t<n> on
<owner>/<name>.

Otherwise reads, through `gh` (as the App when one is configured), the pull request's line comments, reviews and
conversation comments, and keeps each one by a person (not a bot, not the App) that no reply carrying its marker
answers yet, and each chat item no reply answers yet. Each is a comment of the round, keyed `line-<id>`,
`review-<id>`, `talk-<id>` or `chat-<7 hex>`. Anything marked by staff-review (`<!-- staff-review: <k> -->`) is never
the owner's comment. A chat item naming a thread keeps that thread's first comment as its `thread`, so its reply goes
there.
With --staff the round's comments are staff-review's findings instead, read from <tasks folder>/T<n>/staff/findings.md
(never from the pull request: findings stay off it), each line a comment keyed `staff-<k>`, its text the line as
given, less its `- `; a finding a staff round already holds is not read again; review.json says `"staff": true`.
--inputs then also needs findings.md there, in its form (staff-review's check-staff.py reads it), for this task and
its open pull request; and, without --staff, the skills repo's origin on GitHub.
The round is <tasks folder>/T<n>/review-<r>/, numbered across both kinds. A new one starts when the last round's
comments are all in the log (<tasks folder>/reviews.md), or the last round is of the other kind; then the last
round's comments.md, pr-changes.md and fixes.md move into its folder. Else the last round goes on, gaining any new
comment.
Writes the round's review.json (the pull request, its head, the review's state, each comment) and review.md (a
block per comment, its Comment and Where filled; Kind, Cause, Change and Reply left for the caller, a block already
filled kept as it is), and <tasks folder>/T<n>/comments.md (`<key>: <comment>`, one a line, for write-pr's revise).
With no comment to answer, writes nothing.

Prints, each on its own line:
  Round: <tasks folder>/T<n>/review-<r>     or  Round: none
  PR: <url>
  Head: <sha>
  State: <the latest review's state> by <login>     or  State: none
  Comments: <k>: <key>, <key>
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", os.path.join(HERE, "check-review.py"))


def inputs(a, gh=None):
    tasks, tid, n, skills, chat = a[0], a[1], int(a[3]), a[11], a[12]
    p = subprocess.run([sys.executable, cr.CHECK_CODE, "--inputs", *a[:10]], capture_output=True, text=True)
    out = [l for l in p.stdout.splitlines() if l.startswith("Missing: ")]
    if out:
        return out
    report = cr.read(os.path.join(tasks, tid, "report.md")) or ""
    if not re.search(r"^Commit: `[0-9a-f]{7,40}`", report, re.M):
        out.append(f"Missing: {cr.given(tasks, tid, 'report.md')}: write-code's report, its ## Built naming a commit")
    if cr.read(os.path.join(tasks, tid, "pr.md")) is None:
        out.append(f"Missing: {cr.given(tasks, tid, 'pr.md')}: write-pr's pull request text")
    if cr.task_issue(tasks, tid) is None:
        out.append(f"Missing: {cr.given(tasks, 'data', 'issues.md')}: a line `- {tid}: #<number> <url>` for {tid}")
    if not a[13]:
        code, top = cr.git(skills, "rev-parse", "--show-toplevel")
        if code != 0 or not os.path.isfile(os.path.join(skills, "skills", "write-code", "SKILL.md")) \
                or cr.git(skills, "status", "--porcelain")[1].strip():
            out.append(f"Missing: {cr.given(skills)}: a git repository holding skills/write-code/SKILL.md, its "
                       f"worktree clean")
        elif cr.skills_github(skills) is None:
            out.append(f"Missing: {cr.given(skills)}: an origin on GitHub, where its skill changes go as pull requests")
    else:
        where = cr.given(tasks, tid, "staff", "findings.md")
        head, _, bad = staff_findings(a)
        if cr.read(os.path.join(tasks, tid, "staff", "findings.md")) is None:
            out.append(f"Missing: {where}: staff-review's findings")
        elif head is None or bad:
            out.append(f"Missing: {where}: staff-review's findings, in its form: {bad[0][len('findings: '):]}")
        elif (head["n"], head["tid"]) != (n, tid):
            out.append(f"Missing: {where}: findings for M{n} {tid}, not M{head['n']} {head['tid']}")
    items = []
    if chat is not None:
        items, bad = cr.chat_items(chat)
        out += [f"Missing: {b}" for b in bad]
    if out:
        return out
    try:
        gh = gh or cr.GitHub(a[10])
        pr = gh.pull(f"task/m{n}-{tid.lower()}")
        if pr is None:
            out.append(f"Missing: {a[10]}: an open pull request from task/m{n}-{tid.lower()}")
        elif a[13] and staff_findings(a)[0]["pr"] != pr["number"]:
            out.append(f"Missing: {cr.given(tasks, tid, 'staff', 'findings.md')}: findings on pull request "
                       f"#{pr['number']}, not #{staff_findings(a)[0]['pr']}")
        elif any(x["answers"] for x in items):
            lines = {c["id"] for c in gh.pages(f"/pulls/{pr['number']}/comments")}
            out += [f"Missing: {chat}: `{x['where']}` names no line comment on pull request #{pr['number']}"
                    for x in items if x["answers"] and x["answers"] not in lines]
    except cr.GitHubError as e:
        out.append(f"Missing: {a[10]}: gh reading it: {e}")
    return out


def where_of(c):
    if c["kind"] == "line":
        return f"`{c['path']}:{c['line']}`, thread line-{c['thread']}"
    if c["kind"] == "review":
        return f"the review, {c['state'].lower().replace('_', ' ')}"
    if c["kind"] == "chat":
        return f"`{c['path']}`, in chat, {c['date']}" + (f", thread line-{c['thread']}" if c.get("thread") else "")
    if c["kind"] == "finding":
        return (f"`{c['path']}{':' + str(c['line']) if c['line'] else ''}`" if c["path"] else "the change") + \
            ", in staff-review's findings"
    return "the conversation"


def block(c):
    return (f"## {c['key']}\nComment: \"{c['text']}\"\nWhere: {where_of(c)}\nKind:\nCause:\nChange:\nReply:\n")


def staff_findings(a):
    """staff-review's findings.md: ({n, tid, pr, sha}, [{k, path, line, why}], FAILs), read by its own check."""
    cs = load("check_staff", cr.CHECK_STAFF)
    return cs.parse_findings(cr.read(os.path.join(a[0], a[1], "staff", "findings.md")))


def findings(a):
    """staff-review's findings, from findings.md, that no staff round holds yet: (comments, state). They are never
    on the pull request."""
    cs = load("check_staff", cr.CHECK_STAFF)
    _, found, _ = staff_findings(a)
    seen = {c["key"] for _, folder in cr.rounds(a[0], a[1]) if cr.is_staff_round(folder)
            for c in json.loads(cr.read(os.path.join(folder, "review.json")))["comments"]}
    out = [{"key": f"staff-{f['k']}", "kind": "finding", "text": cr.plain(cs.where(f) + f["why"]),
            "path": f["path"], "line": f["line"]} for f in found]
    return [c for c in out if c["key"] not in seen], "staff-review's findings.md"


def unanswered(gh, pr, chat):
    """The comments of the pull request, and the chat's items, that no marked reply answers: (comments, state)."""
    lines, reviews, talk = gh.comments(pr["number"])
    answered = set(cr.replies_of(lines, talk))
    out = []
    for c in lines:
        body = c.get("body") or ""
        if cr.is_bot(c.get("user"), gh.bot) or cr.MARKED.search(body) or cr.STAFF.search(body):
            continue
        out.append({"key": f"line-{c['id']}", "kind": "line", "id": c["id"], "text": cr.plain(c.get("body")),
                    "path": c.get("path"), "line": c.get("line") or c.get("original_line"),
                    "thread": c.get("in_reply_to_id") or c["id"], "user": c["user"]["login"]})
    roots = {c["id"]: c.get("in_reply_to_id") or c["id"] for c in lines}
    state = "none"
    for v in reviews:
        if cr.is_bot(v.get("user"), gh.bot) or cr.STAFF_REVIEW in (v.get("body") or ""):
            continue
        state = f"{v.get('state', '').lower().replace('_', ' ')} by {v['user']['login']}"
        if cr.plain(v.get("body")):
            out.append({"key": f"review-{v['id']}", "kind": "review", "id": v["id"], "text": cr.plain(v.get("body")),
                        "state": v.get("state", ""), "user": v["user"]["login"]})
    for c in talk:
        if cr.is_bot(c.get("user"), gh.bot) or cr.MARKED.search(c.get("body") or ""):
            continue
        out.append({"key": f"talk-{c['id']}", "kind": "talk", "id": c["id"], "text": cr.plain(c.get("body")),
                    "user": c["user"]["login"]})
    for x in chat:
        c = {"key": x["key"], "kind": "chat", "text": x["words"], "path": x["where"], "date": x["date"]}
        if x["answers"] in roots:
            c["thread"] = roots[x["answers"]]
        out.append(c)
    return [c for c in out if c["key"] not in answered], state


def read_review(a, gh=None):
    tasks, tid, n, chat, staff = a[0], a[1], int(a[3]), a[12], a[13]
    gh = gh or cr.GitHub(a[10])
    pr = gh.pull(f"task/m{n}-{tid.lower()}")
    items = cr.chat_items(chat)[0] if chat else []
    fresh, state = findings(a) if staff else unanswered(gh, pr, items)
    found = cr.rounds(tasks, tid)
    log = cr.read(os.path.join(tasks, "reviews.md")) or ""
    last = found[-1] if found else None
    going_on = False
    if last:
        data = json.loads(cr.read(os.path.join(last[1], "review.json")))
        done = all(cr.log_prefix(tid, data["pr"], last[0], c["key"]) in log for c in data["comments"])
        going_on = not done and bool(data.get("staff")) == staff
    if going_on:
        r, folder = last
        keep = data["comments"]
        comments = keep + [c for c in fresh if c["key"] not in {x["key"] for x in keep}]
        head = data["head"]
    else:
        if not fresh:
            return [f"Round: none", f"PR: {pr['html_url']}", f"Head: {pr['head']['sha']}", f"State: {state}",
                    "Comments: 0"]
        r = (last[0] + 1) if last else 1
        folder = os.path.join(tasks, tid, f"review-{r}")
        os.makedirs(folder, exist_ok=True)
        if last:
            for name in ("comments.md", "pr-changes.md", "fixes.md"):
                p = os.path.join(tasks, tid, name)
                if os.path.isfile(p):
                    shutil.move(p, os.path.join(last[1], name))
        comments, head = fresh, pr["head"]["sha"]
    data = {"pr": pr["number"], "url": pr["html_url"], "branch": pr["head"]["ref"], "head": head, "state": state,
            "round": r, "comments": comments}
    if staff:
        data["staff"] = True
    with open(os.path.join(folder, "review.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    md = os.path.join(folder, "review.md")
    have, _, _ = cr.parse_review(cr.read(md))
    if os.path.isfile(md):
        text = cr.read(md).rstrip("\n") + "\n"
        text += "".join("\n" + block(c) for c in comments if c["key"] not in have)
    else:
        text = (f"# Review: M{n} {tid}, pull request #{pr['number']}, round {r}\n\nPR: {pr['html_url']}\n"
                f"Head: {head}\nState: {state}\n" + "".join("\n" + block(c) for c in comments))
    with open(md, "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(tasks, tid, "comments.md"), "w", encoding="utf-8") as f:
        f.write("".join(f"{c['key']}: {c['text']}\n" for c in comments))
    shown = tasks.rstrip("/")
    return [f"Round: {shown}/{tid}/review-{r}", f"PR: {pr['html_url']}", f"Head: {head}", f"State: {state}",
            f"Comments: {len(comments)}: {', '.join(c['key'] for c in comments)}"]


def main(argv):
    only = "--inputs" in argv
    a = cr.args_of([x for x in argv if x != "--inputs"])
    if a is None:
        print(__doc__)
        return 2
    missing = inputs(a)
    if only or missing:
        print("\n".join(missing) if missing else "Inputs: ready")
        return 1 if missing else 0
    try:
        print("\n".join(read_review(a)))
    except cr.GitHubError as e:
        print(f"FAIL github: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
