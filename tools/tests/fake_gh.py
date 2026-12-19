# Copyright 2026 Bold Minds
"""A stand-in for gh in the tests: it answers the calls bot and pull-request make from GitHub's side, a dict.

`call` answers one call of gh, which the `gh` on the tests' path sends to the stand-in in stand_in.py. GitHub's side
holds: `user`, the owner's login; `token`, the bot's; `bot`, its login; `repo`; `users`, the id of each user; `next` and
`next_id`, the next number and the next comment id; `clock`, seconds since the start of the day of the fake GitHub's
times; `milestones`, each title by number; `issues` and `pulls` by number; `comments`, on lines and in the
conversation; `reviews`; `checks` by commit, and `watched`, what they become once `gh pr checks --watch` ends; `logs`
by job id; `activity`, the pushes; `board`, each project's items; `scopes`, the owner's sign-in's; `branches`, the
commit of each branch; and `fail`, calls that fail a number of times first, each with what gh says.
"""

import json
from dataclasses import dataclass
from typing import Any

WRITES = ("pr create", "pr edit", "pr comment", "issue create", "project item-add", "api POST")
ALONE = {"--paginate", "--slurp", "--watch", "--log-failed"}  # the flags that take no value


class RefusedError(Exception):
    """gh fails: what it says on stderr, and exit 1."""


@dataclass
class Call:
    """One call of gh: GitHub's side, who made it, its plain arguments and flags, and its stdin."""

    state: dict[str, Any]
    who: str
    plain: list[str]
    given: dict[str, list[str]]
    stdin: str

    def flag(self, name: str, default: str | None = None) -> str | None:
        """Return a flag's value, or the default when it isn't given."""
        return self.given.get(name, [default])[0]

    def stamp(self) -> str:
        """Move GitHub's clock on by a second and return the time, as GitHub writes it."""
        self.state["clock"] += 1
        hours, rest = divmod(self.state["clock"], 3600)
        return f"2000-01-01T{hours:02d}:{rest // 60:02d}:{rest % 60:02d}Z"

    def number(self) -> str:
        """Take the next number for a pull request or an issue."""
        self.state["next"] += 1
        return f"{self.state['next'] - 1}"

    def pull(self) -> dict[str, Any]:
        """Return the pull request the call is about.

        Raises:
            RefusedError: There's no such pull request.

        """
        if self.plain[2] not in self.state["pulls"]:
            message = f"GraphQL: Could not resolve to a PullRequest with the number of {self.plain[2]}."
            raise RefusedError(message)
        return self.state["pulls"][self.plain[2]]


def address(state: dict[str, Any], number: int | str) -> str:
    """Return a pull request's or an issue's address on GitHub."""
    return f"https://github.com/{state['repo']}/{'pull' if f'{number}' in state['pulls'] else 'issues'}/{number}"


def on_line(state: dict[str, Any], held: dict[str, Any]) -> dict[str, Any]:
    """Return a comment on a line as GitHub's API has it."""
    shown = {"id": held["id"], "user": {"login": held["user"]}, "body": held["body"], "path": held["path"]}
    shown |= {
        "line": held.get("line"),
        "original_line": held.get("original_line"),
        "original_commit_id": held["commit"],
    }
    shown |= {"created_at": held["at"], "html_url": f"{address(state, held['on'])}#discussion_r{held['id']}"}
    return shown | ({"in_reply_to_id": held["reply_to"]} if held.get("reply_to") else {})


def in_talk(state: dict[str, Any], held: dict[str, Any]) -> dict[str, Any]:
    """Return a comment in the conversation as GitHub's API has it."""
    where = f"{address(state, held['on'])}#issuecomment-{held['id']}"
    return {"id": held["id"], "user": {"login": held["user"]}, "body": held["body"], "created_at": held["at"]} | {
        "html_url": where
    }


def review(state: dict[str, Any], held: dict[str, Any]) -> dict[str, Any]:
    """Return a review as GitHub's API has it."""
    where = f"{address(state, held['on'])}#pullrequestreview-{held['id']}"
    shown = {"id": held["id"], "user": {"login": held["user"]}, "body": held["body"], "state": held["state"]}
    return shown | {"commit_id": held["commit"], "submitted_at": held["at"], "html_url": where}


