# Copyright 2026 Bold Minds
"""Unit tests for tools/bot.py: `check`, `identity` and `push`, each against the stand-in for GitHub in stand_in.py.

`push` pushes to a bare repository in a folder, whose hook writes down the part of its environment that says who is
pushing, so the tests can see the token went there and nowhere else.
"""

import contextlib
import io
import os
import unittest
from typing import TYPE_CHECKING, Any

from tools import bot
from tools.tests import stand_in

if TYPE_CHECKING:
    from pathlib import Path

EMAIL = "4242+chores-bot[bot]@users.noreply.github.com"
IDENTITY = f"Identity: chores-bot[bot] <{EMAIL}>\n"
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
NO_BOT = "No bot: <root>/none.json isn't there. Make one as appz's README says"
BUSY_PUSH = "fatal: unable to access 'https://github.com/example/chores.git/': The requested URL returned error: 502"
NOT_INSTALLED = (
    "The bot isn't installed on example/chores: install it at https://github.com/apps/chores-bot/installations/new"
)


def run(*argv: str) -> tuple[int, str]:
    """Run bot's main() and return the exit code and what it printed, on stdout or, when used wrongly, on stderr."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
        try:
            code = bot.main(list(argv))
        except SystemExit as stopped:
            code = stopped.code
    return code, printed.getvalue()


def identity_of(clone: Path) -> tuple[str, ...]:
    """Return the clone's own git name and email, or empty ones."""
    return tuple(
        stand_in.git("-C", clone, "config", "--local", "--default", "", key) for key in ("user.name", "user.email")
    )


def unpushed(gh: stand_in.GitHub) -> Path:
    """Make a clone whose branch isn't pushed yet, with a hook on its origin that notes who pushes."""
    clone, _ = stand_in.clone(gh.root, pushed=False)
    hook = gh.root / "origin.git" / "hooks" / "pre-receive"
    hook.write_text(HOOK, encoding="utf-8")
    hook.chmod(0o755)
    return clone


def theirs(_: stand_in.GitHub, clone: Path) -> None:
    """Put someone else's commit on origin's branch, which the clone's branch doesn't have."""
    stand_in.git("-C", clone, "switch", "--quiet", "-c", "theirs", "main")
    stand_in.git("-C", clone, "commit", "--quiet", "--allow-empty", "-m", "Theirs")
    stand_in.git("-C", clone, "push", "--quiet", "origin", "theirs:task/m1-t3")
    stand_in.git("-C", clone, "switch", "--quiet", "task/m1-t3")


def as_it_is(_: stand_in.GitHub, __: Path) -> None:
    """Leave the clone and GitHub as they are."""


def uninstalled(gh: stand_in.GitHub, _: Path) -> None:
    """Take the App off the repository."""
    gh.app.installed = {}


def elsewhere(gh: stand_in.GitHub, clone: Path) -> None:
    """Point the clone's origin somewhere that isn't on GitHub."""
    stand_in.git("-C", clone, "remote", "set-url", "origin", f"{gh.root}/elsewhere.git")


CHECKED = [
    {"name": "an App installed with every permission", "prints": "Bot: chores-bot[bot] can work on example/chores\n"}
]

CONFIG, NO_CONFIG = "<root>/app.json", "<root>/none.json"  # the config APPZ_APP names: the stand-in's, or none
INSTALLED = {stand_in.REPO: {"permissions": stand_in.WRITE}}

NOT_CHECKED: list[dict[str, Any]] = [
    {
        "name": "no config",
        "args": ["check", "example/chores"],
        "appz_app": NO_CONFIG,
        "installed": INSTALLED,
        "prints": f"{NO_BOT}\n",
        "code": 1,
    },
    {
        "name": "an App that isn't installed there",
        "args": ["check", "example/chores"],
        "appz_app": CONFIG,
        "installed": {},
        "prints": f"{NOT_INSTALLED}\n",
        "code": 1,
    },
    {
        "name": "an App that can't write workflows or issues",
        "args": ["check", "example/chores"],
        "appz_app": CONFIG,
        "installed": {
            "example/chores": {"permissions": {"contents": "write", "pull_requests": "write", "issues": "read"}}
        },
        "prints": "The bot can't write issues, workflows on example/chores: add it on the App's settings page, under "
        "Permissions, then accept it at https://github.com/settings/installations/8\n",
        "code": 1,
    },
    {
        "name": "a repository without its owner",
        "args": ["check", "chores"],
        "appz_app": CONFIG,
        "installed": INSTALLED,
        "prints": "usage: bot check [-h] repo\nbot check: error: chores isn't <owner>/<name>\n",
        "code": 2,
    },
]

# what the clone's own git config had before: each key and value
IDENTIFIED = [
    {"name": "a clone with no identity of its own", "had": [], "runs": 1},
    {"name": "a clone cut off after its name was set", "had": [("user.name", "chores-bot[bot]")], "runs": 1},
    {
        "name": "a clone with someone else's identity",
        "had": [("user.name", "Someone"), ("user.email", "someone@example.com")],
        "runs": 1,
    },
    {"name": "run twice", "had": [], "runs": 2},
]

