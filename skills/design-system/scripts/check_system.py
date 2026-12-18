#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["defusedxml==0.7.1", "jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of design-system and the files it writes, as the skill's `## Out` says it."""

import importlib.util
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import skill_check
from defusedxml import ElementTree

if TYPE_CHECKING:
    from collections.abc import Iterator
    from xml.etree.ElementTree import Element

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # what the plugin's checks share, loaded by its path in the plugin
SHARED.loader.exec_module(checks)
SYSTEM, OPEN = HERE / "system.schema.json", HERE / "open-system.schema.json"
STEP = "design-system"  # the step whose comments and answers are about this design
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")
ROUTE = re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/")
MERMAID = re.compile(r"```\s*mermaid\b", re.IGNORECASE)  # a Mermaid code block, not the word
SHAPES = {"rect", "circle", "ellipse", "polygon", "path", "polyline"}
LINES = {"line", "path", "polyline"}
COLOURS = {"fill", "stroke", "style", "class", "color"}  # a look of a part's own; the page colours the parts


def slug(name: str) -> str:
    """Name a service as its drawing does: lower case, each run of other characters one hyphen."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "service"


def strings(held: Any) -> Iterator[str]:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Give every text a JSON value holds, keys left out.

    Yields:
        Each text, in the order the value holds them.

    """
    if isinstance(held, str):
        yield held
    elif isinstance(held, list):
        for each in held:
            yield from strings(each)
    elif isinstance(held, dict):
        for each in held.values():
            yield from strings(each)


def services(system: dict[str, Any]) -> list[dict[str, Any]]:
    """List the boxes that are services."""
    return [box for box in system["boxes"] if box["kind"] == "service"]


def part_names(box: dict[str, Any]) -> list[str]:
    """List the names of a box's parts."""
    return [part["name"] for part in box.get("parts", [])]


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the three replies this is."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        kinds = [match[1] for line in output if (match := LINE.fullmatch(line))]
        done = kinds == ["Nothing to change", "Page"] or (
            kinds[:1] == ["Wrote"] and kinds[-1:] == ["Page"] and set(kinds[:-1]) == {"Wrote"}
        )
        right = len(kinds) == len(output) and done and not missing
    return [] if right else [("reply-form", "reply")]


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Give the folder the reply's first line names, or `out` when it has none."""
    match = LINE.fullmatch(output[0]) if output else None
    if match and match[1] != "Page":
        return Path(match[2]).parent
    return Path(inputs["out"]) if "out" in inputs else None


def levels(system: dict[str, Any]) -> dict[str, tuple[list[str], list[str]]]:
    """Give each drawing's file name and what it must draw: its box and part names, and its arrow ids."""
    drawn = {"level-1.svg": ([box["name"] for box in system["boxes"]], [arrow["id"] for arrow in system["arrows"]])}
    for box in services(system):
        touching = [arrow for arrow in system["arrows"] if box["name"] in {arrow["from"], arrow["to"]}]
        others = {arrow["to"] if arrow["from"] == box["name"] else arrow["from"] for arrow in touching}
        names = [*part_names(box), *sorted(others)]
        ids = [arrow["id"] for arrow in touching] + [arrow["id"] for arrow in box["arrows"]]
        drawn[f"level-2-{slug(box['name'])}.svg"] = (names, ids)
    return drawn


def wrote_lines(output: list[str], inputs: dict[str, str], system: dict[str, Any] | None) -> Broken:
    """Find a line that names a file other than the system, a drawing of its levels or the page, or one off `out`."""
    first = LINE.fullmatch(output[0])  # broken() holds the first line to LINE before it asks
    out = Path(first[2]).parent
    found: Broken = []
    if Path(first[2]).name != "system.json":
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != out.resolve():
        found.append(("wrote-lines", output[0]))
    named = [Path(match[2]) for line in output[1:-1] if (match := LINE.fullmatch(line))]
    allowed = set(levels(system)) if system is not None else None
    for path in named:
        known = (
            path.name in allowed
            if allowed is not None
            else bool(re.fullmatch(r"level-(1|2-[a-z0-9-]+)\.svg", path.name))
        )
        if path.parent != out or not known or named.count(path) > 1:
            found.append(("wrote-lines", path))
    page = LINE.fullmatch(output[-1])
    if not page or page[1] != "Page" or Path(page[2]) != out / "system.html":
        found.append(("wrote-lines", output[-1]))
    return found


def rests_of(system: dict[str, Any]) -> list[dict[str, str]]:
    """List every entry of every `rests` in the system."""
    return [rest for each in [*system["built_with"], *system["runs"]] for rest in each["rests"]]


