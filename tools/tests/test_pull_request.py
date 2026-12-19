# Copyright 2026 Bold Minds
"""Unit tests for tools/pull_request.py: `open`, `status`, `ask`, `read` and `reply`, against the stand-in for GitHub.

Each case sets GitHub's side (stand_in.state with the case's `github` in place of the usual parts) and the files in a
work folder, runs the command, and checks its exit code, what it printed, every file in the work folder, all of
GitHub's side (with the case's `after` in place of those parts), and which calls wrote, as whom. In a case's text,
`<work>` is the work folder, `<clone>` the clone and `<head>` the commit of its branch.

Every case that succeeds is also run twice, and cut off after each of its writes and run again: both times, it ends
the same as when it's run once.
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
OLD, HEAD, MERGE = "a" * 40, "b" * 40, "c" * 40
PUSHED_SINCE = "d" * 40  # a commit pushed to the branch after pull.json was written
STEP = "review-m1-t3"
PULL = {"number": 14, "url": URL, "repo": REPO, "branch": "task/m1-t3", "base": "milestone/m1", "commit": HEAD}
MILESTONE, LABELS = "Today's chores on one page", ["story: Add a chore"]
LINE_WORDS = "Say what to do next when it fails."
TALK_WORDS = "Can the list be sorted by person?"


def at(time: str) -> str:
    """Return a time of the fake GitHub's day."""
    return f"2000-01-01T{time}Z"


