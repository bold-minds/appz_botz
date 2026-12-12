"""A fake `gh` for address-review's tests: no network. It answers the calls read-review.py, post-review.py,
check-review.py, finish.py and write-pr's open-pr.py make, from a state file, so a run meets what the one before made,
and records each call.

  FAKE_GH_STATE   the state file (JSON), seeded by the test: {"user", "bot", "next", "pulls", "issues",
                  "review_comments", "reviews", "issue_comments", "project", "items", "check_runs"}
  FAKE_GH_LOG     each call appended as one JSON line: {"method", "path", "body", "token"}
  FAKE_GH_ORIGIN  the bare repository the pull request's branch is pushed to: a pull request's head.sha is that
                  branch's commit there, read each call, as GitHub shows it
A write made with a GH_TOKEN (the App's) is the bot's; without one, the signed-in user's. `check_runs` answers for the
pull request's current head only; any other commit has none.
A review posted (POST pulls/<n>/reviews) is kept with its line comments, each refused (HTTP 422) unless its line is
on the right side of a hunk of the pull request's diff, as GitHub refuses it. Each write that GitHub stamps with a
time (a review's submitted_at, an issue event's created_at) takes the next tick of state "clock", so order shows. A
review request and markPullRequestReadyForReview each add an issue event (review_requested, ready_for_review).
  FAKE_GH_ORIGINS  JSON {"<owner>/<name>": <bare repository>} for repositories other than the app's (the skills
                  repo): a pull request opened there (POST pulls) is numbered from 1 in it, its head and its commits
                  (GET pulls/<n>/commits) read from that bare repository, its issue, events and assignees its own.
"""
import json
import os
import re
import subprocess
import sys

APP = os.environ.get("FAKE_GH_APP", "acme/tally")  # the app's repository; the replay's trial names its own
REPO = f"https://github.com/{APP}"


def origin_of(repo):
    return json.loads(os.environ.get("FAKE_GH_ORIGINS") or "{}").get(repo) or os.environ["FAKE_GH_ORIGIN"]


def key_of(repo, n):
    """An issue's key in the state: its number for the app's repository, `<repo>#<n>` for another."""
    return str(n) if repo == APP else f"{repo}#{n}"


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def log(method, path, body):
    with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"method": method, "path": path, "body": body, "token": os.environ.get("GH_TOKEN")}) + "\n")