def pages(items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Split a list into pages of two, as `gh api --paginate --slurp` gives them, so reading every page is tested."""
    return [items[at : at + 2] for at in range(0, len(items), 2)] or [[]]


def pr_view(call: Call) -> dict[str, Any]:
    """Answer `gh pr view <n> --json <fields>` with the fields asked for."""
    pull, number = call.pull(), call.plain[2]
    mergeable = pull.get("mergeable", "MERGEABLE")
    if isinstance(mergeable, list):  # GitHub works it out over a few looks; each look takes the next answer
        mergeable = mergeable.pop(0) if len(mergeable) > 1 else mergeable[0]
    reviews = [each for each in call.state["reviews"] if f"{each['on']}" == number]
    fields = {
        "url": address(call.state, number),
        "state": pull["state"],
        "headRefOid": pull["commit"],
        "mergeable": mergeable,
        "mergeCommit": {"oid": pull["merged"]} if pull.get("merged") else None,
        "mergedBy": {"login": pull["merged_by"]} if pull.get("merged_by") else None,
        "milestone": {"title": pull["milestone"]} if pull.get("milestone") else None,
        "labels": [{"name": name} for name in pull.get("labels", [])],
        "reviewRequests": [{"login": login} for login in pull.get("asked", [])],
        "reviews": [
            {"author": {"login": each["user"]}, "state": each["state"], "commit": {"oid": each["commit"]}}
            for each in reviews
        ],
    }
    return {name: fields[name] for name in call.flag("--json").split(",")}


def pr_list(call: Call) -> list[dict[str, Any]]:
    """Answer `gh pr list --head <branch> --base <base> --state open`."""
    wanted = (call.flag("--head"), call.flag("--base"), "OPEN")
    found = [n for n, each in call.state["pulls"].items() if (each["head"], each["base"], each["state"]) == wanted]
    return [{"number": int(n), "url": address(call.state, n)} for n in found]


def pr_create(call: Call) -> str:
    """Answer `gh pr create`, opening a pull request."""
    number, head = call.number(), call.flag("--head")
    made = {"head": head, "base": call.flag("--base"), "title": call.flag("--title"), "body": call.stdin}
    made |= {"state": "OPEN", "commit": call.state["branches"][head], "milestone": call.flag("--milestone")}
    made |= {"labels": call.given.get("--label", []), "assignees": call.given.get("--assignee", []), "asked": []}
    call.state["pulls"][number] = made | {"by": call.who}
    return address(call.state, number) + "\n"


def pr_edit(call: Call) -> str:
    """Answer `gh pr edit`: its title, description, base, milestone, labels and reviewers.

    Raises:
        RefusedError: The reviewer asked for is the pull request's author, which GitHub refuses.

    """
    pull = call.pull()
    for login in call.given.get("--add-reviewer", []):
        if login == pull["by"]:
            message = "GraphQL: Review cannot be requested from pull request author. (requestReviews)"
            raise RefusedError(message)
        pull["asked"] += [login] * (login not in pull["asked"])
    if "--title" in call.given:
        pull |= {"title": call.flag("--title"), "body": call.stdin, "base": call.flag("--base")}
    pull["milestone"] = call.flag("--milestone", pull["milestone"])
    pull["labels"] += [each for each in call.given.get("--add-label", []) if each not in pull["labels"]]
    return address(call.state, call.plain[2]) + "\n"


def pr_checks(call: Call) -> tuple[int, str] | str:
    """Answer `gh pr checks`: the checks of the head, with exit 1 when one failed and 8 when one is pending.

    With --watch, the checks become what they are once they've finished, and it prints nothing.

    Raises:
        RefusedError: No check has started yet.

    """
    commit = call.pull()["commit"]
    if "--watch" in call.given:
        call.state["checks"] |= {commit: call.state["watched"][commit]} if commit in call.state["watched"] else {}
        return ""
    checks = call.state["checks"].get(commit)
    if checks is None:
        message = f"no checks reported on the '{call.pull()['head']}' branch"
        raise RefusedError(message)
    buckets = {each["bucket"] for each in checks}
    return 1 if buckets & {"fail", "cancel"} else 8 if "pending" in buckets else 0, json.dumps(checks)


def pr_comment(call: Call) -> str:
    """Answer `gh pr comment`, adding a comment to the conversation."""
    call.pull()
    made = {"id": call.state["next_id"], "on": int(call.plain[2]), "kind": "talk", "user": call.who}
    call.state["next_id"] += 1
    call.state["comments"].append(made | {"body": call.stdin, "at": call.stamp()})
    return in_talk(call.state, call.state["comments"][-1])["html_url"] + "\n"


def issue_create(call: Call) -> str:
    """Answer `gh issue create`, opening an issue."""
    number = call.number()
    made = {"title": call.flag("--title"), "body": call.stdin, "by": call.who, "milestone": call.flag("--milestone")}
    call.state["issues"][number] = made | {"labels": call.given.get("--label", [])}
    call.state["hidden"] = [*call.state.get("hidden", []), *[number] * bool(call.state.get("lags"))]
    return address(call.state, number) + "\n"


def issue_view(call: Call) -> dict[str, Any]:
    """Answer `gh issue view <n> --json milestone,labels`."""
    held = call.state["issues"][call.plain[2]]
    milestone = {"title": held["milestone"]} if held.get("milestone") else None
    return {"milestone": milestone, "labels": [{"name": name} for name in held.get("labels", [])]}


def repo_view(call: Call) -> dict[str, str]:
    """Answer `gh repo view <address> --json nameWithOwner`; an address with `elsewhere` in it isn't on GitHub.

    Raises:
        RefusedError: The address isn't a repository on GitHub.

    """
    if "elsewhere" in call.plain[2]:
        message = f"GraphQL: Could not resolve to a Repository with the name '{call.plain[2]}'. (repository)"
        raise RefusedError(message)
    return {"nameWithOwner": call.state["repo"]}


def run_view(call: Call) -> str:
    """Answer `gh run view --job <id> --log-failed` with the job's log.

    Raises:
        RefusedError: GitHub has no log of that job.

    """
    if call.flag("--job") not in call.state["logs"]:
        message = "HTTP 404: Not Found (https://api.github.com/repos/example/chores/actions/jobs/0/logs)"
        raise RefusedError(message)
    return call.state["logs"][call.flag("--job")]


def item_add(call: Call) -> str:
    """Answer `gh project item-add <n> --owner <owner> --url <address>`, putting an issue on the board.

    Raises:
        RefusedError: The owner's sign-in has no `project` scope.

    """
    if "project" not in call.state["scopes"]:
        message = "error: your authentication token is missing required scopes [project]"
        raise RefusedError(message)
    board = call.state["board"][call.plain[2]]
    board += [call.flag("--url")] * (call.flag("--url") not in board)
    return ""


def api(call: Call) -> Any:  # ruff: ignore[any-type]: whatever JSON GitHub's API answers
    """Answer `gh api <path>`: the owner, a user, a milestone, the pushes, or pages of a list.

    Raises:
        RefusedError: There's no such user.

    """
    path, _, query = call.plain[1].partition("?")
    parts = path.split("/") + [""] * 6  # so a short path has its missing parts, empty
    state, number = call.state, parts[4]
    if parts[0] == "user":
        return {"login": state["user"]}
    if parts[0] == "users" and parts[1] not in state["users"]:
        message = "gh: Not Found (HTTP 404)"
        raise RefusedError(message)
    found = {
        "users": lambda: {"login": parts[1], "id": state["users"].get(parts[1])},
        "milestones": lambda: {"number": int(number or 0), "title": state["milestones"].get(number)},
        "activity": lambda: [each for each in state["activity"] if f"ref={each['ref']}&" in f"{query}&"],
        "issues": lambda: pages(issues(state) if not number else talk(state, number)),
        "reviews": lambda: pages([review(state, each) for each in state["reviews"] if f"{each['on']}" == number]),
        "comments": lambda: pages(lines(state, number)),
        "git": lambda: {"object": {"sha": branch_head(state, path.partition("/git/ref/heads/")[2])}},
    }
    return found[parts[0] if parts[0] == "users" else parts[5] if parts[3] == "pulls" else parts[3]]()


def branch_head(state: dict[str, Any], branch: str) -> str:
    """Return the commit a branch is at: as `branches` has it, or else the head of its pull request."""
    heads = {each["head"]: each["commit"] for each in state["pulls"].values()} | state["branches"]
    return heads[branch]


def issues(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the repository's issues and pull requests, as GitHub's API lists them.

    When GitHub's side `lags`, an issue opened since the last read of the list isn't in it this one time.
    """
    hidden = state.pop("hidden", [])
    listed = [
        {"number": int(n), "body": each["body"], "html_url": address(state, n)}
        for n, each in state["issues"].items()
        if n not in hidden
    ]
    return listed + [
        {"number": int(n), "body": each["body"], "html_url": address(state, n), "pull_request": {}}
        for n, each in state["pulls"].items()
    ]


def talk(state: dict[str, Any], number: str) -> list[dict[str, Any]]:
    """Return the comments in a pull request's conversation."""
    return [in_talk(state, each) for each in state["comments"] if f"{each['on']}" == number and each["kind"] == "talk"]


def lines(state: dict[str, Any], number: str) -> list[dict[str, Any]]:
    """Return the comments on a pull request's lines."""
    return [on_line(state, each) for each in state["comments"] if f"{each['on']}" == number and each["kind"] == "line"]


def reply_in_thread(call: Call) -> dict[str, Any]:
    """Answer `gh api --method POST repos/<repo>/pulls/<n>/comments/<id>/replies`, which only takes a thread's first.

    Raises:
        RefusedError: The comment isn't the first of its thread.

    """
    parts = call.plain[1].split("/")
    root = next((each for each in call.state["comments"] if f"{each['id']}" == parts[6]), None)
    if root is None or root.get("reply_to"):
        message = "gh: Not Found (HTTP 404)"
        raise RefusedError(message)
    made = {"id": call.state["next_id"], "on": int(parts[4]), "kind": "line", "user": call.who, "reply_to": root["id"]}
    made |= {key: root.get(key) for key in ("path", "line", "original_line", "commit")}
    call.state["next_id"] += 1
    call.state["comments"].append(made | {"body": json.loads(call.stdin)["body"], "at": call.stamp()})
    return on_line(call.state, call.state["comments"][-1])


COMMANDS = {
    "pr view": pr_view,
    "pr list": pr_list,
    "pr create": pr_create,
    "pr edit": pr_edit,
    "pr checks": pr_checks,
    "pr comment": pr_comment,
    "issue create": issue_create,
    "issue view": issue_view,
    "repo view": repo_view,
    "run view": run_view,
    "project item-add": item_add,
    "api GET": api,
    "api POST": reply_in_thread,
}


def call(state: dict[str, Any], args: list[str], stdin: str, token: str) -> tuple[int, str, str, bool]:
    """Answer one call of gh, made with GH_TOKEN set to `token`, or unset when it's empty.

    Return its exit code, what it prints and what it says on stderr, and whether it wrote to GitHub's side.
    """
    plain, given, at = [], {}, 0
    while at < len(args):
        alone = args[at] in ALONE or not args[at].startswith("--")
        if args[at].startswith("--"):
            given.setdefault(args[at], []).append("" if alone else args[at + 1])
        else:
            plain.append(args[at])
        at += 1 if alone else 2
    key = f"api {given.get('--method', ['GET'])[0]}" if plain[0] == "api" else " ".join(plain[:2])
    if token not in {"", state["token"]}:
        return 1, "", "HTTP 401: Bad credentials (https://api.github.com/graphql)\n", False
    failing = [each for each in state["fail"] if each["call"] in " ".join(args) and each["times"]][:1]
    for each in failing:
        each["times"] -= 1
    if failing and not failing[0].get("landed"):  # one that landed is made all the same, as GitHub does on a 502
        return 1, "", f"{failing[0]['said']}\n", False
    try:
        got = COMMANDS[key](Call(state, state["bot"] if token else state["user"], plain, given, stdin))
    except RefusedError as refused:
        return 1, "", f"{refused}\n", False
    if failing:
        return 1, "", f"{failing[0]['said']}\n", key in WRITES
    if isinstance(got, tuple):
        return *got, "", key in WRITES
    return 0, got if isinstance(got, str) else json.dumps(got), "", key in WRITES
