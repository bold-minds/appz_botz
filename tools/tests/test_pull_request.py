# Copyright 2026 Bold Minds
"""Unit tests for tools/pull_request.py: `open`, `status` and `ask`, against the stand-in for GitHub.

Each case sets GitHub's side (stand_in.state, with the case's `github` in place of the usual parts) and the files in a
work folder, runs the command, and checks its exit code, what it printed, every file in the work folder, all of
GitHub's side (with the case's `after` in place of those parts), which calls wrote and as whom, and the waits. In a
case's text, `<work>` is the work folder, `<clone>` the clone and `<head>` the commit of its branch.

Each case that succeeds is run twice too, and one case of each command that writes is cut off after its first write
and run again: either way, it ends as if it had run once.
"""

import contextlib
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
PULL = {"number": 14, "url": URL, "repo": REPO, "branch": "task/m1-t3", "base": "milestone/m1", "commit": HEAD}
MOVED = f"The branch moved: {URL} is at ddddddd, not bbbbbbb. Run pull-request open again\n"
BAD_GATEWAY = "HTTP 502: Bad Gateway (https://api.github.com/graphql)"  # what gh says while GitHub is down


def at(time: str) -> str:
    """Return a time of the fake GitHub's day."""
    return f"2000-01-01T{time}Z"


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


def written(held: Any) -> str:  # ruff: ignore[any-type]: a file's text, or its JSON
    """Return a file's text: a string as it is, anything else as JSON."""
    return held if isinstance(held, str) else json.dumps(held, indent=2)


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
        github = stand_in.state(**case.get("github", {})) | case.get("after", {})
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


del Commands  # so unittest doesn't run the shared class on its own

if __name__ == "__main__":
    unittest.main()