def head_of(ref, repo=APP):
    p = subprocess.run(["git", "--git-dir", origin_of(repo), "rev-parse", f"refs/heads/{ref}"],
                       capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def who(s):
    if os.environ.get("GH_TOKEN"):
        return {"login": s["bot"], "type": "Bot"}
    return {"login": s["user"], "type": "User"}


def page(items, query):
    n = int((re.search(r"(?:^|&)page=(\d+)", query) or [0, 1])[1])
    return items[(n - 1) * 100:n * 100]


def pull(s, pr):
    pr["head"]["sha"] = head_of(pr["head"]["ref"], pr.get("repo", APP))
    return pr


def tick(s):
    s["clock"] = s.get("clock", 0) + 1
    return f"2026-12-11T12:{s['clock'] // 60:02d}:{s['clock'] % 60:02d}Z"


def diff_lines(pr):
    """{path: the right-side lines of the pull request's diff hunks}, read from the origin."""
    p = subprocess.run(["git", "--git-dir", os.environ["FAKE_GH_ORIGIN"], "diff", f"{pr['base']['ref']}...{pr['head']['ref']}"],
                       capture_output=True, text=True)
    out, path, n = {}, None, 0
    for l in p.stdout.splitlines():
        if l.startswith("+++ "):
            path = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("@@"):
            n = int(re.match(r"@@ -\S+ \+(\d+)", l).group(1))
        elif path and not l.startswith(("---", "\\")) and l[:1] in (" ", "+"):
            out.setdefault(path, set()).add(n)
            n += 1
    return out


def event(s, number, kind, repo=APP, **more):
    more = {**more, "repo": repo} if repo != APP else more
    s.setdefault("events", []).append({"issue": number, "event": kind, "created_at": tick(s), **more})


def rest(s, method, path, body):
    path, _, query = path.partition("?")
    parts = path.strip("/").split("/")
    if parts == ["user"]:
        return {"login": s["user"]}
    repo = "/".join(parts[1:3])
    parts = parts[3:]  # after repos/<owner>/<name>
    if parts[0] == "pulls":
        mine = [p for p in s["pulls"] if p.get("repo", APP) == repo]
        if len(parts) == 1 and method == "GET":
            head = re.search(r"head=([^&]+)", query).group(1)
            every = "state=all" in query
            return [pull(s, p) for p in mine if (every or p["state"] == "open") and "acme:" + p["head"]["ref"] == head]
        if len(parts) == 1:
            if repo == APP:
                fail("fake gh: this fake opens no pull request on the app's repository")
            n = len(mine) + 1
            pr = {"number": n, "repo": repo, "node_id": f"PR_{repo}_{n}", "state": "open", "draft": False,
                  "html_url": f"https://github.com/{repo}/pull/{n}", "title": body["title"], "body": body["body"],
                  "head": {"ref": body["head"], "sha": None}, "base": {"ref": body["base"]}, "user": who(s),
                  "merged_at": None}
            s["pulls"].append(pr)
            s["issues"][key_of(repo, n)] = {"number": n, "node_id": f"I_{repo}_{n}", "title": body["title"],
                                            "body": body["body"], "pull_request": {}, "assignees": [], "labels": [],
                                            "milestone": None}
            return pull(s, pr)
        pr = next(p for p in mine if p["number"] == int(parts[1]))
        if len(parts) == 3 and parts[2] == "commits":
            out = subprocess.run(["git", "--git-dir", origin_of(repo), "rev-list", "--reverse",
                                  f"refs/heads/{pr['base']['ref']}..refs/heads/{pr['head']['ref']}"],
                                 capture_output=True, text=True).stdout.split()
            return page([{"sha": x} for x in out], query)
        if len(parts) == 3 and parts[2] == "comments":
            return page(s["review_comments"], query)
        if len(parts) == 3 and parts[2] == "reviews" and method == "GET":
            return page(s["reviews"], query)
        if len(parts) == 3 and parts[2] == "reviews":
            on = diff_lines(pull(s, pr))
            for c in body.get("comments", []):
                if c["line"] not in on.get(c["path"], set()):
                    fail(f"gh: HTTP 422 Unprocessable Entity: line {c['line']} of {c['path']} isn't in the diff")
            v = {"id": s["next"], "user": who(s), "body": body.get("body", ""), "state": "COMMENTED",
                 "commit_id": body.get("commit_id") or pr["head"]["sha"], "submitted_at": tick(s)}
            s["next"] += 1
            s["reviews"].append(v)
            for c in body.get("comments", []):
                s["review_comments"].append({"id": s["next"], "pull_request_review_id": v["id"], "path": c["path"],
                                             "line": c["line"], "in_reply_to_id": None, "user": who(s),
                                             "body": c["body"]})
                s["next"] += 1
            return v
        if len(parts) == 5 and parts[2] == "comments" and parts[4] == "replies":
            root = next((c for c in s["review_comments"] if c["id"] == int(parts[3])), None)
            if root is None or root.get("in_reply_to_id"):
                fail("fake gh: HTTP 404 a reply goes to its thread's first comment")
            c = {"id": s["next"], "body": body["body"], "user": who(s), "path": root["path"], "line": root["line"],
                 "in_reply_to_id": root["id"]}
            s["next"] += 1
            s["review_comments"].append(c)
            return c
        if len(parts) == 3 and parts[2] == "requested_reviewers":
            pr.setdefault("requested_reviewers", []).extend({"login": u} for u in body["reviewers"])
            for u in body["reviewers"]:
                event(s, pr["number"], "review_requested", repo, requested_reviewer={"login": u}, actor=who(s))
            return pr
        if "base" in body:
            body = {**body, "base": {"ref": body["base"]}}
        pr.update(body)
        return pull(s, pr)
    if parts[0] == "issues":
        if len(parts) == 1 and method == "GET":
            return page([i for k, i in s["issues"].items() if ("#" not in k if repo == APP
                                                              else k.startswith(repo + "#"))], query)
        if len(parts) == 1:
            n = s["next"]
            s["next"] += 1
            ms = body.get("milestone")
            s["issues"][str(n)] = {"number": n, "node_id": f"I_{n}", "title": body["title"], "body": body["body"],
                                   "labels": [{"name": l} for l in body.get("labels", [])], "assignees": [],
                                   "milestone": {"number": ms, "title": f"M{ms}"} if ms else None}
            return s["issues"][str(n)]
        if len(parts) == 3 and parts[2] == "events":
            return page([x for x in s.get("events", []) if x["issue"] == int(parts[1])
                         and x.get("repo", APP) == repo], query)
        if len(parts) == 3 and parts[2] == "comments":
            if method == "GET":
                return page([c for c in s["issue_comments"] if c["issue"] == int(parts[1])], query)
            c = {"id": s["next"], "issue": int(parts[1]), "body": body["body"], "user": who(s)}
            s["next"] += 1
            s["issue_comments"].append(c)
            return c
        if key_of(repo, parts[1]) not in s["issues"]:
            fail("fake gh: HTTP 404 Not Found")
        issue = s["issues"][key_of(repo, parts[1])]
        if method == "GET":
            return issue
        if "milestone" in body:
            issue["milestone"] = {"number": body["milestone"], "title": f"M{body['milestone']}"}
        if "labels" in body:
            issue["labels"] = [{"name": n} for n in body["labels"]]
        if "assignees" in body:
            issue["assignees"] = [{"login": n} for n in body["assignees"]]
        return issue
    if parts[0] == "commits" and parts[2:] == ["check-runs"]:
        heads = {head_of(p["head"]["ref"]) for p in s["pulls"] if p.get("repo", APP) == APP}
        runs = s["check_runs"] if parts[1] in heads else []
        return {"total_count": len(runs), "check_runs": runs}
    fail(f"fake gh: no route {method} {path}")


def main(a):
    body = json.load(sys.stdin) if "--input" in a else None
    with open(os.environ["FAKE_GH_STATE"], encoding="utf-8") as f:
        state = json.load(f)
    if a[1] == "graphql":
        q, v = body["query"], body["variables"]
        if "addProjectV2ItemById" in q:
            kind = "addProjectV2ItemById"
            state["items"].append(v["c"])
            out = {"addProjectV2ItemById": {"item": {"id": "PVTI_1"}}}
        elif "markPullRequestReadyForReview" in q:
            kind = "markPullRequestReadyForReview"
            pr = next(p for p in state["pulls"] if p["node_id"] == v["id"])
            pr["draft"] = False
            event(state, pr["number"], "ready_for_review", actor=who(state))
            out = {"markPullRequestReadyForReview": {"pullRequest": {"isDraft": False}}}
        elif "items(first" in q:
            kind = "items"
            out = {"node": {"items": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                                      "nodes": [{"content": {"id": i}} for i in state["items"]]}}}
        else:
            kind = "repository"
            out = {"repository": {"projectsV2": {"nodes": [state["project"]]}}}
        log("POST", f"graphql:{kind}", v)
        print(json.dumps({"data": out}))
    else:
        method = a[a.index("-X") + 1] if "-X" in a else "GET"
        log(method, a[1].split("?")[0], body)
        print(json.dumps(rest(state, method, a[1], body)))
    with open(os.environ["FAKE_GH_STATE"], "w", encoding="utf-8") as f:
        json.dump(state, f)


if __name__ == "__main__":
    main(sys.argv[1:])
