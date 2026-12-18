#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check plan-milestones' reply and the files it writes against the skill's `## Out` section."""

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
PLAN, OPEN = HERE / "milestones.schema.json", HERE / "open-milestones.schema.json"
STEP = "plan-milestones"  # comments and answers about the plan are filed under this step
LINE = checks.LINE
listed = checks.listed
NUMBER = re.compile(r"M([0-9]+)")


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Report the reply if it isn't exactly one of the three allowed forms."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        kinds = [match[1] for line in output if (match := LINE.fullmatch(line))]
        right = (
            len(kinds) == len(output) and kinds in (["Wrote", "Page"], ["Nothing to change", "Page"]) and not missing
        )
    return [] if right else [("reply-form", "reply")]


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Report a plan that isn't `milestones.json` in `out`, and a page that isn't `milestones.html` next to it."""
    plan, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form makes both match LINE
    found: Broken = []
    if plan.name != "milestones.json":
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != plan.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != plan.parent / "milestones.html":
        found.append(("wrote-lines", output[-1]))
    return found


def rule_requirements(system: dict[str, Any]) -> set[str]:
    """Return the ids of the requirements some part of the design decides, through its rules or the data it keeps."""
    parts = [part for box in listed(system, "boxes") for part in listed(box, "parts")]
    kept = listed(system, "kept")
    named = [each for part in parts for rule in listed(part, "rules") for each in rule.get("requirements", [])]
    return {*named, *(each for one in kept for each in one.get("requirements", []))}


class Given(checks.Given):
    """The inputs the check was given, read in. `system` is the design's folder, and each requirement needs a home."""

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the folder's system.json, or return None if the design isn't complete.

        Complete means it has no open questions, an API for every service called over HTTP, and all its drawings.
        """
        held = checks.system_of(path / "system.json")
        if held is None or any(path.glob("open-*.json")):
            return None
        services = [checks.slug(box["name"]) for box in listed(held, "boxes") if box.get("kind") == "service"]
        needed = [path / f"api-{name}.json" for name in checks.called_over_http(held)]
        needed += [path / "level-1.svg", *(path / f"level-2-{name}.svg" for name in services)]
        return held if all(each.is_file() for each in needed) else None

    def unready(self) -> list[str]:
        """List each given input that can't be used as `## In` says, plus the design when a requirement has no home."""
        found = super().unready()
        return [*found, "system"] if "system" not in found and self.homeless() else found

    def homeless(self) -> bool:
        """Return True when some requirement has no part of the design that decides it."""
        if self.requirements is None or self.system is None:
            return False
        return any(each["id"] not in rule_requirements(self.system) for each in self.requirements["requirements"])


def merged_in(out: Path, doc: dict[str, Any]) -> set[str]:
    """Return the ids of the merged milestones: those whose `m<N>/pull.json`, beside the plan folder, says `merged`."""
    found = set()
    for each in listed(doc, "milestones"):
        number = NUMBER.fullmatch(str(each.get("id")))
        pulled = checks.read(out.parent / f"m{number[1]}" / "pull.json") if number else None
        if "merged" in checks.strings(pulled):
            found.add(each["id"])
    return found


class Cut:
    """A plan's milestones, indexed for the rules: which milestones add each requirement, box, part and arrow."""

    def __init__(self, doc: dict[str, Any], merged: set[str]) -> None:
        """Index what each milestone adds and what is waiting."""
        self.doc = doc
        self.merged = merged
        self.list = listed(doc, "milestones")
        self.waiting = doc["waiting"]
        self.at: dict[str, list[int]] = {}  # a box or part name, mapped to the positions of the milestones that add it
        self.arrow_at: dict[str, list[int]] = {}
        self.req_at: dict[str, list[int]] = {}
        for place, each in enumerate(self.list):
            for name in each["adds"]:
                self.at.setdefault(name, []).append(place)
            for name in each["arrows"]:
                self.arrow_at.setdefault(name, []).append(place)
            for name in each["requirements"]:
                self.req_at.setdefault(name, []).append(place)
        self.waits = {each["name"] for each in self.waiting["parts"]}
        self.arrows_wait = {each["id"] for each in self.waiting["arrows"]}
        self.reqs_wait = {each["id"] for each in self.waiting["requirements"]}

    def kept(self, places: list[int]) -> bool:
        """Return True when every milestone at these positions is merged, or there are no positions."""
        return all(self.list[place]["id"] in self.merged for place in places)


