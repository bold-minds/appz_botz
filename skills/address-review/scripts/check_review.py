#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@c4614bf940529e6230162685aae49189b918caa1#subdirectory=skill_check"]
# ///
"""Check address-review's reply and its review.json against the skill's `## Out` section."""

import importlib.util
import re
import sys
from functools import cached_property
from pathlib import Path
from typing import Any

import jsonschema
import skill_check

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
SCHEMA = HERE / "review.schema.json"
FINDINGS = HERE.parent / "staff-review" / "findings.schema.json"

# the form of open-review.json
TEXT = {"type": "string", "pattern": r"\S"}
QUESTION = {
    "type": "object",
    "required": ["id", "question", "pick", "why"],
    "additionalProperties": False,
    "properties": dict.fromkeys(("id", "question", "pick", "why"), TEXT),
}
OPEN = {
    "type": "object",
    "required": ["title", "questions"],
    "additionalProperties": False,
    "properties": {
        "title": {"type": "string", "pattern": ": the review$"},
        "questions": {"type": "array", "items": QUESTION},
    },
}

# what a reply or an issue must not mention, because whoever reads GitHub doesn't have the plan beside them
SKILL_NAMES = {each.name for each in HERE.parent.iterdir() if each.is_dir()} | {"write-skill", "settle-question"}
HIDDEN = re.compile(
    r"\b[AFMTWX][0-9]+\b"  # an id
    rf"|\b(?:{'|'.join(sorted(SKILL_NAMES))})\b|\b(?:appz|skillz):[a-z]"  # a skill
    r"|(?<![\w.])(?:~|\.\.)/|(?<![\w/])/(?:home|Users|tmp|var|etc|opt|root|mnt)/|\b[A-Za-z]:\\"  # a path
    r"|\bm[0-9]+/"  # a milestone's folder
)

type Broken = list[tuple[str, object]]


class Given(checks.Given):
    """The inputs the check was given, read in."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Read what the base class reads, which here is the words and the technical design's folder."""
        super().__init__(inputs, "address-review")

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the technical design's folder: system.json, with an API for each service called over HTTP."""
        return checks.system_folder(path, drawings=False)

    @cached_property
    def tasks(self) -> dict[str, Any] | None:
        """Read the milestone's tasks.json."""
        return checks.tasks_at(Path(self.inputs["tasks"])) if "tasks" in self.inputs else None

    @cached_property
    def notes(self) -> list[dict[str, str]] | None:
        """Read the owner's comments."""
        return checks.entries(Path(self.inputs["notes"])) if "notes" in self.inputs else None

    def has_findings(self) -> bool:
        """Return whether the findings can be read and are in staff-review's form."""
        return checks.fits(FINDINGS, checks.read(Path(self.inputs["findings"])))

    def has_stories(self) -> bool:
        """Return whether the stories can be read and are the same milestone's as the tasks."""
        milestone = self.tasks["milestone"] if self.tasks else None
        return checks.stories_at(Path(self.inputs["stories"]), milestone) is not None

    def has_task(self) -> bool:
        """Return whether the task is one of the tasks, when the tasks can be read."""
        return self.tasks is None or any(each["id"] == self.inputs["task"] for each in self.tasks["tasks"])

    def absent(self) -> list[str]:
        """List each input that has to be given and wasn't. A hook gets no inputs, so none is absent there."""
        if not self.inputs:
            return []
        found = [] if {"findings", "notes"} & self.inputs.keys() else ["notes"]
        needs_stories = self.tasks is not None and self.tasks["milestone"] != "M0"
        return found + (["stories"] if needs_stories and "stories" not in self.inputs else [])

    def unready(self) -> list[str]:
        """List each input that is absent, or can't be used the way `## In` says."""
        right = {
            "findings": self.has_findings,
            "notes": lambda: self.notes is not None,
            "stories": self.has_stories,
            "tasks": lambda: self.tasks is not None,
            "task": self.has_task,
            "repo": lambda: Path(self.inputs["repo"], ".git").exists(),
            "out": lambda: Path(self.inputs["out"]).is_dir(),
        }
        found = [name for name, ready in right.items() if name in self.inputs and not ready()]
        return super().unready() + found + self.absent()


