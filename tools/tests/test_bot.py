# Copyright 2026 Bold Minds
"""Unit tests for tools/bot.py: `check`, `identity` and `push`, each against the stand-in for GitHub in stand_in.py.

`push` pushes to a bare repository in a folder, whose hook writes down the part of its environment that says who is
pushing, so the tests can see the token went there and nowhere else.
"""

import contextlib
import io
import unittest
from typing import TYPE_CHECKING, Any

from tools import bot
from tools.tests import stand_in

if TYPE_CHECKING:
    from pathlib import Path

EMAIL = "4242+chores-bot[bot]@users.noreply.github.com"
SETTINGS = "\n".join([
    "GH_TOKEN=" + stand_in.TOKEN,
    "GIT_CONFIG_KEY_0=credential.helper",
    "GIT_CONFIG_KEY_1=credential.helper",
    "GIT_CONFIG_KEY_2=url.https://github.com/.insteadOf",
    "GIT_CONFIG_KEY_3=url.https://github.com/.insteadOf",
    "GIT_CONFIG_VALUE_0=",
    "GIT_CONFIG_VALUE_1=!gh auth git-credential",
    "GIT_CONFIG_VALUE_2=git@github.com:",
    "GIT_CONFIG_VALUE_3=ssh://git@github.com/",
])
HOOK = '#!/bin/sh\nenv | grep -E \'^(GH_TOKEN|GIT_CONFIG_(KEY|VALUE))\' | sort > "$(dirname "$0")/../pushed-with"\n'
BUSY_PUSH = "fatal: unable to access 'https://github.com/example/chores.git/': The requested URL returned error: 502"


def run(*argv: str) -> tuple[int, str]:
    """Run bot's main() and return the exit code and what it printed, on stdout or, when used wrongly, on stderr."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
        try:
            code = bot.main(list(argv))
        except SystemExit as stopped:
            code = stopped.code
    return code, printed.getvalue()


def unpushed(gh: stand_in.GitHub) -> Path:
    """Make a clone whose branch isn't pushed yet, with a hook on its origin that notes who pushes."""
    clone, _ = stand_in.clone(gh.root, pushed=False)
    hook = gh.root / "origin.git" / "hooks" / "pre-receive"
    hook.write_text(HOOK, encoding="utf-8")
    hook.chmod(0o755)
    return clone


def theirs(clone: Path) -> None:
    """Put someone else's commit on origin's branch, which the clone's branch doesn't have."""
    stand_in.git("-C", clone, "switch", "--quiet", "-c", "theirs", "main")
    stand_in.git("-C", clone, "commit", "--quiet", "--allow-empty", "-m", "Theirs")
    stand_in.git("-C", clone, "push", "--quiet", "origin", "theirs:task/m1-t3")
    stand_in.git("-C", clone, "switch", "--quiet", "task/m1-t3")


def as_it_is(_: Path) -> None:
    """Leave the clone as it is."""


NOT_CHECKED: list[dict[str, Any]] = [
    {
        "name": "an App that can't write workflows or issues",
        "args": ["check", "example/chores"],
        "installed": {"example/chores": {"permissions": {"contents": "write", "pull_requests": "write"}}},
        "prints": "The bot can't write issues, workflows on example/chores: add it on the App's settings page, under "
        "Permissions, then accept it at https://github.com/settings/installations/8\n",
        "code": 1,
    },
    {
        "name": "a repository without its owner",
        "args": ["check", "chores"],
        "installed": {stand_in.REPO: {"permissions": stand_in.WRITE}},
        "prints": "usage: bot check [-h] repo\nbot check: error: chores isn't <owner>/<name>\n",
        "code": 2,
    },
]

# what the clone's own git config had before, each key and value, and how many times it's run
IDENTIFIED = [
    {"name": "a clone with no identity of its own", "had": [], "runs": 1},
    {"name": "a clone cut off after its name was set", "had": [("user.name", "chores-bot[bot]")], "runs": 1},
    {"name": "a clone with someone else's identity, run twice", "had": [("user.email", "a@example.com")], "runs": 2},
]

PUSHED: list[dict[str, Any]] = [
    {"name": "a branch that isn't on origin yet, pushed twice", "runs": 2, "fail": [], "waits": []},
    {
        "name": "a push GitHub was too busy for once",
        "runs": 1,
        "fail": [{"call": "push origin", "times": 1, "said": BUSY_PUSH}],
        "waits": [5.0],
    },
]

