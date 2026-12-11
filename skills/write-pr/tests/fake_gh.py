#!/usr/bin/env python3
"""A fake `gh` for open-pr.py's unit tests: no network. It answers the calls open-pr.py makes from a state file, so a
second run meets what the first made, and records each call.

  FAKE_GH_STATE  the state file (JSON), seeded by the test: {"user", "issues": {number: issue}, "pulls": [], "project",
                 "items": [], "next"}; a pull request opened with "draft" keeps it until markPullRequestReadyForReview
  FAKE_GH_LOG    each call appended as one JSON line: {"method", "path", "body", "token"}; a graphql call's path is
                 `graphql:<the mutation or query's kind>`; "token" is the GH_TOKEN the call ran with (None when unset)
  state "app_blind_project": true makes every graphql call made with a GH_TOKEN answer "not accessible" (an App
                 without the organization-projects permission)
"""
import json
import os
import re
import sys

REPO = "https://github.com/acme/tally"


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def log(method, path, body):
    with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"method": method, "path": path, "body": body, "token": os.environ.get("GH_TOKEN")}) + "\n")


def rest(s, method, path, body):
    path, _, query = path.partition("?")
    parts = path.strip("/").split("/")
    if parts == ["user"]:
        return {"login": s["user"]}
    parts = parts[3:]  # after repos/<owner>/<name>
    if parts[0] == "pulls":
        if len(parts) == 1 and method == "GET":
            head = re.search(r"head=([^&]+)", query).group(1)
            return [p for p in s["pulls"] if p["state"] == "open" and "acme:" + p["head"]["ref"] == head]
        if len(parts) == 1:
            n = s["next"]
            s["next"] += 1
            pr = {"number": n, "node_id": f"PR_{n}", "html_url": f"{REPO}/pull/{n}", "state": "open",
                  "title": body["title"], "body": body["body"], "head": {"ref": body["head"]},
                  "base": {"ref": body["base"]}, "draft": bool(body.get("draft"))}
            s["pulls"].append(pr)
            s["issues"][str(n)] = {"number": n, "milestone": None, "labels": [], "assignees": []}
            return pr
        pr = next(p for p in s["pulls"] if p["number"] == int(parts[1]))
        if len(parts) == 3 and parts[2] == "requested_reviewers":
            pr.setdefault("requested_reviewers", []).extend({"login": u} for u in body["reviewers"])
            return pr
        if "base" in body:
            body = {**body, "base": {"ref": body["base"]}}
        pr.update(body)
        return pr
    if parts[0] == "issues":
        issue = s["issues"][parts[1]]
        if method == "GET":
            return issue
        if "milestone" in body:
            issue["milestone"] = {"number": body["milestone"], "title": f"M{body['milestone']}"}
        if "labels" in body:
            issue["labels"] = [{"name": n} for n in body["labels"]]
        if "assignees" in body:
            issue["assignees"] = [{"login": n} for n in body["assignees"]]
        return issue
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
            next(p for p in state["pulls"] if p["node_id"] == v["id"])["draft"] = False
            out = {"markPullRequestReadyForReview": {"pullRequest": {"isDraft": False}}}
        elif "items(first" in q:
            kind = "items"
            out = {"node": {"items": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                                      "nodes": [{"content": {"id": i}} for i in state["items"]]}}}
        else:
            kind = "repository"
            out = {"repository": {"projectsV2": {"nodes": [state["project"]]}}}
        log("POST", f"graphql:{kind}", v)
        if state.get("app_blind_project") and os.environ.get("GH_TOKEN"):
            print(json.dumps({"errors": [{"message": "Resource not accessible by integration"}]}))
            return
        print(json.dumps({"data": out}))
    else:
        method = a[a.index("-X") + 1] if "-X" in a else "GET"
        log(method, a[1].split("?")[0], body)
        print(json.dumps(rest(state, method, a[1], body)))
    with open(os.environ["FAKE_GH_STATE"], "w", encoding="utf-8") as f:
        json.dump(state, f)


if __name__ == "__main__":
    main(sys.argv[1:])
