# Copyright 2026 Bold Minds
"""Unit tests for tools/pull_request.py. Each case in pull_request_cases.json runs main() on its `args`.

A case puts its `files` in a work folder, `<work>`, and gh, git and words answer with its `calls`, as recorded.py says.
A call given as a name is the shared call of that name, and one with `like` is that shared call with the case's own
fields in place of its fields; `args` given as a name are the shared arguments of that name. The test checks the exit
code, what was printed, each call that was made, every file in the work folder, with `files_after` in place of what the
case had (a file set to null is gone), and each wait. A case's `hour` is how long --settled waits, a real hour unless it
says.
"""

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools import pull_request
from tools.tests import recorded

CASES = json.loads(Path(__file__).with_name("pull_request_cases.json").read_text(encoding="utf-8"))


def filled(held: Any, work: Path) -> Any:  # ruff: ignore[any-type]: any JSON, and the same back
    """Put the work folder in place of `<work>`."""
    return json.loads(json.dumps(held).replace("<work>", f"{work}"))


def calls(listed: list[str | dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a case's calls, with each shared one it names in place."""
    shared = CASES["calls"]
    made = [shared[each] if isinstance(each, str) else shared.get(each.get("like"), {}) | each for each in listed]
    return [{key: held for key, held in each.items() if key != "like"} for each in made]


def args(case: dict[str, Any], work: Path) -> list[str]:
    """Return a case's arguments, or the shared ones it names, with the work folder in place."""
    return filled(CASES["args"][case["args"]] if isinstance(case["args"], str) else case["args"], work)


def present(files: dict[str, Any]) -> dict[str, Any]:
    """Leave out each file set to null, which isn't there."""
    return {name: held for name, held in files.items() if held is not None}


def put(work: Path, files: dict[str, Any]) -> None:
    """Write each file into the work folder, creating its folders: a string as is, anything else as JSON."""
    for name, held in present(files).items():
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text(held if isinstance(held, str) else json.dumps(held, indent=2), encoding="utf-8")


def there(work: Path) -> dict[str, Any]:
    """Read every file in the work folder: JSON as JSON, anything else as text."""
    found: dict[str, Any] = {}
    for path in sorted(each for each in work.rglob("*") if each.is_file()):
        found[f"{path.relative_to(work)}"] = text = path.read_text(encoding="utf-8")
        with contextlib.suppress(ValueError):  # a file that isn't JSON stays text
            found[f"{path.relative_to(work)}"] = json.loads(text)
    return found


def run(argv: list[str], hour: float) -> tuple[int, str]:
    """Run pull-request's main(), with --settled waiting this long, and return its exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed), mock.patch.object(pull_request, "HOUR", hour):
        code = pull_request.main(argv)
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """pull-request's main() runs a command, and prints what it did, or one line saying why it couldn't."""

    maxDiff = None

    def test_main_succeeds(self) -> None:
        """It does its work on GitHub as the bot, writes its files, and exits 0, or 1 or 3 when its case says."""
        for name, case in CASES["succeeds"].items():
            with self.subTest(name), recorded.Recorded(pull_request, calls(case["calls"])) as github:
                # Arrange
                work = github.root / "work"
                put(work, filled(case["files"], work))
                github.answers = filled(github.answers, work)

                # Act
                code, printed = run(args(case, work), case.get("hour", 3600))

                # Assert
                files = present(case["files"] | case.get("files_after", {}))
                expected = [case.get("code", 0), case["prints"], recorded.asked(calls(case["calls"])), files]
                did = [code, printed, github.calls, there(work)]
                self.assertEqual([*did, github.waits], [*filled(expected, work), case.get("waits", [])])

    def test_main_fails(self) -> None:
        """It prints why in one line, exits 1, and writes nothing to GitHub or its files."""
        for name, case in CASES["fails"].items():
            with self.subTest(name), recorded.Recorded(pull_request, calls(case["calls"])) as github:
                # Arrange
                work = github.root / "work"
                put(work, filled(case["files"], work))
                github.answers = filled(github.answers, work)

                # Act
                code, printed = run(args(case, work), 3600)

                # Assert
                expected = [1, case["prints"], recorded.asked(calls(case["calls"])), present(case["files"])]
                self.assertEqual([code, printed, github.calls, there(work)], filled(expected, work))


if __name__ == "__main__":
    unittest.main()
