#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyjwt[crypto]==2.15.1", "cryptography==51.0.1"]
# ///
"""Make an app's repository and its board on GitHub, or say whether they're ready.

Usage (uv fetches the pinned Python and packages), in the app's folder:
    app_repo.py ready <clone>
    app_repo.py make <owner>/<name> (--public | --private) <clone>

Most of the work is gh's and GitHub's: gh makes the repository and the board, a GitHub ruleset refuses a merge without
the owner's current approval, a setting of the repository deletes each merged branch, and the board's own workflows put
each issue on it. This only looks at what's there, makes
what's missing, and says how to put right what it can't.

Exit 0 means done or ready, 1 that it can't or it isn't, with a line for each thing, and 2 that it was used wrongly.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
BOT = importlib.util.spec_from_file_location("bot", HERE / "bot.py")
bot = importlib.util.module_from_spec(BOT)  # bot check and bot identity, loaded by its path
BOT.loader.exec_module(bot)
github = bot.github  # the code the commands that work on GitHub share, as bot loaded it, so its errors are the same
GitHubError = github.GitHubError

RULESET = HERE / "ruleset.json"  # the rules GitHub keeps on the default branch and milestone/*
BRANCHES = ("main", "milestone/m1")  # where ready looks for those rules
BOARDS = 1000  # how many of the owner's boards make looks through for one of the repository's name
# the board's workflows the issues count on; GitHub's API lists only some of them, so only those can be checked
WORKFLOWS = ("Auto-add to project", "Auto-archive items", "Item closed")
FLOWS = "query($id:ID!){node(id:$id){...on ProjectV2{workflows(first:50){nodes{name enabled}}}}}"  # gh has no command
CLOSING = (
    "On the board's Workflows page: turn on \"Auto-add to project\" for this repository's issues and pull requests, "
    'turn on "Auto-archive items" with the filter is:closed reason:"not planned", and see that "Item closed" is on.'
)


def scoped(gh: github.GitHub) -> bool:
    """Say whether the owner's own gh sign-in may read and write boards, which only they can allow."""
    hosts = gh.json("auth", "status", "--active", "--hostname", "github.com", "--json", "hosts")["hosts"]
    return "project" in hosts["github.com"][0]["scopes"].split(", ")


def linked(gh: github.GitHub) -> dict[str, Any] | None:
    """Return the board titled with the repository's name and linked to it, or None."""
    boards = gh.json("repo", "view", gh.repo, "--json", "projectsV2")["projectsV2"]["Nodes"]
    return next((board for board in boards if board["title"] == gh.repo.partition("/")[2]), None)


def board_lines(gh: github.GitHub) -> list[str]:
    """Say what isn't ready about the board: the sign-in, the board itself, or a workflow the API lists as off."""
    if not scoped(gh):
        return ["gh can't work on boards as you: run gh auth refresh -s project, which only you can do"]
    if not (board := linked(gh)):
        return [f"No board titled {gh.repo.partition('/')[2]} is linked to {gh.repo}: run app-repo make again"]
    flows = gh.json("api", "graphql", "-f", f"query={FLOWS}", "-f", f"id={board['id']}")["data"]["node"]["workflows"]
    off = [flow["name"] for flow in flows["nodes"] if flow["name"] in WORKFLOWS and not flow["enabled"]]
    return [f'"{name}" is off: turn it on at {board["url"]}/workflows' for name in off]


def rules_lines(gh: github.GitHub) -> list[str]:
    """Say which branches' rules don't refuse a merge without the owner's current approval."""
    lines = []
    for branch in BRANCHES:
        rules = gh.json("api", f"repos/{gh.repo}/rules/branches/{branch}")
        asks = [rule.get("parameters", {}) for rule in rules]  # some kinds of rule, such as deletion, have none
        # the last push approved by someone else is left off: the owner may be the last to push, by merging a task
        if not (
            any(each.get("required_approving_review_count", 0) >= 1 for each in asks)
            and any(each.get("dismiss_stale_reviews_on_push") for each in asks)
            and not any(each.get("require_last_push_approval") for each in asks)
        ):
            lines.append(
                f"The rules on {branch} don't refuse a merge without the owner's current approval: fix them at "
                f"https://github.com/{gh.repo}/settings/rules, or delete them there and run app-repo make again"
            )
    return lines


def deletes(gh: github.GitHub) -> bool:
    """Say whether GitHub deletes a pull request's branch once it's merged, by anyone, as the repository's setting."""
    return gh.json("repo", "view", gh.repo, "--json", "deleteBranchOnMerge")["deleteBranchOnMerge"]


