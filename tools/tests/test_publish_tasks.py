# Copyright 2026 Bold Minds
"""Unit tests for tools/publish_tasks.py. Each case in publish_tasks_cases.json runs main() on its `args`.

It runs in the app's folder, `<work>`, with the clone next to it. A case's `files` are put in that folder: each is a
shared set of files named in `files` at the top, or the case's own, and a later one replaces an earlier one's file of
the same name. words, gh and git answer with its `calls`, as recorded.py says; a call given as a name is the shared call
of that name, and one with `like` is that call with the case's own fields in place of its fields. The test checks the
exit code, what was printed, each call that was made, and every file in the folder, with `files_after` in place of what
the case had.
"""

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Any

from tools import publish_tasks
from tools.tests import recorded
from tools.tests.recorded import filled, put, there

CASES = json.loads(Path(__file__).with_name("publish_tasks_cases.json").read_text(encoding="utf-8"))


def files(case: dict[str, Any]) -> dict[str, Any]:
    """Return a case's files, with each shared set it names in place."""
    every: dict[str, Any] = {}
    for each in case["files"]:
        every |= CASES["files"][each] if isinstance(each, str) else each
    return every


def run(argv: list[str], app: Path) -> tuple[int, str]:
    """Run publish-tasks' main() in the app's folder, and return the exit code and what it printed, on either stream."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed), contextlib.chdir(app):
        try:
            code = publish_tasks.main(argv)
        except SystemExit as stopped:
            code = stopped.code
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """publish-tasks' main() puts a milestone on GitHub, and prints what it did, or one line saying why it couldn't."""

    maxDiff = None

    def test_main_succeeds(self) -> None:
        """It writes on GitHub as the bot only what differs from the tasks, writes issues.json, and exits 0."""
        for name, case in CASES["succeeds"].items():
            calls = recorded.shared(case["calls"], CASES["calls"])
            with self.subTest(name), recorded.Recorded(publish_tasks, calls) as github:
                # Arrange
                work = github.root / "work"
                put(work, files(case))

                # Act
                code, printed = run(case["args"], work)

                # Assert
                expected = [0, case["prints"], recorded.asked(calls), files(case) | case.get("files_after", {})]
                self.assertEqual([code, printed, github.calls, there(work)], filled(expected, work))

    def test_main_fails(self) -> None:
        """It says why in one line and exits 1, or 2 when it's used wrongly, and stops there."""
        for name, case in CASES["fails"].items():
            calls = recorded.shared(case["calls"], CASES["calls"])
            with self.subTest(name), recorded.Recorded(publish_tasks, calls) as github:
                # Arrange
                work = github.root / "work"
                put(work, files(case))

                # Act
                code, printed = run(case["args"], work)

                # Assert
                after = files(case) | case.get("files_after", {})
                expected = [case["code"], case["prints"], recorded.asked(calls), after]
                self.assertEqual([code, printed, github.calls, there(work)], filled(expected, work))


if __name__ == "__main__":
    unittest.main()
