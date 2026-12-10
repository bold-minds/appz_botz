#!/usr/bin/env python3
"""Publish an approved milestone's tasks to the app's GitHub repository: a Milestone, a label per story, an Issue per
task and one Project, all found again by their marker or title, so a re-run updates and never duplicates.

Usage: python3 publish-issues.py <folder> <plan folder> <N> <stories folder> <owner>/<name>
  folder:         holds data/tasks.md, approved (`check-tasks.py --approved <folder>` prints `Approved: yes`)
  plan folder:    holds data/milestones.md, from plan-milestones: the milestone's name and goal
  N:              the milestone
  stories folder: the stories, from write-stories: each scenario's words and each story's name
  <owner>/<name>: the app's GitHub repository; its owner (a user or an organization) holds the Project

Uses `gh` (gh api, gh api graphql); its token needs the repo and project scopes. It makes:
  - the repository's Milestone `M<N>: <the milestone's name>`, its description the plan's goal for it;
  - a label `story <NN>: <the story's name>` (50 characters at most) for each story the tasks touch, one colour;
  - an Issue for each task: title `T<n>: <heading>`, the issue type `Task` when the repository has issue types, the
    milestone, its story labels, and a body: what it builds, its scenarios in the stories' words, its tests, its
    components, its size, `Waits on: #a, #b` and the marker `<!-- appz: m<N> T<n> -->` that finds it again; GitHub's
    "blocked by" for each task it waits on (when the API refuses, the `Waits on:` line stays and a line says so);
  - one Project (v2) titled with the app's name, owned by the repository's owner, linked to the repository, holding
    each issue;
  - data/issues.md, one line `- T<n>: #<number> <url>` for each task, under the milestone's and the project's URLs.
An open issue of the milestone whose task is no longer in tasks.md is closed as not planned.
Projects' built-in workflows (closed -> Done, pull request merged -> Done) can't be set by the API: the Project line says
so.

Prints, each on its own line:
  Milestone: <url>
  Project: <url> (<the workflows note>)
  Issues: <n> created, <m> updated
  Gone: #<number>                       for each issue closed as not planned
  Blocked by: <why not>                 only when GitHub's API refused the "blocked by" links
  File: <folder>/data/issues.md
  FAIL <kind>: <what>                   when it can't go on: approved, form, plan, github
  FAILS: <n>                            last; the exit is 1 when n > 0
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")

LABEL_COLOUR = "5319e7"
WORKFLOWS_NOTE = ("turn on its built-in workflows, closed -> Done and pull request merged -> Done, in its settings: "
                  "the API can't")
MARKER = re.compile(r"<!-- appz: m(\d+) T(\d+) -->")


class Stop(Exception):
    """A step that can't go on: its kind and what."""

    def __init__(self, kind, what):
        super().__init__(what)
        self.kind, self.what = kind, what


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---- GitHub ---------------------------------------------------------------------------------------------------------
def gh(args, body=None):
    """One `gh` call; its JSON answer (None when it answers nothing). Anything GitHub refuses is a Stop('github')."""
    p = subprocess.run(["gh", *args], input=None if body is None else json.dumps(body), capture_output=True, text=True)
    if p.returncode != 0:
        raise Stop("github", ((p.stderr or p.stdout).strip().splitlines() or ["gh failed"])[0][:200])
    return json.loads(p.stdout) if p.stdout.strip() else None


def rest(method, path, body=None):
    return gh(["api", path, "-X", method] + (["--input", "-"] if body is not None else []), body)


def pages(path):
    """Every item of a REST list, 100 to a page."""
    out, page = [], 1
    while True:
        got = rest("GET", f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}") or []
        out += got
        if len(got) < 100:
            return out
        page += 1


def graphql(query, **variables):
    got = gh(["api", "graphql", "--input", "-"], {"query": query, "variables": variables})
    if got.get("errors"):
        raise Stop("github", got["errors"][0].get("message", "graphql refused")[:200])
    return got["data"]


# ---- what to publish ------------------------------------------------------------------------------------------------
def story_names(stories):
    """{NN: the story's name} from each `<NN>-<action>.md`'s first heading."""
    out = {}
    for name in sorted(os.listdir(stories)):
        m = re.match(r"^(\d+)-.*\.md$", name)
        h = re.search(r"^# (\S.*)$", read(os.path.join(stories, name)), re.M) if m else None
        if h:
            out[m.group(1)] = h.group(1).strip()
    return out


def label_of(nn, names):
    return f"story {nn}: {names.get(nn, '')}".rstrip(": ")[:50]


def task_stories(x):
    """The story numbers a task touches: its scenarios' (an e2e task's, the ones its journeys travel)."""
    sc = list(x["scenarios"]) + [s for b in x["e2e"] for s in b["through"]]
    return sorted({s.split("-")[0] for s in sc})