def reply_form(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Report a reply that isn't one of the forms in `## Out`."""
    missing = [line.startswith("Missing:") for line in asks]
    if not output:
        right = bool(asks) and all(missing)
    else:
        line = checks.LINE.fullmatch(output[0])
        right = len(output) == 1 and not any(missing) and bool(line) and line[1] != "Page"
        right = right and not (asks and inputs and "findings" not in inputs)
    return [] if right else [("reply-form", "reply")]


def open_form(asks: list[str], path: Path) -> Broken:
    """Report an open-review.json that doesn't match the reply's questions."""
    questions = [match.groups() for line in asks if (match := checks.QUESTION.fullmatch(line))]
    if not questions:
        return [("open-form", path)] if path.exists() else []
    held = checks.read(path)
    right = jsonschema.Draft202012Validator(OPEN).is_valid(held) and [
        (f"Q{number}", text, pick) for number, text, pick in questions
    ] == [(each["id"], each["question"], each["pick"]) for each in held["questions"]]
    return [] if right else [("open-form", path)]


def picks_a_way(item: dict[str, Any]) -> bool:
    """Return whether a call's pick is one of the ways its reply gives before it."""
    ways, _, pick = item["reply"].rpartition("Pick: ")
    return pick.removesuffix(".").lower() in ways.lower()


def ids_of(path: Path) -> list[str]:
    """List the ids of the findings in a findings.json."""
    return [str(each.get("id")) for each in checks.listed(checks.read(path), "findings")]


def all_sorted(items: list[dict[str, Any]], given: Given) -> Broken:
    """Report each finding or comment without exactly one item, and each item that is neither."""
    if "out" not in given.inputs:
        return []
    expected = set(ids_of(Path(given.inputs["out"]) / "findings.json"))
    if "findings" in given.inputs:
        expected |= set(ids_of(Path(given.inputs["findings"])))
    expected |= {each["id"] for each in given.notes or []}
    ids = [item["id"] for item in items]
    wrong = {one for one in expected | set(ids) if one not in expected or ids.count(one) != 1}
    return [("all-sorted", one) for one in sorted(wrong)]


def milestone_fixes(items: list[dict[str, Any]], inputs: dict[str, str]) -> Broken:
    """Report each fix to the code on a milestone's pull request."""
    if not inputs or "task" in inputs:
        return []
    return [("milestone-fixes", item["id"]) for item in items if item.get("starts") == "code"]


def exact_quotes(items: list[dict[str, Any]], given: Given) -> Broken:
    """Report each preference whose quote isn't in its comment's words."""
    said = {each["id"]: each["words"] for each in [*(given.notes or []), *(given.words or [])]}
    if not said:
        return []
    return [
        ("exact-quote", item["id"])
        for item in items
        if "preference" in item and item["preference"]["quote"] not in said.get(item["id"], "")
    ]


def plain_replies(items: list[dict[str, Any]]) -> Broken:
    """Report each reply or issue that mentions something a reader on GitHub can't follow."""
    read = [(item["id"], [item.get("reply", ""), *item.get("issue", {}).values()]) for item in items]
    return [("plain-replies", one) for one, texts in read if any(HIDDEN.search(text) for text in texts)]


def contents(path: Path, given: Given) -> Broken:
    """Check what review.json contains."""
    doc = checks.read(path)
    if not checks.fits(SCHEMA, doc):
        return [("review-form", path)]
    items = doc["items"]
    found: Broken = [("review-form", item["id"]) for item in items if item["kind"] == "call" and not picks_a_way(item)]
    found += all_sorted(items, given) + milestone_fixes(items, given.inputs)
    return found + exact_quotes(items, given) + plain_replies(items)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it breaks."""
    found = reply_form(output, asks, inputs)
    if found:
        return found
    given = Given(inputs)
    found = checks.inputs_ready(asks, given)
    folder = checks.out_of(output, inputs)
    found += open_form(asks, folder / "open-review.json") if folder and output else []
    path = checks.written_by(output)
    if path is None:
        return found
    elsewhere = "out" in inputs and Path(inputs["out"]).resolve() != path.parent.resolve()
    if path.name != "review.json" or elsewhere or checks.read(path) is None:
        return [*found, ("files-there", path)]
    return found + contents(path, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
