# Copyright 2026 Bold Minds
"""Unit tests for tools/app_repo.py: `ready` and `make`. Each case in app_repo_cases.json runs main() on its `args`.

It runs in the app's folder, `<work>/chores`, next to which the clone usually is. A case may put `files` in the work
folder and set the environment with `env`. gh and git answer with its `calls`, and GitHub's API with its `app` answers,
as recorded.py says; a call given as a name is the shared call of that name, and `<tools>` is the tools' folder. The
test checks the exit code, what was printed, each call that was made, and that no file was written.
"""

import contextlib
import io
import json
import os
import unittest
from pathlib import Path
from typing import Any

from tools import app_repo
from tools.tests import recorded
from tools.tests.recorded import filled, put, there

CASES = json.loads(Path(__file__).with_name("app_repo_cases.json").read_text(encoding="utf-8"))
TOOLS = Path(app_repo.__file__).parent


def calls(listed: list[str | dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a case's calls, with each shared one it names, and the tools' folder, in place."""
    return json.loads(json.dumps(recorded.shared(listed, CASES["calls"])).replace("<tools>", f"{TOOLS}"))


def run(argv: list[str], app: Path) -> tuple[int, str]:
    """Run app-repo's main() in the app's folder, and return the exit code and what it printed, on stdout or stderr."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed), contextlib.chdir(app):
        try:
            code = app_repo.main(argv)
        except SystemExit as stopped:
            code = stopped.code
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """app-repo's main() runs a command, and prints what it did and what isn't ready, or a line saying why it can't."""

    maxDiff = None

    def test_main_succeeds(self) -> None:
        """It makes what's missing, as the owner, and says whether the repository is ready: 0 when it is, else 1."""
        for name, case in CASES["succeeds"].items():
            with self.subTest(name), recorded.Recorded(app_repo, calls(case["calls"]), case.get("app")) as github:
                # Arrange
                work = github.root / "work"
                (work / "chores").mkdir(parents=True)
                put(work, case.get("files", {}))
                os.environ.update(filled(case.get("env", {}), work))

                # Act
                code, printed = run(case["args"], work / "chores")

                # Assert
                expected = [case["code"], case["prints"], recorded.asked(calls(case["calls"])), case.get("files", {})]
                self.assertEqual([code, printed, github.calls, there(work)], filled(expected, work))

    def test_main_fails(self) -> None:
        """It says why in one line and exits 1, or 2 when it's used wrongly, and makes nothing after that."""
        for name, case in CASES["fails"].items():
            with self.subTest(name), recorded.Recorded(app_repo, calls(case["calls"])) as github:
                # Arrange
                work = github.root / "work"
                (work / "chores").mkdir(parents=True)
                put(work, case.get("files", {}))

                # Act
                code, printed = run(case["args"], work / "chores")

                # Assert
                expected = [case["code"], case["prints"], recorded.asked(calls(case["calls"])), case.get("files", {})]
                self.assertEqual([code, printed, github.calls, there(work)], filled(expected, work))


if __name__ == "__main__":
    unittest.main()
