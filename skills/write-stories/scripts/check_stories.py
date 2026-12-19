#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check write-stories' reply and the files it writes against the skill's `## Out` section."""

import importlib.util
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import skill_check

if TYPE_CHECKING:
    from collections.abc import Iterator

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the plugin's shared check code, loaded by its path inside the plugin
SHARED.loader.exec_module(checks)
STORIES, OPEN = HERE / "stories.schema.json", HERE / "open-stories.schema.json"
LINE = checks.LINE
listed = checks.listed
KEYWORD = re.compile(r"(given|when|then|and|but)\b", re.IGNORECASE)
NUMBER = re.compile(r"(?<![\w.,:])\d+(?:[.,:]\d+)*")  # a number on its own, such as 7, 2,000, 7:30 or 1.5
HIDDEN = re.compile(r"<(style|script)\b.*?</\1\s*>", re.IGNORECASE | re.DOTALL)  # what a screen doesn't show
TAG = re.compile(r"<[^>]*>")


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Report a reply that isn't one of the allowed forms: the file line, only questions, or only `Missing:` lines."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        match = LINE.fullmatch(output[0]) if len(output) == 1 else None
        right = bool(match) and match[1] in {"Wrote", "Nothing to change"} and not missing
    return [] if right else [("reply-form", "reply")]


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Report a reply line whose file isn't `stories.json` in the `out` folder."""
    path = Path(LINE.fullmatch(output[0])[2])  # reply_form has already checked that the line matches LINE
    found: Broken = [] if path.name == "stories.json" else [("wrote-lines", output[0])]
    if "out" in inputs and Path(inputs["out"]).resolve() != path.parent.resolve():
        found.append(("wrote-lines", output[0]))
    return found


def moment_of(scenario: dict[str, Any]) -> str:
    """Return a scenario's Given and When as lower-case words only, so case and punctuation are ignored."""
    return " ".join(re.findall(r"\w+", " ".join([*scenario["given"], *scenario["when"]]).lower()))


