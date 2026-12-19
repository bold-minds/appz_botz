# Copyright 2026 Bold Minds
"""Unit tests for `check_milestones.py --approved`, which says whether the owner's approval of the plan still stands.

Each case starts from the plan the owner approved as W2 and the technical design, then changes what it needs. `words`
is replaced by what it would print, because these tests are about what the check does with that line.
"""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import subprocess  # ruff: ignore[suspicious-subprocess-import]: only for the result that stands in for `words`
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_milestones.py"
SPEC = importlib.util.spec_from_file_location("check_milestones", SCRIPT)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

CHANGED = "Not approved: changed since W2: plan/milestones.json"
WORDS = [
    {"id": "W1", "kind": "said", "step": "", "words": "A list of today's chores"},
    {"id": "W2", "kind": "approval", "step": "plan-milestones", "words": "Looks good"},
]
SYSTEM = {
    "app": "Chores",
    "boxes": [
        {"name": "Chores program", "kind": "service", "parts": [{"name": "Chore list"}, {"name": "People"}]},
        {"name": "Phone", "kind": "outside"},
    ],
    "arrows": [{"id": "1", "from": "Phone", "to": "Chores program", "from_parts": [], "to_parts": ["Chore list"]}],
}
PLAN = {
    "app": "Chores",
    "milestones": [
        {
            "id": "M1",
            "name": "Today's chores",
            "after": "Everyone can see today's chores",
            "why_here": "The list is what the app is for",
            "requirements": ["A1", "A2"],
            "flows": [{"name": "add-and-finish", "what": "Someone adds a chore and marks it done"}],
            "adds": ["Phone", "Chores program", "Chore list"],
            "arrows": ["1"],
        },
        {
            "id": "M2",
            "name": "Who does it",
            "after": "Each chore says who does it",
            "why_here": "It needs the list first",
            "requirements": ["A3"],
            "flows": [{"name": "give-a-chore", "what": "Someone gives a chore to Sam"}],
            "adds": ["People"],
            "arrows": [],
        },
    ],
    "waiting": {"requirements": [], "parts": [], "arrows": []},
}


def renamed(plan: dict[str, Any]) -> dict[str, Any]:
    """Return the approved plan as it was before the technical design renamed `Chore box` to `Chore list`."""
    plan["milestones"][0]["adds"][2] = "Chore box"
    return plan


def answered(plan: dict[str, Any]) -> dict[str, Any]:
    """Return the plan after the owner's answer W3 on the technical design put A2 off, as its `settled` says."""
    plan["milestones"][0]["requirements"] = ["A1"]
    plan["waiting"]["requirements"] = [{"id": "A2", "why": "The owner put it off on the technical design"}]
    plan["settled"] = [{"word": "W3", "changes": ["M1", "waiting"]}]
    return plan


def unexplained(plan: dict[str, Any]) -> dict[str, Any]:
    """Return the plan with A2 put off, and no answer that says why."""
    plan["milestones"][0]["requirements"] = ["A1"]
    plan["waiting"]["requirements"] = [{"id": "A2", "why": "Later"}]
    return plan


def moved(plan: dict[str, Any]) -> dict[str, Any]:
    """Return the plan with People built in the first milestone instead of the second."""
    plan["milestones"][0]["adds"].append("People")
    plan["milestones"][1]["adds"] = []
    return plan


def unchanged(plan: dict[str, Any]) -> dict[str, Any]:
    """Return the plan as it is."""
    return plan


ANSWER = {"id": "W3", "kind": "answer", "step": "design-system", "words": "Agree"}
EARLY = {"id": "W0", "kind": "answer", "step": "design-system", "words": "Agree"}
CARRIED = "Approved: W2, carried over\n"
SUCCEEDS = [
    {
        "name": "the plan as the owner approved it",
        "said": ("Approved: W2", 0),
        "then": unchanged,
        "now": unchanged,
        "gives": "Approved: W2\n",
    },
    {
        "name": "a part renamed to the technical design's name",
        "said": (CHANGED, 1),
        "then": renamed,
        "now": unchanged,
        "gives": CARRIED,
    },
    {
        "name": "a requirement put off by a later answer on the technical design",
        "said": (CHANGED, 1),
        "then": unchanged,
        "now": answered,
        "words": [*WORDS, ANSWER],
        "gives": CARRIED,
    },
]
FAILS = [
    {"name": "never approved", "said": ("Not approved: never", 1), "then": unchanged, "now": unchanged},
    {"name": "a requirement put off with no answer", "said": (CHANGED, 1), "then": unchanged, "now": unexplained},
    {"name": "a part moved to another milestone", "said": (CHANGED, 1), "then": unchanged, "now": moved},
    {
        "name": "an answer on the technical design from before the approval",
        "said": (CHANGED, 1),
        "then": unchanged,
        "now": answered,
        "words": [EARLY, *WORDS],
    },
    {
        "name": "a kept copy that isn't the approved version",
        "said": (CHANGED, 1),
        "then": unchanged,
        "now": unchanged,
        "copy": "{}",
    },
    {
        "name": "an owner's words file whose entries can't be read",
        "said": (CHANGED, 1),
        "then": renamed,
        "now": unchanged,
        "words": [{"id": "W2"}],
    },
    {"name": "no kept copy", "said": (CHANGED, 1), "then": unchanged, "now": unchanged, "copy": None},
]


