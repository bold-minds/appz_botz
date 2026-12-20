#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@c4614bf940529e6230162685aae49189b918caa1#subdirectory=skill_check"]
# ///
"""Check staff-review's reply and its findings.json against the skill's `## Out` section."""

import importlib.util
import subprocess  # ruff: ignore[suspicious-subprocess-import]: the check runs git, with fixed commands
import sys
from functools import cached_property
from pathlib import Path
from typing import Any

import skill_check

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
SCHEMA = HERE / "findings.schema.json"

type Broken = list[tuple[str, object]]


def git(repo: str, *args: str) -> bytes | None:
    """Run git in the repo and return what it prints, or None if it fails."""
    command = ["git", "-C", repo, *args]
    done = subprocess.run(command, capture_output=True, check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: git is on the path, and no shell reads the arguments
    return done.stdout if done.returncode == 0 else None


def full_commit(repo: str, name: str) -> str | None:
    """Return the full id of a commit in the repo, or None if the repo doesn't have it."""
    found = git(repo, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}")
    return found.decode().strip() if found else None


class Given:
    """The inputs the check was given."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Keep the inputs."""
        self.inputs = inputs

    @cached_property
    def clone(self) -> str | None:
        """The repo input, if it's a clone."""
        repo = self.inputs.get("repo")
        return repo if repo and git(repo, "rev-parse", "--git-dir") is not None else None

    @cached_property
    def tasks(self) -> dict[str, Any] | None:
        """Read the milestone's tasks.json."""
        return checks.tasks_at(Path(self.inputs["tasks"])) if "tasks" in self.inputs else None

    def has_task(self) -> bool:
        """Return whether the task is one of the tasks, when the tasks can be read."""
        return self.tasks is None or any(each["id"] == self.inputs["task"] for each in self.tasks["tasks"])

    def has_stories(self) -> bool:
        """Return whether the stories can be read and are the same milestone's as the tasks."""
        milestone = self.tasks["milestone"] if self.tasks else None
        return checks.stories_at(Path(self.inputs["stories"]), milestone) is not None

    def has_commit(self, name: str) -> bool:
        """Return whether the clone has the commit an input gives, when there is a clone to look in."""
        return self.clone is None or full_commit(self.clone, self.inputs[name]) is not None

    def unready(self) -> list[str]:
        """List each input that was given but can't be used the way `## In` says."""
        right = {
            "repo": lambda: self.clone is not None,
            "base": lambda: self.has_commit("base"),
            "commit": lambda: self.has_commit("commit"),
            "stories": self.has_stories,
            "tasks": lambda: self.tasks is not None,
            "task": self.has_task,
            "system": lambda: checks.system_folder(Path(self.inputs["system"]), drawings=False) is not None,
            "out": lambda: Path(self.inputs["out"]).is_dir(),
        }
        return [name for name, ready in right.items() if name in self.inputs and not ready()]

    def said_missing(self, name: str, asks: list[str]) -> bool:
        """Return whether the reply says what is missing from an input, in the form `## Out` gives."""
        if name in {"base", "commit"} and self.clone:
            return f"Missing: {name}: {self.inputs[name]} in {self.inputs['repo']}" in asks
        return any(line.startswith(f"Missing: {name}:") for line in asks)


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Report a reply that isn't one of the forms in `## Out`."""
    if not output:
        right = bool(asks) and all(line.startswith("Missing:") for line in asks)
    else:
        right = len(output) == 1 and not asks and output[0].startswith("Wrote: ")
    return [] if right else [("reply-form", "reply")]


def open_file(output: list[str], inputs: dict[str, str]) -> Broken:
    """Report a file of open questions, which this skill never writes."""
    folder = checks.out_of(output, inputs)
    path = folder / "open-findings.json" if folder else None
    return [("open-form", path)] if path and path.exists() else []


def repeated(doc: dict[str, Any]) -> list[str]:
    """List each id that more than one finding has."""
    ids = [str(each.get("id")) for each in checks.listed(doc, "findings")]
    return sorted({one for one in ids if ids.count(one) > 1})


def has_place(repo: str, commit: str, finding: dict[str, Any]) -> bool:
    """Return whether the finding's file, and its line if it has one, are in the repo at the commit."""
    path, line = finding.get("file"), finding.get("line")
    if path is None:
        return True
    if "\0" in path:  # no file's path has a NUL in it, and git can't be given one
        return False
    held = git(repo, "cat-file", "blob", f"{commit}:{path}")
    return held is not None and (line is None or line <= len(held.splitlines()))


def places(doc: dict[str, Any], given: Given) -> Broken:
    """Report a commit that isn't the one given, and each finding whose place isn't there."""
    name = given.inputs.get("commit")
    commit = full_commit(given.clone, name) if given.clone and name else None
    if commit is None:
        return []
    found: Broken = [] if doc["commit"] == commit else [("places-there", "commit")]
    findings = doc["findings"]
    return found + [("places-there", each["id"]) for each in findings if not has_place(given.clone, commit, each)]


def contents(path: Path, given: Given) -> Broken:
    """Check what findings.json contains."""
    doc = checks.read(path)
    if not checks.fits(SCHEMA, doc):
        return [("findings-form", path)]
    return [("findings-form", one) for one in repeated(doc)] + places(doc, given)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it breaks."""
    found = reply_form(output, asks)
    if found:
        return found
    given = Given(inputs)
    found = [("inputs-ready", name) for name in given.unready() if not given.said_missing(name, asks)]
    found += open_file(output, inputs)
    if not output:
        return found
    path = Path(output[0].removeprefix("Wrote: "))
    elsewhere = "out" in inputs and Path(inputs["out"]).resolve() != path.parent.resolve()
    if path.name != "findings.json" or elsewhere or checks.read(path) is None:
        return [*found, ("files-there", path)]
    return found + contents(path, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