def body_of(x, n, words, nums):
    """The issue's body: what it builds, its scenarios, tests, components, size, what it waits on, the marker."""
    f = x["fields"]
    out = [f["Builds"]]
    if f.get("Shares"):
        out.append(f"Shares all their new code: {f['Shares']}")
    if x["scenarios"]:
        out.append("Scenarios:\n" + "\n".join(f"- {s}: {words.get(s, '')}" for s in x["scenarios"]))
    if x["behavior"]:
        out.append("Behavior tests:\n" + "\n".join(f"- `{b['name']}` in `{b['file']}`: {b['for']}"
                                                   for b in x["behavior"]))
    if x["e2e"]:
        out.append("E2E tests:\n" + "\n".join(
            f"- `{b['name']}` in `{b['file']}`: `{b['flow']}` through {', '.join(b['through'])}; point "
            f"{', '.join(b['point'])}" + (f"; recovers {', '.join(b['recovers'])}" if b["recovers"] else "")
            for b in x["e2e"]))
    if x["chaos"]:
        out.append("Chaos tests:\n" + "\n".join(f"- `{b['name']}` in `{b['file']}`: {b['for']}" for b in x["chaos"]))
    out.append("Components: " + ", ".join(f"`{c}` in `{s}`" for s, c in x["comps"]))
    out.append(f"Size: about {x['lines']} lines, tests included")
    if x.get("limit"):
        out.append(f"Line limit: {x['limit']} lines for this task, lifted by the owner's words: {f['Limit'].split(' lines ', 1)[1]}")
    waits = ", ".join(f"#{nums[w]}" for w in x["waits"] if w in nums)
    out.append(f"Waits on: {waits or 'nothing'}")
    out.append(f"<!-- appz: m{n} {x['id']} -->")
    return "\n\n".join(out)


# ---- the steps ------------------------------------------------------------------------------------------------------
REPO_Q = """query($o:String!,$n:String!){repository(owner:$o,name:$n){id owner{__typename id login}
issueTypes(first:50){nodes{id name}} projectsV2(first:50){nodes{id title url}}}}"""
OWNER_Q = """query($id:ID!,$t:String!){node(id:$id){... on Organization{projectsV2(first:50,query:$t){nodes{id title url}}}
... on User{projectsV2(first:50,query:$t){nodes{id title url}}}}}"""
CREATE_Q = """mutation($o:ID!,$t:String!,$r:ID!){createProjectV2(input:{ownerId:$o,title:$t,repositoryId:$r})
{projectV2{id title url}}}"""
LINK_Q = """mutation($p:ID!,$r:ID!){linkProjectV2ToRepository(input:{projectId:$p,repositoryId:$r}){clientMutationId}}"""
ITEMS_Q = """query($p:ID!,$c:String){node(id:$p){... on ProjectV2{items(first:100,after:$c){pageInfo{hasNextPage endCursor}
nodes{content{... on Issue{id}}}}}}}"""
ADD_Q = """mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}"""


def ensure_milestone(repo, n, title, goal):
    for m in pages(f"/repos/{repo}/milestones?state=all"):
        if m["title"].startswith(f"M{n}:"):
            return rest("PATCH", f"/repos/{repo}/milestones/{m['number']}",
                        {"title": title, "description": goal, "state": "open"})
    return rest("POST", f"/repos/{repo}/milestones", {"title": title, "description": goal})


def ensure_labels(repo, wanted):
    have = {l["name"] for l in pages(f"/repos/{repo}/labels")}
    for name, text in wanted.items():
        body = {"color": LABEL_COLOUR, "description": text[:100]}
        if name in have:
            rest("PATCH", f"/repos/{repo}/labels/{quote(name, safe='')}", body)
        else:
            rest("POST", f"/repos/{repo}/labels", {"name": name, **body})


def ensure_project(info, app):
    """The Project titled with the app's name: the repository's own, else its owner's, else a new one; linked."""
    repo_id, owner_id = info["id"], info["owner"]["id"]
    linked = [p for p in info["projectsV2"]["nodes"] if p["title"] == app]
    if linked:
        return linked[0]
    mine = [p for p in (graphql(OWNER_Q, id=owner_id, t=app)["node"] or {}).get("projectsV2", {}).get("nodes", [])
            if p["title"] == app]
    if mine:
        graphql(LINK_Q, p=mine[0]["id"], r=repo_id)
        return mine[0]
    return graphql(CREATE_Q, o=owner_id, t=app, r=repo_id)["createProjectV2"]["projectV2"]


def project_issues(project_id):
    """The node ids of the issues the Project holds."""
    out, cursor = set(), None
    while True:
        items = graphql(ITEMS_Q, p=project_id, c=cursor)["node"]["items"]
        out |= {i["content"]["id"] for i in items["nodes"] if i.get("content")}
        if not items["pageInfo"]["hasNextPage"]:
            return out
        cursor = items["pageInfo"]["endCursor"]


