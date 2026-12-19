#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["defusedxml==0.7.1", "jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check design-system's reply, and the files it writes, against what the skill's `## Out` says."""

import importlib.util
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import skill_check
from defusedxml import ElementTree

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code all the plugin's checks share, loaded from its path
SHARED.loader.exec_module(checks)
SYSTEM, OPEN = HERE / "system.schema.json", HERE / "open-system.schema.json"
STEP = "design-system"  # the step whose comments and answers are about this design
LINE = checks.LINE
SHAPES = {"rect", "circle", "ellipse", "polygon", "path", "polyline"}
LINES = {"line", "path", "polyline"}
COLOURS = {"fill", "stroke", "style", "class", "color"}  # attributes that would colour a part; the page does that


def services(system: dict[str, Any]) -> list[dict[str, Any]]:
    """List the boxes that are services."""
    return [box for box in system["boxes"] if box["kind"] == "service"]


def part_names(box: dict[str, Any]) -> list[str]:
    """List the names of a box's parts."""
    return [part["name"] for part in box.get("parts", [])]


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find out whether the reply takes one of the three allowed forms."""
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


def levels(system: dict[str, Any]) -> dict[str, tuple[list[str], list[str]]]:
    """Map each drawing's file name to what it must show: the names of its boxes and parts, and its arrow ids."""
    drawn = {"level-1.svg": ([box["name"] for box in system["boxes"]], [arrow["id"] for arrow in system["arrows"]])}
    for box in services(system):
        touching = [arrow for arrow in system["arrows"] if box["name"] in {arrow["from"], arrow["to"]}]
        others = {arrow["to"] if arrow["from"] == box["name"] else arrow["from"] for arrow in touching}
        names = [*part_names(box), *sorted(others)]
        ids = [arrow["id"] for arrow in touching] + [arrow["id"] for arrow in box["arrows"]]
        drawn[f"level-2-{checks.slug(box['name'])}.svg"] = (names, ids)
    return drawn


def wrote_lines(output: list[str], inputs: dict[str, str], system: dict[str, Any] | None) -> Broken:
    """Find any line listing a file outside `out`, or a file other than system.json, a level's drawing or the page."""
    first = LINE.fullmatch(output[0])  # broken() has already checked that the first line matches LINE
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
    """List every entry in every `rests` list in the system."""
    return [rest for each in [*system["built_with"], *system["runs"]] for rest in each["rests"]]


def names_once(system: dict[str, Any]) -> Broken:
    """Find any name used twice among the boxes and parts, and any id used twice among the arrows or the failures."""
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
    """Find each end of a numbered arrow that isn't a box, or lists the wrong parts for the kind of box it is."""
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
    """Find any lettered arrow whose ends aren't parts of its service, and any data kept by a part that isn't there."""
    found: Broken = [
        ("arrows-join", f"{arrow['id']}: {box['name']}")
        for box in services(system)
        for arrow in box["arrows"]
        if not {arrow["from"], arrow["to"]} <= set(part_names(box))
    ]
    every = {name for box in system["boxes"] for name in part_names(box)}
    return found + [("arrows-join", f"kept: {each['what']}") for each in system["kept"] if each["part"] not in every]


def failures_named(system: dict[str, Any]) -> Broken:
    """Find any failure an arrow lists that isn't in the failures list, and any failure in that list no arrow uses."""
    listed = {each["id"] for each in system["failures"]}
    arrows = [*system["arrows"], *(arrow for box in services(system) for arrow in box["arrows"])]
    named = {name for arrow in arrows for name in arrow["failures"]}
    return [("failures-named", each) for each in sorted(listed ^ named)]


def start_names(system: dict[str, Any]) -> Broken:
    """Find any program or site in `start` that isn't a service's folder name, which is also its drawing's name."""
    start = system["start"]
    folders = {checks.slug(box["name"]) for box in services(system)}
    named = [*start.get("programs", []), *([start["site"]] if "site" in start else [])]
    return [("start-names", name) for name in named if name not in folders]


