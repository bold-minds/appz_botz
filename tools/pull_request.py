#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyjwt[crypto]==2.15.1", "cryptography==51.0.1"]
# ///
"""Open a pull request as the bot, wait for its checks, and ask the owner to look.

Usage (uv fetches the pinned Python and packages):
    pull_request.py open <clone> <branch> <base> <pr.json> <pull.json> [--review <review.json>] [--issues <issues.json>]
    pull_request.py status <pull.json> <checks.json> [--settled]
    pull_request.py ask <pull.json>

Exit 0 means done or true, 1 that it can't or it isn't, with one line saying why, 2 that it was used wrongly, and 3
not yet, so ask again later. appz's README says what each command does.
"""

import argparse
import contextlib
import importlib.util
import json
import re
import subprocess  # ruff: ignore[suspicious-subprocess-import]: it runs gh, with an argument list
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

SHARED = importlib.util.spec_from_file_location("github", Path(__file__).with_name("github.py"))
github = importlib.util.module_from_spec(SHARED)  # the code bot and pull-request share, loaded by its path
SHARED.loader.exec_module(github)
GitHubError = github.GitHubError

CLOSES = "Closes #"  # the template's line that gets the issue's number
FINDING = re.compile(r"F\d+")  # a finding of the fresh review
GRACE = 300.0  # seconds after a push during which no check yet means waiting, not red
HOUR = 3600.0  # how long --settled waits for the checks to finish
POLL = 30.0  # seconds between looks while --settled waits for a check to start
UNKNOWN = (2.0, 5.0, 10.0)  # waits while GitHub works out whether it can be merged
clock, sleep = time.time, time.sleep  # the tests replace these, so they never wait
KINDS = {"path": {"type": Path}, "flag": {"action": "store_true"}}  # the kinds of arguments, for argparse


def load(path: Path, *needs: str) -> Any:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read a JSON file, an object with these fields when any are named; a GitHubError says when it isn't one."""
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        message = f"{path}: {error.strerror}"
        raise GitHubError(message) from error
    except ValueError as error:
        message = f"{path}: isn't JSON: {error}"
        raise GitHubError(message) from error
    if needs and not (isinstance(held, dict) and set(needs) <= held.keys()):
        message = f"{path}: needs {', '.join(needs)}"
        raise GitHubError(message)
    return held


def when(stamp: str) -> datetime:
    """Read one of GitHub's times."""
    return datetime.fromisoformat(stamp)


def flags(milestone: str | None, labels: list[str], label: str = "--label") -> list[str]:
    """Return gh's arguments that set a milestone, by its title, and add labels."""
    return [*(["--milestone", milestone] if milestone else []), *[part for name in labels for part in (label, name)]]


class Pull:
    """A pull request as pull.json has it, and what GitHub says about it now."""

    def __init__(self, path: Path) -> None:
        """Read pull.json."""
        self.path, self.held = path, load(path, "number", "url", "repo", "branch", "base", "commit")
        self.gh = github.GitHub(self.held["repo"])
        self.number, self.url, self.commit = f"{self.held['number']}", self.held["url"], self.held["commit"]

    def view(self, fields: str, *, same: bool = False) -> dict[str, Any]:
        """Ask GitHub about it as the owner; closed without being merged, or moved when `same`, is a GitHubError."""
        found = self.gh.json("pr", "view", self.number, "--repo", self.gh.repo, "--json", f"state,headRefOid,{fields}")
        message = f"Closed on GitHub: {self.url}" if found["state"] == "CLOSED" else ""
        if same and found["state"] == "OPEN":
            # a pull request's head catches up with a push a little after it, while the branch's own ref moves at once
            ref = self.gh.json("api", f"repos/{self.gh.repo}/git/ref/heads/{self.held['branch']}")["object"]["sha"]
            head = ref if ref != self.commit else found["headRefOid"]
            if head != self.commit:
                message = f"The branch moved: {self.url} is at {head[:7]}, not {self.commit[:7]}. "
                message += "Run pull-request open again"
        if message:
            raise GitHubError(message)
        return found


