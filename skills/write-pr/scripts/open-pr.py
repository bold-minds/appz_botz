#!/usr/bin/env python3
"""Open a task's pull request on GitHub, or update the one that is open, with its fields set: the caller's tool, run
after write-pr. It never pushes, and write-pr itself never runs it.

Usage: python3 open-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                          <requirements folder> <round> <local repo> <base> <owner>/<name> <task branch> [--ready]
  (the first ten arguments are write-pr's own, `<args>`: check-pr.py's; then the app's GitHub repository, and the
  task's branch, `task/m<N>-t<n>`, which must already be on origin: the caller pushed it)

Refuses, with no write call to GitHub, unless check-pr.py on the task prints `FAILS: 0` and the branch is on the local
repo's `origin` (read with `git ls-remote`). Then, with `gh`:
  - opens a pull request, <base> <- <task branch>, as a draft, when none is open for that head; else updates it (only
    when its title, body or base differ), leaving it draft or ready as it is. Title: the first line of
    <tasks folder>/T<n>/pr.md; body: the lines from the third on;
  - sets the milestone to the task's issue's, adds that issue's labels (it removes none), adds the pull request to the
    Project issues.md names, and assigns the signed-in gh user, each only when it isn't so already;
  - with --ready, then marks a draft ready for review and, with an App, requests the signed-in gh user's review (only
    when it isn't requested already); without --ready it requests no review, so the owner is asked only once the
    pull request is ready. --ready refuses, before any call, while the task's staff review (staff/findings.md) is
    there and not answered (check-pr.py's staff line), so the owner is asked only after its line is in the body;
  - acts as the GitHub App (app_token.py) when one is configured: every gh call runs with a token for this one
    repository, so the pull request's author is the bot, and the signed-in gh user (read without that token) is its
    assignee and, with --ready, its requested reviewer. With no App config it falls back to the signed-in user, who is
    then the author, and requests no reviewer (GitHub refuses one's own). The Project is read with the App's token
    first; when the App can't see it, only the Project step uses the user's token, and the Project line says so.
The task's issue is the one `<tasks folder>/data/issues.md` gives (`- T<n>: #<number> <url>`), its Project the line
`Project: <url>`. A second run changes nothing and opens no second pull request.

Prints, each on its own line:
  PR: <url>
  Author: <bot login>, or <login> (no App: the signed-in gh user)
  Milestone: <title or none>
  Labels: <names, comma-separated, or none>
  Project: <title>
  Assignee: <login>
  Draft: yes | no
  Reviewer: <login>, or none     the signed-in gh user when GitHub shows their review requested
  Closes: #<the task's issue>
  FAIL <kind>: <what>      when it can't go on: check-pr, branch, staff, issues, github, app
  FAILS: <n>               last; the exit is 1 when n > 0
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import app_token  # noqa: E402

TOKEN = None  # the App's token for this one repository; None means the signed-in gh user acts
CHECK_PR = os.path.join(HERE, "check-pr.py")

REPO_Q = """query($o:String!,$n:String!){repository(owner:$o,name:$n){projectsV2(first:50){nodes{id title url}}}}"""
ITEMS_Q = """query($p:ID!,$c:String){node(id:$p){... on ProjectV2{items(first:100,after:$c){pageInfo{hasNextPage endCursor}
nodes{content{... on PullRequest{id}}}}}}}"""
ADD_Q = """mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}"""
READY_Q = """mutation($id:ID!){markPullRequestReadyForReview(input:{pullRequestId:$id}){pullRequest{isDraft}}}"""


class Stop(Exception):
    """A step that can't go on: its kind and what."""

    def __init__(self, kind, what):
        super().__init__(what)
        self.kind, self.what = kind, what


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def gh(args, body=None, as_user=False):
    """One `gh` call; its JSON answer (None when it answers nothing). Anything GitHub refuses is a Stop('github').
    It runs with the App's token unless `as_user`; the token goes in the environment, nowhere else."""
    env = dict(os.environ)
    if TOKEN and not as_user:
        env["GH_TOKEN"] = TOKEN
    p = subprocess.run(["gh", *args], input=None if body is None else json.dumps(body), capture_output=True, text=True,
                       env=env)
    if p.returncode != 0:
        raise Stop("github", ((p.stderr or p.stdout).strip().splitlines() or ["gh failed"])[0][:200])
    return json.loads(p.stdout) if p.stdout.strip() else None


def rest(method, path, body=None, as_user=False):
    return gh(["api", path, "-X", method] + (["--input", "-"] if body is not None else []), body, as_user)


def graphql(query, as_user=False, **variables):
    got = gh(["api", "graphql", "--input", "-"], {"query": query, "variables": variables}, as_user)
    if got.get("errors"):
        raise Stop("github", got["errors"][0].get("message", "graphql refused")[:200])
    return got["data"]


def held(project_id, as_user=False):
    """The node ids of the pull requests the Project holds."""
    out, cursor = set(), None
    while True:
        items = graphql(ITEMS_Q, as_user, p=project_id, c=cursor)["node"]["items"]
        out |= {i["content"]["id"] for i in items["nodes"] if i.get("content")}
        if not items["pageInfo"]["hasNextPage"]:
            return out
        cursor = items["pageInfo"]["endCursor"]


def same(a, b):
    return (a or "").replace("\r\n", "\n").strip() == (b or "").replace("\r\n", "\n").strip()


