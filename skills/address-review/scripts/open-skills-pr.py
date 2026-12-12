#!/usr/bin/env python3
"""Open the pull request of a review round's skill changes on the skills repo's GitHub repository, or update the one
there, as the App when one is configured, the owner assigned and, with an App, asked to review it: a skill change is
the owner's to review, never a commit on the skills repo's main. Run after the branch is pushed (write-pr's
push-as-app.py); it never pushes.

Usage: python3 open-skills-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                                 <requirements folder> <round> <repo> <base> <owner>/<name> <skills repo> [--chat <file>]
  (check-review.py's arguments; not --staff, which changes no skill)

Reads the latest round of the owner's (review.md's blocks whose Change is a commit) and the skills repo, its origin
naming its GitHub repository. The branch is skills/<the app's repository name>-t<n>-r<round>.
Refuses, with no write to GitHub, unless each such commit is on that branch and not on the skills repo's main, and the
branch is on origin at its local commit. Then opens the pull request, main <- the branch, or updates its title and
body when they differ:
  title: the commit's subject (the rule); with several commits, their subjects joined by `; `
  body:  a line naming the round, then a section per commit: `## <subject>`, each comment it answers quoted
         (`> <comment>`), `- Rule: `<Cause>`, commit <sha7>`, `- Test: `<Test>``, `- From: M<N> T<n>, <the app's
         pull request url>, `<key>``
then assigns the signed-in gh user and, with an App, requests their review, each once.
Prints:
  Skills PR: <url>        or  Skills PR: none, with no skill change in the round
  FAIL <kind>: <what>     refuse | github
  FAILS: <n>              last; exits 1 when n > 0
"""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", os.path.join(HERE, "check-review.py"))


class Refuse(Exception):
    pass


def text_of(a, s, commits):
    """The pull request's title and body: {sha: [(comment, block)]} -> (title, body)."""
    skills, app_pr = a[11], s["data"]["url"]
    subject = {sha: cr.git(skills, "log", "-1", "--format=%s", sha)[1].strip() for sha in commits}
    title = "; ".join(subject[sha] for sha in commits)
    body = [f"Skill changes from the owner's review of {app_pr} (M{a[3]} {a[1]}, round {s['r']}), for the owner to "
            f"review before they reach main."]
    for sha, items in commits.items():
        body += ["", f"## {subject[sha]}"] + [f"> {c['text']}" for c, _ in items] + [""]
        b = items[0][1]
        body += [f"- Rule: `{b.get('Cause')}`, commit {sha[:7]}", f"- Test: `{b.get('Test')}`",
                 f"- From: M{a[3]} {a[1]}, {app_pr}, " + ", ".join(f"`{c['key']}`" for c, _ in items)]
    return title, "\n".join(body) + "\n"


def open_skills_pr(a):
    if a[13]:
        raise Refuse("a --staff round changes no skill")
    s = cr.state(a)
    if s is None:
        raise Refuse(f"no round in {cr.given(a[0], a[1])}/: run read-review.py")
    skills, branch = a[11], cr.skills_branch(a, s["r"])
    commits = {}
    for c in s["data"]["comments"]:
        b = s["blocks"].get(c["key"], {})
        if cr.SHA.match(b.get("Change", "")):
            code, full = cr.git(skills, "rev-parse", "-q", "--verify", f"{b['Change']}^{{commit}}")
            if code != 0:
                raise Refuse(f"`{c['key']}`'s Change {b['Change'][:7]} isn't a commit of the skills repo")
            commits.setdefault(full.strip(), []).append((c, b))
    if not commits:
        return "Skills PR: none"
    name = cr.skills_github(skills)
    if name is None:
        raise Refuse("the skills repo's origin isn't on GitHub")
    local = cr.git(skills, "rev-parse", "-q", "--verify", f"refs/heads/{branch}")[1].strip()
    if not local:
        raise Refuse(f"no branch {branch} in the skills repo: commit each skill change there, not on main")
    for sha, items in commits.items():
        if cr.git(skills, "merge-base", "--is-ancestor", sha, local)[0] != 0:
            raise Refuse(f"`{items[0][0]['key']}`'s commit {sha[:7]} isn't on {branch}")
        if cr.on_main(skills, sha):
            raise Refuse(f"`{items[0][0]['key']}`'s commit {sha[:7]} is on main: a skill change goes to the owner as a "
                         f"pull request")
    p = subprocess.run(["git", "-C", skills, "ls-remote", "origin", f"refs/heads/{branch}"], capture_output=True,
                       text=True)
    if (p.stdout.split() or [""])[0] != local:
        raise Refuse(f"{branch} isn't on origin at {local[:7]}: push it first (push-as-app.py)")
    title, body = text_of(a, s, commits)
    gh = cr.GitHub(name)
    pr = cr.skills_pr(gh, branch)
    if pr is None:
        pr = gh.call("POST", f"/repos/{name}/pulls", {"title": title, "body": body, "head": branch, "base": "main"})
    elif pr.get("state") == "open" and (pr.get("title") != title or (pr.get("body") or "").strip() != body.strip()):
        pr = gh.call("PATCH", f"/repos/{name}/pulls/{pr['number']}", {"title": title, "body": body})
    owner = cr.me()
    issue = gh.get(f"/issues/{pr['number']}") or {}
    who = [u["login"] for u in issue.get("assignees", [])]
    if owner not in who:
        gh.call("PATCH", f"/repos/{name}/issues/{pr['number']}", {"assignees": who + [owner]})
    asked = any(e.get("event") == "review_requested" and (e.get("requested_reviewer") or {}).get("login") == owner
                for e in gh.pages(f"/issues/{pr['number']}/events"))
    if gh.bot and not asked and pr.get("state") == "open":  # with no App the owner is the author
        gh.call("POST", f"/repos/{name}/pulls/{pr['number']}/requested_reviewers", {"reviewers": [owner]})
    return f"Skills PR: {pr['html_url']}"


def main(argv):
    a = cr.args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    try:
        out, n = [open_skills_pr(a)], 0
    except Refuse as e:
        out, n = [f"FAIL refuse: {e}"], 1
    except cr.GitHubError as e:
        out, n = [f"FAIL github: {e}"], 1
    print("\n".join(out + [f"FAILS: {n}"]))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
