# Copyright 2026 Bold Minds
"""A stand-in for gh in the tests: it answers the calls bot and pull-request make from GitHub's side, a dict.

`call` answers one call of gh, which the stand-in in stand_in.py hands it. GitHub's side holds: `user`, the owner's
login; `bot`, the bot's; `repo`; `users`, the id of each user; `next`, the next number; `milestones`, each title by
number; `issues` and `pulls` by number; `reviews`; `checks` by commit, and `watched`, what they become once
`gh pr checks --watch` ends; `logs` by job id; `activity`, the pushes; `branches`, the commit of each branch; and
`fail`, calls that fail a number of times first, each with what gh says.
"""

import json
from dataclasses import dataclass
from typing import Any

WRITES = ("pr create", "pr edit")
ALONE = {"--watch", "--log-failed"}  # the flags that take no value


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

    def number(self) -> str:
        """Take the next number for a pull request or an issue."""
        self.state["next"] += 1
        return f"{self.state['next'] - 1}"

    def pull(self) -> dict[str, Any]:
        """Return the pull request the call is about."""
        return self.state["pulls"][self.plain[2]]


def address(state: dict[str, Any], number: int | str) -> str:
    """Return a pull request's or an issue's address on GitHub."""
    return f"https://github.com/{state['repo']}/{'pull' if f'{number}' in state['pulls'] else 'issues'}/{number}"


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
    """Answer `gh pr edit`: its title, description, base, milestone, labels and reviewers."""
    pull = call.pull()
    for login in call.given.get("--add-reviewer", []):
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


def issue_view(call: Call) -> dict[str, Any]:
    """Answer `gh issue view <n> --json milestone,labels`."""
    held = call.state["issues"][call.plain[2]]
    milestone = {"title": held["milestone"]} if held.get("milestone") else None
    return {"milestone": milestone, "labels": [{"name": name} for name in held.get("labels", [])]}


def repo_view(call: Call) -> dict[str, str]:
    """Answer `gh repo view <address> --json nameWithOwner`."""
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


def api(call: Call) -> Any:  # ruff: ignore[any-type]: whatever JSON GitHub's API answers
    """Answer `gh api <path>`: the owner, a user, a milestone, the pushes, or a branch's head.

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
        "git": lambda: {"object": {"sha": branch_head(state, path.partition("/git/ref/heads/")[2])}},
    }
    return found[parts[0] if parts[0] == "users" else parts[3]]()


def branch_head(state: dict[str, Any], branch: str) -> str:
    """Return the commit a branch is at: as `branches` has it, or else the head of its pull request."""
    heads = {each["head"]: each["commit"] for each in state["pulls"].values()} | state["branches"]
    return heads[branch]


COMMANDS = {
    "pr view": pr_view,
    "pr list": pr_list,
    "pr create": pr_create,
    "pr edit": pr_edit,
    "pr checks": pr_checks,
    "issue view": issue_view,
    "repo view": repo_view,
    "run view": run_view,
    "api GET": api,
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
    key = "api GET" if plain[0] == "api" else " ".join(plain[:2])
    failing = [each for each in state["fail"] if each["call"] in " ".join(args) and each["times"]]
    if failing:
        failing[0]["times"] -= 1
        return 1, "", f"{failing[0]['said']}\n", False
    try:
        got = COMMANDS[key](Call(state, state["bot"] if token else state["user"], plain, given, stdin))
    except RefusedError as refused:
        return 1, "", f"{refused}\n", False
    if isinstance(got, tuple):
        return *got, "", key in WRITES
    return 0, got if isinstance(got, str) else json.dumps(got), "", key in WRITES
