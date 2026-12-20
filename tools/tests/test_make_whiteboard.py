# Copyright 2026 Bold Minds
"""Unit tests for tools/make_whiteboard.py. Each case in make_whiteboard_cases.json runs in a fresh folder.

The folder starts with the shared `files`, with the case's own files replacing them and any file the case sets to null
left out. A string is written as is, and anything else as JSON. main() runs there on `design words.json`, and the test
checks its exit code, what it printed, and every file in the folder afterwards, comparing whiteboard.json as JSON. The
whiteboard a case expects is the shared `whiteboard` with the case's own fields replacing it. An op given only as a
path stands for the op with that path in the shared `whiteboard`.
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools import make_whiteboard

CASES = json.loads(Path(__file__).with_name("make_whiteboard_cases.json").read_text(encoding="utf-8"))
OPS = {op["path"]: op for op in CASES["whiteboard"]["ops"]}
WHITEBOARD = "design/whiteboard.json"
PAGE = f"Page: {WHITEBOARD}\n"


def folder(files: dict[str, Any]) -> dict[str, Any]:
    """Return the files for a case's folder: the shared files, replaced by the case's own, minus any set to null."""
    return {name: held for name, held in (CASES["files"] | files).items() if held is not None}


def expected(whiteboard: dict[str, Any]) -> dict[str, Any]:
    """Return the whiteboard.json a case expects: the shared one with the case's fields, and path-only ops filled in."""
    made = CASES["whiteboard"] | whiteboard
    return made | {"ops": [OPS[op] if isinstance(op, str) else op for op in made["ops"]]}


def texts(files: dict[str, Any]) -> dict[str, str]:
    """Return each file's content as text: a string as is, anything else as JSON."""
    return {name: held if isinstance(held, str) else json.dumps(held, indent=2) for name, held in files.items()}


def put(root: Path, files: dict[str, Any]) -> None:
    """Write each file, creating its folders; a lone surrogate in a string is written as the byte it stands for."""
    for name, held in texts(files).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(held.encode(errors="surrogateescape"))


def there(root: Path) -> dict[str, Any]:
    """Read every file in the folder as text, except whiteboard.json, which is read as JSON."""
    files = {str(path.relative_to(root)): path for path in root.rglob("*") if path.is_file()}
    found: dict[str, Any] = {name: path.read_bytes().decode(errors="surrogateescape") for name, path in files.items()}
    return found | {name: json.loads(found[name]) for name in found if name == WHITEBOARD}


def held(files: dict[str, Any]) -> dict[str, Any]:
    """Return what there() would read from a folder containing these files."""
    return texts(files) | {name: files[name] for name in files if name == WHITEBOARD}


def run(root: Path) -> tuple[int, str]:
    """Run main() in the folder on its design and words, and return the exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.chdir(root), contextlib.redirect_stdout(printed):
        code = make_whiteboard.main(["design", "words.json"])
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """main() writes whiteboard.json and prints its path, or prints one line saying what's wrong and writes nothing."""

    maxDiff = None

    def fresh(self, files: dict[str, Any]) -> Path:
        """Make a fresh folder containing these files."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        put(root, files)
        return root

    def test_main_succeeds(self) -> None:
        """The screens appear in their groups, numbered straight through, and below the calls if there are any."""
        for name, case in CASES["made"].items():
            with self.subTest(name):
                # Arrange
                files = folder(case["files"])
                root = self.fresh(files)

                # Act
                result = run(root)

                # Assert
                after = files | {WHITEBOARD: expected(case["whiteboard"])}
                self.assertEqual((*result, there(root)), (0, PAGE, held(after)))

    def test_main_succeeds_twice(self) -> None:
        """A second run on the same files writes the same whiteboard.json over the first, and deletes nothing."""
        for name, case in CASES["made"].items():
            with self.subTest(name):
                # Arrange
                files = folder(case["files"])
                root = self.fresh(files)
                run(root)

                # Act
                result = run(root)

                # Assert
                after = files | {WHITEBOARD: expected(case["whiteboard"])}
                self.assertEqual((*result, there(root)), (0, PAGE, held(after)))

    def test_stamp_succeeds(self) -> None:
        """stamp() returns the same `made-from` that main() writes for the same files."""
        for name, case in CASES["made"].items():
            with self.subTest(name):
                # Arrange
                root = self.fresh(folder(case["files"]))

                # Act
                made_from = make_whiteboard.stamp(root / "design", root / "words.json")

                # Assert
                self.assertEqual(made_from, expected(case["whiteboard"])["made-from"])

    def test_main_succeeds_with_a_new_version(self) -> None:
        """Changes since the last whiteboard go into the elements with the same ids, and nothing else changes."""
        for name, case in CASES["changed"].items():
            with self.subTest(name):
                # Arrange
                files = folder(case["files"])
                root = self.fresh(files)
                run(root)
                put(root, case["since"])

                # Act
                result = run(root)

                # Assert
                after = files | case["since"] | {WHITEBOARD: expected(case["whiteboard"])}
                self.assertEqual((*result, there(root)), (0, PAGE, held(after)))

    def test_main_succeeds_again_after_a_new_version(self) -> None:
        """Run again before the owner sees the new version, it writes the same whiteboard, with the same deletes."""
        for name, case in CASES["changed"].items():
            with self.subTest(name):
                # Arrange
                files = folder(case["files"])
                root = self.fresh(files)
                run(root)
                put(root, case["since"])
                run(root)

                # Act
                result = run(root)

                # Assert
                after = files | case["since"] | {WHITEBOARD: expected(case["whiteboard"])}
                self.assertEqual((*result, there(root)), (0, PAGE, held(after)))

    def test_main_fails(self) -> None:
        """It prints one line saying what's wrong, and no file is written or changed."""
        for name, case in CASES["refused"].items():
            with self.subTest(name):
                # Arrange
                files = folder(case["files"])
                root = self.fresh(files)

                # Act
                result = run(root)

                # Assert
                self.assertEqual((*result, there(root)), (1, case["prints"], held(files)))


if __name__ == "__main__":
    unittest.main()