NOT_IDENTIFIED: list[dict[str, Any]] = [
    {"name": "no config", "appz_app": NO_CONFIG, "users": {stand_in.BOT: 4242}, "prints": f"{NO_BOT}\n"},
    {"name": "a bot GitHub doesn't know", "appz_app": CONFIG, "users": {}, "prints": "gh: Not Found (HTTP 404)\n"},
]

# git's own words go on with hints that differ from one version of git to the next, so a case gives how they start
NOT_PUSHED: list[dict[str, Any]] = [
    {
        "name": "a branch that can't go forward",
        "arrange": theirs,
        "branch": "task/m1-t3",
        "fail": [],
        "starts": "To <root>/origin.git ! [rejected] task/m1-t3 -> task/m1-t3 (non-fast-forward)",
        "waits": [],
    },
    {
        "name": "a branch the clone doesn't have",
        "arrange": as_it_is,
        "branch": "task/m1-t9",
        "fail": [],
        "starts": "error: src refspec refs/heads/task/m1-t9 does not match any",
        "waits": [],
    },
    {
        "name": "an App that isn't installed there",
        "arrange": uninstalled,
        "branch": "task/m1-t3",
        "fail": [],
        "starts": f"{NOT_INSTALLED}\n",
        "waits": [],
    },
    {
        "name": "an origin that isn't on GitHub",
        "arrange": elsewhere,
        "branch": "task/m1-t3",
        "fail": [],
        "starts": "GraphQL: Could not resolve to a Repository with the name '<root>/elsewhere.git'. (repository)\n",
        "waits": [],
    },
    {
        "name": "GitHub busy every time",
        "arrange": as_it_is,
        "branch": "task/m1-t3",
        "fail": [{"call": "push origin", "times": 3, "said": BUSY_PUSH}],
        "starts": BUSY_PUSH,
        "waits": [5.0, 20.0],
    },
]

PUSHED: list[dict[str, Any]] = [
    {"name": "a branch that isn't on origin yet", "runs": 1, "fail": [], "waits": []},
    {"name": "run twice", "runs": 2, "fail": [], "waits": []},
    {
        "name": "a push GitHub was too busy for once",
        "runs": 1,
        "fail": [{"call": "push origin", "times": 1, "said": BUSY_PUSH}],
        "waits": [5.0],
    },
]


class TestCheck(unittest.TestCase):
    """`bot check` says the bot can work on a repository, or why it can't and the page to fix it on."""

    maxDiff = None

    def test_check_succeeds(self) -> None:
        """It prints that the bot can work there, having got a token of that repository."""
        for case in CHECKED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Act
                result = run("check", "example/chores")

                # Assert
                paths = [request["path"] for request in gh.app.requests]
                calls = [f"/repos/{stand_in.REPO}/installation", "/app/installations/8/access_tokens"]
                self.assertEqual((*result, paths), (0, case["prints"], calls))

    def test_check_fails(self) -> None:
        """It prints one line saying why and exits 1, or exits 2 when it's used wrongly; it asks for no token."""
        for case in NOT_CHECKED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                os.environ["APPZ_APP"] = case["appz_app"].replace("<root>", f"{gh.root}")
                gh.app.installed = case["installed"]

                # Act
                code, printed = run(*case["args"])

                # Assert
                tokens = [each for each in gh.app.requests if each["method"] == "POST"]
                expected = (case["code"], case["prints"], [])
                self.assertEqual((code, printed.replace(f"{gh.root}", "<root>"), tokens), expected)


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
                expected = ([(0, IDENTITY)] * case["runs"], ("chores-bot[bot]", EMAIL))
                self.assertEqual((results, identity_of(clone)), expected)

    def test_identity_fails(self) -> None:
        """It prints why, exits 1, and leaves the clone's identity as it was."""
        for case in NOT_IDENTIFIED:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                clone, _ = stand_in.clone(gh.root)
                os.environ["APPZ_APP"] = case["appz_app"].replace("<root>", f"{gh.root}")
                gh.seed(stand_in.state(users=case["users"]))

                # Act
                code, printed = run("identity", f"{clone}")

                # Assert
                expected = (1, case["prints"], ("", ""))
                self.assertEqual((code, printed.replace(f"{gh.root}", "<root>"), identity_of(clone)), expected)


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
                case["arrange"](gh, clone)
                origin = gh.root / "origin.git"
                before = stand_in.git("--git-dir", origin, "for-each-ref")

                # Act
                code, printed = run("push", f"{clone}", case["branch"])

                # Assert
                said = printed.replace(f"{gh.root}", "<root>")[: len(case["starts"])]
                after = stand_in.git("--git-dir", origin, "for-each-ref")
                expected = (1, case["starts"], before, False, case["waits"])
                self.assertEqual((code, said, after, stand_in.TOKEN in printed, gh.waits), expected)


if __name__ == "__main__":
    unittest.main()