def ids_in_order(doc: dict[str, Any]) -> Broken:
    """Report milestone ids that don't run M1, M2, … (after M0 if there is one), and any flow name used twice."""
    ids = [each["id"] for each in listed(doc, "milestones")]
    start = 1 if ids[:1] == ["M0"] else 0
    found: Broken = [("ids-in-order", name) for place, name in enumerate(ids[start:], 1) if name != f"M{place}"]
    flows = [flow["name"] for each in listed(doc, "milestones") for flow in listed(each, "flows")]
    return found + [("ids-in-order", name) for name in sorted({name for name in flows if flows.count(name) > 1})]


def start_milestone(doc: dict[str, Any], system: dict[str, Any]) -> Broken:
    """Report M0 if it exists with no `start`, is missing when there is one, or adds more or less than `start` lists."""
    start = system.get("start")
    start = start if isinstance(start, dict) else {}
    zero = [each for each in listed(doc, "milestones") if each["id"] == "M0"]
    if bool(start) != bool(zero):
        return [("start-milestone", "M0")]
    if not zero:
        return []
    named = {checks.slug(str(name)) for name in [*start.get("programs", []), start.get("site", "")] if name}
    services = {box["name"] for box in listed(system, "boxes") if checks.slug(str(box.get("name", ""))) in named}
    return [] if set(zero[0]["adds"]) == services and not zero[0]["arrows"] else [("start-milestone", "M0")]


def requirements_placed(cut: Cut, requirements: dict[str, Any]) -> Broken:
    """Report a requirement that isn't in exactly one milestone or waiting, and any id used that isn't a requirement."""
    ids = {each["id"] for each in requirements["requirements"]}
    held = [name for each in cut.list for name in each["requirements"]] + sorted(cut.reqs_wait)
    found: Broken = [("requirements-placed", name) for name in sorted(ids) if held.count(name) != 1]
    for name in sorted(set(held) - ids):
        if not cut.kept(cut.req_at.get(name, [])) or name in cut.reqs_wait:
            found.append(("requirements-placed", name))
    return found