class TestApproved(unittest.TestCase):
    """The approval stands when `words` says so, or when a change only takes the design's new names and answers."""

    maxDiff = None

    def folder(self, case: dict[str, Any]) -> Path:
        """Write the case's words, kept copy, plan and technical design into a fresh folder, and return the folder."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        then = json.dumps(case["then"](copy.deepcopy(PLAN)))
        (root / "plan").mkdir()
        (root / "system").mkdir()
        (root / "words.json").write_text(json.dumps(case.get("words", WORDS)), encoding="utf-8")
        (root / "words.json.versions").mkdir()
        hashes = {"plan/milestones.json": hashlib.sha256(then.encode()).hexdigest()}
        (root / "words.json.versions" / "W2.json").write_text(json.dumps(hashes), encoding="utf-8")
        kept = case.get("copy", then)
        if kept is not None:
            (root / "plan" / "approved-milestones.json").write_text(kept, encoding="utf-8")
        now = json.dumps(case["now"](copy.deepcopy(PLAN)))
        (root / "plan" / "milestones.json").write_text(now, encoding="utf-8")
        (root / "system" / "system.json").write_text(json.dumps(SYSTEM), encoding="utf-8")
        return root

    @staticmethod
    def run_on(case: dict[str, Any], root: Path) -> tuple[tuple[str, int], str]:
        """Run the check with `--approved` on the folder, with `words` printing what the case says it prints."""
        line, code = case["said"]
        ran = subprocess.CompletedProcess([], code, stdout=f"{line}\n", stderr="")
        printed = io.StringIO()
        argv = ["--approved", str(root / "words.json"), str(root / "plan" / "milestones.json"), str(root / "system")]
        with (
            mock.patch.object(check.shutil, "which", return_value="/usr/bin/words"),
            mock.patch.object(check.subprocess, "run", return_value=ran),
            contextlib.redirect_stdout(printed),
        ):
            found = check.main(argv)
        return (printed.getvalue(), found), line

    def test_approved_succeeds(self) -> None:
        """The approval stands for the plan as approved, and carries over a rename or a later answer it applies."""
        for case in SUCCEEDS:
            with self.subTest(case["name"]):
                # Arrange
                root = self.folder(case)

                # Act
                found, _ = self.run_on(case, root)

                # Assert
                self.assertEqual(found, (case["gives"], 0))

    def test_approved_fails(self) -> None:
        """Any other change, or a copy that can't be trusted, leaves what `words` said as it is."""
        for case in FAILS:
            with self.subTest(case["name"]):
                # Arrange
                root = self.folder(case)

                # Act
                found, line = self.run_on(case, root)

                # Assert
                self.assertEqual(found, (f"{line}\n", 1))

    def test_approved_without_words_fails(self) -> None:
        """Without the `words` command, nothing can say the plan is approved."""
        # Arrange
        root = self.folder(SUCCEEDS[0])
        printed = io.StringIO()
        argv = ["--approved", str(root / "words.json"), str(root / "plan" / "milestones.json"), str(root / "system")]

        # Act
        with mock.patch.object(check.shutil, "which", return_value=None), contextlib.redirect_stdout(printed):
            found = check.main(argv)

        # Assert
        self.assertEqual((printed.getvalue(), found), ("Not approved: the words command isn't installed\n", 1))

    def test_approved_with_missing_arguments_fails(self) -> None:
        """`--approved` needs the words, the plan and the technical design's folder."""
        # Arrange
        printed = io.StringIO()

        # Act
        with contextlib.redirect_stdout(printed):
            found = check.main(["--approved", "words.json"])

        # Assert
        usage = "give --approved, then words.json, milestones.json and the technical design's folder\n"
        self.assertEqual((printed.getvalue(), found), (usage, 1))


if __name__ == "__main__":
    unittest.main()
