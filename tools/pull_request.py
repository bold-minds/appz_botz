#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyjwt[crypto]==2.15.1", "cryptography==51.0.1"]
# ///
"""Open a pull request as the bot, wait for its checks, ask the owner to look, keep what they said, answer, and merge.

Usage (uv fetches the pinned Python and packages):
    pull_request.py open <clone> <branch> <base> <pr.json> <pull.json> [--review <review.json>] [--issues <issues.json>]
    pull_request.py status <pull.json> <checks.json> [--settled]
    pull_request.py ask <pull.json>
    pull_request.py read <pull.json> <words.json> --step <step> [--sorted <review.json>]
    pull_request.py reply <pull.json> <words.json> <review.json> <made>...
    pull_request.py merge <pull.json> <clone>

Exit 0 means done or true, 1 that it can't or it isn't, with one line saying why, 2 that it was used wrongly, and 3
not yet, so ask again later. appz's README says what each command does.
"""

import argparse
import contextlib
import importlib.util
import json
import re
import subprocess  # ruff: ignore[suspicious-subprocess-import]: for its TimeoutExpired, when --settled's wait runs out
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

SHARED = importlib.util.spec_from_file_location("github", Path(__file__).with_name("github.py"))
github = importlib.util.module_from_spec(SHARED)  # the code bot and pull-request share, loaded by its path
SHARED.loader.exec_module(github)
GitHubError = github.GitHubError

WORDS = "words"  # skillz's command that keeps the owner's words
CLOSES = "Closes #"  # the template's line that gets the issue's number
FINDING = re.compile(r"F\d+")  # a finding of the fresh review, which is never posted
HOUR = 3600.0  # how long --settled waits for the checks to finish
POLL = 30.0  # seconds between looks while --settled waits for a check to start
RECORD = "tracked.json"  # next to pull.json: the address of each later's issue, by its mark, written once it's opened
clock, sleep = time.time, time.sleep  # the tests replace these, so they never wait
# the kinds of arguments on the command line, for argparse
KINDS = {"path": {"type": Path}, "paths": {"type": Path, "nargs": "+"}, "flag": {"action": "store_true"}}
KINDS["needed"] = {"required": True}
type Comments = tuple[list[dict[str, Any]], ...]  # the comments on lines, the reviews, and those in the conversation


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


def mark(said: str) -> str:
    """Return the hidden mark an answer or an issue carries, so a later run sees it's there already."""
    return f"<!-- {said} -->"


