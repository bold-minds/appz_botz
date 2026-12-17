# Copyright 2026 Bold Minds
"""Unit tests for tools/make_whiteboard.py: each case of make_whiteboard_cases.json in a fresh folder.

A case's files are written in the folder: a text as it is, anything else as JSON. main() is run there on `design
words.json`, and it is held to its exit code, what it printed, and every file in the folder after, whiteboard.json as
its JSON.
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
WHITEBOARD = "design/whiteboard.json"
PAGE = f"Page: {WHITEBOARD}\n"


def texts(files: dict[str, Any]) -> dict[str, str]:
    """Give what each file holds: a text as it is, anything else as JSON."""
    return {name: held if isinstance(held, str) else json.dumps(held, indent=2) for name, held in files.items()}


def put(root: Path, files: dict[str, Any]) -> None:
    """Write each file, with the folders it is in; a lone surrogate in a text is the byte it stands for."""
    for name, held in texts(files).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(held.encode(errors="surrogateescape"))


def there(root: Path) -> dict[str, Any]:
    """Read every file in the folder: the text of each, but whiteboard.json's JSON."""
    files = {str(path.relative_to(root)): path for path in root.rglob("*") if path.is_file()}
    found: dict[str, Any] = {name: path.read_bytes().decode(errors="surrogateescape") for name, path in files.items()}
    return found | {name: json.loads(found[name]) for name in found if name == WHITEBOARD}


def held(files: dict[str, Any]) -> dict[str, Any]:
    """Give what there() reads from a folder that holds these files."""
    return texts(files) | {name: files[name] for name in files if name == WHITEBOARD}


def run(root: Path) -> tuple[int, str]:
    """Run main() in the folder on its design and words; gives the exit code and what it printed."""
    printed = io.StringIO()
    with contextlib.chdir(root), contextlib.redirect_stdout(printed):
        code = make_whiteboard.main(["design", "words.json"])
    return code, printed.getvalue()


class TestMain(unittest.TestCase):
    """main() writes whiteboard.json and prints its path, or prints one line that says what is wrong and writes none."""

    maxDiff = None

    def fresh(self, files: dict[str, Any]) -> Path:
        """Make a fresh folder that holds these files."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        put(root, files)
        return root

    def test_main_succeeds(self) -> None:
        """The whiteboard holds the screens, grouped and numbered through, under the calls when there are any."""
        for name, case in CASES["made"].items():
            with self.subTest(name):
                # Arrange
                root = self.fresh(case["files"])

                # Act
                result = run(root)

                # Assert
                self.assertEqual((*result, there(root)), (0, PAGE, held(case["files"] | {WHITEBOARD: case["made"]})))

    def test_main_succeeds_twice(self) -> None:
        """The same files give the same whiteboard.json again, over the one made from them before."""
        for name, case in CASES["made"].items():
            with self.subTest(name):
                # Arrange
                root = self.fresh(case["files"])
                run(root)

                # Act
                result = run(root)

                # Assert
                self.assertEqual((*result, there(root)), (0, PAGE, held(case["files"] | {WHITEBOARD: case["made"]})))

    def test_main_succeeds_with_a_new_version(self) -> None:
        """What changed since the last whiteboard is in the same elements, by the same ids; the rest stays as it was."""
        for name, case in CASES["changed"].items():
            with self.subTest(name):
                # Arrange
                root = self.fresh(case["files"])
                run(root)
                put(root, case["since"])

                # Act
                result = run(root)

                # Assert
                after = case["files"] | case["since"] | {WHITEBOARD: case["made"]}
                self.assertEqual((*result, there(root)), (0, PAGE, held(after)))

    def test_main_fails(self) -> None:
        """One line says what is wrong, and no file is written or changed."""
        for name, case in CASES["refused"].items():
            with self.subTest(name):
                # Arrange
                root = self.fresh(case["files"])

                # Act
                result = run(root)

                # Assert
                self.assertEqual((*result, there(root)), (1, case["prints"], held(case["files"])))


if __name__ == "__main__":
    unittest.main()