def line(number: int, words: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a comment on a line as the stand-in keeps it: the owner's, on line 10 of the head, unless said."""
    usual = {"user": OWNER, "path": "chores.go", "line": 10, "original_line": 10, "commit": HEAD, "at": at("10:00:00")}
    return {"id": number, "on": 14, "kind": "line", "body": words, **usual, **more}


def talk(number: int, words: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a comment in the conversation, as the stand-in keeps it: the owner's, unless said otherwise."""
    return {"id": number, "on": 14, "kind": "talk", "user": OWNER, "body": words, "at": at("10:01:00"), **more}


def review(number: int, state: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return a review, as the stand-in keeps it: the owner's, of the head, with no words, unless said otherwise."""
    return {
        "id": number,
        "on": 14,
        "user": OWNER,
        "body": "",
        "state": state,
        "commit": HEAD,
        "at": at("11:00:00"),
        **more,
    }


def said(number: int, where: str, words: str, **more: str) -> dict[str, str]:
    """Return an entry of words.json: a comment of the step, unless said otherwise."""
    usual = {"step": STEP, "kind": "comment", "about": "", "version": ""}
    return {"id": f"W{number}", "at": "", "where": where, **usual, "words": words, **more}


def version(held: Any) -> str:  # ruff: ignore[any-type]: a file's JSON
    """Return the version the fake words gives a JSON file as the tests write it."""
    return hashlib.sha256(written(held).encode()).hexdigest()


def written(held: Any) -> str:  # ruff: ignore[any-type]: a file's text, or its JSON
    """Return a file's text: a string as it is, anything else as JSON."""
    return held if isinstance(held, str) else json.dumps(held, indent=2)


ON_LINE = said(1, f"{URL}#discussion_r101", LINE_WORDS, about="chores.go:10", version=HEAD)
IN_TALK = said(2, f"{URL}#issuecomment-102", TALK_WORDS)


def approval(number: int, review_id: int, words: str = "") -> dict[str, str]:
    """Return the entry `words approve` keeps for the owner's approval of pull.json as it is."""
    where = f"{URL}#pullrequestreview-{review_id}"
    return said(number, where, words, kind="approval", about="pull.json", version=version(PULL))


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
CHECK = "## How to check\n\nRun task run, add a chore for Sam, and see it under Sam's name.\n"
BODY = f"## Why\n\nNobody can add a chore yet.\n\nCloses #12\n\n{WHAT}{CHECK}"
OPEN = ["open", "<clone>", "task/m1-t3", "milestone/m1", "<work>/pr.json", "<work>/pull.json"]
MADE = {
    "number": 15,
    "url": f"https://github.com/{REPO}/pull/15",
    "repo": REPO,
    "branch": "task/m1-t3",
    "base": "milestone/m1",
    "commit": "<head>",
}
OPENED_PR = stand_in.pull(body=BODY, commit="<head>")
NO_PULL = {"pulls": {}, "branches": {"task/m1-t3": "<head>"}}
CREATED = ["pr create as bot"]

OPENED: list[dict[str, Any]] = [
    {
        "name": "a branch with no pull request yet",
        "github": NO_PULL,
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": OPENED_PR}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": CREATED,
    },
    {
        "name": "a pull request that closes no issue",
        "github": NO_PULL,
        "files": {"pr.json": PR | {"closes": None}, "issues.json": {"milestone": {"number": 1}}},
        "args": [*OPEN, "--issues", "<work>/issues.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": OPENED_PR | {"body": BODY.replace("Closes #12\n\n", ""), "labels": []}}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": CREATED,
    },
    {
        "name": "a fresh review with findings",
        "github": NO_PULL,
        "files": {"pr.json": PR, "review.json": sorted_as(("F1", "fix"), ("F2", "question"), ("W3", "fix"))},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {
            "pulls": {"15": OPENED_PR | {"body": f"{BODY}\nFresh review: 2 found, 1 fixed, 1 left as it was.\n"}},
            "next": 16,
        },
        "files_after": {"pull.json": MADE},
        "writes": CREATED,
    },
    {
        "name": "a fresh review that found nothing",
        "github": NO_PULL,
        "files": {"pr.json": PR, "review.json": {"items": []}},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": OPENED_PR | {"body": f"{BODY}\nFresh review: nothing found.\n"}}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": CREATED,
    },
    {
        "name": "a fresh review that hasn't been done",
        "github": NO_PULL,
        "files": {"pr.json": PR},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": f"Pull request: {MADE['url']}\n",
        "after": {"pulls": {"15": OPENED_PR}, "next": 16},
        "files_after": {"pull.json": MADE},
        "writes": CREATED,
    },
    {
        "name": "a pull request from the branch that's open already",
        "github": {"pulls": {"14": stand_in.pull(title="Old", body="Old", labels=[], milestone=None, commit="<head>")}},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": f"Pull request: {URL}\n",
        "after": {"pulls": {"14": OPENED_PR}},
        "files_after": {"pull.json": PULL | {"commit": "<head>"}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "a pull.json written before the branch moved",
        "github": {"pulls": {"14": stand_in.pull(commit="<head>")}},
        "files": {"pr.json": PR, "pull.json": PULL | {"commit": OLD}},
        "args": OPEN,
        "prints": f"Pull request: {URL}\n",
        "after": {"pulls": {"14": OPENED_PR}},
        "files_after": {"pull.json": PULL | {"commit": "<head>"}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "a pull request that's merged",
        "github": {"pulls": {"14": stand_in.pull(state="MERGED", merged=MERGE)}},
        "files": {"pr.json": PR, "pull.json": PULL},
        "args": OPEN,
        "prints": f"Merged already: {URL}\n",
    },
]

NOT_OPENED: list[dict[str, Any]] = [
    {
        "name": "a branch that isn't on GitHub",
        "clone": {"pushed": False},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "task/m1-t3 isn't on GitHub: push it first, with bot push\n",
        "called": False,
    },
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "files": {"pr.json": PR, "pull.json": PULL},
        "args": OPEN,
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "a clone without the pull request template",
        "clone": {"template": None},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "<clone>/.github/pull_request_template.md: isn't there, and the description is made from it\n",
        "called": False,
    },
    {
        "name": "a template without a Closes line or a What heading",
        "clone": {"template": "## Why\n\n## How to check\n"},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "<clone>/.github/pull_request_template.md: has no ## What or Closes # line to fill in\n",
        "called": False,
    },
    {
        "name": "a pr.json that isn't JSON",
        "files": {"pr.json": "Add a chore"},
        "args": OPEN,
        "prints": "<work>/pr.json: isn't JSON: Expecting value: line 1 column 1 (char 0)\n",
        "called": False,
    },
    {
        "name": "a pr.json without a title",
        "files": {"pr.json": {key: held for key, held in PR.items() if key != "title"}},
        "args": OPEN,
        "prints": "<work>/pr.json: needs title, why, what, check, closes\n",
        "called": False,
    },
    {
        "name": "a review.json that isn't JSON",
        "files": {"pr.json": PR, "review.json": "F1 fixed"},
        "args": [*OPEN, "--review", "<work>/review.json"],
        "prints": "<work>/review.json: isn't JSON: Expecting value: line 1 column 1 (char 0)\n",
        "called": False,
    },
    {
        "name": "a pr.json that isn't there",
        "args": OPEN,
        "prints": "<work>/pr.json: No such file or directory\n",
        "called": False,
    },
    {
        "name": "GitHub refusing to open it",
        "github": NO_PULL | {"fail": [{"call": "pr create", "times": 1, "said": "HTTP 422: Validation Failed"}]},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "HTTP 422: Validation Failed\n",
        "after": {"fail": [{"call": "pr create", "times": 0, "said": "HTTP 422: Validation Failed"}]},
    },
    {
        "name": "GitHub busy every time",
        "github": NO_PULL | {"fail": [{"call": "pr list", "times": 3, "said": "HTTP 502: Bad Gateway"}]},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "HTTP 502: Bad Gateway\n",
        "after": {"fail": [{"call": "pr list", "times": 0, "said": "HTTP 502: Bad Gateway"}]},
        "waits": [5.0, 20.0],
    },
    {
        "name": "an App that isn't installed there",
        "github": NO_PULL,
        "installed": {},
        "files": {"pr.json": PR},
        "args": OPEN,
        "prints": "The bot isn't installed on example/chores: install it at "
        "https://github.com/apps/chores-bot/installations/new\n",
    },
]

# ---- status

STATUS = ["status", "<work>/pull.json", "<work>/checks.json"]
JOB = f"https://github.com/{REPO}/actions/runs/7/job/77"
LONG_LOG = "\n".join(f"line {n}" for n in range(1, 251))


def checks(*buckets: str, link: str = JOB) -> list[dict[str, str]]:
    """Return gh's checks of a pull request, one in each bucket."""
    return [{"name": f"check {n}", "bucket": bucket, "link": link} for n, bucket in enumerate(buckets, 1)]


def state_of(state: str, *failed: dict[str, str]) -> dict[str, Any]:
    """Return checks.json for the head."""
    return {"commit": HEAD, "state": state, "failed": list(failed)}


PUSHED = [{"ref": "refs/heads/task/m1-t3", "after": HEAD, "timestamp": at("11:58:00")}]
NONE_STARTED = {"name": "no check started", "url": "", "log": ""}
BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"  # what gh says while GitHub is down
NO_LOG = "HTTP 404: Not Found (https://api.github.com/repos/example/chores/actions/jobs/0/logs)"

LOOKED: list[dict[str, Any]] = [
    {
        "name": "every check passed",
        "github": {"checks": {HEAD: checks("pass", "skipping")}},
        "prints": f"Green: {URL}/checks\n",
        "files_after": {"checks.json": state_of("green")},
    },
    {
        "name": "checks GitHub was too busy to read once",
        "github": {"checks": {HEAD: checks("pass")}, "fail": [{"call": "pr checks", "times": 1, "said": BAD_GATEWAY}]},
        "prints": f"Green: {URL}/checks\n",
        "after": {"fail": [{"call": "pr checks", "times": 0, "said": BAD_GATEWAY}]},
        "files_after": {"checks.json": state_of("green")},
        "waits": [5.0],
    },
    {
        "name": "a check still running",
        "github": {"checks": {HEAD: checks("pass", "pending")}},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": {"checks.json": state_of("waiting")},
    },
    {
        "name": "a failed GitHub Actions job, with the end of its log",
        "github": {"checks": {HEAD: checks("pass", "fail")}, "logs": {"77": LONG_LOG}},
        "prints": f"Red: check 2: {URL}/checks\n",
        "code": 1,
        "files_after": {
            "checks.json": state_of("red", {"name": "check 2", "url": JOB, "log": LONG_LOG.partition("line 50\n")[2]})
        },
    },
    {
        "name": "a failed job whose log GitHub can't give, which says so in place of the log",
        "github": {"checks": {HEAD: checks("fail")}},
        "prints": f"Red: check 1: {URL}/checks\n",
        "code": 1,
        "files_after": {"checks.json": state_of("red", {"name": "check 1", "url": JOB, "log": NO_LOG})},
    },
    {
        "name": "a cancelled check that isn't a GitHub Actions job",
        "github": {"checks": {HEAD: checks("cancel", link="https://ci.example.com/builds/5")}},
        "prints": f"Red: check 1: {URL}/checks\n",
        "code": 1,
        "files_after": {
            "checks.json": state_of("red", {"name": "check 1", "url": "https://ci.example.com/builds/5", "log": ""})
        },
    },
    {
        "name": "a conflict, whatever the checks say",
        "github": {"pulls": {"14": stand_in.pull(mergeable="CONFLICTING")}, "checks": {HEAD: checks("pass")}},
        "prints": f"Conflict: task/m1-t3 can't be merged into milestone/m1: {URL}\n",
        "code": 1,
        "files_after": {"checks.json": state_of("conflict")},
    },
    {
        "name": "a conflict GitHub took a while to work out",
        "github": {"pulls": {"14": stand_in.pull(mergeable=["UNKNOWN", "CONFLICTING"])}},
        "prints": f"Conflict: task/m1-t3 can't be merged into milestone/m1: {URL}\n",
        "code": 1,
        "after": {"pulls": {"14": stand_in.pull(mergeable=["CONFLICTING"])}},
        "files_after": {"checks.json": state_of("conflict")},
        "waits": [2.0],
    },
    {
        "name": "GitHub still working out whether it can be merged",
        "github": {"pulls": {"14": stand_in.pull(mergeable=["UNKNOWN"])}},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": {"checks.json": state_of("waiting")},
        "waits": [2.0, 5.0, 10.0],
    },
    {
        "name": "no check yet, two minutes after the push",
        "github": {"activity": PUSHED},
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": {"checks.json": state_of("waiting")},
    },
    {
        "name": "no check yet, ten minutes after the push",
        "github": {"activity": [PUSHED[0] | {"timestamp": at("11:50:00")}]},
        "prints": f"Red: no check started: {URL}/checks\n",
        "code": 1,
        "files_after": {"checks.json": state_of("red", NONE_STARTED)},
    },
    {
        "name": "no check and no push of the head",
        "github": {"activity": [PUSHED[0] | {"after": OLD}]},
        "prints": f"Red: no check started: {URL}/checks\n",
        "code": 1,
        "files_after": {"checks.json": state_of("red", NONE_STARTED)},
    },
    {
        "name": "a merged pull request, which can't conflict",
        "github": {
            "pulls": {"14": stand_in.pull(state="MERGED", mergeable="CONFLICTING")},
            "checks": {HEAD: checks("pass")},
        },
        "prints": f"Green: {URL}/checks\n",
        "files_after": {"checks.json": state_of("green")},
    },
    {
        "name": "settled: the checks finish green",
        "github": {"checks": {HEAD: checks("pending")}, "watched": {HEAD: checks("pass")}},
        "args": [*STATUS, "--settled"],
        "prints": f"Green: {URL}/checks\n",
        "after": {"checks": {HEAD: checks("pass")}},
        "files_after": {"checks.json": state_of("green")},
    },
    {
        "name": "settled: the checks finish red",
        "github": {"checks": {HEAD: checks("pending")}, "watched": {HEAD: checks("fail")}, "logs": {"77": "It broke."}},
        "args": [*STATUS, "--settled"],
        "prints": f"Red: check 1: {URL}/checks\n",
        "after": {"checks": {HEAD: checks("fail")}},
        "files_after": {"checks.json": state_of("red", {"name": "check 1", "url": JOB, "log": "It broke."})},
    },
    {
        "name": "settled: no check starts in five minutes",
        "github": {"activity": PUSHED},
        "args": [*STATUS, "--settled"],
        "prints": f"Red: no check started: {URL}/checks\n",
        "files_after": {"checks.json": state_of("red", NONE_STARTED)},
        "waits": [30.0] * 6,
    },
    {
        "name": "settled: the hour is up",
        "github": {"checks": {HEAD: checks("pending")}},
        "hour": 60.0,
        "args": [*STATUS, "--settled"],
        "prints": f"Waiting: {URL}/checks\n",
        "code": 3,
        "files_after": {"checks.json": state_of("waiting")},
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
    {
        "name": "a pull.json that isn't there",
        "files": {},
        "prints": "<work>/pull.json: No such file or directory\n",
        "called": False,
    },
]

# ---- ask

ASK = ["ask", "<work>/pull.json"]
ASKED_LINE = f"Asked: {OWNER}, on {URL}\n"

ASKED: list[dict[str, Any]] = [
    {
        "name": "the owner not asked yet",
        "prints": ASKED_LINE,
        "after": {"pulls": {"14": stand_in.pull(asked=[OWNER])}},
        "writes": ["pr edit as bot"],
    },
    {
        "name": "the owner asked already",
        "github": {"pulls": {"14": stand_in.pull(asked=[OWNER])}},
        "prints": ASKED_LINE,
    },
    {
        "name": "the owner reviewed that commit already",
        "github": {"reviews": [review(201, "COMMENTED")]},
        "prints": ASKED_LINE,
    },
    {
        "name": "the owner reviewed an earlier commit",
        "github": {"reviews": [review(201, "CHANGES_REQUESTED", commit=OLD)]},
        "prints": ASKED_LINE,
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
        "name": "a branch that moved since pull.json was written",
        "github": {"pulls": {"14": stand_in.pull(commit=OLD)}},
        "prints": f"The branch moved: {URL} is at aaaaaaa, not bbbbbbb. Run pull-request open again\n",
    },
    {
        "name": "a push the pull request hasn't caught up with yet",
        "github": {"branches": {"task/m1-t3": PUSHED_SINCE}},
        "prints": f"The branch moved: {URL} is at ddddddd, not bbbbbbb. Run pull-request open again\n",
    },
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "a pull request the owner opened themselves",
        "github": {"pulls": {"14": stand_in.pull(by=OWNER)}},
        "prints": "GraphQL: Review cannot be requested from pull request author. (requestReviews)\n",
    },
]

# ---- read

READ = ["read", "<work>/pull.json", "<work>/words.json", "--step", STEP]
SORTED = [*READ, "--sorted", "<work>/review.json"]
LINE_101 = line(101, LINE_WORDS)
TALK_102 = talk(102, TALK_WORDS)
CALL = line(
    501,
    "Do you mean the button, or the words on it? Pick: the words.\n\n<!-- W1 -->",
    user=BOT,
    reply_to=101,
    at=at("11:30:00"),
)
MERGED_BY_OWNER = stand_in.pull(state="MERGED", merged=MERGE, merged_by=OWNER)
UNAPPROVED = "Not approved: the owner hasn't approved it\n"

KEPT: list[dict[str, Any]] = [
    {
        "name": "a comment on a line and one in the conversation",
        "github": {"comments": [LINE_101, TALK_102]},
        "files": {"words.json": []},
        "prints": f"Kept: W1, W2\n{UNAPPROVED}",
        "files_after": {"words.json": [ON_LINE, IN_TALK]},
        "writes": ["words add as owner"],
    },
    {
        "name": "a comment by someone else, which isn't kept",
        "github": {"comments": [LINE_101, talk(103, "Nice work!", user="someone-else")]},
        "files": {"words.json": []},
        "prints": f"Kept: W1\nNot kept: 1 comment by others, at {URL}\n{UNAPPROVED}",
        "files_after": {"words.json": [ON_LINE]},
        "writes": ["words add as owner"],
    },
    {
        "name": "a comment whose line moved with a push",
        "github": {"comments": [LINE_101 | {"line": 14}]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "question"))},
        "args": SORTED,
        "prints": f"Kept: W1\n{UNAPPROVED}",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "a comment the owner edited",
        "github": {"comments": [LINE_101]},
        "files": {"words.json": [ON_LINE | {"words": "Say what to do."}]},
        "prints": f"Kept: W2\n{UNAPPROVED}",
        "files_after": {"words.json": [ON_LINE | {"words": "Say what to do."}, ON_LINE | {"id": "W2"}]},
        "writes": ["words add as owner"],
    },
    {
        "name": "the bot's own answer, which is nobody's comment",
        "github": {"comments": [LINE_101, line(501, "Done.\n\n<!-- W1 -->", user=BOT, reply_to=101)]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "fix"))},
        "args": SORTED,
        "prints": f"Kept: W1\n{UNAPPROVED}",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval that stands",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "fix"))},
        "args": SORTED,
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval with words, which are a comment too",
        "github": {"reviews": [review(201, "APPROVED", body="Looks good")]},
        "files": {"words.json": [], "review.json": sorted_as(("W1", "question"))},
        "args": SORTED,
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {
            "words.json": [
                said(1, f"{URL}#pullrequestreview-201", "Looks good", version=HEAD),
                approval(2, 201, "Looks good"),
            ]
        },
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval that's kept already",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE, approval(2, 201)], "review.json": sorted_as(("W1", "fix"))},
        "args": SORTED,
        "prints": "Kept: W1\nApproved: W2\n",
        "writes": ["words add as owner"],
    },
    {
        "name": "a question after the approval, once it's sorted",
        "github": {"comments": [LINE_101, TALK_102 | {"at": at("11:30:00")}], "reviews": [review(201, "APPROVED")]},
        "files": {
            "words.json": [ON_LINE, approval(2, 201), IN_TALK | {"id": "W3"}],
            "review.json": sorted_as(("W1", "fix"), ("W3", "question")),
        },
        "args": SORTED,
        "prints": "Kept: W1, W3\nApproved: W4\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201), IN_TALK | {"id": "W3"}, approval(4, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval with a comment that isn't sorted",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": []},
        "prints": "Kept: W1\nNot approved: W1 not sorted yet\n",
        "files_after": {"words.json": [ON_LINE]},
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval made before the answer to a call",
        "github": {"comments": [LINE_101, CALL], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "args": SORTED,
        "prints": "Kept: W1\nNot approved: it came before the answer to W1\n",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "an approval made after the answer to a call",
        "github": {"comments": [LINE_101, CALL], "reviews": [review(201, "APPROVED", at=at("12:00:00"))]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "args": SORTED,
        "prints": "Kept: W1\nApproved: W2\n",
        "files_after": {"words.json": [ON_LINE, approval(2, 201)]},
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "a call with no answer yet",
        "github": {"comments": [LINE_101], "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "call"))},
        "args": SORTED,
        "prints": "Kept: W1\nNot approved: W1 has no answer yet\n",
        "code": 3,
        "writes": ["words add as owner"],
    },
    {
        "name": "a call made in chat, which has no answer on GitHub",
        "github": {"reviews": [review(201, "APPROVED")]},
        "files": {"words.json": [said(1, "chat", "Make it bigger")], "review.json": sorted_as(("W1", "call"))},
        "args": SORTED,
        "prints": "Kept: none\nApproved: W2\n",
        "files_after": {"words.json": [said(1, "chat", "Make it bigger"), approval(2, 201)]},
        "writes": ["words approve as owner"],
    },
    {
        "name": "an approval followed by a reply in a thread",
        "github": {
            "comments": [LINE_101, line(104, "Thanks, that's it.", reply_to=101, at=at("11:30:00"))],
            "reviews": [review(201, "APPROVED"), review(202, "COMMENTED", at=at("11:30:00"))],
        },
        "files": {"words.json": [ON_LINE], "review.json": sorted_as(("W1", "fix"), ("W2", "question"))},
        "args": SORTED,
        "prints": "Kept: W1, W2\nApproved: W3\n",
        "files_after": {
            "words.json": [
                ON_LINE,
                said(2, f"{URL}#discussion_r104", "Thanks, that's it.", about="chores.go:10", version=HEAD),
                approval(3, 201),
            ]
        },
        "writes": ["words add as owner", "words approve as owner"],
    },
    {
        "name": "an approval of an earlier commit",
        "github": {"reviews": [review(201, "APPROVED", commit=OLD)]},
        "files": {"words.json": []},
        "prints": "Kept: none\nNot approved: the approval is of aaaaaaa, not bbbbbbb\n",
        "code": 3,
    },
    {
        "name": "a last review that asks for changes",
        "github": {"reviews": [review(201, "APPROVED", at=at("10:30:00")), review(202, "CHANGES_REQUESTED", body="")]},
        "files": {"words.json": []},
        "prints": "Kept: none\nNot approved: the owner's last review asks for changes\n",
        "code": 3,
    },
    {
        "name": "a comment in chat that isn't sorted",
        "files": {"words.json": [said(1, "chat", "Make it bigger")]},
        "prints": f"Kept: none\n{UNAPPROVED}",
    },
    {
        "name": "a sorted file that isn't there yet",
        "github": {"comments": [LINE_101]},
        "files": {"words.json": [ON_LINE]},
        "args": SORTED,
        "prints": f"Kept: W1\n{UNAPPROVED}",
        "writes": ["words add as owner"],
    },
    {
        "name": "a pull request the owner merged",
        "github": {"pulls": {"14": MERGED_BY_OWNER}, "comments": [LINE_101]},
        "files": {"words.json": []},
        "prints": f"Kept: W1\nMerged: {MERGE}\n",
        "files_after": {"words.json": [ON_LINE], "pull.json": PULL | {"merged": MERGE}},
        "writes": ["words add as owner"],
    },
    {
        "name": "a pull request the owner merged that pull.json says is merged",
        "github": {"pulls": {"14": MERGED_BY_OWNER}},
        "files": {"words.json": [], "pull.json": PULL | {"merged": MERGE}},
        "prints": f"Kept: none\nMerged: {MERGE}\n",
    },
    {
        "name": "a pull request someone else merged, which isn't the owner's approval",
        "github": {"pulls": {"14": MERGED_BY_OWNER | {"merged_by": "someone-else"}}},
        "files": {"words.json": []},
        "prints": f"Kept: none\n{UNAPPROVED}",
        "code": 3,
    },
]

NOT_KEPT: list[dict[str, Any]] = [
    {
        "name": "a branch that moved since pull.json was written",
        "github": {"pulls": {"14": stand_in.pull(commit=OLD)}, "comments": [LINE_101]},
        "files": {"words.json": []},
        "prints": f"The branch moved: {URL} is at aaaaaaa, not bbbbbbb. Run pull-request open again\n",
    },
    {
        "name": "an approval of the head the pull request shows, after a push it hasn't caught up with yet",
        "github": {"branches": {"task/m1-t3": PUSHED_SINCE}, "reviews": [review(201, "APPROVED")]},
        "files": {"words.json": []},
        "prints": f"The branch moved: {URL} is at ddddddd, not bbbbbbb. Run pull-request open again\n",
    },
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "files": {"words.json": []},
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "a words.json that isn't JSON",
        "github": {"comments": [LINE_101]},
        "files": {"words.json": "not JSON"},
        "prints": "words: <work>/words.json: isn't JSON\n",
    },
    {
        "name": "GitHub busy every time",
        "github": {"fail": [{"call": "pulls/14/reviews", "times": 3, "said": "HTTP 503: Service Unavailable"}]},
        "files": {"words.json": []},
        "prints": "HTTP 503: Service Unavailable\n",
        "after": {"fail": [{"call": "pulls/14/reviews", "times": 0, "said": "HTTP 503: Service Unavailable"}]},
        "waits": [5.0, 20.0],
    },
]

# ---- reply

REPLY = ["reply", "<work>/pull.json", "<work>/words.json", "<work>/review.json", "<work>/report.json"]
REPORT = {
    "task": "T3",
    "branch": "task/m1-t3",
    "base": OLD,
    "commits": [OLD, MERGE],
    "libraries": [],
    "not_new": [],
    "fixes": [{"for": "W1", "did": "Each error message now says what to do next."}],
}
TASKS = {
    "app": "Chores",
    "milestone": "M1",
    "tasks": [{"id": "T4", "kind": "change", "name": "Sort a day's chores by person", "for": ["W2"]}],
}
ISSUES = {"milestone": {"number": 1}, "project": {"number": 3, "url": "https://github.com/orgs/example/projects/3"}}
IN_CHAT = said(3, "chat", "Could the page be darker?")
LATER = {
    "id": "W2",
    "kind": "later",
    "reply": "Yes, after this milestone.",
    "issue": {"title": "Sort a day's chores by person", "why": "On a busy day it's hard to find your own."},
}
ISSUE_URL = f"https://github.com/{REPO}/issues/15"


def answered(number: int, words: str, **more: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field
    """Return an answer the bot posted in the conversation, with the next id and time."""
    return talk(number, words, **{"user": BOT, "at": at("01:00:01")} | more)


def new_issue(body: str) -> dict[str, Any]:
    """Return the issue the bot opens for a later, with the pull request's milestone and labels."""
    title = "Sort a day's chores by person"
    return {"title": title, "body": body, "by": BOT, "milestone": MILESTONE, "labels": LABELS}


FIXED_ANSWER = line(
    500,
    "Each error message now says what to do next. (ccccccc)\n\n<!-- W1 -->",
    user=BOT,
    reply_to=101,
    at=at("01:00:01"),
)
QUOTED = f"> {TALK_WORDS}\n\n"

REPLIED: list[dict[str, Any]] = [
    {
        "name": "a fix on a line, in its thread, and a question in the conversation, quoted",
        "github": {"comments": [LINE_101, TALK_102]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "review.json": {
                "items": [{"id": "W1", "kind": "fix"}, {"id": "W2", "kind": "question", "reply": "Yes, by name."}]
            },
            "report.json": REPORT,
        },
        "prints": "Replied: W1, W2\nIssues: none\n",
        "after": {
            "comments": [
                LINE_101,
                TALK_102,
                FIXED_ANSWER,
                answered(501, f"{QUOTED}Yes, by name.\n\n<!-- W2 -->", at=at("01:00:02")),
            ],
            "next_id": 502,
            "clock": 3602,
        },
        "writes": ["api POST as bot", "pr comment as bot"],
    },
    {
        "name": "an answer to a reply in a thread, which goes to the thread's first comment",
        "github": {"comments": [LINE_101, line(104, "And when it's slow?", reply_to=101)]},
        "files": {
            "words.json": [
                said(1, f"{URL}#discussion_r104", "And when it's slow?", about="chores.go:10", version=HEAD)
            ],
            "review.json": {"items": [{"id": "W1", "kind": "question", "reply": "It says so after two seconds."}]},
            "report.json": REPORT,
        },
        "prints": "Replied: W1\nIssues: none\n",
        "after": {
            "comments": [
                LINE_101,
                line(104, "And when it's slow?", reply_to=101),
                FIXED_ANSWER | {"body": "It says so after two seconds.\n\n<!-- W1 -->"},
            ],
            "next_id": 501,
            "clock": 3601,
        },
        "writes": ["api POST as bot"],
    },
    {
        "name": "a fix that's a task of its own",
        "github": {"comments": [TALK_102]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "review.json": {"items": [{"id": "W2", "kind": "fix"}]},
            "report.json": REPORT,
            "tasks.json": TASKS,
        },
        "args": [*REPLY, "<work>/tasks.json"],
        "prints": "Replied: W2\nIssues: none\n",
        "after": {
            "comments": [
                TALK_102,
                answered(500, f"{QUOTED}A task of its own: Sort a day's chores by person.\n\n<!-- W2 -->"),
            ],
            "next_id": 501,
            "clock": 3601,
        },
        "writes": ["pr comment as bot"],
    },
    {
        "name": "a later, with its issue on the board",
        "github": {"comments": [TALK_102]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "review.json": {"items": [LATER]},
            "report.json": REPORT,
            "issues.json": ISSUES,
        },
        "args": [*REPLY, "--issues", "<work>/issues.json"],
        "prints": "Replied: W2\nIssues: #15\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {
                "15": new_issue(
                    f"On a busy day it's hard to find your own.\n\n> {TALK_WORDS}\n\nFrom {URL}#issuecomment-102\n\n"
                    "<!-- #14 W2 -->\n"
                )
            },
            "board": {"3": [ISSUE_URL]},
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, after this milestone. Tracked in #15.\n\n<!-- W2 -->")],
            "next": 16,
            "next_id": 501,
            "clock": 3601,
        },
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot", "project item-add as owner", "pr comment as bot"],
        "waits": [5.0],
    },
    {
        "name": "a later whose issue GitHub's list doesn't show for a moment after it's opened",
        "github": {"comments": [TALK_102], "lags": True},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "review.json": {"items": [LATER]},
            "report.json": REPORT,
            "issues.json": ISSUES,
        },
        "args": [*REPLY, "--issues", "<work>/issues.json"],
        "prints": "Replied: W2\nIssues: #15\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {
                "15": new_issue(
                    f"On a busy day it's hard to find your own.\n\n> {TALK_WORDS}\n\nFrom {URL}#issuecomment-102\n\n"
                    "<!-- #14 W2 -->\n"
                )
            },
            "board": {"3": [ISSUE_URL]},
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, after this milestone. Tracked in #15.\n\n<!-- W2 -->")],
            "next": 16,
            "next_id": 501,
            "clock": 3601,
        },
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot", "project item-add as owner", "pr comment as bot"],
        "waits": [5.0],
    },
    {
        "name": "a later whose issue the answer posted says, while GitHub's list doesn't show it yet",
        "github": {
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, after this milestone. Tracked in #15.\n\n<!-- W2 -->")],
            "issues": stand_in.state()["issues"] | {"15": new_issue("Opened a moment ago.\n\n<!-- #14 W2 -->\n")},
            "hidden": ["15"],
            "next": 16,
            "next_id": 501,
        },
        "files": {"words.json": [ON_LINE, IN_TALK], "review.json": {"items": [LATER]}, "report.json": REPORT},
        "prints": "Replied: W2\nIssues: #15\n",
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
    },
    {
        "name": "a question asked in chat, answered there and not on GitHub",
        "files": {
            "words.json": [IN_CHAT],
            "review.json": {
                "items": [{"id": "W3", "kind": "question", "reply": "It follows the phone's own setting."}]
            },
            "report.json": REPORT,
        },
        "prints": "Replied: none\nIssues: none\nChat: W3: It follows the phone's own setting.\n",
    },
    {
        "name": "a later asked in chat, whose issue doesn't quote it",
        "files": {"words.json": [IN_CHAT], "review.json": {"items": [LATER | {"id": "W3"}]}, "report.json": REPORT},
        "prints": "Replied: none\nIssues: #15\nChat: W3: Yes, after this milestone. Tracked in #15.\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {"15": new_issue("On a busy day it's hard to find your own.\n\n<!-- #14 W3 -->\n")},
            "next": 16,
        },
        "files_after": {"tracked.json": {"#14 W3": ISSUE_URL}},
        "writes": ["issue create as bot"],
        "waits": [5.0],
    },
    {
        "name": "findings, never posted, and a later one with its issue",
        "files": {
            "words.json": [],
            "report.json": REPORT,
            "review.json": {
                "items": [
                    {"id": "F1", "kind": "question", "reply": "Not so: the list is read once."},
                    LATER | {"id": "F2"},
                ]
            },
        },
        "prints": "Replied: none\nIssues: #15\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {"15": new_issue("On a busy day it's hard to find your own.\n\n<!-- #14 F2 -->\n")},
            "next": 16,
        },
        "files_after": {"tracked.json": {"#14 F2": ISSUE_URL}},
        "writes": ["issue create as bot"],
        "waits": [5.0],
    },
    {
        "name": "a comment answered already",
        "github": {"comments": [TALK_102, answered(500, f"{QUOTED}Yes, by name.\n\n<!-- W2 -->")]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "report.json": REPORT,
            "review.json": {"items": [{"id": "W2", "kind": "question", "reply": "Yes, by name."}]},
        },
        "prints": "Replied: W2\nIssues: none\n",
    },
    {
        "name": "a merged pull request",
        "github": {"pulls": {"14": stand_in.pull(state="MERGED", merged=MERGE)}, "comments": [TALK_102]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "report.json": REPORT,
            "review.json": {"items": [{"id": "W2", "kind": "question", "reply": "Yes, by name."}]},
        },
        "prints": "Replied: W2\nIssues: none\n",
        "after": {
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, by name.\n\n<!-- W2 -->")],
            "next_id": 501,
            "clock": 3601,
        },
        "writes": ["pr comment as bot"],
    },
]