# git's own words go on with hints that differ from one version of git to the next, so a case gives how they start
NOT_PUSHED: list[dict[str, Any]] = [
    {
        "name": "a branch that can't go forward",
        "arrange": theirs,
        "fail": [],
        "starts": "To <root>/origin.git ! [rejected] task/m1-t3 -> task/m1-t3 (non-fast-forward)",
        "waits": [],
    },
    {
        "name": "GitHub busy every time",
        "arrange": as_it_is,
        "fail": [{"call": "push origin", "times": 3, "said": BUSY_PUSH}],
        "starts": BUSY_PUSH,
        "waits": [5.0, 20.0],
    },
]


class TestCheck(unittest.TestCase):
    """`bot check` says the bot can work on a repository, or why it can't and the page to fix it on."""

    maxDiff = None

    def test_check_succeeds(self) -> None:
        """It prints that the bot can work there, having got a token of that repository."""
        with stand_in.GitHub(bot) as gh:
            # Act
            result = run("check", "example/chores")

            # Assert
            paths = [request["path"] for request in gh.app.requests]
            calls = [f"/repos/{stand_in.REPO}/installation", "/app/installations/8/access_tokens"]
            self.assertEqual((*result, paths), (0, "Bot: chores-bot[bot] can work on example/chores\n", calls))

    def test_check_fails(self) -> None:
        """It prints one line saying why and exits 1, or exits 2 when it's used wrongly; it asks for no token."""
        for case in NOT_CHECKED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                gh.app.installed = case["installed"]

                # Act
                code, printed = run(*case["args"])

                # Assert
                tokens = [each for each in gh.app.requests if each["method"] == "POST"]
                self.assertEqual((code, printed, tokens), (case["code"], case["prints"], []))


class TestIdentity(unittest.TestCase):
    """`bot identity` sets a clone's own git name and email to the bot's, so commits made there are the bot's."""

    maxDiff = None

    def test_identity_succeeds(self) -> None:
        """The clone's own name is the bot's login, and its email has the bot's user id."""
        for case in IDENTIFIED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                clone, _ = stand_in.clone(gh.root)
                for key, value in case["had"]:
                    stand_in.git("-C", clone, "config", "--local", key, value)

                # Act
                results = [run("identity", f"{clone}") for _ in range(case["runs"])]

                # Assert
                found = tuple(
                    stand_in.git("-C", clone, "config", "--local", key) for key in ("user.name", "user.email")
                )
                printed = [(0, f"Identity: chores-bot[bot] <{EMAIL}>\n")] * case["runs"]
                self.assertEqual((results, found), (printed, ("chores-bot[bot]", EMAIL)))


class TestPush(unittest.TestCase):
    """`bot push` pushes a branch as the bot, with the token only in git's environment, and never forces."""

    maxDiff = None

    def test_push_succeeds(self) -> None:
        """The branch is on origin at the clone's commit, and the token was only in the push's environment."""
        for case in PUSHED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                clone = unpushed(gh)
                gh.seed(stand_in.state(fail=case["fail"]))

                # Act
                results = [run("push", f"{clone}", "task/m1-t3") for _ in range(case["runs"])]

                # Assert
                origin = gh.root / "origin.git"
                there = stand_in.git("--git-dir", origin, "rev-parse", "task/m1-t3")
                pushed_with = (origin / "pushed-with").read_text(encoding="utf-8").strip()
                calls = [(call["args"][:2], call["as"]) for call in gh.calls()]
                printed = [(0, "Pushed: task/m1-t3 to example/chores as chores-bot[bot]\n")] * case["runs"]
                head = stand_in.git("-C", clone, "rev-parse", "HEAD")
                expected = (printed, head, SETTINGS, [(["repo", "view"], "owner")] * case["runs"], case["waits"])
                self.assertEqual((results, there, pushed_with, calls, gh.waits), expected)

    def test_push_fails(self) -> None:
        """It prints git's or GitHub's words, never the token, exits 1, and origin's branches are as they were."""
        for case in NOT_PUSHED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                clone = unpushed(gh)
                gh.seed(stand_in.state(fail=case["fail"]))
                case["arrange"](clone)
                origin = gh.root / "origin.git"
                before = stand_in.git("--git-dir", origin, "for-each-ref")

                # Act
                code, printed = run("push", f"{clone}", "task/m1-t3")

                # Assert
                said = printed.replace(f"{gh.root}", "<root>")[: len(case["starts"])]
                after = stand_in.git("--git-dir", origin, "for-each-ref")
                expected = (1, case["starts"], before, False, case["waits"])
                self.assertEqual((code, said, after, stand_in.TOKEN in printed, gh.waits), expected)


if __name__ == "__main__":
    unittest.main()