def questions_rested(system: dict[str, Any], out: Path) -> Broken:
    """Find a question a `rests` names that open-system.json lacks; it may hold others, such as one on a comment."""
    held = checks.read(out / "open-system.json")
    asked = {each["id"] for each in held["questions"]} if checks.fits(OPEN, held) else set()
    named = {rest["question"] for rest in rests_of(system) if "question" in rest}
    return [("open-form", question) for question in sorted(named - asked)]


def names_once(system: dict[str, Any]) -> Broken:
    """Find a name that is there twice among the boxes and parts, or an id among the arrows or the failures."""
    boxes = system["boxes"]
    names = [box["name"] for box in boxes] + [name for box in boxes for name in part_names(box)]
    arrows = [arrow["id"] for arrow in system["arrows"]] + [
        arrow["id"] for box in services(system) for arrow in box["arrows"]
    ]
    failures = [each["id"] for each in system["failures"]]
    return [
        ("names-once", each)
        for group in (names, arrows, failures)
        for each in sorted(set(group))
        if group.count(each) > 1
    ]


def ends_join(system: dict[str, Any]) -> Broken:
    """Find an end of a numbered arrow that is no box, has parts not its service's, or has parts but no service."""
    boxes = {box["name"]: box for box in system["boxes"]}
    found: Broken = []
    for arrow in system["arrows"]:
        for end, carried in (("from", "from_parts"), ("to", "to_parts")):
            box = boxes.get(arrow[end])
            held = arrow[carried]
            if box is None:
                right = False
            elif box["kind"] == "service":
                right = bool(held) and set(held) <= set(part_names(box))
            else:
                right = not held
            if not right:
                found.append(("arrows-join", f"{arrow['id']}: {arrow[end]}"))
    return found


def inner_join(system: dict[str, Any]) -> Broken:
    """Find a lettered arrow whose ends aren't parts of its service, and a thing kept in no part."""
    found: Broken = [
        ("arrows-join", f"{arrow['id']}: {box['name']}")
        for box in services(system)
        for arrow in box["arrows"]
        if not {arrow["from"], arrow["to"]} <= set(part_names(box))
    ]
    every = {name for box in system["boxes"] for name in part_names(box)}
    return found + [("arrows-join", f"kept: {each['what']}") for each in system["kept"] if each["part"] not in every]


def failures_named(system: dict[str, Any]) -> Broken:
    """Find an arrow that names a failure that isn't there, and a failure no arrow names."""
    listed = {each["id"] for each in system["failures"]}
    arrows = [*system["arrows"], *(arrow for box in services(system) for arrow in box["arrows"])]
    named = {name for arrow in arrows for name in arrow["failures"]}
    return [("failures-named", each) for each in sorted(listed ^ named)]


def route_free(system: dict[str, Any]) -> Broken:
    """Find a text of the system that names an HTTP route."""
    return [("no-route", text) for text in strings(system) if ROUTE.search(text)]


def start_names(system: dict[str, Any]) -> Broken:
    """Find a program or site of `start` that is no service's folder name, the name its drawing has."""
    start = system["start"]
    folders = {slug(box["name"]) for box in services(system)}
    named = [*start.get("programs", []), *([start["site"]] if "site" in start else [])]
    return [("start-names", name) for name in named if name not in folders]


def part_rules(system: dict[str, Any]) -> list[tuple[str, str]]:
    """List each requirement a part's rule names, with the part's name."""
    return [
        (requirement, part["name"])
        for box in services(system)
        for part in box["parts"]
        for rule in part["rules"]
        for requirement in rule["requirements"]
    ]


def one_part_per_rule(system: dict[str, Any]) -> Broken:
    """Find a requirement that is in the rules of two parts."""
    named = part_rules(system)
    return [
        ("one-part-per-rule", each)
        for each in sorted({r for r, _ in named})
        if len({p for q, p in named if q == each}) > 1
    ]


def requirements_ready(path: Path) -> dict[str, Any] | None:
    """Read requirements.json; none when its lists aren't entries, or an open-requirements.json is beside it."""
    held = checks.read(path)
    lists = (
        isinstance(held, dict)
        and isinstance(held.get("requirements"), list)
        and isinstance(held.get("set_aside"), list)
    )
    ok = lists and all(isinstance(each, dict) and isinstance(each.get("id"), str) for each in held["requirements"])
    ok = ok and all(isinstance(each, dict) for each in held["set_aside"])
    return held if ok and not (path.parent / "open-requirements.json").exists() else None


def requirements_home(system: dict[str, Any], requirements: dict[str, Any]) -> Broken:
    """Find a requirement no rule or way it runs names, and an id named anywhere that is no requirement."""
    known = {each["id"] for each in requirements["requirements"]}
    homes = {requirement for requirement, _ in part_rules(system)}
    homes |= {rest["requirement"] for each in system["runs"] for rest in each["rests"] if "requirement" in rest}
    named = homes | {requirement for each in system["kept"] for requirement in each["requirements"]}
    named |= {rest["requirement"] for rest in rests_of(system) if "requirement" in rest}
    return [("requirements-home", each) for each in sorted((known - homes) | (named - known))]


