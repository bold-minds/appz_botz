# Copyright 2026 Bold Minds
"""Unit tests for tools/pull_request.py: `open`, `status`, `ask`, `read` and `reply`, against the stand-in for GitHub.

Each case sets GitHub's side (stand_in.state, with the case's `github` in place of the usual parts) and the files in a
work folder, runs the command, and checks its exit code, what it printed, every file in the work folder, all of
GitHub's side (with the case's `after` in place of those parts), which calls wrote and as whom, and the waits. In a
case's text, `<work>` is the work folder, `<clone>` the clone and `<head>` the commit of its branch.

Each case that succeeds is run twice too, and one case of each command that writes is cut off after its first write
and run again: either way, it ends as if it had run once.
"""

import contextlib
import hashlib
import io
import json
import unittest
from typing import TYPE_CHECKING, Any, ClassVar

from tools import pull_request
from tools.tests import stand_in

if TYPE_CHECKING:
    from pathlib import Path

OWNER, BOT, URL, REPO = stand_in.OWNER, stand_in.BOT, stand_in.URL, stand_in.REPO
OLD, HEAD, MERGE, PUSHED_SINCE = "a" * 40, "b" * 40, "c" * 40, "d" * 40
STEP = "review-m1-t3"
PULL = {"number": 14, "url": URL, "repo": REPO, "branch": "task/m1-t3", "base": "milestone/m1", "commit": HEAD}
LINE_WORDS, TALK_WORDS = "Say what to do next when it fails.", "Can the list be sorted by person?"
MOVED = f"The branch moved: {URL} is at ddddddd, not bbbbbbb. Run pull-request open again\n"
BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"  # what gh says while GitHub is down


def at(time: str) -> str:
    """Return a time of the fake GitHub's day."""
    return f"2000-01-01T{time}Z"


