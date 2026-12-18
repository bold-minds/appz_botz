#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of write-stories and the files it writes, as the skill's `## Out` says it."""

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
STORIES, OPEN = HERE / "stories.schema.json", HERE / "open-stories.schema.json"
PLAN = HERE.parent / "plan-milestones" / "milestones.schema.json"
LINE = checks.LINE
listed = checks.listed
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")  # the operations a path item may hold
KEYWORD = re.compile(r"(given|when|then|and|but)\b", re.IGNORECASE)
NUMBERED = re.compile(
    r"\b[A-Z][0-9]+\b|\b[0-9]+-[0-9]+\b|\b[0-9]+ of [0-9]+\b|\b(?:part|scenario) [0-9]+\b", re.IGNORECASE
)


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the replies this is: the file's line, or only questions or only `Missing:`."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        match = LINE.fullmatch(output[0]) if len(output) == 1 else None
        right = bool(match) and match[1] in {"Wrote", "Nothing to change"} and not missing
    return [] if right else [("reply-form", "reply")]


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find a file that isn't `stories.json` in `out`."""
    path = Path(LINE.fullmatch(output[0])[2])  # reply_form holds the line to LINE
    found: Broken = [] if path.name == "stories.json" else [("wrote-lines", output[0])]
    if "out" in inputs and Path(inputs["out"]).resolve() != path.parent.resolve():
        found.append(("wrote-lines", output[0]))
    return found


def moment_of(scenario: dict[str, Any]) -> str:
    """Give a scenario's Given and When as lower case words alone: case and punctuation don't count."""
    return " ".join(re.findall(r"\w+", " ".join([*scenario["given"], *scenario["when"]]).lower()))