def wants_rested(system: dict[str, Any], requirements: dict[str, Any]) -> Broken:
    """Find a want set aside for `system` that no `rests` has by its word and quote."""
    held = {(rest["word"], rest["quote"]) for rest in rests_of(system) if "word" in rest}
    return [
        ("wants-rested", each.get("word"))
        for each in requirements["set_aside"]
        if each.get("for") == "system" and (each.get("word"), each.get("quote")) not in held
    ]


def design_ready(path: Path) -> bool:
    """Tell whether a design folder holds a board.json with screens and no open-board.json."""
    board = checks.read(path / "board.json")
    screens = board.get("screens") if isinstance(board, dict) else None
    return isinstance(screens, list) and not (path / "open-board.json").exists()


def unread(inputs: dict[str, str], held: object, wants: object, sorting: object) -> list[str]:
    """Name each input given that can't be read as `## In` says."""
    found = []
    if "words" in inputs and held is None:
        found.append("words")
    unread_wants = "wants" in inputs and (wants is None or sorting is None)
    read_all = held is not None and wants is not None and sorting is not None
    if unread_wants or (read_all and checks.behind(held, sorting, STEP)):
        found.append("wants")
    if "design" in inputs and not design_ready(Path(inputs["design"])):
        found.append("design")
    if "requirements" in inputs and requirements_ready(Path(inputs["requirements"])) is None:
        found.append("requirements")
    return found


def reading(asks: list[str], inputs: dict[str, str]) -> tuple[Broken, list[dict[str, str]] | None, Any, Any]:
    """Read the inputs; give what is wrong with them, and the words, the wants and the requirements, none if unread."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    held = checks.entries(Path(inputs["words"])) if "words" in inputs else None
    wants = checks.wants_of(Path(inputs["wants"])) if "wants" in inputs else None
    sorting = checks.sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
    requirements = requirements_ready(Path(inputs["requirements"])) if "requirements" in inputs else None
    found: Broken = [("inputs-ready", name) for name in unread(inputs, held, wants, sorting) if name not in said]
    return found, held, wants, requirements


def rest_pairs(system: dict[str, Any]) -> list[dict[str, str]]:
    """List each pair of a word and a quote in the system's `rests`."""
    return [rest for rest in rests_of(system) if "word" in rest]


def rests_exact(system: dict[str, Any], held: list[dict[str, str]]) -> Broken:
    """Find a quote that is empty or isn't in the words of the entry its `word` names, exactly as they are."""
    said = {each["id"]: each["words"] for each in held}
    return [
        ("rests-exact", f"{each['word']}: {each['quote']}")
        for each in rest_pairs(system)
        if not each["quote"].strip() or each["quote"] not in said.get(each["word"], "")
    ]


