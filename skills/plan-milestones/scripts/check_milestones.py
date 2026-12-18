#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of plan-milestones and the files it writes, as the skill's `## Out` says it."""

import html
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
PLAN, OPEN = HERE / "milestones.schema.json", HERE / "open-milestones.schema.json"
STEP = "plan-milestones"  # the step whose comments and answers are about the plan
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")
NUMBER = re.compile(r"M([0-9]+)")
TITLE = re.compile(r"<title>(.*?)</title>", re.DOTALL)
LEDE = re.compile(r'<p class="lede">(.*?)</p>', re.DOTALL)
META = re.compile(r"(\d+) milestones? · (\d+) requirements? placed(?: · (\d+) not yet)?")


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the three replies this is."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        kinds = [match[1] for line in output if (match := LINE.fullmatch(line))]
        right = (
            len(kinds) == len(output) and kinds in (["Wrote", "Page"], ["Nothing to change", "Page"]) and not missing
        )
    return [] if right else [("reply-form", "reply")]


def written_by(output: list[str]) -> Path | None:
    """Give the plan the reply's first line names, none when the reply names none."""
    match = LINE.fullmatch(output[0]) if output else None
    return Path(match[2]) if match and match[1] != "Page" else None


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Give the folder the reply's first line names, or `out` when it has none."""
    path = written_by(output)
    if path:
        return path.parent
    return Path(inputs["out"]) if "out" in inputs else None


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find a plan that isn't `milestones.json` in `out`, and a page that isn't `milestones.html` beside it."""
    plan, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form holds both to LINE
    found: Broken = []
    if plan.name != "milestones.json":
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != plan.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != plan.parent / "milestones.html":
        found.append(("wrote-lines", output[-1]))
    return found


def listed(held: Any, key: str) -> list[dict[str, Any]]:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Give a list of objects a JSON object holds under a key; empty when it holds anything else."""
    each = held.get(key) if isinstance(held, dict) else None
    return [one for one in each if isinstance(one, dict)] if isinstance(each, list) else []


def system_of(folder: Path) -> dict[str, Any] | None:
    """Read the technical design's system.json; none unless it is whole, with no open question and every API there."""
    held = checks.read(folder / "system.json")
    ok = isinstance(held, dict) and all(
        isinstance(held.get(key), list) and all(isinstance(one, dict) for one in held[key])
        for key in ("boxes", "arrows")
    )
    if not ok or any(folder.glob("open-*.json")):
        return None
    apis = (folder / f"api-{name}.json" for name in checks.called_over_http(held))
    return held if all(api.is_file() for api in apis) else None


def rule_requirements(system: dict[str, Any]) -> set[str]:
    """Give the ids of the requirements the parts of the design decide, by their rules or what they keep."""
    parts = [part for box in listed(system, "boxes") for part in listed(box, "parts")]
    kept = listed(system, "kept")
    named = [each for part in parts for rule in listed(part, "rules") for each in rule.get("requirements", [])]
    return {
        each for each in named + [id_ for one in kept for id_ in one.get("requirements", [])] if isinstance(each, str)
    }


class Given:
    """The inputs the check was given, read: each is none when it wasn't given or can't be used as `## In` says."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Read each input given."""
        self.inputs = inputs
        self.words = checks.entries(Path(inputs["words"])) if "words" in inputs else None
        self.wants = checks.wants_of(Path(inputs["wants"])) if "wants" in inputs else None
        self.sorting = checks.sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
        self.requirements = (
            checks.requirements_ready(Path(inputs["requirements"])) if "requirements" in inputs else None
        )
        self.system = system_of(Path(inputs["system"])) if "system" in inputs else None

    def unready(self) -> list[str]:
        """Name each input given that can't be used as `## In` says."""
        found = []
        if "words" in self.inputs and self.words is None:
            found.append("words")
        if "wants" in self.inputs and self.wants_behind():
            found.append("wants")
        if "requirements" in self.inputs and self.requirements is None:
            found.append("requirements")
        if "system" in self.inputs and (self.system is None or self.homeless()):
            found.append("system")
        return found

    def wants_behind(self) -> bool:
        """Tell whether wants.json can't be used, or its sorting asks something or stops short of the last word."""
        if self.wants is None or self.sorting is None or self.sorting["asked"]:
            return True
        return self.words is not None and checks.behind(self.words, self.sorting, STEP)

    def homeless(self) -> bool:
        """Tell whether a requirement has no part of the design that decides it."""
        if self.requirements is None or self.system is None:
            return False
        return any(each["id"] not in rule_requirements(self.system) for each in self.requirements["requirements"])


