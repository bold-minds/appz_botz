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
    """Convert what JSON can't store: a path becomes its string, and a set or generator becomes a sorted list."""
    return found.as_posix() if isinstance(found, Path) else sorted(found)


def as_json(found: object) -> Any:  # ruff: ignore[any-type]: whatever JSON a function's answer is
    """Round-trip an answer through JSON as a case writes it: tuples as lists, paths as strings, sets sorted."""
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

    def test_milestone_file_succeeds(self) -> None:
        """A milestone's stories or tasks are read when they fit their schema, are its own and have no open- file."""
        for case in CASES["milestone_file"]:
            with self.subTest(case["name"]):
                # Arrange
                name = case["file"]
                root = self.fresh({name: CASES["milestone_files"][name]} | case["files"])
                read = checks.stories_at if name == "stories.json" else checks.tasks_at

                # Act
                found = read(root / name, case["milestone"])

                # Assert
                self.assertEqual(found is not None, case["gives"])

    def test_merged_in_succeeds(self) -> None:
        """An item is merged when the pull.json in its subfolder of the folder says so, and its id has the letter."""
        for case in CASES["merged_in"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"])

                # Act
                found = checks.merged_in(root, case["items"], case["letter"])

                # Assert
                self.assertEqual(as_json(found), case["gives"])

    def test_system_folder_succeeds(self) -> None:
        """A complete design folder returns its system: it has the APIs, and the drawings when they're needed."""
        for case in CASES["system_folder"]["reads"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"system.json": CASES["system_folder_system"]} | case["files"])

                # Act
                found = checks.system_folder(root, drawings=case["drawings"])

                # Assert
                self.assertEqual(found, CASES["system_folder_system"])

    def test_system_folder_fails(self) -> None:
        """A design folder returns None if its system is incomplete, it lacks an API or drawing, or it has questions."""
        for case in CASES["system_folder"]["refuses"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"system.json": CASES["system_folder_system"]} | case["files"])

                # Act
                found = checks.system_folder(root, drawings=case["drawings"])

                # Assert
                self.assertIsNone(found)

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
        """open-form is broken unless the open questions file matches its schema and has just the reply's questions."""
        for case in CASES["open_form"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.open_form(case["asks"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_questions_rested_succeeds(self) -> None:
        """open-form is broken for each question in `rests` that the file of open questions doesn't have."""
        for case in CASES["questions_rested"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.questions_rested(case["rests"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_inputs_ready_succeeds(self) -> None:
        """A given input that can't be used as `## In` says is reported, unless the reply has a `Missing:` line."""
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