def publish(folder, plan, n, stories, repo):
    ct = load("check_tasks", os.path.join(HERE, "check-tasks.py"))
    tp = load("tasks_page", os.path.join(HERE, "tasks_page.py"))
    pp = load("plan_page", os.path.join(SKILLS, "plan-milestones", "scripts", "plan_page.py"))

    p = subprocess.run([sys.executable, os.path.join(HERE, "check-tasks.py"), "--approved", folder],
                       capture_output=True, text=True)
    line = (p.stdout.strip().splitlines() or ["Approved: no: no output"])[-1]
    if p.returncode != 0 or not line.startswith("Approved: yes"):
        raise Stop("approved", line)
    t, fails = ct.parse(read(os.path.join(folder, "data", "tasks.md")))
    if fails or t["n"] != n:
        raise Stop("form", fails[0] if fails else f"tasks.md is for Milestone {t['n']}, not {n}")
    ms = next((m for m in pp.parse(read(os.path.join(plan, "data", "milestones.md")))["milestones"]
               if m["n"] == n), None)
    if ms is None:
        raise Stop("plan", f"{os.path.join(plan, 'data', 'milestones.md')} has no Milestone {n}")
    title = f"M{n}: {ms['name']}"
    goal = f"After it, {ms['who']} can: {ms['after']}" if ms["who"] else ms["after"]
    words, names = tp.stories(stories), story_names(stories)
    owner, name = repo.split("/")

    info = graphql(REPO_Q, o=owner, n=name)["repository"]
    task_type = "Task" if any(x["name"] == "Task" for x in info["issueTypes"]["nodes"]) else None
    milestone = ensure_milestone(repo, n, title, goal)
    labels = {label_of(nn, names): names.get(nn, "") for x in t["tasks"] for nn in task_stories(x)}
    ensure_labels(repo, labels)
    project = ensure_project(info, t["app"])

    # the milestone's issues, found by their marker
    found = {}
    for i in pages(f"/repos/{repo}/issues?state=all&milestone={milestone['number']}"):
        m = MARKER.search(i.get("body") or "")
        if m and int(m.group(1)) == n and "pull_request" not in i:
            found[f"T{m.group(2)}"] = i
    made = {}  # task id -> the issue as GitHub holds it
    nums = {}
    created = updated = 0
    for x in t["tasks"]:
        post = {"title": f"{x['id']}: {x['head']}", "body": body_of(x, n, words, nums), "milestone": milestone["number"],
                "labels": [label_of(nn, names) for nn in task_stories(x)]}
        if task_type:
            post["type"] = task_type
        if x["id"] in found:
            issue = rest("PATCH", f"/repos/{repo}/issues/{found[x['id']]['number']}", {**post, "state": "open"})
            updated += 1
        else:
            issue = rest("POST", f"/repos/{repo}/issues", post)
            created += 1
        made[x["id"]] = issue
        nums[x["id"]] = issue["number"]

    # what is gone
    gone = []
    for tid, i in sorted(found.items(), key=lambda kv: int(kv[0][1:])):
        if tid not in made and i["state"] == "open":
            rest("PATCH", f"/repos/{repo}/issues/{i['number']}", {"state": "closed", "state_reason": "not_planned"})
            gone.append(i["number"])

    # blocked by: each task's Waits on, as GitHub's own dependencies
    refused = None
    mine = {i["id"] for i in made.values()} | {i["id"] for tid, i in found.items()}
    try:
        for x in t["tasks"]:
            path = f"/repos/{repo}/issues/{nums[x['id']]}/dependencies/blocked_by"
            want = {made[w]["id"] for w in x["waits"]}
            have = {b["id"] for b in rest("GET", path) or []}
            for i in sorted(want - have):
                rest("POST", path, {"issue_id": i})
            for i in sorted((have & mine) - want):
                rest("DELETE", f"{path}/{i}")
    except Stop as s:
        refused = s.what

    # the project holds each issue
    held = project_issues(project["id"])
    for x in t["tasks"]:
        if made[x["id"]]["node_id"] not in held:
            graphql(ADD_Q, p=project["id"], c=made[x["id"]]["node_id"])

    data = os.path.join(folder, "data")
    rows = [f"- {x['id']}: #{nums[x['id']]} {made[x['id']]['html_url']}" for x in t["tasks"]]
    with open(os.path.join(data, "issues.md"), "w", encoding="utf-8") as f:
        f.write(f"# Issues: {t['app']}, Milestone {n}\n\nMilestone: {milestone['html_url']}\n"
                f"Project: {project['url']}\n\n" + "\n".join(rows) + "\n")
    out = [f"Milestone: {milestone['html_url']}", f"Project: {project['url']} ({WORKFLOWS_NOTE})",
           f"Issues: {created} created, {updated} updated"] + [f"Gone: #{g}" for g in gone]
    if refused:
        out.append(f"Blocked by: GitHub refused the links ({refused}); each Waits on line stays")
    out.append(f"File: {folder.rstrip('/')}/data/issues.md")
    return out


def main(a):
    if len(a) != 5 or not a[2].isdigit() or not re.fullmatch(r"[\w.-]+/[\w.-]+", a[4]):
        print(__doc__)
        return 2
    try:
        lines = publish(a[0], a[1], int(a[2]), a[3], a[4])
    except Stop as s:
        print(f"FAIL {s.kind}: {s.what}\nFAILS: 1")
        return 1
    print("\n".join(lines) + "\nFAILS: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