def part_rules(system: dict[str, Any]) -> list[tuple[str, str]]:
    """List each requirement that a part's rule mentions, paired with the part's name."""
    return [
        (requirement, part["name"])
        for box in services(system)
        for part in box["parts"]
        for rule in part["rules"]
        for requirement in rule["requirements"]
    ]


def one_part_per_rule(system: dict[str, Any]) -> Broken:
    """Find any requirement that appears in the rules of two parts."""
    named = part_rules(system)
    return [
        ("one-part-per-rule", each)
        for each in sorted({r for r, _ in named})
        if len({p for q, p in named if q == each}) > 1
    ]


def requirements_home(system: dict[str, Any], requirements: dict[str, Any]) -> Broken:
    """Find any requirement no rule or way the app runs lists, and any id mentioned that isn't a requirement."""
    known = {each["id"] for each in requirements["requirements"]}
    homes = {requirement for requirement, _ in part_rules(system)}
    homes |= {rest["requirement"] for each in system["runs"] for rest in each["rests"] if "requirement" in rest}
    named = homes | {requirement for each in system["kept"] for requirement in each["requirements"]}
    named |= {rest["requirement"] for rest in rests_of(system) if "requirement" in rest}
    return [("requirements-home", each) for each in sorted((known - homes) | (named - known))]


def wants_rested(system: dict[str, Any], requirements: dict[str, Any]) -> Broken:
    """Find anything the owner wants, set aside for `system`, that no `rests` entry gives with the same id and quote."""
    held = {(rest["word"], rest["quote"]) for rest in rests_of(system) if "word" in rest}
    return [
        ("wants-rested", each.get("word"))
        for each in requirements["set_aside"]
        if each.get("for") == "system" and (each.get("word"), each.get("quote")) not in held
    ]


def rest_pairs(system: dict[str, Any]) -> list[dict[str, str]]:
    """List each `rests` entry in the system that gives a word id and a quote."""
    return [rest for rest in rests_of(system) if "word" in rest]


def rests_exact(system: dict[str, Any], held: list[dict[str, str]]) -> Broken:
    """Find any quote that is empty, or isn't found word for word in the entry its `word` points to."""
    said = {each["id"]: each["words"] for each in held}
    return [
        ("rests-good", f"{each['word']}: {each['quote']}")
        for each in rest_pairs(system)
        if not each["quote"].strip() or each["quote"] not in said.get(each["word"], "")
    ]


