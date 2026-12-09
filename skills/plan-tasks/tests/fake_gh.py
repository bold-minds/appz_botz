#!/usr/bin/env python3
"""A fake `gh` for publish-issues.py's unit tests: no network. It answers the calls publish-issues.py makes from a
state file, so a second run meets what the first made, and records each call.

  FAKE_GH_STATE  the state file (JSON), made on the first call
  FAKE_GH_LOG    each call appended as one JSON line: {"method", "path", "body"}; a graphql call's path is
                 `graphql:<the mutation or query's first word>`
  FAKE_GH_TYPES  the repository's issue types, comma-separated (default `Task,Bug`; empty for none)
  FAKE_GH_REFUSE `blocked_by` to answer 403 to every POST of a "blocked by" link
"""
import json
import os
import re
import sys

REPO = "https://github.com/acme/found-it"


def load():
    path = os.environ["FAKE_GH_STATE"]
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"next": 1000, "milestones": [], "labels": [], "issues": [], "deps": {}, "projects": []}


def save(s):
    with open(os.environ["FAKE_GH_STATE"], "w", encoding="utf-8") as f:
        json.dump(s, f)


def fresh(s):
    s["next"] += 1
    return s["next"]


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def rest(s, method, path, body):
    path, _, query = path.partition("?")
    page = int(re.search(r"(?<![_\w])page=(\d+)", query).group(1)) if re.search(r"(?<![_\w])page=", query) else 1
    parts = path.strip("/").split("/")[3:]  # after repos/<owner>/<name>
    if parts[0] == "milestones":
        if len(parts) == 1 and method == "GET":
            return s["milestones"] if page == 1 else []
        if len(parts) == 1:
            n = len([m for m in s["milestones"]]) + 1
            m = {"number": n, "state": "open", "html_url": f"{REPO}/milestone/{n}", **body}
            s["milestones"].append(m)
            return m
        m = next(m for m in s["milestones"] if m["number"] == int(parts[1]))
        m.update(body)
        return m
    if parts[0] == "labels":
        if len(parts) == 1 and method == "GET":
            return s["labels"] if page == 1 else []
        if len(parts) == 1:
            s["labels"].append(body)
            return body
        from urllib.parse import unquote
        next(l for l in s["labels"] if l["name"] == unquote(parts[1])).update(body)
        return {}
    if parts[0] == "issues":
        if len(parts) == 1 and method == "GET":
            want = int(re.search(r"milestone=(\d+)", query).group(1))
            return [i for i in s["issues"] if i["milestone"] == want] if page == 1 else []
        if len(parts) == 1:
            i = {"id": fresh(s), "number": len(s["issues"]) + 1, "state": "open", **body}
            i["node_id"] = f"I_{i['id']}"
            i["html_url"] = f"{REPO}/issues/{i['number']}"
            s["issues"].append(i)
            return i
        i = next(i for i in s["issues"] if i["number"] == int(parts[1]))
        if len(parts) == 2:
            i.update(body)
            return i
        deps = s["deps"].setdefault(str(i["number"]), [])
        blockers = [b for b in s["issues"] if b["id"] in deps]
        if method == "GET":
            return blockers
        if method == "POST":
            if os.environ.get("FAKE_GH_REFUSE") == "blocked_by":
                fail("gh: Forbidden (HTTP 403)")
            deps.append(body["issue_id"])
            return {}
        deps.remove(int(parts[4]))
        return {}
    fail(f"fake gh: no route {method} {path}")


def main(a):
    body = json.load(sys.stdin) if "--input" in a else None
    state = load()
    if a[1] == "graphql":
        q, v = body["query"], body["variables"]
        types = [t for t in os.environ.get("FAKE_GH_TYPES", "Task,Bug").split(",") if t]
        proj = lambda p: {"id": p["id"], "title": p["title"], "url": p["url"]}
        if "createProjectV2" in q:
            kind = "createProjectV2"
            p = {"id": f"PVT_{fresh(state)}", "title": v["t"], "linked": True, "items": []}
            p["url"] = f"https://github.com/users/acme/projects/{len(state['projects']) + 1}"
            state["projects"].append(p)
            out = {"createProjectV2": {"projectV2": proj(p)}}
        elif "linkProjectV2ToRepository" in q:
            kind = "linkProjectV2ToRepository"
            next(p for p in state["projects"] if p["id"] == v["p"])["linked"] = True
            out = {"linkProjectV2ToRepository": {"clientMutationId": None}}
        elif "addProjectV2ItemById" in q:
            kind = "addProjectV2ItemById"
            next(p for p in state["projects"] if p["id"] == v["p"])["items"].append(v["c"])
            out = {"addProjectV2ItemById": {"item": {"id": "PVTI_1"}}}
        elif "items(first" in q:
            kind = "items"
            p = next(p for p in state["projects"] if p["id"] == v["p"])
            out = {"node": {"items": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                                      "nodes": [{"content": {"id": i}} for i in p["items"]]}}}
        elif "issueTypes" in q:
            kind = "repository"
            out = {"repository": {"id": "R_1", "owner": {"__typename": "User", "id": "U_1", "login": "acme"},
                                  "issueTypes": {"nodes": [{"id": f"IT_{t}", "name": t} for t in types]},
                                  "projectsV2": {"nodes": [proj(p) for p in state["projects"] if p["linked"]]}}}
        else:
            kind = "owner"
            out = {"node": {"projectsV2": {"nodes": [proj(p) for p in state["projects"]]}}}
        log("POST", f"graphql:{kind}", v)
        save(state)
        print(json.dumps({"data": out}))
        return
    method = a[a.index("-X") + 1] if "-X" in a else "GET"
    path = a[1]
    log(method, path.split("?")[0], body)
    out = rest(state, method, path, body)
    save(state)
    print(json.dumps(out))


def log(method, path, body):
    with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"method": method, "path": path, "body": body}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
