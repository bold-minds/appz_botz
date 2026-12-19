# Copyright 2026 Bold Minds
"""Unit tests for tools/bot.py: `check`, `identity` and `push`. Each case in bot_cases.json runs main() on its `args`.

gh and git answer with the case's `calls` and GitHub's API with its `app` answers, as recorded.py says, and the test
checks the exit code, what was printed, each call that was made, and each request for the bot's token. `<root>` is the
test's folder.
"""

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Any

from tools import bot
from tools.tests import recorded

CASES = json.loads(Path(__file__).with_name("bot_cases.json").read_text(encoding="utf-8"))


def filled(held: Any, root: Path) -> Any:  # ruff: ignore[any-type]: any JSON, and the same back
    """Put the test's folder in place of `<root>`."""
    return json.loads(json.dumps(held).replace("<root>", f"{root}"))


def run(argv: list[str]) -> tuple[int, str]:
    """Run bot's main() and return the exit code and what it printed, on stdout or, when used wrongly, on stderr."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
        try:
            code = bot.main(argv)
        except SystemExit as stopped:
            code = stopped.code
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """bot's main() runs a command and prints what it did, or one line saying why it couldn't."""

    maxDiff = None

    def test_main_succeeds(self) -> None:
        """It prints what it did, exits 0, and makes the calls the case expects, as the bot where it must."""
        for name, case in CASES["succeeds"].items():
            with self.subTest(name), recorded.Recorded(bot, case["calls"], case.get("app")) as github:
                # Act
                code, printed = run(filled(case["args"], github.root))

                # Assert
                expected = [0, case["prints"], recorded.asked(case["calls"]), case["requests"]]
                self.assertEqual([code, printed, github.calls, github.requests], filled(expected, github.root))

    def test_main_fails(self) -> None:
        """It prints why in one line and exits 1, or 2 when it's used wrongly, and never prints the token."""
        for name, case in CASES["fails"].items():
            with self.subTest(name), recorded.Recorded(bot, case["calls"], case.get("app")) as github:
                # Act
                code, printed = run(filled(case["args"], github.root))

                # Assert
                expected = [case["code"], case["prints"], recorded.asked(case["calls"]), case["requests"]]
                self.assertEqual([code, printed, github.calls, github.requests], filled(expected, github.root))


if __name__ == "__main__":
    unittest.main()