def line(number: int, words: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a comment on a line as the stand-in keeps it: the owner's, on line 10 of the head, unless said."""
    usual = {"user": OWNER, "path": "chores.go", "line": 10, "original_line": 10, "commit": HEAD, "at": at("10:00:00")}
    return {"id": number, "on": 14, "kind": "line", "body": words, **usual, **more}


def talk(number: int, words: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a comment in the conversation as the stand-in keeps it: the owner's, unless said otherwise."""
    return {"id": number, "on": 14, "kind": "talk", "user": OWNER, "body": words, "at": at("10:01:00"), **more}


def review(number: int, state: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a review as the stand-in keeps it: the owner's, of the head, with no words, unless said otherwise."""
    return {
        "id": number,
        "on": 14,
        "user": OWNER,
        "body": "",
        "state": state,
        "commit": HEAD,
        "at": at("11:00:00"),
    } | more


def said(number: int, where: str, words: str, **more: str) -> dict[str, str]:
    """Return an entry of words.json: a comment of the step, unless said otherwise."""
    return (
        {"id": f"W{number}", "at": "", "where": where, "step": STEP, "kind": "comment", "about": "", "version": ""}
        | {"words": words}
        | more
    )


def written(held: Any) -> str:  # ruff: ignore[any-type]: a file's text, or its JSON
    """Return a file's text: a string as it is, anything else as JSON."""
    return held if isinstance(held, str) else json.dumps(held, indent=2)


def approval(number: int, review_id: int) -> dict[str, str]:
    """Return the entry `words approve` keeps for the owner's approval of pull.json as it is."""
    version = hashlib.sha256(written(PULL).encode()).hexdigest()  # the fake words' version of pull.json
    return said(number, f"{URL}#pullrequestreview-{review_id}", "", kind="approval", about="pull.json", version=version)


def sorted_as(*kinds: tuple[str, str]) -> dict[str, Any]:
    """Return a review.json in which address-review sorted these ids as these kinds."""
    return {"items": [{"id": each, "kind": kind, "reply": "Done."} for each, kind in kinds]}


# ---- open

PR = {
    "title": "Add a chore and see it on its day",
    "why": "Nobody can add a chore yet.",
    "what": ["Anyone can add a chore for a person and a day.", "Today's page lists everyone's chores."],
    "check": "Run task run, add a chore for Sam, and see it under Sam's name.",
    "closes": 12,
}
WHAT = "## What\n\n- Anyone can add a chore for a person and a day.\n- Today's page lists everyone's chores.\n\n"
BODY = f"## Why\n\nNobody can add a chore yet.\n\nCloses #12\n\n{WHAT}## How to check\n\n{PR['check']}\n"
OPEN = ["open", "<clone>", "task/m1-t3", "milestone/m1", "<work>/pr.json", "<work>/pull.json"]
MADE = PULL | {"number": 15, "url": f"https://github.com/{REPO}/pull/15", "commit": "<head>"}
NO_PULL = {"pulls": {}, "branches": {"task/m1-t3": "<head>"}}
UNCLOSED = BODY.replace("Closes #12\n\n", "") + "\nFresh review: 2 found, 1 fixed, 1 left as it was.\n"

OPENED: list[dict[str, Any]] = [
    {
        "name": "a branch with no pull request yet",
        "github": NO_PULL,
        "files": {"pr.json": PR},
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": stand_in.pull(body=BODY, commit="<head>")}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": ["pr create as bot"],
    },
    {
        "name": "a pull request that closes no issue, with the fresh review's findings",
        "github": NO_PULL,
        "files": {"pr.json": PR | {"closes": None}, "issues.json": {"milestone": {"number": 1}}}
        | {"review.json": sorted_as(("F1", "fix"), ("F2", "question"), ("W3", "fix"))},
        "args": [*OPEN, "--review", "<work>/review.json", "--issues", "<work>/issues.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": stand_in.pull(body=UNCLOSED, commit="<head>", labels=[])}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": ["pr create as bot"],
    },
    {
        "name": "its pull request open already, and a pull.json from before the branch moved",
        "github": {"pulls": {"14": stand_in.pull(title="Old", body="Old", labels=[], milestone=None, commit="<head>")}},
        "files": {"pr.json": PR, "pull.json": PULL | {"commit": OLD}},
        "prints": f"Pull request: {URL}\n",
        "after": {"pulls": {"14": stand_in.pull(body=BODY, commit="<head>")}},
        "files_after": {"pull.json": PULL | {"commit": "<head>"}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "a fresh review that found nothing",
        "github": NO_PULL,
        "files": {"pr.json": PR, "review.json": {"items": []}},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": stand_in.pull(body=f"{BODY}\nFresh review: nothing found.\n", commit="<head>")}}
        | {"next": 16},
        "files_after": {"pull.json": MADE},
        "writes": ["pr create as bot"],
    },
    {
        "name": "a fresh review that hasn't been done yet, which adds no line",
        "github": NO_PULL,
        "files": {"pr.json": PR},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": stand_in.pull(body=BODY, commit="<head>")}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": ["pr create as bot"],
    },
    {
        "name": "a pull request that's merged, which isn't changed",
        "github": {"pulls": {"14": stand_in.pull(state="MERGED", merged=MERGE)}},
        "files": {"pr.json": PR, "pull.json": PULL},
        "prints": f"Merged already: {URL}\n",
    },
]

NOT_OPENED: list[dict[str, Any]] = [
    {
        "name": "a clone without the pull request template",
        "clone": {"template": None},
        "files": {"pr.json": PR},
        "prints": "<clone>/.github/pull_request_template.md: isn't there, and the description is made from it\n",
        "called": False,
    },
    {
        "name": "a pr.json that isn't JSON",
        "files": {"pr.json": "Add a chore"},
        "prints": "<work>/pr.json: isn't JSON: Expecting value: line 1 column 1 (char 0)\n",
        "called": False,
    },
    {
        "name": "a pr.json without a title",
        "files": {"pr.json": {key: held for key, held in PR.items() if key != "title"}},
        "prints": "<work>/pr.json: needs title, why, what, check, closes\n",
        "called": False,
    },
    {
        "name": "a branch that isn't on GitHub",
        "clone": {"pushed": False},
        "files": {"pr.json": PR},
        "prints": "task/m1-t3 isn't on GitHub: push it first, with bot push\n",
        "called": False,
    },
    {
        "name": "a template without a Closes line or a What heading",
        "clone": {"template": "## Why\n\n## How to check\n"},
        "files": {"pr.json": PR},
        "prints": "<clone>/.github/pull_request_template.md: has no ## What or Closes # line to fill in\n",
        "called": False,
    },
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "files": {"pr.json": PR, "pull.json": PULL},
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "GitHub refusing to open it, which leaves no pull.json",
        "github": NO_PULL | {"fail": [{"call": "pr create", "times": 1, "said": "HTTP 422: Validation Failed"}]},
        "files": {"pr.json": PR},
        "prints": "HTTP 422: Validation Failed\n",
        "after": {"fail": [{"call": "pr create", "times": 0, "said": "HTTP 422: Validation Failed"}]},
    },
]

# ---- status

STATUS = ["status", "<work>/pull.json", "<work>/checks.json"]
JOB = f"https://github.com/{REPO}/actions/runs/7/job/77"
LONG_LOG = "\n".join(f"line {n}" for n in range(1, 251))
NO_LOG = "HTTP 404: Not Found (https://api.github.com/repos/example/chores/actions/jobs/0/logs)"


def checks(*buckets: str) -> list[dict[str, str]]:
    """Return gh's checks of a pull request, one in each bucket."""
    return [{"name": f"check {n}", "bucket": bucket, "link": JOB} for n, bucket in enumerate(buckets, 1)]


def state_of(state: str, *failed: dict[str, str]) -> dict[str, Any]:
    """Return checks.json for the head."""
    return {"checks.json": {"commit": HEAD, "state": state, "failed": list(failed)}}


LOOKED: list[dict[str, Any]] = [
    {
        "name": "every check passed or was skipped",
        "github": {"checks": {HEAD: checks("pass", "skipping")}},
        "prints": f"Green: {URL}/checks\n",
        "files_after": state_of("green"),
    },
    {
        "name": "a check still running",
        "github": {"checks": {HEAD: checks("pass", "pending")}},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": state_of("waiting"),
    },
    {
        "name": "a failed GitHub Actions job, with the end of its log",
        "github": {"checks": {HEAD: checks("pass", "fail")}, "logs": {"77": LONG_LOG}},
        "prints": f"Red: check 2: {URL}/checks\n",
        "code": 1,
        "files_after": state_of("red", {"name": "check 2", "url": JOB, "log": LONG_LOG.partition("line 50\n")[2]}),
    },
    {
        "name": "a failed job whose log GitHub can't give, which says so in place of the log",
        "github": {"checks": {HEAD: checks("fail")}},
        "prints": f"Red: check 1: {URL}/checks\n",
        "code": 1,
        "files_after": state_of("red", {"name": "check 1", "url": JOB, "log": NO_LOG}),
    },
    {
        "name": "a conflict, whatever the checks say",
        "github": {"pulls": {"14": stand_in.pull(mergeable="CONFLICTING")}, "checks": {HEAD: checks("pass")}},
        "prints": f"Conflict: task/m1-t3 can't be merged into milestone/m1: {URL}\n",
        "code": 1,
        "files_after": state_of("conflict"),
    },
    {
        "name": "no check yet, two minutes after the push",
        "github": {"activity": [{"ref": "refs/heads/task/m1-t3", "after": HEAD, "timestamp": at("11:58:00")}]},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": state_of("waiting"),
    },
    {
        "name": "checks GitHub was too busy to read once",
        "github": {"checks": {HEAD: checks("pass")}, "fail": [{"call": "pr checks", "times": 1, "said": BAD_GATEWAY}]},
        "prints": f"Green: {URL}/checks\n",
        "after": {"fail": [{"call": "pr checks", "times": 0, "said": BAD_GATEWAY}]},
        "files_after": state_of("green"),
        "waits": [5.0],
    },
    {
        "name": "a cancelled check that isn't a GitHub Actions job, which has no log",
        "github": {"checks": {HEAD: [{"name": "build", "bucket": "cancel", "link": "https://ci.example.com/5"}]}},
        "prints": f"Red: build: {URL}/checks\n",
        "code": 1,
        "files_after": state_of("red", {"name": "build", "url": "https://ci.example.com/5", "log": ""}),
    },
    {
        "name": "GitHub still working out whether it can be merged, after every look",
        "github": {"pulls": {"14": stand_in.pull(mergeable=["UNKNOWN"])}},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": state_of("waiting"),
        "waits": [2.0, 5.0, 10.0],
    },
    {
        "name": "no check yet, ten minutes after the push",
        "github": {"activity": [{"ref": "refs/heads/task/m1-t3", "after": HEAD, "timestamp": at("11:50:00")}]},
        "prints": f"Red: no check started: {URL}/checks\n",
        "code": 1,
        "files_after": state_of("red", {"name": "no check started", "url": "", "log": ""}),
    },
    {
        "name": "a merged pull request, which can't be in conflict",
        "github": {"pulls": {"14": stand_in.pull(state="MERGED", mergeable="CONFLICTING")}}
        | {"checks": {HEAD: checks("pass")}},
        "prints": f"Green: {URL}/checks\n",
        "files_after": state_of("green"),
    },
    {
        "name": "settled: the checks finish red, which still exits 0",
        "github": {"checks": {HEAD: checks("pending")}, "watched": {HEAD: checks("fail")}, "logs": {"77": "It broke."}},
        "args": [*STATUS, "--settled"],
        "prints": f"Red: check 1: {URL}/checks\n",
        "after": {"checks": {HEAD: checks("fail")}},
        "files_after": state_of("red", {"name": "check 1", "url": JOB, "log": "It broke."}),
    },
    {
        "name": "settled: the hour is up",
        "github": {"checks": {HEAD: checks("pending")}},
        "hour": 60.0,
        "args": [*STATUS, "--settled"],
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": state_of("waiting"),
        "waits": [30.0, 30.0],
    },
]

NOT_LOOKED: list[dict[str, Any]] = [
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "gh failing to read the checks",
        "github": {"fail": [{"call": "pr checks", "times": 1, "said": "HTTP 401: Bad credentials"}]},
        "prints": "HTTP 401: Bad credentials\n",
        "after": {"fail": [{"call": "pr checks", "times": 0, "said": "HTTP 401: Bad credentials"}]},
    },
    {"name": "a pull.json that isn't there", "files": {"pull.json": None}, "called": False}
    | {"prints": "<work>/pull.json: No such file or directory\n"},
]

# ---- ask

ASKED: list[dict[str, Any]] = [
    {
        "name": "the owner not asked yet",
        "prints": f"Asked: {OWNER}, on {URL}\n",
        "after": {"pulls": {"14": stand_in.pull(asked=[OWNER])}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "the owner reviewed that commit already",
        "github": {"reviews": [review(201, "COMMENTED")]},
        "prints": f"Asked: {OWNER}, on {URL}\n",
    },
    {
        "name": "the owner reviewed an earlier commit, so they're asked again",
        "github": {"reviews": [review(201, "CHANGES_REQUESTED", commit=OLD)]},
        "prints": f"Asked: {OWNER}, on {URL}\n",
        "after": {"pulls": {"14": stand_in.pull(asked=[OWNER])}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "a merged pull request",
        "github": {"pulls": {"14": stand_in.pull(state="MERGED", merged=MERGE)}},
        "prints": f"Merged already: {URL}\n",
    },
]

NOT_ASKED: list[dict[str, Any]] = [
    {
        "name": "a branch whose pull request moved since pull.json was written",
        "github": {"pulls": {"14": stand_in.pull(commit=OLD)}},
        "prints": f"The branch moved: {URL} is at aaaaaaa, not bbbbbbb. Run pull-request open again\n",
    },
    {"name": "a push the pull request hasn't caught up with yet", "github": {"branches": {"task/m1-t3": PUSHED_SINCE}}}
    | {"prints": MOVED},
]

# ---- read

READ = ["read", "<work>/pull.json", "<work>/words.json", "--step", STEP, "--sorted", "<work>/review.json"]
LINE_101, TALK_102 = line(101, LINE_WORDS), talk(102, TALK_WORDS)
ON_LINE = said(1, f"{URL}#discussion_r101", LINE_WORDS, about="chores.go:10", version=HEAD)
IN_TALK = said(2, f"{URL}#issuecomment-102", TALK_WORDS)
CALL = line(501, "Do you mean the button or its words? Pick: the words.\n\n<!-- W1 -->", user=BOT, reply_to=101)
UNAPPROVED = "Not approved: the owner hasn't approved it\n"
OWNERS_MERGE = stand_in.pull(state="MERGED", merged=MERGE, merged_by=OWNER)

KEPT: list[dict[str, Any]] = [
    {
        "name": "a comment on a line and one in the conversation, and one by someone else, not kept",
        "github": {"comments": [LINE_101, TALK_102, talk(103, "Nice work!", user="someone-else")]},
        "prints": f"Kept: W1, W2\nNot kept: 1 comment by others, at {URL}\n{UNAPPROVED}",
        "files_after": {"words.json": [ON_LINE, IN_TALK]},
        "writes": ["words add as owner"],
    },
    {
        "name": "a comment whose line moved with a push, and one the owner edited",
        "github": {"comments": [LINE_101 | {"line": 14}, TALK_102]},
        "files": {"words.json": [ON_LINE, IN_TALK | {"words": "Sorted how?"}]},
        "prints": f"Kept: W1, W3\n{UNAPPROVED}",
        "files_after": {"words.json": [ON_LINE, IN_TALK | {"words": "Sorted how?"}, IN_TALK | {"id": "W3"}]},
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval that stands",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "fix"))},
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval with a comment that isn't sorted",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "prints": "Kept: W1\nNot approved: W1 not sorted yet\n",
        "files_after": {"words.json": [ON_LINE]},
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval of an earlier commit",
        "github": {"reviews": [review(201, "APPROVED", commit=OLD)]},
        "prints": "Kept: none\nNot approved: the approval is of aaaaaaa, not bbbbbbb\n",
        "code": 3,
    },
    {
        "name": "an approval made before the answer to a call",
        "github": {"comments": [LINE_101, CALL | {"at": at("11:30:00")}], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "prints": "Kept: W1\nNot approved: it came before the answer to W1\n",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval followed by a reply in a thread, which doesn't count as a review",
        "github": {
            "comments": [LINE_101, line(104, "Thanks, that's it.", reply_to=101, at=at("11:30:00"))],
            "reviews": [review(201, "APPROVED"), review(202, "COMMENTED", at=at("11:30:00"))],
        },
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "fix"), ("W2", "question"))},
        "prints": "Kept: W1, W2\nApproved: W3\n",
        "files_after": {
            "words.json": [
                ON_LINE,
                ON_LINE | {"id": "W2", "where": f"{URL}#discussion_r104", "words": "Thanks, that's it."},
                approval(3, 201),
            ]
        },
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval made after the answer to a call",
        "github": {"comments": [LINE_101, CALL | {"at": at("11:30:00")}]}
        | {"reviews": [review(201, "APPROVED", at=at("12:00:00"))]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "a call whose mark is only in someone else's comment, which isn't the bot's answer",
        "github": {"comments": [LINE_101, talk(103, "Done.\n\n<!-- W1 -->", user="someone-else", at=at("10:30:00"))]}
        | {"reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "prints": f"Kept: W1\nNot kept: 1 comment by others, at {URL}\nNot approved: W1 has no answer yet\n",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "a call with no answer yet",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "prints": "Kept: W1\nNot approved: W1 has no answer yet\n",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "a call made in chat, whose answer in chat has no time to compare",
        "github": {"reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [said(1, "chat", "Make it bigger")], "review.json": sorted_as(("W1", "call"))},
        "prints": "Kept: none\nApproved: W2\n",
        "files_after": {"words.json": [said(1, "chat", "Make it bigger"), approval(2, 201)]},
        "writes": ["words approve as owner"],
    },
    {
        "name": "an approval with words, which are a comment too",
        "github": {"reviews": [review(201, "APPROVED", body="Looks good")]},
        "files": {"review.json": sorted_as(("W1", "question"))},
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {
            "words.json": [
                said(1, f"{URL}#pullrequestreview-201", "Looks good", version=HEAD),
                approval(2, 201) | {"words": "Looks good"},
            ]
        },
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "a question after the approval, which doesn't undo it once it's sorted",
        "github": {"comments": [LINE_101, TALK_102 | {"at": at("11:30:00")}], "reviews": [review(201, "APPROVED")]},
        "files": {
            "words.json": [ON_LINE, approval(2, 201), IN_TALK | {"id": "W3"}],
            "review.json": sorted_as(("W1", "fix"), ("W3", "question")),
        },
        "prints": "Kept: W1, W3\nApproved: W4\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201), IN_TALK | {"id": "W3"}, approval(4, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "a last review that asks for changes",
        "github": {"reviews": [review(201, "APPROVED", at=at("10:30:00")), review(202, "CHANGES_REQUESTED")]},
        "prints": "Kept: none\nNot approved: the owner's last review asks for changes\n",
        "code": 3,
    },
    {
        "name": "a comment in chat that isn't sorted, which is something to act on",
        "files": {"words.json": [said(1, "chat", "Make it bigger")]},
        "prints": f"Kept: none\n{UNAPPROVED}",
    },
    {
        "name": "a pull request the owner merged",
        "github": {"pulls": {"14": OWNERS_MERGE}, "comments": [LINE_101]},
        "prints": f"Kept: W1\nMerged: {MERGE}\n",
        "files_after": {"words.json": [ON_LINE], "pull.json": PULL | {"merged": MERGE}},
        "writes": ["words add as owner"],
    },
    {
        "name": "a pull request someone else merged, which isn't the owner's approval",
        "github": {"pulls": {"14": OWNERS_MERGE | {"merged_by": "someone-else"}}},
        "prints": f"Kept: none\n{UNAPPROVED}",
        "code": 3,
    },
]

NOT_KEPT: list[dict[str, Any]] = [
    {
        "name": "an approval of the head the pull request shows, after a push it hasn't caught up with yet",
        "github": {"branches": {"task/m1-t3": PUSHED_SINCE}, "reviews": [review(201, "APPROVED")]},
        "prints": MOVED,
    },
    {
        "name": "a words.json that isn't JSON, which words says",
        "github": {"comments": [LINE_101]},
        "files": {"words.json": "not JSON"},
        "prints": "words: <work>/words.json: isn't JSON\n",
    },
]

# ---- reply

REPLY = ["reply", "<work>/pull.json", "<work>/words.json", "<work>/review.json", "<work>/report.json"]
REPORT = {"task": "T3", "branch": "task/m1-t3", "base": OLD, "commits": [OLD, MERGE], "libraries": [], "not_new": []}
REPORT |= {"fixes": [{"for": "W1", "did": "Each error message now says what to do next."}]}
ISSUES = {"milestone": {"number": 1}, "project": {"number": 3, "url": "https://github.com/orgs/example/projects/3"}}
TASKS = {"app": "Chores", "milestone": "M1"}
TASKS |= {"tasks": [{"id": "T4", "kind": "change", "name": "Sort a day's chores by person", "for": ["W2"]}]}
LATER = {"id": "W2", "kind": "later", "reply": "Yes, after this milestone."}
LATER |= {"issue": {"title": "Sort a day's chores by person", "why": "On a busy day it's hard to find your own."}}
ISSUE_URL = f"https://github.com/{REPO}/issues/15"
QUOTED = f"> {TALK_WORDS}\n\n"
TRACKED = talk(500, f"{QUOTED}Yes, after this milestone. Tracked in #15.\n\n<!-- W2 -->", user=BOT, at=at("01:00:01"))
ISSUE_BODY = f"{LATER['issue']['why']}\n\n> {TALK_WORDS}\n\nFrom {URL}#issuecomment-102\n\n<!-- #14 W2 -->\n"
NEW_ISSUE = {"title": "Sort a day's chores by person", "body": ISSUE_BODY, "by": BOT}
NEW_ISSUE |= {"milestone": "Today's chores on one page", "labels": ["story: Add a chore"]}
ANSWERED = {"words.json": [ON_LINE, IN_TALK], "report.json": REPORT}
IN_THREAD = line(500, "It says so.\n\n<!-- W1 -->", user=BOT, reply_to=101, at=at("01:00:01"))  # the bot's answer
OTHERS = talk(103, "Copied: <!-- W2 -->", user="someone-else")  # someone else's comment, holding an answer's mark

REPLIED: list[dict[str, Any]] = [
    {
        "name": "a fix on a line, answered in its thread, and a question in the conversation, quoted",
        "github": {"comments": [LINE_101, TALK_102]},
        "files": ANSWERED | {"review.json": {"items": [{"id": "W1", "kind": "fix"}, LATER | {"kind": "question"}]}},
        "prints": "Replied: W1, W2\nIssues: none\n",
        "after": {
            "comments": [
                LINE_101,
                TALK_102,
                IN_THREAD | {"body": f"{REPORT['fixes'][0]['did']} (ccccccc)\n\n<!-- W1 -->"},
                talk(501, f"{QUOTED}Yes, after this milestone.\n\n<!-- W2 -->", user=BOT, at=at("01:00:02")),
            ],
            "next_id": 502,
            "clock": 3602,
        },
        "writes": ["api POST as bot", "pr comment as bot"],
    },
    {
        "name": "a later, its issue on the board, while GitHub's list doesn't show a new issue for a moment",
        "github": {"comments": [TALK_102], "lags": True},
        "files": ANSWERED | {"review.json": {"items": [LATER]}, "issues.json": ISSUES},
        "args": [*REPLY, "--issues", "<work>/issues.json"],
        "prints": "Replied: W2\nIssues: #15\n",
        "after": {"issues": stand_in.state()["issues"] | {"15": NEW_ISSUE}, "board": {"3": [ISSUE_URL]}}
        | {"comments": [TALK_102, TRACKED], "next": 16, "next_id": 501, "clock": 3601},
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot", "project item-add as owner", "pr comment as bot"],
        "waits": [5.0],
    },
    {
        "name": "a later whose issue the answer posted says, while GitHub's list doesn't show it yet",
        "github": {"comments": [TALK_102, TRACKED], "issues": stand_in.state()["issues"] | {"15": NEW_ISSUE}}
        | {"hidden": ["15"], "next": 16, "next_id": 501},
        "files": ANSWERED | {"review.json": {"items": [LATER]}},
        "prints": "Replied: W2\nIssues: #15\n",
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
    },
    {
        "name": "an answer to a reply in a thread, which goes to the thread's first comment",
        "github": {"comments": [LINE_101, line(104, "And when it's slow?", reply_to=101)]},
        "files": ANSWERED
        | {"words.json": [ON_LINE | {"where": f"{URL}#discussion_r104", "words": "And when it's slow?"}]}
        | {"review.json": {"items": [{"id": "W1", "kind": "question", "reply": "It says so."}]}},
        "prints": "Replied: W1\nIssues: none\n",
        "after": {
            "comments": [LINE_101, line(104, "And when it's slow?", reply_to=101), IN_THREAD],
            "next_id": 501,
            "clock": 3601,
        },
        "writes": ["api POST as bot"],
    },
    {
        "name": "a question whose mark is in someone else's comment and a later's in their issue, both still made",
        "github": {"comments": [TALK_102, OTHERS]}
        | {"issues": stand_in.state()["issues"] | {"13": {"title": "Me", "body": "<!-- #14 W3 -->", "by": "someone"}}},
        "files": {"words.json": [ON_LINE, IN_TALK, said(3, "chat", "Sort it by person?")], "report.json": REPORT}
        | {"review.json": {"items": [LATER | {"kind": "question"}, LATER | {"id": "W3"}]}},
        "prints": "Replied: W2\nIssues: #15\nChat: W3: Yes, after this milestone. Tracked in #15.\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {"13": {"title": "Me", "body": "<!-- #14 W3 -->", "by": "someone"}}
            | {"15": NEW_ISSUE | {"body": f"{LATER['issue']['why']}\n\n<!-- #14 W3 -->\n"}},
            "comments": [TALK_102, OTHERS, TRACKED | {"body": f"{QUOTED}Yes, after this milestone.\n\n<!-- W2 -->"}],
            "next": 16,
            "next_id": 501,
            "clock": 3601,
        },
        "files_after": {"tracked.json": {"#14 W3": ISSUE_URL}},
        "writes": ["issue create as bot", "pr comment as bot"],
        "waits": [5.0],
    },
    {
        "name": "a fix that's a task of its own",
        "github": {"comments": [TALK_102]},
        "files": ANSWERED | {"review.json": {"items": [{"id": "W2", "kind": "fix"}]}, "tasks.json": TASKS},
        "args": [*REPLY, "<work>/tasks.json"],
        "prints": "Replied: W2\nIssues: none\n",
        "after": {
            "comments": [
                TALK_102,
                TRACKED | {"body": f"{QUOTED}A task of its own: {TASKS['tasks'][0]['name']}.\n\n<!-- W2 -->"},
            ],
            "next_id": 501,
            "clock": 3601,
        },
        "writes": ["pr comment as bot"],
    },
    {
        "name": "a later asked in chat, whose issue doesn't quote what was said in private",
        "files": {"words.json": [said(2, "chat", "Sort it by person?")], "review.json": {"items": [LATER]}}
        | {"report.json": REPORT},
        "prints": "Replied: none\nIssues: #15\nChat: W2: Yes, after this milestone. Tracked in #15.\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {"15": NEW_ISSUE | {"body": f"{LATER['issue']['why']}\n\n<!-- #14 W2 -->\n"}}
        }
        | {"next": 16},
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot"],
        "waits": [5.0],
    },
    {
        "name": "a question asked in chat, answered there, and a finding, never posted",
        "files": {"words.json": [said(3, "chat", "Could the page be darker?")], "report.json": REPORT}
        | {
            "review.json": {
                "items": [
                    {"id": "W3", "kind": "question", "reply": "Yes."},
                    {"id": "F1", "kind": "question", "reply": "No."},
                ]
            }
        },
        "prints": "Replied: none\nIssues: none\nChat: W3: Yes.\n",
    },
]

NOT_REPLIED: list[dict[str, Any]] = [
    {
        "name": "an answer GitHub made but answered with a 502, which isn't made again",
        "github": {
            "comments": [TALK_102],
            "fail": [{"call": "pr comment", "times": 1, "said": BAD_GATEWAY, "landed": True}],
        },
        "files": ANSWERED | {"review.json": {"items": [LATER | {"kind": "question"}]}},
        "prints": f"{BAD_GATEWAY}\n",
        "after": {
            "comments": [TALK_102, TRACKED | {"body": f"{QUOTED}Yes, after this milestone.\n\n<!-- W2 -->"}],
            "next_id": 501,
            "clock": 3601,
            "fail": [{"call": "pr comment", "times": 0, "said": BAD_GATEWAY, "landed": True}],
        },
        "writes": ["pr comment as bot"],
    },
    {
        "name": "a fix that isn't made yet",
        "github": {"comments": [LINE_101]},
        "files": ANSWERED
        | {"report.json": REPORT | {"fixes": []}, "review.json": {"items": [{"id": "W1", "kind": "fix"}]}},
        "prints": "W1 has no reply and no fix that was made, so nothing was posted\n",
    },
    {
        "name": "an item that isn't the owner's words or a finding",
        "files": ANSWERED | {"review.json": {"items": [{"id": "W9", "kind": "question", "reply": "Yes."}]}},
        "prints": "W9 isn't in <work>/words.json, so nothing was posted\n",
    },
    {
        "name": "a board the owner's sign-in can't write, though the rest is done",
        "github": {"comments": [TALK_102], "scopes": ["repo"]},
        "files": ANSWERED | {"review.json": {"items": [LATER]}, "issues.json": ISSUES},
        "args": [*REPLY, "--issues", "<work>/issues.json"],
        "prints": "Replied: W2\nIssues: #15\nThe board: error: your authentication token is missing required scopes "
        "[project]. Run gh auth refresh -s project, then this again\n",
        "after": {"issues": stand_in.state()["issues"] | {"15": NEW_ISSUE}}
        | {"comments": [TALK_102, TRACKED], "next": 16, "next_id": 501, "clock": 3601},
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot", "pr comment as bot"],
        "waits": [5.0],
    },
]


# ---- the runs


def filled(held: Any, values: dict[str, str]) -> Any:  # ruff: ignore[any-type]: any JSON, and the same back
    """Put the case's folders and commit in place of `<work>`, `<clone>` and `<head>`."""
    if isinstance(held, str):
        for name, value in values.items():
            held = held.replace(f"<{name}>", value)
        return held
    if isinstance(held, list):
        return [filled(each, values) for each in held]
    return {key: filled(each, values) for key, each in held.items()} if isinstance(held, dict) else held


def present(files: dict[str, Any]) -> dict[str, Any]:
    """Leave out each file a case sets to None, which isn't in the work folder."""
    return {name: held for name, held in files.items() if held is not None}


def read_back(folder: Path) -> dict[str, Any]:
    """Read every file in the work folder: JSON as JSON, anything else as text."""
    found = {path.name: path.read_text(encoding="utf-8") for path in sorted(folder.iterdir())}
    for name, text in found.items():
        with contextlib.suppress(ValueError):  # a file that isn't JSON stays text
            found[name] = json.loads(text)
    return found


class Commands(unittest.TestCase):
    """What the tests of each command share: setting up a case, running it, and what it should end with."""

    maxDiff = None
    usual: tuple[str, ...] = ()  # the command's arguments when a case doesn't give its own
    files: ClassVar[dict[str, Any]] = {}  # the work folder's files, to which a case adds its own

    @classmethod
    def places(cls, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Make the work folder, and return what `<work>` stands for."""
        del case  # only open's cases say what clone they need
        (gh.root / "work").mkdir()
        return {"work": f"{gh.root / 'work'}"}

    def arrange(self, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Set GitHub's side and the work folder for the case, and return what its text stands for."""
        values = self.places(gh, case)
        gh.seed(filled(stand_in.state(**case.get("github", {})), values))
        for name, held in present(filled(self.files | case.get("files", {}), values)).items():
            (gh.root / "work" / name).write_text(written(held), encoding="utf-8")
        return values

    def act(self, values: dict[str, str], case: dict[str, Any]) -> tuple[int, str]:
        """Run the case's command and return its exit code and what it printed."""
        printed = io.StringIO()
        # a case may make --settled's hour shorter than a real one, so the test of its end is quick
        with (
            contextlib.redirect_stdout(printed),
            unittest.mock.patch.object(pull_request, "HOUR", case.get("hour", 3600.0)),
        ):
            code = pull_request.main(filled(case.get("args", list(self.usual)), values))
        return code, printed.getvalue()

    @staticmethod
    def outcome(gh: stand_in.GitHub, result: tuple[int, str]) -> dict[str, Any]:
        """Return all that a run left: its exit code and printed text, the files, GitHub's side, writes and waits."""
        made = [call for call in gh.calls() if call["wrote"]]  # gh's api writes are told apart by their method
        writes = [f"{' '.join(call['args'][:2]).replace('--method', 'POST')} as {call['as']}" for call in made]
        files, github = read_back(gh.root / "work"), gh.held()
        return {"code": result[0], "prints": result[1], "files": files, "github": github, "writes": writes} | {
            "waits": gh.waits,
            "called": bool(gh.calls()),
        }

    def expected(self, case: dict[str, Any], values: dict[str, str], code: int) -> dict[str, Any]:
        """Return all that the case should leave."""
        files = present(filled(self.files | case.get("files", {}) | case.get("files_after", {}), values))
        made = stand_in.state(**case.get("github", {})) | case.get("after", {})
        github = {key: held for key, held in made.items() if key != "hidden"}  # how it lags isn't GitHub's side
        prints = filled(case["prints"], values)
        return {"code": case.get("code", code), "prints": prints, "files": files, "github": filled(github, values)} | {
            "writes": case.get("writes", []),
            "waits": case.get("waits", []),
            "called": case.get("called", True),  # False for a case that stops before asking gh anything
        }

    def succeeds(self, cases: list[dict[str, Any]]) -> None:
        """Run each case once and check all it left."""
        for case in cases:
            with self.subTest(case["name"]), stand_in.GitHub(pull_request) as gh:
                # Arrange
                values = self.arrange(gh, case)

                # Act
                result = self.act(values, case)

                # Assert
                self.assertEqual(self.outcome(gh, result), self.expected(case, values, 0))

    def fails(self, cases: list[dict[str, Any]]) -> None:
        """Run each case once and check it exits 1, saying why, and changes nothing but what it says."""
        for case in cases:
            with self.subTest(case["name"]), stand_in.GitHub(pull_request) as gh:
                # Arrange
                values = self.arrange(gh, case)

                # Act
                result = self.act(values, case)

                # Assert
                self.assertEqual(self.outcome(gh, result), self.expected(case, values, 1))

    def succeeds_twice(self, cases: list[dict[str, Any]]) -> None:
        """Run each case twice: the second run ends as the first did, and prints the same."""
        for case in cases:
            with self.subTest(case["name"]), stand_in.GitHub(pull_request) as gh:
                # Arrange
                values = self.arrange(gh, case)
                self.act(values, case)

                # Act
                result = self.act(values, case)

                # Assert
                ignored = {"writes": None, "waits": None}  # they're the two runs'
                self.assertEqual(self.outcome(gh, result) | ignored, self.expected(case, values, 0) | ignored)

    def succeeds_after_a_cut(self, case: dict[str, Any]) -> None:
        """Cut the case off after its first write, run it again, and check it ends as if it had run once."""
        with stand_in.GitHub(pull_request) as gh:
            # Arrange
            values = self.arrange(gh, case)
            gh.cut_after(1)
            stopped = self.act(values, case)

            # Act
            result = self.act(values, case)

            # Assert
            ignored = {"writes": None, "waits": None}  # they're the two runs'
            expected = (1, self.expected(case, values, 0) | ignored)
            self.assertEqual((stopped[0], self.outcome(gh, result) | ignored), expected)


class TestOpen(Commands):
    """`pull-request open` opens the pull request of a branch, or updates it, as the bot, and writes pull.json."""

    usual = tuple(OPEN)

    @classmethod
    def places(cls, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Also make the clone the case needs, and return what `<clone>` and `<head>` stand for."""
        clone, head = stand_in.clone(gh.root, **case.get("clone", {}))
        return super().places(gh, case) | {"clone": f"{clone}", "head": head}

    def test_open_succeeds(self) -> None:
        """The description is the template filled in, with the milestone and labels of the issue it closes."""
        self.succeeds(OPENED)

    def test_open_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it finds the pull request and changes nothing."""
        self.succeeds_twice(OPENED)

    def test_open_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after opening it, it finds it the next time and doesn't open another."""
        self.succeeds_after_a_cut(OPENED[0])

    def test_open_fails(self) -> None:
        """It says why in one line, and writes no pull.json."""
        self.fails(NOT_OPENED)


class TestStatus(Commands):
    """`pull-request status` writes checks.json, waiting for the checks with --settled."""

    usual = tuple(STATUS)
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL}

    def test_status_succeeds(self) -> None:
        """It writes the state and exits 0 when green, 3 when waiting and 1 when red or in conflict."""
        self.succeeds(LOOKED)

    def test_status_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it writes the same."""
        self.succeeds_twice(LOOKED)

    def test_status_fails(self) -> None:
        """It says why in one line, and writes no checks.json."""
        self.fails(NOT_LOOKED)


class TestAsk(Commands):
    """`pull-request ask` asks the owner to review, as the bot, unless they're asked or have reviewed that commit."""

    usual = ("ask", "<work>/pull.json")
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL}

    def test_ask_succeeds(self) -> None:
        """The owner is asked, once."""
        self.succeeds(ASKED)

    def test_ask_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it asks no more."""
        self.succeeds_twice(ASKED)

    def test_ask_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after asking, it sees the owner is asked."""
        self.succeeds_after_a_cut(ASKED[0])

    def test_ask_fails(self) -> None:
        """It says why in one line, and asks nobody."""
        self.fails(NOT_ASKED)


class TestRead(Commands):
    """`pull-request read` keeps the owner's comments word for word, and their approval when it stands."""

    usual = tuple(READ)
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL, "words.json": []}

    def test_read_succeeds(self) -> None:
        """It exits 0 when there's something to act on, and 3 when there isn't yet."""
        self.succeeds(KEPT)

    def test_read_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it keeps nothing twice."""
        self.succeeds_twice(KEPT)

    def test_read_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after keeping the comments, it keeps nothing twice and keeps the approval."""
        self.succeeds_after_a_cut(KEPT[2])

    def test_read_fails(self) -> None:
        """It says why in one line, and keeps nothing."""
        self.fails(NOT_KEPT)


class TestReply(Commands):
    """`pull-request reply` answers each comment in its place, as the bot, and opens an issue for each later."""

    usual = tuple(REPLY)
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL}

    def test_reply_succeeds(self) -> None:
        """Each answer is where its comment is, with its mark, and what was said in chat stays in chat."""
        self.succeeds(REPLIED)

    def test_reply_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it posts nothing twice and opens no second issue."""
        self.succeeds_twice(REPLIED)

    def test_reply_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off right after opening an issue GitHub's list doesn't show yet, it opens no second one."""
        self.succeeds_after_a_cut(REPLIED[1])

    def test_reply_fails(self) -> None:
        """It says why, and posts nothing twice."""
        self.fails(NOT_REPLIED)


del Commands  # so unittest doesn't run the shared class on its own

if __name__ == "__main__":
    unittest.main()