def described(template: Path, pr: dict[str, Any], review: Path | None) -> str:
    """Fill in the pull request template from pr.json, adding the fresh review's line when there is a review.

    GitHub only puts the template in its own web page, and gh only puts it in an editor, so filling it in is ours.
    """
    if not template.is_file():
        message = f"{template}: isn't there, and the description is made from it"
        raise GitHubError(message)
    fills = {"## Why": [pr["why"]], "## What": [f"- {line}" for line in pr["what"]], "## How to check": [pr["check"]]}
    made, closes = [], False
    for line in re.sub(r"<!--.*?-->", "", template.read_text(encoding="utf-8"), flags=re.DOTALL).splitlines():
        if line.strip() in fills:
            made += [line, "", *fills.pop(line.strip()), ""]
        elif line.strip() == CLOSES:
            closes = True
            made += [f"{CLOSES}{pr['closes']}"] * bool(pr["closes"])
        elif line.strip() != "-":  # the template's empty bullet, which the what replaces
            made.append(line)
    if lacks := [*fills, *[CLOSES] * bool(pr["closes"] and not closes)]:
        message = f"{template}: has no {' or '.join(lacks)} line to fill in"
        raise GitHubError(message)
    if review and review.exists():
        found = [item for item in load(review, "items")["items"] if FINDING.fullmatch(item["id"])]
        fixed = sum(item["kind"] == "fix" for item in found)
        left = f"{len(found)} found, {fixed} fixed, {len(found) - fixed} left as it was" if found else "nothing found"
        made += ["", f"Fresh review: {left}."]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(made)).strip() + "\n"


def marks_of(gh: github.GitHub, closes: int | None, issues: Path | None) -> tuple[str | None, list[str]]:
    """Return the milestone and labels of the issue the pull request closes, or else the milestone of `--issues`."""
    if closes:
        issue = gh.json("issue", "view", f"{closes}", "--repo", gh.repo, "--json", "milestone,labels")
        return (issue["milestone"] or {}).get("title"), [label["name"] for label in issue["labels"]]
    milestone = load(issues, "milestone")["milestone"]["number"] if issues else None
    return gh.json("api", f"repos/{gh.repo}/milestones/{milestone}")["title"] if milestone else None, []


def open_pull(args: argparse.Namespace) -> tuple[list[str], int]:
    """Open the pull request as the bot, or update the one that's open, and write pull.json."""
    command = ["git", "-C", f"{args.clone}", "ls-remote", "--exit-code", "origin", f"refs/heads/{args.branch}"]
    if not (remote := github.run(command, ok=(0, 2)).stdout):  # git exits 2 when the branch isn't there
        message = f"{args.branch} isn't on GitHub: push it first, with bot push"
        raise GitHubError(message)
    pr = load(args.pr, "title", "why", "what", "check", "closes")
    body = described(args.clone / ".github" / "pull_request_template.md", pr, args.review)
    gh = github.GitHub(github.repo_of(args.clone))
    if args.pull.exists():
        pull = Pull(args.pull)
        if pull.view("url")["state"] == "MERGED":
            return [f"Merged already: {pull.url}"], 0
        found = [{"number": pull.number, "url": pull.url}]
    else:
        among = ["--head", args.branch, "--base", args.base, "--state", "open"]
        found = gh.json("pr", "list", "--repo", gh.repo, *among, "--json", "number,url")
    marks = marks_of(gh, pr["closes"], args.issues)
    text = ["--title", pr["title"], "--body-file", "-", "--base", args.base]
    if found:
        url, edit = found[0]["url"], [*text, *flags(*marks, "--add-label")]
        gh.gh("pr", "edit", f"{found[0]['number']}", "--repo", gh.repo, *edit, bot=True, stdin=body)
    else:
        create = ["--head", args.branch, "--assignee", gh.owner(), *text, *flags(*marks)]
        url = gh.gh("pr", "create", "--repo", gh.repo, *create, bot=True, stdin=body).split()[-1]
    held = {"number": int(url.rpartition("/")[2]), "url": url, "repo": gh.repo, "branch": args.branch}
    github.write_json(args.pull, held | {"base": args.base, "commit": remote.split()[0]})
    return [f"Pull request: {url}"], 0