def open_pr(a, repo, branch, ready=False):
    global TOKEN
    tasks, tid, base = a[0], a[1], a[9]
    local = a[8]

    # the gates: no call to GitHub before both pass
    p = subprocess.run([sys.executable, CHECK_PR, *a], capture_output=True, text=True)
    lines = p.stdout.splitlines()
    if p.returncode != 0 or not lines or lines[-1] != "FAILS: 0":
        why = [l[5:] for l in lines if l.startswith("FAIL ")] or [(lines or ["no output"])[-1]]
        raise Stop("check-pr", "; ".join(why)[:300])
    g = subprocess.run(["git", "-C", local, "ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}"],
                       capture_output=True, text=True)
    if g.returncode != 0:
        raise Stop("branch", f"{branch} isn't on origin; push it first")

    spec = importlib.util.spec_from_file_location("check_pr", CHECK_PR)
    cp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cp)
    if ready and read(os.path.join(tasks, tid, "staff", "findings.md")) is not None \
            and cp.staff_summary(tasks, tid) is None:
        raise Stop("staff", "the staff review isn't answered yet: the owner is asked only once its line is in pr.md")
    issues = read(os.path.join(tasks, "data", "issues.md")) or ""
    number = cp.issues_of(issues).get(tid)
    project_url = next((l[len("Project: "):].strip() for l in issues.splitlines() if l.startswith("Project: ")), None)
    if number is None or not project_url:
        raise Stop("issues", f"issues.md has no {'line for ' + tid if number is None else '`Project:` line'}")
    text = read(os.path.join(tasks, tid, "pr.md")).splitlines()
    title, body = text[0], "\n".join(text[2:]).rstrip("\n") + "\n"
    owner, name = repo.split("/")

    # who acts: the App when configured (one token, this repository only), else the signed-in gh user
    try:
        cfg = app_token.load_config()
        TOKEN = app_token.token_for(repo, cfg)
    except app_token.AppError as e:
        raise Stop("app", str(e))
    me = rest("GET", "/user", as_user=True)["login"]  # the human who reviews, read without the App's token
    author = app_token.login(cfg) if TOKEN else f"{me} (no App: the signed-in gh user)"

    # what is read, before anything is written
    issue = rest("GET", f"/repos/{repo}/issues/{number}")
    milestone = issue.get("milestone")
    labels = [l["name"] for l in issue.get("labels", [])]
    project, project_user = None, False
    for as_user in ([False, True] if TOKEN else [True]):
        try:
            projects = graphql(REPO_Q, as_user, o=owner, n=name)["repository"]["projectsV2"]["nodes"]
        except Stop:
            if as_user:
                raise
            continue
        project = next((x for x in projects if x["url"] == project_url), None)
        if project is not None:
            project_user = as_user and bool(TOKEN)
            break
    if project is None:
        raise Stop("github", f"the Project {project_url} isn't one of {repo}'s")
    open_ones = rest("GET", f"/repos/{repo}/pulls?state=open&head={owner}:{branch}&per_page=100") or []

    # the pull request
    if open_ones:
        pr = open_ones[0]
        change = {k: v for k, v in (("title", title), ("body", body), ("base", base))
                  if not (same(pr.get(k), v) if k != "base" else pr["base"]["ref"] == v)}
        if change:
            pr = rest("PATCH", f"/repos/{repo}/pulls/{pr['number']}", change)
    else:
        pr = rest("POST", f"/repos/{repo}/pulls", {"title": title, "body": body, "head": branch, "base": base,
                                                    "draft": True})

    # its fields: the issue API holds a pull request's milestone, labels and assignees
    now = rest("GET", f"/repos/{repo}/issues/{pr['number']}")
    have_labels = [l["name"] for l in now.get("labels", [])]
    have_who = [u["login"] for u in now.get("assignees", [])]
    change = {}
    if milestone and (now.get("milestone") or {}).get("number") != milestone["number"]:
        change["milestone"] = milestone["number"]
    if set(labels) - set(have_labels):
        change["labels"] = have_labels + [l for l in labels if l not in have_labels]
    if me not in have_who:
        change["assignees"] = have_who + [me]
    if change:
        rest("PATCH", f"/repos/{repo}/issues/{pr['number']}", change)
    if pr["node_id"] not in held(project["id"], project_user):
        graphql(ADD_Q, project_user, p=project["id"], c=pr["node_id"])

    # ready for review, and only then the owner asked
    draft = bool(pr.get("draft"))
    asked = [u["login"] for u in pr.get("requested_reviewers") or []]
    if ready:
        if draft:
            graphql(READY_Q, id=pr["node_id"])
            draft = False
        if TOKEN and me not in asked:
            rest("POST", f"/repos/{repo}/pulls/{pr['number']}/requested_reviewers", {"reviewers": [me]})
            asked.append(me)

    return [f"PR: {pr['html_url']}", f"Author: {author}", f"Milestone: {milestone['title'] if milestone else 'none'}",
            f"Labels: {', '.join(labels) or 'none'}", f"Project: {project['title']}{' (the App cannot see it: added with your token)' if project_user else ''}",
            f"Assignee: {me}", f"Draft: {'yes' if draft else 'no'}", f"Reviewer: {me if me in asked else 'none'}",
            f"Closes: #{number}"]


def main(a):
    ready = "--ready" in a
    a = [x for x in a if x != "--ready"]
    if len(a) != 12 or not a[3].isdigit() or a[10].count("/") != 1 or not re.fullmatch(r"T\d+", a[1]):
        print(__doc__)
        return 2
    a[7] = a[7].rstrip("/") or "/"
    try:
        out, fails = open_pr(a[:10], a[10], a[11], ready), 0
    except Stop as s:
        out, fails = [f"FAIL {s.kind}: {s.what}"], 1
    print("\n".join(out + [f"FAILS: {fails}"]))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
