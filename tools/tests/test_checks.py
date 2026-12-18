# Copyright 2026 Bold Minds
"""Unit tests for tools/checks.py, the code the skills' checks share. The tests run the cases in checks_cases.json.

Each `answers` case gives a function's arguments and what it should return, compared as JSON. The `reads` and `refuses`
cases put a file named `in` in a fresh folder and run a reader on it: a `reads` case expects the file's own content
back, as JSON or text, and a `refuses` case expects None. A file given as a string is written as is, with a lone
surrogate standing for a byte that isn't UTF-8; anything else is written as JSON.
"""

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools import checks

CASES = json.loads(Path(__file__).with_name("checks_cases.json").read_text(encoding="utf-8"))


def put(root: Path, files: dict[str, Any]) -> None:
    """Write each file into the folder, creating its folders: a string as is, None not at all, anything else as JSON."""
    for name, held in files.items():
        if held is None:
            continue
        text = held if isinstance(held, str) else json.dumps(held)
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(text.encode(errors="surrogateescape"))


def plain(found: object) -> Any:  # ruff: ignore[any-type]: a path, or what can be sorted
    """Convert what JSON can't store into something it can: a path to its string, a set or generator to a sorted list."""
    return found.as_posix() if isinstance(found, Path) else sorted(found)


def as_json(found: object) -> Any:  # ruff: ignore[any-type]: whatever JSON a function's answer is
    """Round-trip an answer through JSON, the way a case writes it: a tuple becomes a list, a path a string, a set sorted."""
    return json.loads(json.dumps(found, default=plain))


def shown(found: list[tuple[str, object]], root: Path) -> list[list[str]]:
    """Format what the rules found the way a case writes it: each rule and where, with the folder shown as `<root>`."""
    return [[rule, str(where).replace(str(root), "<root>")] for rule, where in found]


class TestChecks(unittest.TestCase):
    """Each shared function returns what its cases expect, and None or an empty result for what it can't read."""

    maxDiff = None

    def fresh(self, files: dict[str, Any]) -> Path:
        """Make a fresh folder containing these files."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        put(root, files)
        return root

    def test_answers_succeed(self) -> None:
        """A function that doesn't read a file returns what the case expects for its arguments."""
        for name, cases in CASES["answers"].items():
            for case in cases:
                with self.subTest(f"{name}: {case['name']}"):
                    # Arrange
                    function = getattr(checks, name)

                    # Act
                    found = function(*case["args"])

                    # Assert
                    self.assertEqual(as_json(found), case["gives"])

    def test_reading_succeeds(self) -> None:
        """A reader returns the file's content, as JSON or as text."""
        for name, cases in CASES["reads"].items():
            for case in cases:
                with self.subTest(f"{name}: {case['name']}"):
                    # Arrange
                    root = self.fresh({"in": case["file"]})

                    # Act
                    found = getattr(checks, name)(root / "in")

                    # Assert
                    self.assertEqual(found, case["file"])

    def test_reading_fails(self) -> None:
        """A reader returns None for a file that's missing, can't be read, or isn't in the form it expects."""
        for name, cases in CASES["refuses"].items():
            for case in cases:
                with self.subTest(f"{name}: {case['name']}"):
                    # Arrange
                    root = self.fresh(case["files"])

                    # Act
                    found = getattr(checks, name)(root / "in")

                    # Assert
                    self.assertIsNone(found)

    def test_design_ready_succeeds(self) -> None:
        """A design folder is ready when it has a board.json that lists screens, and no open-board.json next to it."""
        for case in CASES["design_ready"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"])

                # Act
                found = checks.design_ready(root)

                # Assert
                self.assertEqual(found, case["gives"])

    def test_fits_succeeds(self) -> None:
        """fits() says whether JSON matches the schema in a file."""
        for case in CASES["fits"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"schema.json": CASES["schema"]})

                # Act
                found = checks.fits(root / "schema.json", case["held"])

                # Assert
                self.assertEqual(found, case["gives"])

    def test_open_form_succeeds(self) -> None:
        """The file of open questions matches its schema and has exactly the reply's questions, or open-form is broken."""
        for case in CASES["open_form"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.open_form(case["asks"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_questions_rested_succeeds(self) -> None:
        """Every question listed in `rests` is in the file of open questions, which may have more, or open-form is broken."""
        for case in CASES["questions_rested"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.questions_rested(case["rests"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_inputs_ready_succeeds(self) -> None:
        """Each input that was given but can't be used as `## In` says is reported, unless a `Missing:` line covers it."""
        for case in CASES["inputs_ready"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(CASES["ready_files"] | case["files"])
                inputs = {name: str(root / value) for name, value in CASES["ready_inputs"].items()}
                given = checks.Given(inputs, CASES["ready_step"])

                # Act
                found = checks.inputs_ready(case["asks"], given)

                # Assert
                self.assertEqual(as_json(found), case["gives"])

    def test_load_succeeds(self) -> None:
        """A plugin module is loaded from its path, and only once."""
        # Arrange
        root = self.fresh({"shared.py": "VALUE = 3\n"})

        # Act
        found = (checks.load(root / "shared.py"), checks.load(root / "shared.py"))

        # Assert
        self.assertEqual((found[0].VALUE, found[0] is found[1]), (3, True))


if __name__ == "__main__":
    unittest.main()
