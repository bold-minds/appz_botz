#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check write-requirements' reply and the files it writes against the skill's `## Out` section."""

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the plugin's shared check helpers, loaded by path
SHARED.loader.exec_module(checks)
REQUIREMENTS, OPEN = HERE / "requirements.schema.json", HERE / "open-requirements.schema.json"
STEP = "write-requirements"  # the step name that marks the owner's comments and answers about these requirements
LINE = re.compile(r"(Wrote|Nothing to change): (\S.*)")
CHANGED = re.compile(r'Changed: (W[0-9]+) "([^"]+)": (\S.*)')  # a comment or answer worked in, and what it changed


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Report the reply when it isn't exactly one of the three allowed forms."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        changed = all(CHANGED.fullmatch(line) for line in output[1:])
        changed = changed and (len(output) == 1 or output[0].startswith("Wrote: "))
        right = bool(LINE.fullmatch(output[0])) and changed and not missing
    return [] if right else [("reply-form", "reply")]


def changed_lines(output: list[str], held: list[dict[str, str]]) -> Broken:
    """Find a `Changed:` line whose id isn't a comment or answer on the requirements, or whose quote isn't in it."""
    notes = {each["id"]: each["words"] for each in held if checks.about(each, STEP)}
    found: Broken = []
    for line in output[1:]:
        match = CHANGED.fullmatch(line)  # broken() has already checked that every line after the first matches
        if match[2] not in notes.get(match[1], ""):
            found.append(("changed-lines", match[1]))
    return found


def noted(inputs: dict[str, str]) -> list[str]:
    """Return the ids in the `notes` input, which is the JSON that `words notes` prints, or none if it's not that."""
    try:
        held = json.loads(inputs.get("notes", "[]"))
    except ValueError:
        return []
    ok = isinstance(held, list) and all(isinstance(each, dict) and isinstance(each.get("id"), str) for each in held)
    return [each["id"] for each in held] if ok else []


def changes_said(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find each comment or answer in `notes` that a revision worked in, but that no `Changed:` line is about."""
    if not output[0].startswith("Wrote: "):
        return []
    said = {CHANGED.fullmatch(line)[1] for line in output[1:]}  # broken() has already checked that each line matches
    return [("changes-said", each) for each in noted(inputs) if each not in said]


def wrote_line(output: list[str], inputs: dict[str, str]) -> Broken:
    """Report the line when it points to a file other than requirements.json, or to one outside `out`."""
    path = Path(LINE.fullmatch(output[0])[2])  # broken() has already checked that the line matches LINE
    right = path.name == "requirements.json"
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == path.parent.resolve())
    return [] if right else [("wrote-line", output[0])]


def from_asked(out: Path, requirements: dict[str, Any]) -> Broken:
    """Find a `question` in a `from` that isn't in open-requirements.json."""
    named = [pair for each in requirements["requirements"] for pair in each["from"]]
    return checks.questions_rested(named, out / "open-requirements.json", OPEN)


def ids(requirements: dict[str, Any]) -> Broken:
    """Find an `id` that is used twice or is higher than `last_id`."""
    numbers = [each["id"] for each in requirements["requirements"]]
    found: Broken = [("ids", each) for each in sorted(set(numbers)) if numbers.count(each) > 1]
    found += [("ids", each) for each in numbers if int(each[1:]) > requirements["last_id"]]
    return found


def pairs_of(requirements: dict[str, Any]) -> list[tuple[str, dict[str, str]]]:
    """List each word-and-quote entry in a `from` or in `set_aside`, with the requirement id or `set_aside` it's in."""
    found = [(each["id"], pair) for each in requirements["requirements"] for pair in each["from"] if "word" in pair]
    return found + [("set_aside", pair) for pair in requirements["set_aside"]]


def screens_named(design: Path, requirements: dict[str, Any]) -> Broken:
    """Find board screens that no requirement lists, and listed screens not on the board. The design is ready."""
    drawn = {each["id"] for each in checks.read(design / "board.json")["screens"]}
    named = {name for each in requirements["requirements"] for name in each["screens"]}
    return [("screens-named", name) for name in sorted(drawn ^ named)]


def good_pairs(requirements: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a quote that is neither a want nor copied from a comment or answer on the requirements, or was replaced."""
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
    """Find a want in wants.json that isn't in any `from` or in `set_aside`."""
    held = {(each["word"], each["quote"]) for _, each in pairs_of(requirements)}
    return [("wants-covered", each["word"]) for each in wants["wants"] if (each["word"], each["quote"]) not in held]


def set_aside_apart(requirements: dict[str, Any]) -> Broken:
    """Find a requirement based on a want that's set aside, for how the app is built or for later."""
    aside = {(each["word"], each["quote"]) for each in requirements["set_aside"]}
    return [
        ("set-aside-apart", f"{where}: {each['word']}")
        for where, each in pairs_of(requirements)
        if where != "set_aside" and (each["word"], each["quote"]) in aside
    ]


def ruled_out(requirements: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a requirement whose `text` or `area` contains a term that wants.json rules out."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    found: Broken = []
    for each in requirements["requirements"]:
        shown = f"{each['text']} {each['area']}"
        found.extend(("no-ruled-out", f"{each['id']}: {term}") for term in terms if checks.holds(shown, term))
    return found


def listed(requirements: dict[str, Any], given: checks.Given) -> Broken:
    """Find what's wrong with the requirements, as far as the inputs given make it possible to tell."""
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
    found = ids(requirements) + from_asked(out, requirements) + set_aside_apart(requirements)
    found += listed(requirements, given)
    if "design" in given.inputs and checks.design_ready(Path(given.inputs["design"])):
        found += screens_named(Path(given.inputs["design"]), requirements)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it broke."""
    given = checks.Given(inputs, STEP)
    found = reply_form(output, asks) + checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-requirements.json", OPEN)
    if reply_form(output, []) or not LINE.fullmatch(output[0]):
        return found
    if given.words is not None:
        found += changed_lines(output, given.words)
    found += changes_said(output, inputs)
    return found + wrote_line(output, inputs) + written(out, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