def design_names(system: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Return the names of the design's boxes and parts, and the ids of its arrows."""
    boxes = listed(system, "boxes")
    names = {str(each.get("name")) for each in boxes}
    names |= {str(part.get("name")) for box in boxes for part in listed(box, "parts")}
    ids = {str(each.get("id")) for each in listed(system, "arrows")}
    return names, ids | {str(each.get("id")) for box in boxes for each in listed(box, "arrows")}


def design_placed(cut: Cut, system: dict[str, Any]) -> Broken:
    """Report a box, part or arrow that isn't added exactly once or waiting, and any name the design doesn't have."""
    names, ids = design_names(system)
    heard = [name for each in cut.list for name in each["adds"]] + sorted(cut.waits)
    arrows = [name for each in cut.list for name in each["arrows"]] + sorted(cut.arrows_wait)
    found: Broken = [("design-placed", name) for name in sorted(names) if heard.count(name) != 1]
    found += [("design-placed", name) for name in sorted(ids) if arrows.count(name) != 1]
    found += [
        ("design-placed", name)
        for name in sorted(set(heard) - names)
        if not cut.kept(cut.at.get(name, [])) or name in cut.waits
    ]
    return found + [
        ("design-placed", name)
        for name in sorted(set(arrows) - ids)
        if not cut.kept(cut.arrow_at.get(name, [])) or name in cut.arrows_wait
    ]


def first(places: list[int] | None) -> int | None:
    """Return the earliest position, or None when there isn't one."""
    return min(places) if places else None


def late(cut: Cut, thing: str, places: list[int] | None, ends: list[str]) -> Broken:
    """Report a thing that's built before something it needs, or while that need is still waiting."""
    here = first(places)
    if here is None or cut.kept(places or []):
        return []
    return [("built-before-used", thing) for end in ends if first(cut.at.get(end)) is None or first(cut.at[end]) > here]


def sent_by(cut: Cut, arrow: dict[str, Any], here: int) -> Broken:
    """Report a connection between boxes built before any of the parts at one end that send or receive it."""
    found: Broken = []
    for end, parts in ((arrow.get("from"), arrow.get("from_parts")), (arrow.get("to"), arrow.get("to_parts"))):
        places = [place for part in parts or [] for place in cut.at.get(part, [])]
        if parts and not any(place <= here for place in places) and end in cut.at:
            found.append(("built-before-used", f"{arrow.get('id')}: {end}"))
    return found


def ends_of(arrow: dict[str, Any]) -> list[str]:
    """Return the names of the two things a connection joins."""
    return [str(arrow.get("from")), str(arrow.get("to"))]


def decided_late(cut: Cut, part: dict[str, Any]) -> Broken:
    """Report a requirement placed before the part that decides it is built, or while that part is waiting."""
    name = str(part.get("name"))
    places = cut.at.get(name)
    found: Broken = []
    for rule in listed(part, "rules"):
        for each in rule.get("requirements", []):
            needed = first(cut.req_at.get(each))
            if needed is None or cut.kept(cut.req_at[each]) or (places and cut.kept(places)):
                continue
            if first(places) is None or first(places) > needed:
                found.append(("built-before-used", f"{name}: {each}"))
    return found


def built_before_used(cut: Cut, system: dict[str, Any]) -> Broken:
    """Report anything used before the milestone that builds it.

    A part needs its service, a connection needs both things it connects and the part that sends or receives it, and a
    requirement needs the part that decides it.
    """
    found: Broken = []
    services = [box for box in listed(system, "boxes") if box.get("kind") == "service"]
    for box in services:
        for part in listed(box, "parts"):
            found += late(cut, str(part.get("name")), cut.at.get(str(part.get("name"))), [str(box.get("name"))])
        for arrow in listed(box, "arrows"):
            found += late(cut, str(arrow.get("id")), cut.arrow_at.get(str(arrow.get("id"))), ends_of(arrow))
    for arrow in listed(system, "arrows"):
        places = cut.arrow_at.get(str(arrow.get("id")))
        found += late(cut, str(arrow.get("id")), places, ends_of(arrow))
        if first(places) is not None and not cut.kept(places or []):
            found += sent_by(cut, arrow, first(places) or 0)
    for box in listed(system, "boxes"):
        for part in listed(box, "parts"):
            found += decided_late(cut, part)
    return found


def no_ruled_out(texts: list[str], wants: dict[str, Any]) -> Broken:
    """Report each term that `wants` rules out and that appears in the texts."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def page_fresh(out: Path, inputs: dict[str, str]) -> Broken:
    """Report any file the page is built from that's newer than it: the plan, and the requirements and design if given.

    open-milestones.json isn't one of them, because the page doesn't show the questions.
    """
    page = out / "milestones.html"
    if not page.is_file():
        return []
    sources = [out / "milestones.json"]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    if "system" in inputs:
        folder = Path(inputs["system"])
        sources += [folder / "system.json", *folder.glob("level-*.svg")]
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def against_files(cut: Cut, given: Given) -> Broken:
    """Check a plan that matches its schema against whichever inputs were given, and report what's wrong."""
    found: Broken = []
    if given.requirements is not None:
        found += requirements_placed(cut, given.requirements)
    if given.system is not None:
        found += start_milestone(cut.doc, given.system) + design_placed(cut, given.system)
        found += built_before_used(cut, given.system)
    return found


def written(output: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Report what's wrong with the files the reply mentions."""
    plan = checks.written_by(output)
    if plan is None:
        return []
    doc = checks.read(plan)
    page = checks.text_of(plan.parent / "milestones.html")
    found: Broken = [] if doc is not None else [("files-there", plan)]
    found += [] if page is not None else [("files-there", plan.parent / "milestones.html")]
    found += page_fresh(plan.parent, inputs)
    if doc is None or not checks.fits(PLAN, doc):
        return found + ([("milestones-form", plan)] if doc is not None else [])
    cut = Cut(doc, merged_in(plan.parent, doc))
    found += ids_in_order(doc) + against_files(cut, given)
    if given.wants is not None:
        found += no_ruled_out(list(checks.strings(doc)), given.wants)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Return each rule the reply breaks, as its id and where it breaks."""
    found = reply_form(output, asks)
    given = Given(inputs, STEP)
    found += checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-milestones.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    return found + wrote_lines(output, inputs) + written(output, inputs, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
