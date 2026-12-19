# Copyright 2026 Bold Minds
"""Unit tests for tools/github.py: getting the bot's token. The cases are in github_cases.json.

GitHub's API answers with each case's `app` answers, as recorded.py says. A case may add files to the test's folder,
`<root>`, and set the environment, and the test checks the token or what it says, and each request it made.
"""

import json
import os
import unittest
from pathlib import Path
from typing import Any

from tools import bot
from tools.tests import recorded

github = bot.github
CASES = json.loads(Path(__file__).with_name("github_cases.json").read_text(encoding="utf-8"))


def filled(held: Any, root: Path) -> Any:  # ruff: ignore[any-type]: any JSON, and the same back
    """Put the test's folder in place of `<root>`."""
    return json.loads(json.dumps(held).replace("<root>", f"{root}"))


class TestToken(unittest.TestCase):
    """token() gets a token that works as the bot on one repository, or says why it can't."""

    maxDiff = None

    def test_token_succeeds(self) -> None:
        """It finds the installation on the repository and asks for a token of that repository only."""
        for name, case in CASES["succeeds"].items():
            with self.subTest(name), recorded.Recorded(bot, [], case["app"]) as gh:
                # Act
                got = github.token(github.app(), "example/chores")

                # Assert
                self.assertEqual([got, gh.requests], [recorded.TOKEN, case["requests"]])

    def test_token_fails(self) -> None:
        """It says why in one line, in GitHub's own words when GitHub refused, and asks no more after that."""
        for name, case in CASES["fails"].items():
            with self.subTest(name), recorded.Recorded(bot, [], case["app"]) as gh:
                # Arrange
                for file, text in case["files"].items():
                    (gh.root / file).write_text(text, encoding="utf-8")
                os.environ.update(filled(case["env"], gh.root))

                # Act
                with self.assertRaises(github.GitHubError) as raised:
                    github.token(github.app(), "example/chores")

                # Assert
                said = f"{raised.exception}".replace(f"{gh.root}", "<root>")
                self.assertEqual([said, gh.requests], [case["says"], case["requests"]])


if __name__ == "__main__":
    unittest.main()
