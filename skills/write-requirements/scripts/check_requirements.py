#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of write-requirements and the files it writes, as the skill's `## Out` says it."""

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # what the plugin's checks share, loaded by its path in the plugin
SHARED.loader.exec_module(checks)
REQUIREMENTS, OPEN = HERE / "requirements.schema.json", HERE / "open-requirements.schema.json"
STEP = "write-requirements"  # the step whose comments and answers are about these requirements
LINE = re.compile(r"(Wrote|Nothing to change): (\S.*)")


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the three replies this is."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        right = len(output) == 1 and bool(LINE.fullmatch(output[0])) and not missing
    return [] if right else [("reply-form", "reply")]


def wrote_line(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find a line that names a file other than requirements.json, or one outside `out`."""
    path = Path(LINE.fullmatch(output[0])[2])  # broken() holds the line to LINE before it asks
    right = path.name == "requirements.json"
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == path.parent.resolve())
    return [] if right else [("wrote-line", output[0])]


def from_asked(out: Path, requirements: dict[str, Any]) -> Broken:
    """Find a `question` in a `from` that open-requirements.json doesn't hold."""
    named = [pair for each in requirements["requirements"] for pair in each["from"]]
    return checks.questions_rested(named, out / "open-requirements.json", OPEN)


def ids(requirements: dict[str, Any]) -> Broken:
    """Find an `id` that is there twice, or above `last_id`."""
    numbers = [each["id"] for each in requirements["requirements"]]
    found: Broken = [("ids", each) for each in sorted(set(numbers)) if numbers.count(each) > 1]
    found += [("ids", each) for each in numbers if int(each[1:]) > requirements["last_id"]]
    return found


def pairs_of(requirements: dict[str, Any]) -> list[tuple[str, dict[str, str]]]:
    """List each pair of a `from` or of `set_aside`, with where it stands."""
    found = [(each["id"], pair) for each in requirements["requirements"] for pair in each["from"] if "word" in pair]
    return found + [("set_aside", pair) for pair in requirements["set_aside"]]


def screens_named(design: Path, requirements: dict[str, Any]) -> Broken:
    """Find a screen of board.json no requirement names, and a name that is no screen; the design is ready."""
    drawn = {each["id"] for each in checks.read(design / "board.json")["screens"]}
    named = {name for each in requirements["requirements"] for name in each["screens"]}
    return [("screens-named", name) for name in sorted(drawn ^ named)]


def good_pairs(requirements: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a pair that is no want and quotes no comment or answer on the requirements, or that is replaced."""
    stands = {(each["word"], each["quote"]) for each in wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in wants["replaced"]}
    comments = {each["id"]: each["words"] for each in held if checks.about(each, STEP)}
    found: Broken = []
    for where, each in pairs_of(requirements):
        pair = (each["word"], each["quote"])
        backed = pair in stands or (bool(each["quote"].strip()) and each["quote"] in comments.get(each["word"], ""))
        if not backed or pair in replaced:
            found.append(("pairs-good", f"{where}: {each['word']}"))
    return found


def wants_covered(requirements: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a want of wants.json that no `from` and no `set_aside` holds."""
    held = {(each["word"], each["quote"]) for _, each in pairs_of(requirements)}
    return [("wants-covered", each["word"]) for each in wants["wants"] if (each["word"], each["quote"]) not in held]


def ruled_out(requirements: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a requirement whose `text` or `area` holds a term that wants.json rules out."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    found: Broken = []
    for each in requirements["requirements"]:
        shown = f"{each['text']} {each['area']}"
        found.extend(("no-ruled-out", f"{each['id']}: {term}") for term in terms if checks.holds(shown, term))
    return found


def listed(requirements: dict[str, Any], given: checks.Given) -> Broken:
    """Find what is wrong with the requirements, as far as the inputs given let it be seen."""
    found: Broken = []
    if given.words is not None and given.wants is not None:
        found += good_pairs(requirements, given.words, given.wants)
    if given.wants is not None:
        found += wants_covered(requirements, given.wants) + ruled_out(requirements, given.wants)
    return found


def written(out: Path, given: checks.Given) -> Broken:
    """Find what is wrong with requirements.json."""
    path = out / "requirements.json"
    requirements = checks.read(path)
    if requirements is None:
        return [("files-there", path)]
    if not checks.fits(REQUIREMENTS, requirements):
        return [("requirements-form", path)]
    found = ids(requirements) + from_asked(out, requirements) + listed(requirements, given)
    if "design" in given.inputs and checks.design_ready(Path(given.inputs["design"])):
        found += screens_named(Path(given.inputs["design"]), requirements)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    given = checks.Given(inputs, STEP)
    found = reply_form(output, asks) + checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-requirements.json", OPEN)
    if len(output) != 1 or not LINE.fullmatch(output[0]):
        return found
    return found + wrote_line(output, inputs) + written(out, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