def inputs_ready(asks: list[str], given: Given) -> Broken:
    """Find an input given that can't be used as `## In` says, with no `Missing:` line for it."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    return [("inputs-ready", name) for name in given.unready() if name not in said]


def merged_in(out: Path, doc: dict[str, Any]) -> set[str]:
    """Give the ids of the milestones merged: `m<N>/pull.json`, beside the plan's folder, says `merged`."""
    found = set()
    for each in listed(doc, "milestones"):
        number = NUMBER.fullmatch(str(each.get("id")))
        pulled = checks.read(out.parent / f"m{number[1]}" / "pull.json") if number else None
        if "merged" in checks.strings(pulled):
            found.add(each["id"])
    return found


class Cut:
    """A plan's milestones as the rules read them: where each requirement, box, part and arrow is added."""

    def __init__(self, doc: dict[str, Any], merged: set[str]) -> None:
        """Index what each milestone adds, and what waits."""
        self.doc = doc
        self.merged = merged
        self.list = listed(doc, "milestones")
        self.waiting = doc["waiting"]
        self.at: dict[str, list[int]] = {}  # a box's or part's name, to the places of the milestones that add it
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
        """Tell whether every milestone of these places is merged, or there is none."""
        return all(self.list[place]["id"] in self.merged for place in places)


def ids_in_order(doc: dict[str, Any]) -> Broken:
    """Find ids that don't run M1, M2, … after an M0, and a flow named twice."""
    ids = [each["id"] for each in listed(doc, "milestones")]
    start = 1 if ids[:1] == ["M0"] else 0
    found: Broken = [("ids-in-order", name) for place, name in enumerate(ids[start:], 1) if name != f"M{place}"]
    flows = [flow["name"] for each in listed(doc, "milestones") for flow in listed(each, "flows")]
    return found + [("ids-in-order", name) for name in sorted({name for name in flows if flows.count(name) > 1})]


def start_milestone(doc: dict[str, Any], system: dict[str, Any]) -> Broken:
    """Find an M0 that is there without a `start`, or not there with one, or adds more or less than `start` names."""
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
    """Find a requirement in no milestone or in two, and an id named that is no requirement."""
    ids = {each["id"] for each in requirements["requirements"]}
    held = [name for each in cut.list for name in each["requirements"]] + sorted(cut.reqs_wait)
    found: Broken = [("requirements-placed", name) for name in sorted(ids) if held.count(name) != 1]
    for name in sorted(set(held) - ids):
        if not cut.kept(cut.req_at.get(name, [])) or name in cut.reqs_wait:
            found.append(("requirements-placed", name))
    return found


def screens_reached(cut: Cut, requirements: dict[str, Any]) -> Broken:
    """Find a screen that requirements name, that none in a milestone reaches while one of them doesn't wait."""
    found: Broken = []
    for screen in sorted({name for each in requirements["requirements"] for name in each["screens"]}):
        named = [each["id"] for each in requirements["requirements"] if screen in each["screens"]]
        if not any(name in cut.req_at for name in named) and not all(name in cut.reqs_wait for name in named):
            found.append(("screens-reached", screen))
    return found


