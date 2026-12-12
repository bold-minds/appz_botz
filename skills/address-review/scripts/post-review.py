#!/usr/bin/env python3
"""Post the round's replies on the pull request, as the App when one is configured, and open an issue for each comment
sorted later. The only step that writes to GitHub; run after the fixed commit is pushed and the pull request
refreshed.

Usage: python3 post-review.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                              <requirements folder> <round> <repo> <base> <owner>/<name> <skills repo> [--chat <file>]
       python3 post-review.py <the first eleven> --staff      (staff-review's findings: check-review.py's --staff)

Refuses, with no write call to GitHub, unless check-review.py's facts that hold before posting pass (form, ask,
change, slip, fixes, head, pr): prints `FAIL gate: <each FAIL>` and `FAILS: <n>`.
Then, for each comment of the latest round that no reply carrying its marker answers yet:
  - a later: the issue for it, found by its marker or opened (title: its `Issue:`; body: the comment quoted, the pull
    request it came from and the marker; the task issue's milestone and labels), and added to the Project issues.md
    names; its reply ends `Tracked in #<n>.`;
  - a line comment: its Reply, in its thread;
  - a chat item naming a line comment's thread: the owner's words quoted, then its Reply, in that thread;
  - any other (the review's body, a conversation comment, any other chat item): one comment on the pull request, the
    comment quoted (`> `), then its Reply;
each reply ending with its marker, `<!-- address-review: <key> -->`. A second run posts nothing.
With --staff nothing goes on the pull request: each finding's Reply stays in review.md, and a later's issue says it
came from the task's staff review, not from the pull request.
Prints:
  Replies: <k> posted, <j> there already      or, with --staff,  Replies: none posted, <k> recorded in review.md
  Issues: #<n>, #<n>        or  Issues: none
  FAILS: <n>                last; exits 1 when n > 0
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", os.path.join(HERE, "check-review.py"))
OPEN_PR = os.path.join(cr.SKILLS, "write-pr", "scripts", "open-pr.py")


def quoted(text):
    return "\n".join(f"> {l}" for l in text.splitlines()) + "\n\n"


def issue_for(gh, a, c, b, pr):
    """The later's issue: found by its marker among the repo's issues, or opened; and on the Project."""
    key = c["key"]
    for i in gh.pages("/issues?state=all"):
        if cr.marker(key) in (i.get("body") or "") and "pull_request" not in i:
            return i["number"]
    task = gh.get(f"/issues/{cr.task_issue(a[0], a[1])}")
    # a finding's issue names the task, not its pull request, which would show it there
    source = f"From the staff review of M{a[3]} {a[1]}." if a[13] else f"From the review of #{pr['number']}."
    body = {"title": b["Issue"], "body": f"{quoted(c['text'])}{source}\n\n{cr.marker(key)}",
            "labels": [l["name"] for l in task.get("labels", [])]}
    if task.get("milestone"):
        body["milestone"] = task["milestone"]["number"]
    issue = gh.call("POST", f"/repos/{gh.repo}/issues", body)
    project = next((l[len("Project: "):].strip() for l in (cr.read(os.path.join(a[0], "data", "issues.md")) or "")
                    .splitlines() if l.startswith("Project: ")), None)
    if project:  # on the board, as open-pr.py puts a pull request there
        op = load("open_pr", OPEN_PR)
        op.TOKEN = gh.token
        owner, name = gh.repo.split("/")
        try:
            projects = op.graphql(op.REPO_Q, o=owner, n=name)["repository"]["projectsV2"]["nodes"]
            board = next((x for x in projects if x["url"] == project), None)
            if board and issue["node_id"] not in op.held(board["id"]):
                op.graphql(op.ADD_Q, p=board["id"], c=issue["node_id"])
        except op.Stop as e:
            raise cr.GitHubError(f"the Project: {e.what}")
    return issue["number"]


def post(a):
    s = cr.state(a)
    if s is None:
        return [f"FAIL gate: no round in {cr.given(a[0], a[1])}/: run read-review.py"], 1
    gate = cr.pre_post(a, s)
    if gate:
        return [f"FAIL gate: {f}" for f in gate], len(gate)
    gh, pr = s["gh"], s["pr"]
    if a[13]:  # findings stay off the pull request: each reply stays in review.md; a later still gets its issue
        issues = [issue_for(gh, a, c, s["blocks"][c["key"]], pr) for c in s["data"]["comments"]
                  if s["blocks"][c["key"]].get("Kind") == "later"]
        return [f"Replies: none posted, {len(s['data']['comments'])} recorded in review.md",
                f"Issues: {', '.join(f'#{i}' for i in issues) if issues else 'none'}"], 0
    lines, _, talk = gh.comments(pr["number"])
    have = cr.replies_of(lines, talk)
    done, there, issues = 0, 0, []
    for c in s["data"]["comments"]:
        b = s["blocks"][c["key"]]
        if b.get("Kind") == "later":
            issues.append(issue_for(gh, a, c, b, pr))
        if have.get(c["key"]):
            there += 1
            continue
        reply = b["Reply"] + (f" Tracked in #{issues[-1]}." if b.get("Kind") == "later" else "")
        reply += f"\n\n{cr.marker(c['key'])}"
        if c["kind"] == "chat" and c.get("thread"):  # it answers a line comment's thread: its reply goes there
            gh.call("POST", f"/repos/{gh.repo}/pulls/{pr['number']}/comments/{c['thread']}/replies",
                    {"body": quoted(c["text"]) + f"(in chat, {c['date']})\n\n" + reply})
        elif c["kind"] == "line":
            gh.call("POST", f"/repos/{gh.repo}/pulls/{pr['number']}/comments/{c['thread']}/replies", {"body": reply})
        else:
            where = f"(in chat, {c['date']}, on `{c['path']}`)\n\n" if c["kind"] == "chat" else ""
            gh.call("POST", f"/repos/{gh.repo}/issues/{pr['number']}/comments",
                    {"body": quoted(c["text"]) + where + reply})
        done += 1
    return [f"Replies: {done} posted, {there} there already",
            f"Issues: {', '.join(f'#{i}' for i in issues) if issues else 'none'}"], 0


def main(argv):
    a = cr.args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    try:
        out, n = post(a)
    except cr.GitHubError as e:
        out, n = [f"FAIL github: {e}"], 1
    print("\n".join(out + [f"FAILS: {n}"]))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