def scenarios_of(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List every scenario in a stories file, paired with its story's action."""
    return [(story["action"], each) for story in doc["stories"] for each in story["scenarios"]]


def first_of(plan: dict[str, Any], milestone: str) -> list[dict[str, Any]]:
    """Return the milestones before this one that have requirements, in the plan's order."""
    found = []
    for each in listed(plan, "milestones"):
        if each["id"] == milestone:
            break
        found += [each] if each["requirements"] else []
    return found


def objects(held: object) -> bool:
    """Return whether a JSON value is an object whose values are all objects."""
    return isinstance(held, dict) and all(isinstance(each, dict) for each in held.values())


def operation_whole(api: dict[str, Any], operation: object) -> bool:
    """Return whether an operation has the shape failures_in expects, following each `$ref`.

    That means it has an operationId, its requirements are a list of strings, and its responses, their content and
    their examples are objects.
    """
    if not (isinstance(operation, dict) and isinstance(operation.get("operationId"), str)):
        return False
    if not (checks.texts(operation.get("x-requirements", [])) and objects(operation.get("responses", {}))):
        return False
    media = [each.get("content", {}) for each in checks.responses(api, operation).values()]
    return all(map(objects, media)) and all(objects(one.get("examples", {})) for each in media for one in each.values())


def api_whole(api: object) -> bool:
    """Return whether an API has the shape failures_in expects: its paths are objects, and so is every operation."""
    if not (isinstance(api, dict) and objects(api.get("paths"))):
        return False
    return all(operation_whole(api, each) for _, _, each in checks.operations(api))


def codes_of(api: dict[str, Any], response: dict[str, Any]) -> list[tuple[str, bool]]:
    """List each example of a response by its code, with whether it comes from a part breaking. Follows `$ref`s."""
    media = response.get("content", {}).values()
    return [(name, "x-failure" in each) for one in media for name, each in checks.named_examples(api, one).items()]


def failures_in(api: dict[str, Any]) -> list[tuple[str, set[str], bool]]:
    """List every failure in a well-formed API: `<operationId>.<code>`, its requirements, and if a part broke."""
    found = []
    for _, _, operation in checks.operations(api):
        wanted = set(operation.get("x-requirements", []))
        for status, response in checks.responses(api, operation).items():
            if status[:1] in {"4", "5"}:
                found += [
                    (f"{operation['operationId']}.{code}", wanted, broke) for code, broke in codes_of(api, response)
                ]
    return found


class Given(checks.Given):
    """The inputs the check was given, read from disk, plus the plan, the milestone and earlier milestones' stories."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read everything the base class reads, plus `milestones` and `earlier`."""
        super().__init__(inputs, step)
        self.plan = checks.plan_at(Path(inputs["milestones"])) if "milestones" in inputs else None
        self.earlier = [checks.read(Path(each)) for each in inputs.get("earlier", "").split()]

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the folder's system.json, or return None if it's incomplete, has an open question or a malformed API."""
        held = checks.system_folder(path, drawings=False)
        apis = path.glob("api-*.json") if held is not None else []
        return held if held is not None and all(api_whole(checks.read(each)) for each in apis) else None

    def unready(self) -> list[str]:
        """List every given input that can't be used, going by `## In`."""
        found = super().unready()
        if "milestones" in self.inputs and self.plan is None:
            found.append("milestones")
        ids = [each["id"] for each in listed(self.plan, "milestones")]
        if "milestone" in self.inputs and self.plan is not None and self.inputs["milestone"] not in ids:
            found.append("milestone")
        if any(not checks.fits(STORIES, each) for each in self.earlier) or self.before_wrong():
            found.append("earlier")
        return found

    def before_wrong(self) -> bool:
        """Return whether `earlier` isn't one stories file for each earlier milestone that has requirements."""
        if self.plan is None or self.inputs.get("milestone") not in [
            each["id"] for each in listed(self.plan, "milestones")
        ]:
            return False
        return len(first_of(self.plan, self.inputs["milestone"])) != len(self.earlier)

    def shown_before(self) -> list[dict[str, Any]]:
        """Return the earlier milestones' stories files that fit their schema."""
        return [each for each in self.earlier if checks.fits(STORIES, each)]


def apis_of(system: Path) -> list[tuple[str, set[str], bool]]:
    """List the failures of every API in the technical design folder."""
    found = []
    for path in sorted(system.glob("api-*.json")):
        found += failures_in(checks.read(path))
    return found


def steps_form(doc: dict[str, Any]) -> Broken:
    """Report each step that starts with a keyword: the field it's in gives the keyword, and the reader adds `And`."""
    return [
        ("steps-form", f"{each['name']}: {step}")
        for _, each in scenarios_of(doc)
        for kind in ("given", "when", "then")
        for step in each[kind]
        if KEYWORD.match(step.strip())
    ]


def unique_names(doc: dict[str, Any], before: list[dict[str, Any]]) -> Broken:
    """Report stories that share an action, and scenarios that share a name here or with an earlier milestone."""
    actions = [story["action"].strip().lower() for story in doc["stories"]]
    found: Broken = [("unique-names", name) for name in sorted({each for each in actions if actions.count(each) > 1})]
    names = [each["name"].strip().lower() for _, each in scenarios_of(doc)]
    seen = [each["name"].strip().lower() for held in before for _, each in scenarios_of(held)]
    return found + [
        ("unique-names", name) for name in sorted({each for each in names if names.count(each) > 1 or each in seen})
    ]


def names_plain(doc: dict[str, Any]) -> Broken:
    """Report each scenario name that contains an id or a scenario number."""
    return [("names-plain", each["name"]) for _, each in scenarios_of(doc) if checks.numbered(each["name"])]


def moments_differ(doc: dict[str, Any], before: list[dict[str, Any]]) -> Broken:
    """Report scenarios that share their Given and When with another, here or in an earlier milestone."""
    moments = [moment_of(each) for _, each in scenarios_of(doc)]
    seen = {moment_of(each) for held in before for _, each in scenarios_of(held)}
    return [
        ("moments-differ", each["name"])
        for (_, each), moment in zip(scenarios_of(doc), moments, strict=True)
        if moments.count(moment) > 1 or moment in seen
    ]


def milestone_of(given: Given, doc: dict[str, Any]) -> dict[str, Any] | None:
    """Return the plan's milestone these stories are for, or None if the stories name a different one."""
    found = [each for each in listed(given.plan, "milestones") if each["id"] == given.inputs.get("milestone")]
    return found[0] if found and doc["milestone"] == found[0]["id"] else None


def requirements_shown(doc: dict[str, Any], given: Given) -> Broken:
    """Report the milestone's requirements no scenario covers, and other milestones' requirements a scenario lists."""
    here = milestone_of(given, doc)
    if here is None:
        return []
    named = {name for _, each in scenarios_of(doc) for name in each["requirements"]}
    return [("requirements-shown", name) for name in sorted(set(here["requirements"]) ^ named)]


def failures_shown(doc: dict[str, Any], given: Given) -> Broken:
    """Report failures of built endpoints that no scenario covers.

    Also report each failure a scenario lists that no API has, or that comes from a part breaking.
    """
    here = milestone_of(given, doc)
    if here is None or given.system is None or given.before_wrong():
        return []
    reached = set(here["requirements"])
    for each in first_of(given.plan, here["id"]):
        reached |= set(each["requirements"])
    codes = apis_of(Path(given.inputs["system"]))
    shown = {
        name for held in [doc, *given.shown_before()] for _, each in scenarios_of(held) for name in each["failures"]
    }
    found: Broken = [
        ("failures-shown", name)
        for name, wanted, broke in codes
        if not broke and wanted <= reached and name not in shown
    ]
    allowed = {name for name, _, broke in codes if not broke}
    named = {name for _, each in scenarios_of(doc) for name in each["failures"]}
    return found + [("failures-shown", name) for name in sorted(named - allowed)]


def screens_good(doc: dict[str, Any], given: Given) -> Broken:
    """Report screens that aren't in board.json, and empty screens on scenarios whose requirements have a screen."""
    if "design" not in given.inputs or not checks.design_ready(Path(given.inputs["design"])):
        return []
    drawn = {each["id"] for each in checks.read(Path(given.inputs["design"]) / "board.json")["screens"]}
    has = (
        {each["id"]: bool(each["screens"]) for each in given.requirements["requirements"]} if given.requirements else {}
    )
    found: Broken = []
    for _, each in scenarios_of(doc):
        if each["screen"] and each["screen"] not in drawn:
            found.append(("screens-good", f"{each['name']}: {each['screen']}"))
        elif not each["screen"] and any(has.get(name) for name in each["requirements"]):
            found.append(("screens-good", f"{each['name']}: no screen"))
    return found


def rests_good(doc: dict[str, Any], given: Given) -> Broken:
    """Report quotes of the owner's words that aren't exact, were replaced, or have no backing.

    A quote is backed when it is an entry under `wants` in wants.json, or comes from a comment on these stories.
    """
    if given.words is None or given.wants is None:
        return []
    said = {each["id"]: each["words"] for each in given.words}
    stands = {(each["word"], each["quote"]) for each in given.wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in given.wants["replaced"]}
    comments = {each["id"] for each in given.words if checks.about(each, given.step)}
    found: Broken = []
    for _, scenario in scenarios_of(doc):
        for each in (rest for rest in scenario["rests"] if "word" in rest):
            pair = (each["word"], each["quote"])
            exact = bool(each["quote"].strip()) and each["quote"] in said.get(each["word"], "")
            if not exact or pair in replaced or (pair not in stands and each["word"] not in comments):
                found.append(("rests-good", f"{each['word']}: {each['quote']}"))
    return found


def screen_text(design: Path) -> str:
    """Return the text of every screen in the design, without its styles, scripts and tags."""
    pages = [checks.text_of(path) or "" for path in sorted((design / "screens").glob("*.html"))]
    return " ".join(TAG.sub(" ", HIDDEN.sub(" ", page)) for page in pages)


def values_in(held: Any) -> Iterator[str]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Go through every value inside a JSON value as text, numbers included, leaving out object keys.

    Yields:
        Each string, number or other plain value, written as text.

    """
    if isinstance(held, list):
        for each in held:
            yield from values_in(each)
    elif isinstance(held, dict):
        for each in held.values():
            yield from values_in(each)
    else:
        yield str(held)


def api_text(system: Path) -> str:
    """Return the values in the paths and components of every API in the technical design folder, as one text.

    The version and title in `info` describe the file rather than the app, so they are left out.
    """
    apis = [api for path in sorted(system.glob("api-*.json")) if isinstance(api := checks.read(path), dict)]
    return " ".join(text for api in apis for text in values_in([api.get("paths"), api.get("components")]))


def numbers_given(doc: dict[str, Any], given: Given) -> Broken:
    """Report a number in a story's `shows` or a scenario that no requirement, screen, API or quote of the owner gives.

    `2,000` and `2000` are the same number. A default can't give a number, because numbers and limits nobody gave
    stay out of the stories.
    """
    if given.requirements is None:
        return []
    sources = [each["text"] for each in given.requirements["requirements"]]
    if "design" in given.inputs and checks.design_ready(Path(given.inputs["design"])):
        sources.append(screen_text(Path(given.inputs["design"])))
    if given.system is not None:
        sources.append(api_text(Path(given.inputs["system"])))
    found: Broken = []
    for story in doc["stories"]:
        allowed = {each.replace(",", "") for each in NUMBER.findall(" ".join(sources))}
        texts = [story["shows"]]
        for scenario in story["scenarios"]:
            quotes = [rest["quote"] for rest in scenario["rests"] if "word" in rest]
            scenario_allowed = allowed | {each.replace(",", "") for each in NUMBER.findall(" ".join(quotes))}
            said = " ".join([scenario["name"], *scenario["given"], *scenario["when"], *scenario["then"]])
            loose = sorted({each for each in NUMBER.findall(said) if each.replace(",", "") not in scenario_allowed})
            found += [("numbers-given", f"{scenario['name']}: {each}") for each in loose]
        loose = sorted({each for each in NUMBER.findall(" ".join(texts)) if each.replace(",", "") not in allowed})
        found += [("numbers-given", f"{story['action']}: {each}") for each in loose]
    return found


def no_ruled_out(doc: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Report each term ruled out in `wants` that appears in the stories."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = list(checks.strings(doc))
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def against_files(doc: dict[str, Any], given: Given) -> Broken:
    """Report problems in stories that fit their schema, as far as the given inputs allow them to be checked."""
    before = given.shown_before()
    found = unique_names(doc, before) + names_plain(doc) + moments_differ(doc, before) + steps_form(doc)
    if given.requirements is not None and doc["app"] != given.requirements["app"]:
        found.append(("stories-form", f"app: {doc['app']}"))
    if "milestone" in given.inputs and doc["milestone"] != given.inputs["milestone"]:
        found.append(("stories-form", f"milestone: {doc['milestone']}"))
    found += screens_good(doc, given) + rests_good(doc, given) + numbers_given(doc, given)
    found += failures_shown(doc, given) if given.plan is not None else []
    found += requirements_shown(doc, given) if given.plan is not None else []
    return found + (no_ruled_out(doc, given.wants) if given.wants is not None else [])


def written(output: list[str], given: Given) -> Broken:
    """Report problems with the files named in the reply."""
    path = checks.written_by(output)
    doc = checks.read(path) if path else None
    found: Broken = [] if doc is not None else [("files-there", path)]
    if doc is None or not checks.fits(STORIES, doc):
        return found + ([("stories-form", path)] if doc is not None else [])
    found += against_files(doc, given)
    rests = [rest for _, each in scenarios_of(doc) for rest in each["rests"]]
    return found + checks.questions_rested(rests, path.parent / "open-stories.json", OPEN)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Return each rule the reply breaks, as its id and where it breaks."""
    found = reply_form(output, asks)
    plan = checks.written_by(output)
    doc = checks.read(plan) if plan else None
    milestone = inputs.get("milestone") or (doc.get("milestone", "") if isinstance(doc, dict) else "")
    given = Given(inputs, f"write-stories-{str(milestone).lower()}")
    found += checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-stories.json", OPEN)
    if not output or not LINE.fullmatch(output[0]):
        return found
    return found + wrote_lines(output, inputs) + written(output, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