NOT_REPLIED: list[dict[str, Any]] = [
    {
        "name": "a fix that isn't made yet",
        "github": {"comments": [LINE_101, TALK_102]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "report.json": REPORT | {"fixes": []},
            "review.json": {"items": [{"id": "W2", "kind": "question", "reply": "Yes."}, {"id": "W1", "kind": "fix"}]},
        },
        "prints": "W1 has no reply and no fix that was made, so nothing was posted\n",
    },
    {
        "name": "an item that isn't the owner's words or a finding",
        "files": {
            "words.json": [],
            "report.json": REPORT,
            "review.json": {"items": [{"id": "W9", "kind": "question", "reply": "Yes."}]},
        },
        "prints": "W9 isn't in <work>/words.json, so nothing was posted\n",
    },
    {
        "name": "a board the owner's sign-in can't write",
        "github": {"comments": [TALK_102], "scopes": ["repo"]},
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "review.json": {"items": [LATER]},
            "report.json": REPORT,
            "issues.json": ISSUES,
        },
        "args": [*REPLY, "--issues", "<work>/issues.json"],
        "prints": "Replied: W2\nIssues: #15\nThe board: error: your authentication token is missing required scopes "
        "[project]. Run gh auth refresh -s project, then this again\n",
        "after": {
            "issues": stand_in.state()["issues"]
            | {
                "15": new_issue(
                    f"On a busy day it's hard to find your own.\n\n> {TALK_WORDS}\n\nFrom {URL}#issuecomment-102\n\n"
                    "<!-- #14 W2 -->\n"
                )
            },
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, after this milestone. Tracked in #15.\n\n<!-- W2 -->")],
            "next": 16,
            "next_id": 501,
            "clock": 3601,
        },
        "files_after": {"tracked.json": {"#14 W2": ISSUE_URL}},
        "writes": ["issue create as bot", "pr comment as bot"],
        "waits": [5.0],
    },
    {
        "name": "an answer GitHub made but answered with a 502, which isn't made again",
        "github": {
            "comments": [TALK_102],
            "fail": [{"call": "pr comment", "times": 1, "said": BAD_GATEWAY, "landed": True}],
        },
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "report.json": REPORT,
            "review.json": {"items": [{"id": "W2", "kind": "question", "reply": "Yes, by name."}]},
        },
        "prints": f"{BAD_GATEWAY}\n",
        "after": {
            "comments": [TALK_102, answered(500, f"{QUOTED}Yes, by name.\n\n<!-- W2 -->")],
            "next_id": 501,
            "clock": 3601,
            "fail": [{"call": "pr comment", "times": 0, "said": BAD_GATEWAY, "landed": True}],
        },
        "writes": ["pr comment as bot"],
    },
    {
        "name": "a review.json without its items",
        "files": {"words.json": [], "report.json": REPORT, "review.json": [{"id": "W1", "kind": "question"}]},
        "prints": "<work>/review.json: needs items\n",
    },
    {
        "name": "a pull request closed without being merged",
        "github": {"pulls": {"14": stand_in.pull(state="CLOSED")}},
        "files": {"words.json": [], "report.json": REPORT, "review.json": {"items": []}},
        "prints": f"Closed on GitHub: {URL}\n",
    },
    {
        "name": "GitHub refusing an answer",
        "github": {
            "comments": [TALK_102],
            "fail": [{"call": "pr comment", "times": 1, "said": "HTTP 422: Validation Failed"}],
        },
        "files": {
            "words.json": [ON_LINE, IN_TALK],
            "report.json": REPORT,
            "review.json": {"items": [{"id": "W2", "kind": "question", "reply": "Yes."}]},
        },
        "prints": "HTTP 422: Validation Failed\n",
        "after": {"fail": [{"call": "pr comment", "times": 0, "said": "HTTP 422: Validation Failed"}]},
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
    if isinstance(held, dict):
        return {key: filled(each, values) for key, each in held.items()}
    return held


def read_back(folder: Path) -> dict[str, Any]:
    """Read every file in the work folder: JSON as JSON, anything else as text."""
    found = {}
    for path in sorted(folder.iterdir()):
        text = path.read_text(encoding="utf-8")
        try:
            found[path.name] = json.loads(text)
        except ValueError:
            found[path.name] = text
    return found


class Commands(unittest.TestCase):
    """What the tests of each command share: setting up a case, running it, and what it should end with."""

    maxDiff = None
    usual: tuple[str, ...] = ()  # the command's arguments when a case doesn't give its own
    files: ClassVar[dict[str, Any]] = {}  # the work folder's files when a case doesn't give its own

    @classmethod
    def places(cls, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Make the work folder, and return what `<work>` stands for."""
        del case  # only open's cases say what clone they need
        (gh.root / "work").mkdir()
        return {"work": f"{gh.root / 'work'}"}

    def arrange(self, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Set GitHub's side and the work folder for the case, and return what its text stands for."""
        values = self.places(gh, case)
        work = gh.root / "work"
        gh.seed(filled(stand_in.state(**case.get("github", {})), values))
        for name, held in filled(case.get("files", self.files), values).items():
            (work / name).write_text(written(held), encoding="utf-8")
        gh.app.installed = case.get("installed", gh.app.installed)
        return values

    def act(self, values: dict[str, str], case: dict[str, Any]) -> tuple[int, str]:
        """Run the case's command and return its exit code and what it printed."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = pull_request.main(filled(case.get("args", list(self.usual)), values))
        return code, printed.getvalue()

    @staticmethod
    def outcome(gh: stand_in.GitHub, result: tuple[int, str]) -> dict[str, Any]:
        """Return all that a run left: its exit code and printed text, the files, GitHub's side and the writes."""
        made = [call for call in gh.calls() if call["wrote"]]  # gh's api writes are told apart by their method
        writes = [f"{' '.join(call['args'][:2]).replace('--method', 'POST')} as {call['as']}" for call in made]
        return {
            "code": result[0],
            "prints": result[1],
            "files": read_back(gh.root / "work"),
            "github": gh.held(),
            "writes": writes,
            "waits": gh.waits,
            "called": bool(gh.calls()),
        }

    def expected(self, case: dict[str, Any], values: dict[str, str], code: int) -> dict[str, Any]:
        """Return all that the case should leave."""
        before = filled(case.get("files", self.files), values)
        files = before | filled(case.get("files_after", {}), values)
        made = stand_in.state(**case.get("github", {})) | case.get("after", {})
        github = {key: held for key, held in made.items() if key != "hidden"}  # how it lags isn't GitHub's side
        return {
            "code": case.get("code", code),
            "prints": filled(case["prints"], values),
            "files": files,
            "github": filled(github, values),
            "writes": case.get("writes", []),
            "waits": case.get("waits", []),
            "called": case.get("called", True),  # False for a case that stops before asking gh anything
        }

    def succeeds(self, cases: list[dict[str, Any]]) -> None:
        """Run each case once and check all it left."""
        for case in cases:
            with self.subTest(case["name"]), stand_in.GitHub(pull_request) as gh, self.hour(case):
                # Arrange
                values = self.arrange(gh, case)

                # Act
                result = self.act(values, case)

                # Assert
                self.assertEqual(self.outcome(gh, result), self.expected(case, values, 0))

    def fails(self, cases: list[dict[str, Any]]) -> None:
        """Run each case once and check that it exits 1, saying why, and changes nothing but what it says."""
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
            with self.subTest(case["name"]), stand_in.GitHub(pull_request) as gh, self.hour(case):
                # Arrange
                values = self.arrange(gh, case)
                self.act(values, case)
                gh.waits.clear()

                # Act
                result = self.act(values, case)

                # Assert
                outcome = self.outcome(gh, result) | {"writes": None, "waits": None}
                self.assertEqual(outcome, self.expected(case, values, 0) | {"writes": None, "waits": None})

    def succeeds_after_a_cut(self, cases: list[dict[str, Any]]) -> None:
        """Cut each case off after each of its writes, run it again, and check it ends as if it had run once."""
        for case in cases:
            for cut in range(1, len(case.get("writes", [])) + 1):
                with self.subTest(f"{case['name']}, cut off after write {cut}"), stand_in.GitHub(pull_request) as gh:
                    # Arrange
                    values = self.arrange(gh, case)
                    gh.cut_after(cut)
                    stopped = self.act(values, case)

                    # Act
                    result = self.act(values, case)

                    # Assert
                    # the waits are both runs', and a run cut off may wait again for GitHub's list to show its issue
                    outcome = self.outcome(gh, result) | {"writes": None, "waits": None}
                    expected = self.expected(case, values, 0) | {"writes": None, "waits": None}
                    self.assertEqual((stopped[0], outcome), (1, expected))

    @staticmethod
    def hour(case: dict[str, Any]) -> contextlib.AbstractContextManager[Any]:
        """Make --settled wait the case's hour: a real one, or one shorter, so the test of its end is quick."""
        return unittest.mock.patch.object(pull_request, "HOUR", case.get("hour", pull_request.HOUR))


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
        """Run again, it finds the pull request by its branch and changes nothing."""
        self.succeeds_twice(OPENED)

    def test_open_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after opening it, it finds it the next time and doesn't open another."""
        self.succeeds_after_a_cut(OPENED)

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

    usual = tuple(ASK)
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL}

    def test_ask_succeeds(self) -> None:
        """The owner is asked, once."""
        self.succeeds(ASKED)

    def test_ask_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it asks no more."""
        self.succeeds_twice(ASKED)

    def test_ask_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after asking, it sees the owner is asked."""
        self.succeeds_after_a_cut(ASKED)

    def test_ask_fails(self) -> None:
        """It says why in one line, and asks nobody."""
        self.fails(NOT_ASKED)


class TestRead(Commands):
    """`pull-request read` keeps the owner's comments word for word, and their approval when it stands."""

    usual = tuple(READ)
    files: ClassVar[dict[str, Any]] = {"pull.json": PULL, "words.json": []}

    def arrange(self, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Every case has pull.json; most don't change it."""
        return super().arrange(gh, case | {"files": {"pull.json": PULL} | case.get("files", {})})

    def expected(self, case: dict[str, Any], values: dict[str, str], code: int) -> dict[str, Any]:
        """Every case has pull.json; most don't change it."""
        return super().expected(case | {"files": {"pull.json": PULL} | case.get("files", {})}, values, code)

    def test_read_succeeds(self) -> None:
        """It exits 0 when there's something to act on, and 3 when there isn't yet."""
        self.succeeds(KEPT)

    def test_read_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it keeps nothing twice."""
        self.succeeds_twice(KEPT)

    def test_read_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after keeping the comments or the approval, it keeps nothing twice."""
        self.succeeds_after_a_cut(KEPT)

    def test_read_fails(self) -> None:
        """It says why in one line, and keeps nothing."""
        self.fails(NOT_KEPT)


class TestReply(Commands):
    """`pull-request reply` answers each comment in its place, as the bot, and opens an issue for each later."""

    usual = tuple(REPLY)

    def arrange(self, gh: stand_in.GitHub, case: dict[str, Any]) -> dict[str, str]:
        """Every case has pull.json."""
        return super().arrange(gh, case | {"files": {"pull.json": PULL} | case.get("files", {})})

    def expected(self, case: dict[str, Any], values: dict[str, str], code: int) -> dict[str, Any]:
        """Every case has pull.json."""
        return super().expected(case | {"files": {"pull.json": PULL} | case.get("files", {})}, values, code)

    def test_reply_succeeds(self) -> None:
        """Each answer is where its comment is, with its mark, and what was said in chat stays in chat."""
        self.succeeds(REPLIED)

    def test_reply_with_an_earlier_run_succeeds(self) -> None:
        """Run again, it posts nothing twice and opens no second issue."""
        self.succeeds_twice(REPLIED)

    def test_reply_with_a_cut_off_run_succeeds(self) -> None:
        """Cut off after any answer or issue, it posts nothing twice and opens no second issue."""
        self.succeeds_after_a_cut(REPLIED)

    def test_reply_fails(self) -> None:
        """It says why, and posts nothing, except when only the board can't be written."""
        self.fails(NOT_REPLIED)


del Commands  # so unittest doesn't run the shared class on its own

if __name__ == "__main__":
    unittest.main()