def scenarios_of(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List each scenario of a stories file with the action of its story."""
    return [(story["action"], each) for story in doc["stories"] for each in story["scenarios"]]


def first_of(plan: dict[str, Any], milestone: str) -> list[dict[str, Any]]:
    """Give the milestones that come before this one and have requirements, in the plan's order."""
    found = []
    for each in listed(plan, "milestones"):
        if each["id"] == milestone:
            break
        found += [each] if each["requirements"] else []
    return found


def plan_at(path: Path) -> dict[str, Any] | None:
    """Read milestones.json; none unless it fits its schema and has no open-milestones.json beside it."""
    held = checks.read(path)
    ok = checks.fits(PLAN, held) and not (path.parent / "open-milestones.json").exists()
    return held if ok else None


def objects(held: object) -> bool:
    """Tell whether a JSON value is an object whose values are objects."""
    return isinstance(held, dict) and all(isinstance(each, dict) for each in held.values())


def operations(api: dict[str, Any]) -> list[Any]:
    """List the operations of an API whose paths are objects."""
    return [item[method] for item in api["paths"].values() for method in METHODS if method in item]


def operation_whole(api: dict[str, Any], operation: object) -> bool:
    """Tell whether an operation is as failures_in reads it, each `$ref` followed.

    It has an operationId, its requirements are texts, and its responses, their content and their examples are objects.
    """
    if not (isinstance(operation, dict) and isinstance(operation.get("operationId"), str)):
        return False
    if not (checks.texts(operation.get("x-requirements", [])) and objects(operation.get("responses", {}))):
        return False
    media = [each.get("content", {}) for each in checks.responses(api, operation).values()]
    return all(map(objects, media)) and all(objects(one.get("examples", {})) for each in media for one in each.values())


def api_whole(api: object) -> bool:
    """Tell whether an API is as failures_in reads it: its paths are objects, and so is each of their operations."""
    if not (isinstance(api, dict) and objects(api.get("paths"))):
        return False
    return all(operation_whole(api, each) for each in operations(api))


def codes_of(api: dict[str, Any], response: dict[str, Any]) -> list[tuple[str, bool]]:
    """List each example of a response by its code, and whether a part breaking is behind it; `$ref`s are followed."""
    media = response.get("content", {}).values()
    return [(name, "x-failure" in each) for one in media for name, each in checks.named_examples(api, one).items()]


def failures_in(api: dict[str, Any]) -> list[tuple[str, set[str], bool]]:
    """List each failure of a whole API: `<operationId>.<code>`, its operation's requirements, and if a part broke."""
    found = []
    for operation in operations(api):
        wanted = set(operation.get("x-requirements", []))
        for status, response in checks.responses(api, operation).items():
            if status[:1] in {"4", "5"}:
                found += [
                    (f"{operation['operationId']}.{code}", wanted, broke) for code, broke in codes_of(api, response)
                ]
    return found


class Given(checks.Given):
    """The inputs the check was given, read: and the plan, the milestone, and the stories of earlier milestones."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read what the base reads, and `milestones` and `earlier`."""
        super().__init__(inputs, step)
        self.plan = plan_at(Path(inputs["milestones"])) if "milestones" in inputs else None
        self.earlier = [checks.read(Path(each)) for each in inputs.get("earlier", "").split()]

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the folder's system.json; none unless it is whole, with no open question, and each API whole."""
        held = checks.system_of(path / "system.json")
        if held is None or any(path.glob("open-*.json")):
            return None
        apis = {*path.glob("api-*.json"), *(path / f"api-{name}.json" for name in checks.called_over_http(held))}
        return held if all(api_whole(checks.read(each)) for each in apis) else None

    def unready(self) -> list[str]:
        """Name each input given that can't be used as `## In` says."""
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
        """Tell whether `earlier` holds other than one stories file for each milestone before this one."""
        if self.plan is None or self.inputs.get("milestone") not in [
            each["id"] for each in listed(self.plan, "milestones")
        ]:
            return False
        return len(first_of(self.plan, self.inputs["milestone"])) != len(self.earlier)

    def shown_before(self) -> list[dict[str, Any]]:
        """Give the stories files of the earlier milestones that can be read."""
        return [each for each in self.earlier if checks.fits(STORIES, each)]


def apis_of(system: Path) -> list[tuple[str, set[str], bool]]:
    """List the failures of every API in the technical design's folder."""
    found = []
    for path in sorted(system.glob("api-*.json")):
        found += failures_in(checks.read(path))
    return found


def steps_form(doc: dict[str, Any]) -> Broken:
    """Find a step that starts with its keyword: the keyword is the key's, and `And` is what the reader adds."""
    return [
        ("steps-form", f"{each['name']}: {step}")
        for _, each in scenarios_of(doc)
        for kind in ("given", "when", "then")
        for step in each[kind]
        if KEYWORD.match(step.strip())
    ]


def unique_names(doc: dict[str, Any], before: list[dict[str, Any]]) -> Broken:
    """Find two stories with one action, and two scenarios with one name, here or in an earlier milestone."""
    actions = [story["action"].strip().lower() for story in doc["stories"]]
    found: Broken = [("unique-names", name) for name in sorted({each for each in actions if actions.count(each) > 1})]
    names = [each["name"].strip().lower() for _, each in scenarios_of(doc)]
    seen = [each["name"].strip().lower() for held in before for _, each in scenarios_of(held)]
    return found + [
        ("unique-names", name) for name in sorted({each for each in names if names.count(each) > 1 or each in seen})
    ]


def names_plain(doc: dict[str, Any]) -> Broken:
    """Find a name that holds an id or a number that numbers the scenario."""
    return [("names-plain", each["name"]) for _, each in scenarios_of(doc) if NUMBERED.search(each["name"])]


def moments_differ(doc: dict[str, Any], before: list[dict[str, Any]]) -> Broken:
    """Find two scenarios with one Given and When, here or in an earlier milestone."""
    moments = [moment_of(each) for _, each in scenarios_of(doc)]
    seen = {moment_of(each) for held in before for _, each in scenarios_of(held)}
    return [
        ("moments-differ", each["name"])
        for (_, each), moment in zip(scenarios_of(doc), moments, strict=True)
        if moments.count(moment) > 1 or moment in seen
    ]


def requirements_known(doc: dict[str, Any], given: Given) -> Broken:
    """Find a requirement id a scenario names that requirements.json lacks."""
    if given.requirements is None:
        return []
    known = {each["id"] for each in given.requirements["requirements"]}
    named = {name for _, each in scenarios_of(doc) for name in each["requirements"]}
    return [("requirements-known", name) for name in sorted(named - known)]


def milestone_of(given: Given, doc: dict[str, Any]) -> dict[str, Any] | None:
    """Give the plan's milestone these stories are for."""
    found = [each for each in listed(given.plan, "milestones") if each["id"] == given.inputs.get("milestone")]
    return found[0] if found and doc["milestone"] == found[0]["id"] else None


def requirements_shown(doc: dict[str, Any], given: Given) -> Broken:
    """Find a requirement of the milestone no scenario shows, and a scenario that shows one of another milestone."""
    here = milestone_of(given, doc)
    if here is None:
        return []
    named = {name for _, each in scenarios_of(doc) for name in each["requirements"]}
    return [("requirements-shown", name) for name in sorted(set(here["requirements"]) ^ named)]


def failures_shown(doc: dict[str, Any], given: Given) -> Broken:
    """Find a failure of a built endpoint no scenario shows, and a failure named that no API has or a part's break."""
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
    """Find a screen that isn't a screen of board.json, and an empty one where a requirement has a screen."""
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
    """Find a pair of a word and a quote that isn't exact, no want or comment on the stories backs, or is replaced."""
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


def no_ruled_out(doc: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a term `wants` rules out in the stories."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = list(checks.strings(doc))
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def against_files(doc: dict[str, Any], given: Given) -> Broken:
    """Find what is wrong with stories that fit their schema, as far as the inputs given let it be seen."""
    before = given.shown_before()
    found = unique_names(doc, before) + names_plain(doc) + moments_differ(doc, before) + steps_form(doc)
    if given.requirements is not None and doc["app"] != given.requirements["app"]:
        found.append(("stories-form", f"app: {doc['app']}"))
    if "milestone" in given.inputs and doc["milestone"] != given.inputs["milestone"]:
        found.append(("stories-form", f"milestone: {doc['milestone']}"))
    found += requirements_known(doc, given) + screens_good(doc, given) + rests_good(doc, given)
    found += failures_shown(doc, given) if given.plan is not None else []
    found += requirements_shown(doc, given) if given.plan is not None else []
    return found + (no_ruled_out(doc, given.wants) if given.wants is not None else [])


def written(output: list[str], given: Given) -> Broken:
    """Find what is wrong with the files the reply names."""
    path = checks.written_by(output)
    doc = checks.read(path) if path else None
    found: Broken = [] if doc is not None else [("files-there", path)]
    if doc is None or not checks.fits(STORIES, doc):
        return found + ([("stories-form", path)] if doc is not None else [])
    found += against_files(doc, given)
    rests = [rest for _, each in scenarios_of(doc) for rest in each["rests"]]
    return found + checks.questions_rested(rests, path.parent / "open-stories.json", OPEN)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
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
