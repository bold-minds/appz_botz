# Copyright 2026 Bold Minds
"""Unit tests for tools/checks.py, what the skills' checks share: each case of checks_cases.json.

`answers` are what a function gives for its arguments, compared as JSON. `reads` and `refuses` are what a reader gives
for a file `in` in a fresh folder: the file itself as JSON or text, or none. A file is written as it is when it is a
text, a lone surrogate standing for a byte that isn't UTF-8, and as JSON when it is anything else.
"""

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools import checks

CASES = json.loads(Path(__file__).with_name("checks_cases.json").read_text(encoding="utf-8"))


def put(root: Path, files: dict[str, Any]) -> None:
    """Write each file in the folder, and the folders it is in: a text as it is, none not at all, else as JSON."""
    for name, held in files.items():
        if held is None:
            continue
        text = held if isinstance(held, str) else json.dumps(held)
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(text.encode(errors="surrogateescape"))


def plain(found: object) -> Any:  # ruff: ignore[any-type]: a path, or what can be sorted
    """Give what JSON can't hold as it can: a path as its text, a set or a generator sorted."""
    return found.as_posix() if isinstance(found, Path) else sorted(found)


def as_json(found: object) -> Any:  # ruff: ignore[any-type]: whatever JSON a function's answer is
    """Give an answer as JSON gives it back: a tuple as the list a case writes, a path as its text, a set sorted."""
    return json.loads(json.dumps(found, default=plain))


def shown(found: list[tuple[str, object]], root: Path) -> list[list[str]]:
    """Give what a rule finds as a case writes it: each rule and where, with the folder as `<root>`."""
    return [[rule, str(where).replace(str(root), "<root>")] for rule, where in found]


class TestChecks(unittest.TestCase):
    """Each shared function gives what its cases say, and none or nothing found for what it can't read."""

    maxDiff = None

    def fresh(self, files: dict[str, Any]) -> Path:
        """Make a fresh folder that holds these files."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        put(root, files)
        return root

    def test_answers_succeed(self) -> None:
        """A function of no file gives what the case says for its arguments."""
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
        """A reader gives what the file holds: its JSON, or its text."""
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
        """A reader gives none for a file that isn't there, can't be read, or isn't what it reads."""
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
        """A design folder is ready with a board.json that lists screens, and no open-board.json beside it."""
        for case in CASES["design_ready"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"])

                # Act
                found = checks.design_ready(root)

                # Assert
                self.assertEqual(found, case["gives"])

    def test_system_folder_succeeds(self) -> None:
        """A technical design's folder gives its system when whole, with its APIs, and its drawings when needed."""
        for case in CASES["system_folder"]["reads"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"system.json": CASES["system_folder_system"]} | case["files"])

                # Act
                found = checks.system_folder(root, drawings=case["drawings"])

                # Assert
                self.assertEqual(found, CASES["system_folder_system"])

    def test_system_folder_fails(self) -> None:
        """A technical design's folder gives none when it isn't whole, lacks an API or a drawing, or asks something."""
        for case in CASES["system_folder"]["refuses"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"system.json": CASES["system_folder_system"]} | case["files"])

                # Act
                found = checks.system_folder(root, drawings=case["drawings"])

                # Assert
                self.assertIsNone(found)

    def test_fits_succeeds(self) -> None:
        """JSON fits a schema given by its file, or doesn't."""
        for case in CASES["fits"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh({"schema.json": CASES["schema"]})

                # Act
                found = checks.fits(root / "schema.json", case["held"])

                # Assert
                self.assertEqual(found, case["gives"])

    def test_open_form_succeeds(self) -> None:
        """The file of open questions holds exactly the reply's questions, in its form, or breaks open-form."""
        for case in CASES["open_form"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.open_form(case["asks"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_questions_rested_succeeds(self) -> None:
        """Every question a `rests` names is in the file of open questions, which may hold more, or breaks open-form."""
        for case in CASES["questions_rested"]:
            with self.subTest(case["name"]):
                # Arrange
                root = self.fresh(case["files"] | {"schema.json": CASES["schema"]})

                # Act
                found = checks.questions_rested(case["rests"], root / "open.json", root / "schema.json")

                # Assert
                self.assertEqual(shown(found, root), case["gives"])

    def test_inputs_ready_succeeds(self) -> None:
        """Each input given that can't be used as `## In` says is named, unless a `Missing:` line names it."""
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
        """A module of the plugin is loaded by its path, once."""
        # Arrange
        root = self.fresh({"shared.py": "VALUE = 3\n"})

        # Act
        found = (checks.load(root / "shared.py"), checks.load(root / "shared.py"))

        # Assert
        self.assertEqual((found[0].VALUE, found[0] is found[1]), (3, True))


if __name__ == "__main__":
    unittest.main()
