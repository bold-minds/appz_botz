#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyjwt[crypto]==2.15.1", "cryptography==51.0.1"]
# ///
"""Work on GitHub as the bot, a GitHub App, so that the owner can approve what it opens.

Usage (uv fetches the pinned Python and packages):
    bot.py check <owner>/<name>     make sure the bot can work on the repository
    bot.py identity <clone>         commit as the bot in the clone and its worktrees
    bot.py push <clone> <branch>    push the branch to origin as the bot, never forcing

Exit 0 means done, 1 that it can't, with one line saying why, and 2 that it was used wrongly.
"""

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

SHARED = importlib.util.spec_from_file_location("github", Path(__file__).with_name("github.py"))
github = importlib.util.module_from_spec(SHARED)  # the code bot and pull-request share, loaded by its path
SHARED.loader.exec_module(github)
GitHubError = github.GitHubError

# git's settings for one push, in its environment so nothing is saved: gh hands git the token in GH_TOKEN when it asks
# for the password, in place of any other helper, and an SSH address goes over HTTPS so it's the bot that pushes
PUSH = (
    ("credential.helper", ""),
    ("credential.helper", "!gh auth git-credential"),
    ("url.https://github.com/.insteadOf", "git@github.com:"),
    ("url.https://github.com/.insteadOf", "ssh://git@github.com/"),
)


def check(repo: str) -> str:
    """Make sure the bot can work on the repository, or say why not and the page to fix it on."""
    bot = github.app()
    found = github.installation(bot, repo)
    missing = [name for name in github.NEEDS if found[0].get("permissions", {}).get(name) != "write"]
    if missing:
        message = (
            f"The bot can't write {', '.join(missing)} on {repo}: add it on the App's settings page, under "
            f"Permissions, then accept it at {found[0]['html_url']}"
        )
        raise GitHubError(message)
    github.token(bot, repo, found)  # proves the token can be had
    return f"Bot: {bot['login']} can work on {repo}"


def identity(clone: Path) -> str:
    """Set the clone's own git name and email to the bot's; the email needs the bot's user id."""
    login = github.app()["login"]
    email = f"{json.loads(github.run(['gh', 'api', f'users/{login}']).stdout)['id']}+{login}@users.noreply.github.com"
    for key, value in (("user.name", login), ("user.email", email)):
        github.run(["git", "-C", f"{clone}", "config", "--local", key, value])
    return f"Identity: {login} <{email}>"


def push(clone: Path, branch: str) -> str:
    """Push the branch to origin as the bot. A branch that's already there is fine; one that can't go forward isn't."""
    bot, repo = github.app(), github.repo_of(clone)
    env = os.environ | {
        "GIT_CONFIG_COUNT": f"{len(PUSH)}",
        "GIT_TERMINAL_PROMPT": "0",
        "GH_TOKEN": github.token(bot, repo),
    }
    for number, (key, value) in enumerate(PUSH):
        env |= {f"GIT_CONFIG_KEY_{number}": key, f"GIT_CONFIG_VALUE_{number}": value}
    github.run(["git", "-C", f"{clone}", "push", "origin", f"refs/heads/{branch}:refs/heads/{branch}"], env=env)
    return f"Pushed: {branch} to {repo} as {bot['login']}"


def main(argv: list[str] | None = None) -> int:
    """Run the command given on the command line, and print what it did or why it couldn't."""
    parser = argparse.ArgumentParser(prog="bot", description="Work on GitHub as the bot.")
    commands = parser.add_subparsers(dest="command", required=True)
    checking = commands.add_parser("check")
    checking.add_argument("repo")
    commands.add_parser("identity").add_argument("clone", type=Path)
    pushing = commands.add_parser("push")
    pushing.add_argument("clone", type=Path)
    pushing.add_argument("branch")
    args = parser.parse_args(argv)
    if args.command == "check" and args.repo.count("/") != 1:
        checking.error(f"{args.repo} isn't <owner>/<name>")
    runs = {"check": lambda: check(args.repo), "identity": lambda: identity(args.clone)}
    runs["push"] = lambda: push(args.clone, args.branch)
    try:
        line, code = runs[args.command](), 0
    except GitHubError as error:
        line, code = f"{error}", 1
    sys.stdout.write(f"{line}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