def rests_good(system: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a pair no want or comment about the design backs, or that wants.json lists as replaced."""
    stands = {(each["word"], each["quote"]) for each in wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in wants["replaced"]}
    comments = {each["id"]: each["words"] for each in held if checks.about(each, STEP)}
    found: Broken = []
    for each in rest_pairs(system):
        backed = (each["word"], each["quote"]) in stands or (
            bool(each["quote"].strip()) and each["quote"] in comments.get(each["word"], "")
        )
        if not backed or (each["word"], each["quote"]) in replaced:
            found.append(("rests-good", f"{each['word']}: {each['quote']}"))
    return found


def parse(path: Path) -> Element | None:
    """Read a drawing as SVG; none when it isn't well-formed, doesn't start at an `svg` element, or holds Mermaid."""
    text = checks.text_of(path)
    if text is None or MERMAID.search(text):
        return None
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError, ValueError:
        return None
    for element in root.iter():  # in a drawing the names have no namespace
        element.tag = element.tag.rpartition("}")[2]
    return root if root.tag == "svg" else None


def shown(element: Element) -> str:
    """Give the text an element shows, its words joined by single spaces."""
    return " ".join(word for text in element.iter("text") for word in " ".join(text.itertext()).split())


def ruled_out(system: dict[str, Any], drawings: list[Element], wants: dict[str, Any]) -> Broken:
    """Find a term that wants.json rules out in the system's text or a drawing's text."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = [*strings(system), *(shown(root) for root in drawings)]
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def drawing_files(out: Path, system: dict[str, Any]) -> tuple[Broken, dict[str, Element]]:
    """Find a level with no drawing it can be read from, and a drawing no level has; give the drawings read."""
    drawn = levels(system)
    roots = {name: root for name in drawn if (root := parse(out / name)) is not None}
    found: Broken = [("drawing-files", out / name) for name in drawn if name not in roots]
    found += [("drawing-files", path) for path in sorted(out.glob("*.svg")) if path.name not in drawn]
    return found, roots


def coloured(group: Element) -> bool:
    """Tell whether anything in a part's group has a look of its own."""
    return any(COLOURS & set(element.attrib) for element in group.iter())


def part_marks(root: Element, wanted: list[str]) -> list[str]:
    """Name what is wrong with a drawing's `data-part` groups: the names, and each group's shape, text and look."""
    groups = [group for group in root.iter("g") if "data-part" in group.attrib]
    found = [] if sorted(group.attrib["data-part"] for group in groups) == sorted(wanted) else ["its parts"]
    for group in groups:
        name = group.attrib["data-part"]
        has_shape = any(element.tag in SHAPES for element in group.iter())
        if not has_shape or " ".join(name.split()) not in shown(group) or coloured(group):
            found.append(name)
    return found


def arrow_marks(root: Element, wanted: list[str]) -> list[str]:
    """Name what is wrong with a drawing's `data-arrow` groups: the ids, and each group's line, circle and id."""
    groups = [group for group in root.iter("g") if "data-arrow" in group.attrib]
    found = [] if sorted(group.attrib["data-arrow"] for group in groups) == sorted(wanted) else ["its arrows"]
    for group in groups:
        tags = {element.tag for element in group.iter()}
        if not tags & LINES or "circle" not in tags or group.attrib["data-arrow"] not in shown(group).split():
            found.append(group.attrib["data-arrow"])
    return found


def drawing_marks(system: dict[str, Any], roots: dict[str, Element]) -> Broken:
    """Find what a drawing marks that its level doesn't name, or lacks."""
    found: Broken = []
    for name, (parts, arrows) in levels(system).items():
        if name in roots:
            found += [("drawing-marks", f"{name}: {each}") for each in part_marks(roots[name], parts)]
            found += [("drawing-marks", f"{name}: {each}") for each in arrow_marks(roots[name], arrows)]
    return found


def page_fresh(out: Path, system: dict[str, Any], inputs: dict[str, str]) -> Broken:
    """Find a file the page is made from that is newer than it, and an API of a service no numbered arrow comes into."""
    page = out / "system.html"
    if not page.is_file():
        return []
    sources = [out / "system.json", *out.glob("level-*.svg"), out / "open-system.json"]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    found: Broken = [
        ("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime
    ]
    called = {slug(arrow["to"]) for arrow in system["arrows"]} & {slug(box["name"]) for box in services(system)}
    return found + [("page-fresh", path) for path in sorted(out.glob("api-*.json")) if path.stem[4:] not in called]


def structure(system: dict[str, Any]) -> Broken:
    """Find what is wrong with the system that no input is needed to see."""
    return (
        names_once(system)
        + ends_join(system)
        + inner_join(system)
        + failures_named(system)
        + one_part_per_rule(system)
        + route_free(system)
        + start_names(system)
    )


def against_inputs(
    system: dict[str, Any],
    drawings: list[Element],
    given: tuple[list[dict[str, str]] | None, dict[str, Any] | None, dict[str, Any] | None],
) -> Broken:
    """Find what is wrong with the system as far as the inputs given let it be seen."""
    held, wants, requirements = given
    found: Broken = []
    if requirements is not None:
        found += requirements_home(system, requirements) + wants_rested(system, requirements)
    if held is not None:
        found += rests_exact(system, held)
    if held is not None and wants is not None:
        found += rests_good(system, held, wants)
    if wants is not None:
        found += ruled_out(system, drawings, wants)
    return found


def written(
    out: Path,
    inputs: dict[str, str],
    given: tuple[list[dict[str, str]] | None, dict[str, Any] | None, dict[str, Any] | None],
) -> Broken:
    """Find what is wrong with the files the reply names."""
    system = checks.read(out / "system.json")
    if system is None:
        return [("files-there", out / "system.json")]
    if not checks.fits(SYSTEM, system):
        return [("system-form", out / "system.json")]
    found = structure(system) + questions_rested(system, out)
    unread_files = drawing_files(out, system)
    found += unread_files[0] + drawing_marks(system, unread_files[1])
    found += [("files-there", out / "system.html")] if checks.text_of(out / "system.html") is None else []
    return found + page_fresh(out, system, inputs) + against_inputs(system, list(unread_files[1].values()), given)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks) + checks.pick_one(asks)
    read_found, held, wants, requirements = reading(asks, inputs)
    found += read_found
    out = out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-system.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    system = checks.read(out / "system.json")
    found += wrote_lines(output, inputs, system if checks.fits(SYSTEM, system) else None)
    return found + written(out, inputs, (held, wants, requirements))


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