def rests_good(system: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find any quote that isn't from wants.json or a comment or answer on the design, or that was replaced."""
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
    """Read a drawing as SVG, or return None when it isn't well-formed or its root isn't an `svg` element."""
    text = checks.text_of(path)
    if text is None:
        return None
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError, ValueError:
        return None
    for element in root.iter():  # drop the namespace, so tags are matched by their plain names
        element.tag = element.tag.rpartition("}")[2]
    return root if root.tag == "svg" else None


def shown(element: Element) -> str:
    """Return the text an element shows, with its words joined by single spaces."""
    return " ".join(word for text in element.iter("text") for word in " ".join(text.itertext()).split())


def ruled_out(system: dict[str, Any], drawings: list[Element], wants: dict[str, Any]) -> Broken:
    """Find any term that wants.json rules out and that appears in the system's text or a drawing's text."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = [*checks.strings(system), *(shown(root) for root in drawings)]
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def drawing_files(out: Path, system: dict[str, Any]) -> tuple[Broken, dict[str, Element]]:
    """Find any level without a readable drawing and any drawing of no level, and return the drawings that were read."""
    drawn = levels(system)
    roots = {name: root for name in drawn if (root := parse(out / name)) is not None}
    found: Broken = [("drawings", out / name) for name in drawn if name not in roots]
    found += [("drawings", path) for path in sorted(out.glob("*.svg")) if path.name not in drawn]
    return found, roots


def coloured(group: Element) -> bool:
    """Tell whether anything in a part's group gives it a colour or style of its own."""
    return any(COLOURS & set(element.attrib) for element in group.iter())


def part_marks(root: Element, wanted: list[str]) -> list[str]:
    """List what's wrong with a drawing's parts: wrong names, or a part with no shape or name, or its own colour."""
    groups = [group for group in root.iter("g") if "data-part" in group.attrib]
    found = [] if sorted(group.attrib["data-part"] for group in groups) == sorted(wanted) else ["its parts"]
    for group in groups:
        name = group.attrib["data-part"]
        has_shape = any(element.tag in SHAPES for element in group.iter())
        if not has_shape or " ".join(name.split()) not in shown(group) or coloured(group):
            found.append(name)
    return found


def arrow_marks(root: Element, wanted: list[str]) -> list[str]:
    """List what's wrong with a drawing's arrows: the wrong set of ids, or an arrow with no line, circle or id shown."""
    groups = [group for group in root.iter("g") if "data-arrow" in group.attrib]
    found = [] if sorted(group.attrib["data-arrow"] for group in groups) == sorted(wanted) else ["its arrows"]
    for group in groups:
        tags = {element.tag for element in group.iter()}
        if not tags & LINES or "circle" not in tags or group.attrib["data-arrow"] not in shown(group).split():
            found.append(group.attrib["data-arrow"])
    return found


def drawing_marks(system: dict[str, Any], roots: dict[str, Element]) -> Broken:
    """Find anything a drawing shows that its level doesn't have, and anything of its level it leaves out."""
    found: Broken = []
    for name, (parts, arrows) in levels(system).items():
        if name in roots:
            found += [("drawings", f"{name}: {each}") for each in part_marks(roots[name], parts)]
            found += [("drawings", f"{name}: {each}") for each in arrow_marks(roots[name], arrows)]
    return found


def page_fresh(out: Path, system: dict[str, Any], inputs: dict[str, str]) -> Broken:
    """Find any file the page is made from that is newer than it, and any API or interface nothing calls that way.

    An API belongs to a service a numbered HTTP arrow reaches, and an interface to one that a numbered arrow with
    `calls` reaches some other way.
    """
    page = out / "system.html"
    if not page.is_file():
        return []
    sources = [out / "system.json", *out.glob("level-*.svg"), out / "open-system.json"]
    sources += [*out.glob("api-*.json"), *out.glob("interface-*.json"), *out.glob("open-api-*.json")]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    found: Broken = [
        ("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime
    ]
    called = checks.called_over_http(system)
    found += [("page-fresh", path) for path in sorted(out.glob("api-*.json")) if path.stem[4:] not in called]
    called = checks.called_by_calls(system)
    found += [("page-fresh", path) for path in sorted(out.glob("interface-*.json")) if path.stem[10:] not in called]
    return list(dict.fromkeys(found))  # a file that's both newer than the page and not called is reported once


def structure(system: dict[str, Any]) -> Broken:
    """Find what is wrong with the system that can be seen without any of the inputs."""
    return (
        names_once(system)
        + ends_join(system)
        + inner_join(system)
        + failures_named(system)
        + one_part_per_rule(system)
        + start_names(system)
    )


def against_inputs(
    system: dict[str, Any],
    drawings: list[Element],
    given: tuple[list[dict[str, str]] | None, dict[str, Any] | None, dict[str, Any] | None],
) -> Broken:
    """Find what is wrong with the system, as far as the inputs given make it possible to tell."""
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
    """Find what is wrong with the files the reply lists."""
    system = checks.read(out / "system.json")
    if system is None:
        return [("files-there", out / "system.json")]
    if not checks.fits(SYSTEM, system):
        return [("system-form", out / "system.json")]
    found = structure(system) + checks.questions_rested(rests_of(system), out / "open-system.json", OPEN)
    unread_files = drawing_files(out, system)
    found += unread_files[0] + drawing_marks(system, unread_files[1])
    found += [("files-there", out / "system.html")] if checks.text_of(out / "system.html") is None else []
    return found + page_fresh(out, system, inputs) + against_inputs(system, list(unread_files[1].values()), given)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it breaks."""
    found = reply_form(output, asks)
    given = checks.Given(inputs, STEP)
    found += checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-system.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    system = checks.read(out / "system.json")
    found += wrote_lines(output, inputs, system if checks.fits(SYSTEM, system) else None)
    return found + written(out, inputs, (given.words, given.wants, given.requirements))


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