def ready_lines(clone: Path) -> tuple[str, list[str]]:
    """Return the clone's repository, and a line for each thing that isn't ready, with how to put it right."""
    try:
        repo = github.repo_of(clone)
    except GitHubError as error:
        message = f"{clone} isn't a clone of a repository on GitHub: {error}"
        raise GitHubError(message) from error
    gh, lines = github.GitHub(repo), []
    try:
        gh.gh("api", f"repos/{repo}/git/ref/heads/main")
    except GitHubError as error:
        lines.append(f"{repo} has no main branch with a commit: {error}")
    if clone.resolve().parent != Path.cwd().resolve().parent or clone.resolve() == Path.cwd().resolve():
        lines.append(f"{clone} isn't beside the app's folder, which is this one: clone {repo} next to it")
    try:
        bot.check(repo)
    except GitHubError as error:
        lines.append(f"{error}")
    try:
        lines += identity_lines(clone)
    except GitHubError as error:
        lines.append(f"{error}")
    lines += rules_lines(gh)
    lines += [] if deletes(gh) else ["Merged branches aren't deleted: run app-repo make again"]
    lines += board_lines(gh)
    return repo, list(dict.fromkeys(lines))  # without the bot's config, both bot checks say so, and once is enough


def identity_lines(clone: Path) -> list[str]:
    """Say how to make the clone commit as the bot, as bot identity does, unless it does already."""
    login = github.app()["login"]
    said = github.run(["git", "-C", f"{clone}", "config", "--local", "--get-regexp", r"^user\."], ok=(0, 1)).stdout
    held = {key: value for key, _, value in (line.partition(" ") for line in said.splitlines())}
    if held.get("user.name") == login and held.get("user.email", "").endswith(f"+{login}@users.noreply.github.com"):
        return []
    return [f"{clone} doesn't commit as the bot: run bot identity {clone}"]


def ready(args: argparse.Namespace) -> tuple[list[str], int]:
    """Say the repository is ready, or what isn't."""
    repo, lines = ready_lines(args.clone)
    return (lines, 1) if lines else ([f"Ready: {repo}"], 0)


def make(args: argparse.Namespace) -> tuple[list[str], int]:
    """Make what's missing of the repository, its clone, its rules and its board, then say what ready says."""
    gh, done = github.GitHub(args.repo), []
    owner, name = args.repo.split("/")
    try:  # a repository that isn't there is GitHub's 404
        commits = gh.json("api", f"repos/{args.repo}/commits?per_page=2")
    except GitHubError as error:
        if "HTTP 404" not in f"{error}":
            raise
        kind = ["--public", "--license", "mit"] if args.public else ["--private"]
        done.append(f"Made: {gh.gh('repo', 'create', args.repo, *kind, '--add-readme').strip()}")
        commits = []
    if len(commits) > 1:  # its first commit is the README that gh repo create adds
        message = f"{args.repo} is there already, with commits of its own"
        raise GitHubError(message)
    if not args.clone.exists():
        gh.gh("repo", "clone", args.repo, f"{args.clone}")
        done.append(f"Cloned: {args.repo} to {args.clone}")
    elif (there := github.repo_of(args.clone)) != args.repo:
        message = f"{args.clone} is a clone of {there}, not {args.repo}"
        raise GitHubError(message)
    done.append(bot.identity(args.clone))
    rules = json.loads(RULESET.read_text(encoding="utf-8"))
    if all(each["name"] != rules["name"] for each in gh.json("api", f"repos/{args.repo}/rulesets")):
        gh.gh("api", "--method", "POST", f"repos/{args.repo}/rulesets", "--input", f"{RULESET}")
        done.append(f"Rules: {rules['name']}, on main and milestone/*")
    if not deletes(gh):
        gh.gh("repo", "edit", args.repo, "--delete-branch-on-merge")
        done.append("Turned on: Automatically delete head branches")
    if scoped(gh) and not linked(gh):  # without the scope, ready says how to get it, and a rerun makes the board
        listed = ["--owner", owner, "--limit", f"{BOARDS}", "--format", "json"]  # gh lists only 30 unless told
        boards = gh.json("project", "list", *listed)["projects"]
        board = next((each for each in boards if each["title"] == name), None)
        board = board or gh.json("project", "create", "--owner", owner, "--title", name, "--format", "json")
        gh.gh("project", "link", f"{board['number']}", "--owner", owner, "--repo", name)
        done.append(f"Board: {board['url']}")
    lines, code = ready(args)
    return [*done, *lines, CLOSING], code


def main(argv: list[str] | None = None) -> int:
    """Run the command given on the command line, and print what it did or why it couldn't."""
    parser = argparse.ArgumentParser(prog="app-repo", description="Make an app's repository, or say if it's ready.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ready").add_argument("clone", type=Path)
    making = commands.add_parser("make")
    making.add_argument("repo")
    kind = making.add_mutually_exclusive_group(required=True)  # always the owner's pick: public can't be taken back
    kind.add_argument("--public", action="store_true")
    kind.add_argument("--private", action="store_true")
    making.add_argument("clone", type=Path)
    args = parser.parse_args(argv)
    if args.command == "make" and args.repo.count("/") != 1:
        making.error(f"{args.repo} isn't <owner>/<name>")
    try:
        lines, code = (make if args.command == "make" else ready)(args)
    except GitHubError as error:
        lines, code = [f"{error}"], 1
    sys.stdout.write("\n".join(lines) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