def checked(pull: Pull) -> dict[str, Any]:
    """Look at whether the pull request can be merged, and at its checks, now."""
    found = pull.view("mergeable")
    for wait in UNKNOWN:  # GitHub may still be working out whether it can be merged
        if found["state"] == "MERGED" or found["mergeable"] != "UNKNOWN":
            break
        sleep(wait)
        found = pull.view("mergeable")
    state = {"commit": found["headRefOid"], "state": "waiting", "failed": []}
    if found["state"] != "MERGED" and found["mergeable"] != "MERGEABLE":  # GitHub starts no check on a conflict
        return state | {"state": "conflict"} if found["mergeable"] == "CONFLICTING" else state
    command = ["gh", "pr", "checks", pull.number, "--repo", pull.gh.repo, "--json", "name,bucket,link"]
    done = github.run(command, ok=(0, 1, 8))  # gh exits 1 when a check failed and 8 when one is pending
    if "no checks reported" in done.stderr:  # right after a push, GitHub may not have started one yet
        path = f"repos/{pull.gh.repo}/activity?ref=refs/heads/{pull.held['branch']}&activity_type=push&per_page=100"
        pushed = [when(push["timestamp"]) for push in pull.gh.json("api", path) if push["after"] == state["commit"]]
        if pushed and clock() - pushed[0].timestamp() < GRACE:
            return state
        return state | {"state": "red", "failed": [{"name": "no check started", "url": "", "log": ""}]}
    if not done.stdout:
        raise GitHubError(" ".join(done.stderr.split()))
    checks = json.loads(done.stdout)
    for each in [each for each in checks if each["bucket"] in {"fail", "cancel"}]:
        job = re.search(r"/actions/runs/\d+/jobs?/(\d+)", each["link"])  # only a GitHub Actions job has a log
        try:
            log = pull.gh.gh("run", "view", "--job", job[1], "--repo", pull.gh.repo, "--log-failed") if job else ""
        except GitHubError as error:  # the check is red all the same, so what gh said stands in for its log
            log = f"{error}"
        state["failed"].append({"name": each["name"], "url": each["link"], "log": "\n".join(log.splitlines()[-200:])})
    pending = any(each["bucket"] == "pending" for each in checks)
    return state | {"state": "red" if state["failed"] else "waiting" if pending else "green"}


def status(args: argparse.Namespace) -> tuple[list[str], int]:
    """Write checks.json, after the checks have finished with --settled, and say what they are and where."""
    pull = Pull(args.pull)
    deadline = clock() + HOUR
    checks = checked(pull)
    while args.settled and checks["state"] == "waiting" and clock() < deadline:
        # gh waits for every check to finish, and exits at once when none has started yet
        with contextlib.suppress(subprocess.TimeoutExpired):
            watch = ["gh", "pr", "checks", pull.number, "--repo", pull.gh.repo, "--watch"]
            subprocess.run(watch, capture_output=True, timeout=deadline - clock(), check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: an argument list
        if (checks := checked(pull))["state"] == "waiting" and clock() < deadline:
            sleep(POLL)
    github.write_json(args.checks, checks)
    line = f"{checks['state'].capitalize()}: {pull.url}/checks"
    if checks["state"] == "conflict":
        line = f"Conflict: {pull.held['branch']} can't be merged into {pull.held['base']}: {pull.url}"
    if checks["state"] == "red":
        line = f"Red: {', '.join(each['name'] for each in checks['failed'])}: {pull.url}/checks"
    if checks["state"] == "waiting":
        return [line], 3
    return [line], 0 if args.settled or checks["state"] == "green" else 1


def ask(args: argparse.Namespace) -> tuple[list[str], int]:
    """Ask the owner to review, as the bot, unless they're asked already or have reviewed that commit."""
    pull = Pull(args.pull)
    found = pull.view("reviewRequests,reviews", same=True)
    if found["state"] == "MERGED":
        return [f"Merged already: {pull.url}"], 0
    owner = pull.gh.owner()
    asked = any(each.get("login") == owner for each in found["reviewRequests"])
    seen = any(each["author"]["login"] == owner and each["commit"]["oid"] == pull.commit for each in found["reviews"])
    if not (asked or seen):
        pull.gh.gh("pr", "edit", pull.number, "--repo", pull.gh.repo, "--add-reviewer", owner, bot=True)
    return [f"Asked: {owner}, on {pull.url}"], 0


def main(argv: list[str] | None = None) -> int:
    """Run the command given on the command line, and print what it did or why it couldn't."""
    parser = argparse.ArgumentParser(prog="pull-request", description="Work on a pull request on GitHub.")
    commands = parser.add_subparsers(dest="command", required=True)
    for run, given in (
        (open_pull, "clone:path branch base pr:path pull:path --review:path --issues:path"),
        (status, "pull:path checks:path --settled:flag"),
        (ask, "pull:path"),
    ):
        command = commands.add_parser("open" if run is open_pull else run.__name__)
        command.set_defaults(run=run)
        for each in given.split():
            name, _, kind = each.partition(":")
            command.add_argument(name, **KINDS.get(kind, {}))
    args = parser.parse_args(argv)
    try:
        lines, code = args.run(args)
    except GitHubError as error:
        lines, code = [f"{error}"], 1
    sys.stdout.write("\n".join(lines) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
