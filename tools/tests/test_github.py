# Copyright 2026 Bold Minds
"""Unit tests for tools/github.py: reading the bot's config, getting its token, and trying again while GitHub is busy.

Each case runs against the stand-in for GitHub in stand_in.py, with the fake App answering the two token calls. A case
of a token that can't be had says which config APPZ_APP names, the files written in the stand-in's folder first, where
the App is installed, and what GitHub answers before it answers as usual.
"""

import json
import os
import unittest
from typing import Any
from unittest import mock

from tools import bot
from tools.tests import stand_in

github = bot.github
INSTALLED = "/repos/example/chores/installation"
TOKENS = f"/app/installations/{stand_in.INSTALLATION}/access_tokens"
BUSY = (502, '{"message": "Server Error"}')  # GitHub's answer while it's down
PAGE = (502, "<!DOCTYPE html><html><head><title>Unicorn!</title></head></html>")  # GitHub's page while it's down
CONFIG = {"id": 1, "slug": stand_in.SLUG, "client_id": stand_in.CLIENT_ID, "key": "bot.pem"}
USUAL: dict[str, Any] = {
    "appz_app": "<root>/app.json",
    "files": {"app.json": json.dumps(CONFIG)},
    "installed": {stand_in.REPO: {"permissions": stand_in.WRITE}},
    "busy": [],
}

GOT = [
    {
        "name": "the first time",
        "busy": [],
        "requests": [
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "POST", "path": TOKENS, "body": {"repositories": ["chores"]}, "signed": True},
        ],
        "waits": [],
    },
    {
        "name": "after GitHub was busy twice",
        "busy": [BUSY] * 2,
        "requests": [
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "POST", "path": TOKENS, "body": {"repositories": ["chores"]}, "signed": True},
        ],
        "waits": [5.0, 20.0],
    },
    {
        "name": "after GitHub answered with its page for a 502",
        "busy": [PAGE],
        "requests": [
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "GET", "path": INSTALLED, "body": None, "signed": True},
            {"method": "POST", "path": TOKENS, "body": {"repositories": ["chores"]}, "signed": True},
        ],
        "waits": [5.0],
    },
]

NOT_GOT: list[dict[str, Any]] = [
    USUAL
    | {
        "name": "GitHub's page for a 502 every time",
        "busy": [PAGE] * 3,
        "says": f"GET {INSTALLED}: HTTP 502: Bad Gateway",
        "requests": 3,
        "waits": [5.0, 20.0],
    },
    USUAL
    | {
        "name": "no config",
        "appz_app": "<root>/none.json",
        "says": "No bot: <root>/none.json isn't there. Make one as appz's README says",
        "requests": 0,
        "waits": [],
    },
    USUAL
    | {
        "name": "a config without a key",
        "files": {"app.json": json.dumps({"id": 1, "slug": "chores-bot", "client_id": "Iv1.chores"})},
        "says": "<root>/app.json isn't a bot's config: it needs id, slug, client_id and key (KeyError('key'))",
        "requests": 0,
        "waits": [],
    },
    USUAL
    | {
        "name": "a config that isn't JSON",
        "files": {"app.json": "id: 1"},
        "says": "<root>/app.json isn't a bot's config: it needs id, slug, client_id and key "
        "(JSONDecodeError('Expecting value: line 1 column 1 (char 0)'))",
        "requests": 0,
        "waits": [],
    },
    USUAL
    | {
        "name": "a key that isn't a private key",
        "files": {"app.json": json.dumps(CONFIG | {"key": "app.json"})},
        "says": "The bot's private key <root>/app.json can't be used: Could not parse the provided public key.",
        "requests": 0,
        "waits": [],
    },
    USUAL
    | {
        "name": "an App that isn't installed there",
        "installed": {},
        "says": "The bot isn't installed on example/chores: install it at "
        "https://github.com/apps/chores-bot/installations/new",
        "requests": 1,
        "waits": [],
    },
    USUAL
    | {
        "name": "GitHub busy every time",
        "busy": [BUSY] * 3,
        "says": f"GET {INSTALLED}: HTTP 502: Server Error",
        "requests": 3,
        "waits": [5.0, 20.0],
    },
    USUAL
    | {
        "name": "a key GitHub doesn't take",
        "files": {"app.json": json.dumps(CONFIG | {"client_id": "Iv1.someone-else"})},
        "says": f"GET {INSTALLED}: HTTP 401: A JSON web token could not be decoded",
        "requests": 1,
        "waits": [],
    },
]


class TestToken(unittest.TestCase):
    """token() gets a token that works as the bot on one repository, or says why it can't."""

    maxDiff = None

    def test_token_succeeds(self) -> None:
        """It finds the installation on the repository and asks for a token of that repository only."""
        for case in GOT:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                gh.app.busy = list(case["busy"])

                # Act
                got = github.token(github.app(), stand_in.REPO)

                # Assert
                self.assertEqual((got, gh.app.requests, gh.waits), (stand_in.TOKEN, case["requests"], case["waits"]))

    def test_token_fails(self) -> None:
        """It says in one line why, with GitHub's own words when GitHub refused, and tries again only while busy."""
        for case in NOT_GOT:
            with self.subTest(case["name"]), stand_in.GitHub(bot) as gh:
                # Arrange
                for name, text in case["files"].items():
                    (gh.root / name).write_text(text, encoding="utf-8")
                os.environ["APPZ_APP"] = case["appz_app"].replace("<root>", f"{gh.root}")
                gh.app.installed, gh.app.busy = case["installed"], list(case["busy"])

                # Act
                with self.assertRaises(github.GitHubError) as raised:
                    github.token(github.app(), stand_in.REPO)

                # Assert
                said = f"{raised.exception}".replace(f"{gh.root}", "<root>")
                expected = (case["says"], case["requests"], case["waits"])
                self.assertEqual((said, len(gh.app.requests), gh.waits), expected)

    def test_token_with_no_answer_fails(self) -> None:
        """When nothing answers at all, it's tried three times and then says what the network said."""
        with stand_in.GitHub(bot) as gh, mock.patch.object(github, "API", "http://127.0.0.1:9"):
            # Act
            with self.assertRaises(github.BusyError) as raised:
                github.token(github.app(), stand_in.REPO)

            # Assert
            said = f"{raised.exception}"
            self.assertEqual((said.startswith(f"GET {INSTALLED}: <urlopen error"), gh.waits), (True, [5.0, 20.0]))


class TestConfig(unittest.TestCase):
    """app() reads the bot's config from APPZ_APP, or from appz's own folder in the person's home."""

    def test_app_succeeds(self) -> None:
        """A relative key is taken from the config's folder, and the bot's name ends in [bot]."""
        with stand_in.GitHub(bot) as gh:
            # Act
            made = github.app()

            # Assert
            expected = {"slug": stand_in.SLUG, "client_id": stand_in.CLIENT_ID, "key": gh.root / "bot.pem"}
            self.assertEqual(made, expected | {"login": stand_in.BOT})

    def test_app_with_no_config_at_home_fails(self) -> None:
        """Without APPZ_APP, the config is the one in appz's folder in the home folder, and it says when it's not."""
        with stand_in.GitHub(bot) as gh, mock.patch.dict(os.environ, {"APPZ_APP": "", "HOME": f"{gh.root}"}):
            # Act
            with self.assertRaises(github.GitHubError) as raised:
                github.app()

            # Assert
            where = gh.root / ".config" / "appz" / "app.json"
            self.assertEqual(f"{raised.exception}", f"No bot: {where} isn't there. Make one as appz's README says")


if __name__ == "__main__":
    unittest.main()