def design_names(system: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Give the names of the boxes and parts of the design, and the ids of its arrows."""
    boxes = listed(system, "boxes")
    names = {str(each.get("name")) for each in boxes}
    names |= {str(part.get("name")) for box in boxes for part in listed(box, "parts")}
    ids = {str(each.get("id")) for each in listed(system, "arrows")}
    return names, ids | {str(each.get("id")) for box in boxes for each in listed(box, "arrows")}


def design_placed(cut: Cut, system: dict[str, Any]) -> Broken:
    """Find a box, part or arrow added by no milestone and not waiting, or twice, and a name the design lacks."""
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
    """Give the earliest place, none when there is none."""
    return min(places) if places else None


def late(cut: Cut, thing: str, places: list[int] | None, ends: list[str]) -> Broken:
    """Find a thing in a milestone before an end that it needs, or while that end waits."""
    here = first(places)
    if here is None or cut.kept(places or []):
        return []
    return [("part-order", thing) for end in ends if first(cut.at.get(end)) is None or first(cut.at[end]) > here]


def carried(cut: Cut, arrow: dict[str, Any], here: int) -> Broken:
    """Find a numbered arrow with no part that carries it at an end that is a service, in a milestone by its own."""
    found: Broken = []
    for end, parts in ((arrow.get("from"), arrow.get("from_parts")), (arrow.get("to"), arrow.get("to_parts"))):
        places = [place for part in parts or [] for place in cut.at.get(part, [])]
        if parts and not any(place <= here for place in places) and end in cut.at:
            found.append(("part-order", f"{arrow.get('id')}: {end}"))
    return found


def ends_of(arrow: dict[str, Any]) -> list[str]:
    """Give the names of the two ends of an arrow."""
    return [str(arrow.get("from")), str(arrow.get("to"))]


def part_order(cut: Cut, system: dict[str, Any]) -> Broken:
    """Find a part before its service, and an arrow before an end of it or before the parts that carry it."""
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
            found += carried(cut, arrow, first(places) or 0)
    return found


def rule_by_requirement(cut: Cut, system: dict[str, Any]) -> Broken:
    """Find a part that comes after the milestone of a requirement its rule names, or waits while it is in one."""
    found: Broken = []
    for box in listed(system, "boxes"):
        for part in listed(box, "parts"):
            name = str(part.get("name"))
            places = cut.at.get(name)
            for rule in listed(part, "rules"):
                for each in rule.get("requirements", []):
                    needed = first(cut.req_at.get(each))
                    if needed is None or cut.kept(cut.req_at[each]) or (places and cut.kept(places)):
                        continue
                    if first(places) is None or first(places) > needed:
                        found.append(("rule-by-requirement", f"{name}: {each}"))
    return found


def no_ruled_out(texts: list[str], wants: dict[str, Any]) -> Broken:
    """Find a term `wants` rules out, and a word it lists as replaced, in the texts."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    terms += [each["quote"] for each in wants["replaced"]]
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def page_fresh(out: Path, inputs: dict[str, str]) -> Broken:
    """Find a file the page is made from that is newer than it."""
    page = out / "milestones.html"
    if not page.is_file():
        return []
    sources = [out / "milestones.json", out / "open-milestones.json"]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    if "system" in inputs:
        folder = Path(inputs["system"])
        sources += [folder / "system.json", *folder.glob("level-*.svg")]
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def plural(count: int, word: str) -> str:
    """Write a count and its word, as the page does."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def page_form(page: str, doc: dict[str, Any], requirements: dict[str, Any] | None) -> Broken:
    """Find what is wrong with the page's title, its meta line, its milestone cards and its waiting section."""
    title = TITLE.search(page)
    lede = LEDE.search(page)
    meta = META.fullmatch(" ".join(html.unescape(lede[1]).split())) if lede else None
    placed = sum(len(each["requirements"]) for each in listed(doc, "milestones"))
    waiting = doc["waiting"]
    held = sum(len(waiting[name]) for name in ("requirements", "parts", "arrows"))
    if requirements is not None:
        held += sum(1 for each in requirements["set_aside"] if each.get("for") == "later")
    found: Broken = []
    if not title or html.unescape(title[1]).strip() != f"The plan for {doc['app']}":
        found.append(("page-form", "title"))
    counts = (len(listed(doc, "milestones")), placed, held if requirements is not None else None)
    if not meta or any(
        want is not None and int(got or 0) != want for got, want in zip(meta.groups(), counts, strict=True)
    ):
        found.append(("page-form", "meta line"))
    for each in listed(doc, "milestones"):
        tag = f"Milestone {each['id'][1:]} · {plural(len(each['requirements']), 'requirement')}"
        if tag not in html.unescape(page):
            found.append(("page-form", each["id"]))
    shown = "Not in any milestone yet" in page
    if (held and not shown) or (requirements is not None and shown and not held):
        found.append(("page-form", "Not in any milestone yet"))
    return found


def against_files(cut: Cut, given: Given) -> Broken:
    """Find what is wrong with a plan that is sound, as far as the inputs given let it be seen."""
    found: Broken = []
    if given.requirements is not None:
        found += requirements_placed(cut, given.requirements) + screens_reached(cut, given.requirements)
    if given.system is not None:
        found += start_milestone(cut.doc, given.system) + design_placed(cut, given.system)
        found += part_order(cut, given.system)
        if given.requirements is not None:
            found += rule_by_requirement(cut, given.system)
    return found


def written(output: list[str], asks: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Find what is wrong with the files the reply names."""
    plan = written_by(output)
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
        found += no_ruled_out([*checks.strings(doc), *output, *asks], given.wants)
    if page is not None:
        found += page_form(page, doc, given.requirements)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks)
    given = Given(inputs)
    found += inputs_ready(asks, given)
    out = out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-milestones.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    return found + wrote_lines(output, inputs) + written(output, asks, inputs, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