def by_bot(written: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the comments or issues the bot wrote: anyone could write a mark, so it only counts in the bot's own."""
    bot = github.app()["login"]
    return [each for each in written if each["user"]["login"] == bot]


def quoted(said: str) -> str:
    """Quote someone's words as GitHub shows a quote."""
    return "\n".join(f"> {line}" for line in said.splitlines())


def when(stamp: str) -> datetime:
    """Read one of GitHub's times."""
    return datetime.fromisoformat(stamp)


def on_github(said: dict[str, str]) -> bool:
    """Say whether the owner's words were written on GitHub, rather than said in chat."""
    return said["where"].startswith("https://")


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

    def comments(self) -> Comments:
        """Read its comments on lines, its reviews, and the comments in its conversation."""
        kinds = (f"pulls/{self.number}/comments", f"pulls/{self.number}/reviews", f"issues/{self.number}/comments")
        return tuple(self.gh.pages(f"repos/{self.gh.repo}/{kind}") for kind in kinds)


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


def checked(pull: Pull, found: dict[str, Any] | None = None) -> tuple[dict[str, Any], bool]:
    """Look at whether the pull request can be merged, and at its checks, now; and say whether any check started.

    `found` is what GitHub said about it just now, with `mergeable`, when the caller has asked already.
    """
    found = found or pull.view("mergeable")
    state = {"commit": found["headRefOid"], "state": "waiting", "failed": []}
    # GitHub starts no check on a conflict, and while it says UNKNOWN, it's still working out whether there is one
    if found["state"] != "MERGED" and found["mergeable"] != "MERGEABLE":
        return (state | {"state": "conflict"} if found["mergeable"] == "CONFLICTING" else state), True
    command = ["gh", "pr", "checks", pull.number, "--repo", pull.gh.repo, "--json", "name,bucket,link"]
    done = github.run(command, ok=(0, 1, 8))  # gh exits 1 when a check failed and 8 when one is pending
    if "no checks reported" in done.stderr:  # right after a push, GitHub may not have started one yet
        return state, False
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
    return state | {"state": "red" if state["failed"] else "waiting" if pending else "green"}, True


def status(args: argparse.Namespace) -> tuple[list[str], int]:
    """Write checks.json, after the checks have finished with --settled, and say what they are and where."""
    pull = Pull(args.pull)
    deadline = clock() + HOUR
    checks, started = checked(pull)
    while args.settled and checks["state"] == "waiting" and clock() < deadline:
        # gh waits for every check to finish, and stops at once when none has started yet
        with contextlib.suppress(subprocess.TimeoutExpired):
            watch = ["gh", "pr", "checks", pull.number, "--repo", pull.gh.repo, "--watch"]
            github.run(watch, ok=(0, 1, 8), timeout=deadline - clock())
        if (got := checked(pull))[0]["state"] == "waiting" and clock() < deadline:
            sleep(POLL)
        checks, started = got
    if args.settled and not started:  # the wait ran out, and still no check has started
        checks |= {"state": "red", "failed": [{"name": "no check started", "url": "", "log": ""}]}
    github.write_json(args.checks, checks)
    if checks["state"] == "waiting":
        return [told(pull, checks)], 3
    return [told(pull, checks)], 0 if args.settled or checks["state"] == "green" else 1


def told(pull: Pull, checks: dict[str, Any]) -> str:
    """Say what the checks are, and where to see them."""
    if checks["state"] == "conflict":
        return f"Conflict: {pull.held['branch']} can't be merged into {pull.held['base']}: {pull.url}"
    if checks["state"] == "red":
        return f"Red: {', '.join(each['name'] for each in checks['failed'])}: {pull.url}/checks"
    return f"{checks['state'].capitalize()}: {pull.url}/checks"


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


def owners(pull: Pull, step: str, found: Comments) -> tuple[list[dict[str, str]], int]:
    """Return the owner's comments as entries of words.json, oldest first, and how many others wrote."""
    lines, reviews, talk = found
    every = []  # each comment, with its time and its entry
    for each in lines:  # GitHub's original line and commit stay as they were; `line` moves with each push
        about = f"{each['path']}:{each['original_line']}" if each.get("original_line") else each["path"]
        every.append((each["created_at"], each, about, each["original_commit_id"]))
    # a review with no words only holds comments on lines, or is a bare approval; a pending one isn't sent yet
    every += [
        (each["submitted_at"], each, "", each["commit_id"])
        for each in reviews
        if each["body"] and each["state"] != "PENDING"
    ]
    every += [(each["created_at"], each, "", "") for each in talk]
    bot = github.app()["login"]  # the bot's own answers are nobody's comments
    theirs = [each for each in sorted(every, key=lambda each: when(each[0])) if each[1]["user"]["login"] != bot]
    mine = [
        (comment, about, version)
        for _, comment, about, version in theirs
        if comment["user"]["login"] == pull.gh.owner()
    ]
    said = [
        {"where": comment["html_url"], "step": step, "kind": "comment", "about": about, "version": version}
        | {"words": comment["body"]}
        for comment, about, version in mine
    ]
    return said, len(theirs) - len(said)


def standing(
    pull: Pull, decision: str, found: Comments, notes: list[dict[str, str]], items: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, str]:
    """Return the owner's approval if it stands, or None and why it doesn't."""
    lines, reviews, talk = found
    # a reply in a thread is a review too, but it neither approves nor asks for changes, so it doesn't count
    decided = [
        each
        for each in reviews
        if each["user"]["login"] == pull.gh.owner() and each["state"] in {"APPROVED", "CHANGES_REQUESTED"}
    ]
    last = max(decided, key=lambda each: when(each["submitted_at"]), default=None)
    unsorted = [each["id"] for each in notes if each["id"] not in {item["id"] for item in items}]
    calls = {item["id"] for item in items if item["kind"] == "call"}
    call = next((each["id"] for each in reversed(notes) if each["id"] in calls), "")
    answers = [each["created_at"] for each in by_bot(lines + talk) if call and mark(call) in each["body"]]
    # GitHub's own verdict, which is empty when no rule on the branch asks for a review; then the owner's review decides
    if decision not in {"APPROVED", ""}:  # someone asked for changes, or a review is still needed
        why = f"GitHub's review decision is {decision}"
    elif last is None:  # nobody approved it, or someone else did
        why = "the owner hasn't approved it"
    elif last["state"] != "APPROVED":
        why = "the owner's last review asks for changes"
    elif last["commit_id"] != pull.commit:  # nothing dismisses an approval when the branch moves
        why = f"the approval is of {last['commit_id'][:7]}, not {pull.commit[:7]}"
    elif unsorted:
        why = f"{', '.join(unsorted)} not sorted yet"
    elif call and not answers and on_github(next(each for each in notes if each["id"] == call)):
        why = f"{call} has no answer yet"  # a call made in chat is answered there, so there's no time to compare
    elif answers and when(last["submitted_at"]) <= when(answers[0]):
        why = f"it came before the answer to {call}"  # so a comment that could mean two things is never merged past
    else:
        why = ""
    return (None if why else last), why


def read(args: argparse.Namespace) -> tuple[list[str], int]:
    """Keep the owner's comments, and their approval when it stands."""
    pull = Pull(args.pull)
    found = pull.view("mergeCommit,mergedBy,reviewDecision")
    comments = pull.comments()
    said, others = owners(pull, args.step, comments)
    entries = json.dumps(said, ensure_ascii=False)
    ids = github.run([WORDS, "add", f"{args.words}", "/dev/stdin"], stdin=entries).stdout.split() if said else []
    lines = [f"Kept: {', '.join(dict.fromkeys(ids)) or 'none'}"]
    lines += [f"Not kept: {others} comment{'s' * (others != 1)} by others, at {pull.url}"] * bool(others)
    # the owner merging it is their approval of the commit that was merged; anyone else's merge isn't
    if found["state"] == "MERGED" and (found["mergedBy"] or {}).get("login") == pull.gh.owner():
        keep_merge(pull, found)
        return [*lines, f"Merged: {found['mergeCommit']['oid']}"], 0
    kept = load(args.words)
    items = load(args.sorted, "items")["items"] if args.sorted and args.sorted.exists() else []
    notes = [each for each in kept if each["step"] == args.step and each["kind"] in {"comment", "answer"}]
    approval, why = standing(pull, found["reviewDecision"], comments, notes, items)
    if approval is None:  # a comment to sort, from GitHub or chat, is something to act on
        unsorted = {each["id"] for each in notes} - {item["id"] for item in items}
        return [*lines, f"Not approved: {why}"], 0 if unsorted else 3
    return [*lines, approve(args, approval, kept)], 0


def approve(args: argparse.Namespace, approval: dict[str, Any], kept: list[dict[str, str]]) -> str:
    """Keep the approval with `words approve`, of pull.json as it is, unless it's the step's last entry already."""
    last = next((each for each in reversed(kept) if each["step"] == args.step), {})
    if last.get("kind") == "approval" and last["where"] == approval["html_url"]:
        return f"Approved: {last['id']}"  # so a question asked after it doesn't undo it, once it's answered
    shown = github.run([WORDS, "version", f"{args.words}", f"{args.pull}"]).stdout.strip()  # the commit it was made on
    given = [f"{args.words}", "--step", args.step, "--where", approval["html_url"], "--words", "/dev/stdin"]
    given += ["--shown", shown, f"{args.pull}"]  # the approval's words come on stdin, as they were written
    return github.run([WORDS, "approve", *given], stdin=approval["body"]).stdout.strip()


def answers_of(
    args: argparse.Namespace, kept: dict[str, dict[str, str]], items: list[dict[str, Any]]
) -> dict[str, str]:
    """Return the answer to each item: its reply, or what was done about a fix, from a task's report or its own task."""
    done: dict[str, str] = {}
    for held in map(load, args.made):
        done |= {fix["for"]: f"{fix['did']} ({held['commits'][-1][:7]})" for fix in held.get("fixes", [])}
        for task in held.get("tasks", []):
            done |= dict.fromkeys(task.get("for", []), f"A task of its own: {task['name']}.")
    texts = {item["id"]: done.get(item["id"]) if item["kind"] == "fix" else item.get("reply") for item in items}
    for item in items:
        if not texts[item["id"]] or not (FINDING.fullmatch(item["id"]) or item["id"] in kept):
            why = "has no reply and no fix that was made" if not texts[item["id"]] else f"isn't in {args.words}"
            message = f"{item['id']} {why}, so nothing was posted"
            raise GitHubError(message)
    return texts


def tracked(pull: Pull, item: dict[str, Any], said: dict[str, str] | None) -> int:
    """Find a later's issue, in the record next to pull.json or by its mark among the bot's, or open it as the bot."""
    key = f"#{pull.number} {item['id']}"  # a finding's id repeats from task to task, so the number comes too
    record = pull.path.with_name(RECORD)
    made = load(record) if record.exists() else {}
    url = made.get(key)
    if url is None:  # a run cut off before it wrote the record finds the issue by its mark
        bots = by_bot(pull.gh.pages(f"repos/{pull.gh.repo}/issues?state=all&per_page=100"))
        url = next((each["html_url"] for each in bots if mark(key) in (each["body"] or "")), None)
    if url is None:
        found = pull.view("milestone,labels")
        body = item["issue"]["why"]
        if said and on_github(said):  # only a comment from GitHub is quoted: what was said in private stays private
            body += f"\n\n{quoted(said['words'])}\n\nFrom {said['where']}"
        marks = flags((found["milestone"] or {}).get("title"), [label["name"] for label in found["labels"]])
        given = ["--title", item["issue"]["title"], "--body-file", "-", *marks]
        url = pull.gh.gh("issue", "create", "--repo", pull.gh.repo, *given, bot=True, stdin=f"{body}\n\n{mark(key)}\n")
        url = url.split()[-1]
        github.write_json(record, made | {key: url})  # before anything else, so a run right after this finds it
    return int(url.rpartition("/")[2])


def reply(args: argparse.Namespace) -> tuple[list[str], int]:
    """Answer each comment of review.json in its place as the bot, and open an issue for each one that's for later."""
    pull = Pull(args.pull)
    pull.view("url")
    kept = {each["id"]: each for each in load(args.words)}
    items = load(args.review, "items")["items"]
    texts, numbers = answers_of(args, kept, items), []
    lines, _, talk = pull.comments()
    there = "\n".join(comment["body"] for comment in by_bot(lines + talk))  # the answers posted already have marks
    for item in [item for item in items if item["kind"] == "later"]:
        numbers.append(tracked(pull, item, kept.get(item["id"])))
        texts[item["id"]] += f" Tracked in #{numbers[-1]}."
    posted, chat = [], []
    for item in [item for item in items if item["id"] in kept]:  # a finding is never posted
        if not on_github(kept[item["id"]]):  # what was said in private stays private, for whoever runs it to answer
            chat.append(f"Chat: {item['id']}: {texts[item['id']]}")
            continue
        if mark(item["id"]) not in there:
            answer(pull, kept[item["id"]], f"{texts[item['id']]}\n\n{mark(item['id'])}", lines)
        posted.append(item["id"])
    printed = [f"Replied: {', '.join(posted) or 'none'}", f"Issues: {', '.join(f'#{n}' for n in numbers) or 'none'}"]
    return [*printed, *chat], 0


def answer(pull: Pull, said: dict[str, str], text: str, lines: list[dict[str, Any]]) -> None:
    """Post an answer as the bot: in its thread for a comment on a line, else in the conversation, quoting it."""
    if place := re.search(r"#discussion_r(\d+)$", said["where"]):
        root = next((each.get("in_reply_to_id") for each in lines if f"{each['id']}" == place[1]), None) or place[1]
        path = f"repos/{pull.gh.repo}/pulls/{pull.number}/comments/{root}/replies"  # gh has no command for it
        pull.gh.gh("api", "--method", "POST", path, "--input", "-", bot=True, stdin=json.dumps({"body": text}))
    else:
        body = f"{quoted(said['words'])}\n\n{text}"
        pull.gh.gh("pr", "comment", pull.number, "--repo", pull.gh.repo, "--body-file", "-", bot=True, stdin=body)


def merge(args: argparse.Namespace) -> tuple[list[str], int]:
    """Merge the pull request as the bot once the owner approved it as it is and its checks are green, then tidy up.

    Each step after the merge looks for itself whether it's done, so a run cut off partway, or a pull request the owner
    merged on GitHub, ends the same way.
    """
    pull = Pull(args.pull)
    found = pull.view("mergeable,mergeCommit,reviewDecision", same=True)
    if found["state"] == "OPEN":
        reviews = pull.gh.pages(f"repos/{pull.gh.repo}/pulls/{pull.number}/reviews")
        # read's rule, with no comments to sort: whether each one is sorted and answered is read's to say
        approval, why = standing(pull, found["reviewDecision"], ([], reviews, []), [], [])
        if approval is None:
            return [f"Not approved: {why}"], 1
        checks = checked(pull, found)[0]
        if checks["state"] != "green":
            return [told(pull, checks)], 3 if checks["state"] == "waiting" else 1
        # GitHub refuses it when its rules aren't met, or when the branch moved since the look above
        given = ["--repo", pull.gh.repo, "--merge", "--match-head-commit", pull.commit]
        pull.gh.gh("pr", "merge", pull.number, *given, bot=True)
        found = pull.view("mergeCommit")
    keep_merge(pull, found)  # first, so tidying up that fails never loses it
    lines = [f"Merged: {pull.url}", *([closed(pull)] if pull.held["base"] == "main" else [])]
    return [*lines, *removed(pull, args.clone, found["headRefOid"])], 0


def keep_merge(pull: Pull, found: dict[str, Any]) -> None:
    """Add the commit the merge became to pull.json as `merged`, unless it's there already."""
    if "merged" not in pull.held:
        github.write_json(pull.path, pull.held | {"merged": found["mergeCommit"]["oid"]})


def closed(pull: Pull) -> str:
    """Close the GitHub milestone, as the bot, unless it's closed already; GitHub never closes one by itself."""
    held = load(pull.path.with_name("issues.json"), "milestone")["milestone"]  # publish-tasks wrote it
    path = f"repos/{pull.gh.repo}/milestones/{held['number']}"
    if pull.gh.json("api", path)["state"] == "open":
        pull.gh.gh("api", "--method", "PATCH", path, "-f", "state=closed", bot=True)  # gh has no command for it
    return f"Milestone closed: {held['url']}"


def removed(pull: Pull, clone: Path, head: str) -> list[str]:
    """Remove the clone's worktree on the pull request's branch, then the branch, when nothing in them would be lost.

    `head` is the commit GitHub merged. A local branch anywhere else may have commits GitHub never saw.
    """
    git, branch = ["git", "-C", f"{clone}"], pull.held["branch"]
    listed = [each.splitlines() for each in github.run([*git, "worktree", "list", "--porcelain"]).stdout.split("\n\n")]
    # git lets a branch be in one worktree at most, and a milestone's branch is in none
    at = next((at for at, one in enumerate(listed) if f"branch refs/heads/{branch}" in one), None)
    path = "" if at is None else listed[at][0].removeprefix("worktree ")
    if at == 0:  # git lists the clone's own folder first, and that is never removed
        return [f"Kept: {path}, the clone itself, which has {branch} checked out"]
    # git exits 1, saying nothing, when there's no such branch
    local = github.run([*git, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], ok=(0, 1)).stdout.strip()
    if local and local != head:
        kept = f"{branch} and {path}" if path else branch
        why = f"at {local[:7]}, not the {head[:7]} GitHub merged, so it may have commits GitHub never saw"
        return [f"Kept: {kept}, {why}"]
    if path:
        try:
            github.run([*git, "worktree", "remove", path])
        except GitHubError as error:  # git refuses to remove one with changes not committed, which only --force loses
            if "modified or untracked files" not in f"{error}":
                raise
            return [f"Kept: {path}, which has changes not committed"]
    if local:
        # -D, because GitHub says it's merged, while -d would only look at the clone's own main, which nobody updates
        github.run([*git, "branch", "-D", branch])
    return []


def main(argv: list[str] | None = None) -> int:
    """Run the command given on the command line, and print what it did or why it couldn't."""
    parser = argparse.ArgumentParser(prog="pull-request", description="Work on a pull request on GitHub.")
    commands = parser.add_subparsers(dest="command", required=True)
    for run, given in (
        (open_pull, "clone:path branch base pr:path pull:path --review:path --issues:path"),
        (status, "pull:path checks:path --settled:flag"),
        (ask, "pull:path"),
        (read, "pull:path words:path --step:needed --sorted:path"),
        (reply, "pull:path words:path review:path made:paths"),
        (merge, "pull:path clone:path"),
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
