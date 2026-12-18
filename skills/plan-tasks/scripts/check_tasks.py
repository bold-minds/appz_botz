#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of plan-tasks and the files it writes, as the skill's `## Out` says it."""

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
TASKS, OPEN = HERE / "tasks.schema.json", HERE / "open-tasks.schema.json"
STEP = "plan-tasks"  # the step whose comments and answers are about the tasks
LINE = checks.LINE
listed = checks.listed
NUMBERED = re.compile(
    r"\b[A-Z][0-9]+\b|\b[0-9]+-[0-9]+\b|\b(?:part|scenario) [0-9]+\b|\b[0-9]+ of [0-9]+\b", re.IGNORECASE
)
TASK_NUMBER = re.compile(r"T([0-9]+)")
MOST_LINES = 400
SHORTEST_WALK = 2  # a journey walks two scenarios, unless the milestone has only one
NO_KINDS = {"foundation", "scenarios", "piece"}  # the kinds that list no journey and no chaos test


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the ways to reply this is."""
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
    """Find tasks that aren't `tasks.json` in `out`, and a page that isn't `tasks.html` beside it."""
    tasks, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form holds both to LINE
    found: Broken = []
    if tasks.name != "tasks.json":
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != tasks.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != tasks.parent / "tasks.html":
        found.append(("wrote-lines", output[-1]))
    return found


def design_names(system: dict[str, Any]) -> set[str]:
    """Give the names of the boxes and parts of the design."""
    boxes = listed(system, "boxes")
    return {str(each.get("name")) for each in boxes} | {
        str(part.get("name")) for box in boxes for part in listed(box, "parts")
    }


def texts_of(held: object, key: str) -> list[str]:
    """Give the texts a JSON object holds in a list under a key; empty when it holds anything else there."""
    each = held.get(key) if isinstance(held, dict) else None
    return [one for one in each if isinstance(one, str)] if isinstance(each, list) else []


class Given(checks.Given):
    """The inputs the check was given, read: the design's folder, the milestones and the milestone's stories."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read each input given, and the milestone's id."""
        super().__init__(inputs, step)
        self.milestone = inputs.get("milestone")
        self.milestones = self.milestones_at(Path(inputs["milestones"])) if "milestones" in inputs else None
        self.stories = self.stories_at(Path(inputs["stories"])) if "stories" in inputs else None

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the folder's system.json; none unless it is whole, with no open question and its APIs."""
        held = checks.system_of(path / "system.json")
        if held is None or any(path.glob("open-*.json")):
            return None
        needed = [path / f"api-{name}.json" for name in checks.called_over_http(held)]
        return held if all(each.is_file() for each in needed) else None

    def milestones_at(self, path: Path) -> dict[str, Any] | None:
        """Read milestones.json, or return None if it's incomplete or doesn't have the milestone.

        It's complete when it has a list of milestones, each an object with a string id, `adds` and `arrows` that are
        lists of strings, and flows whose names are strings.
        """
        held = checks.read(path)
        each = listed(held, "milestones")
        whole = isinstance(held, dict) and isinstance(held.get("milestones"), list)
        whole = whole and len(each) == len(held["milestones"]) > 0
        whole = whole and all(
            isinstance(one.get("id"), str)
            and checks.texts(one.get("adds"))
            and checks.texts(one.get("arrows"))
            and all(isinstance(flow.get("name"), str) for flow in listed(one, "flows"))
            for one in each
        )
        has = whole and (self.milestone is None or any(one["id"] == self.milestone for one in each))
        return held if has else None

    def stories_at(self, path: Path) -> dict[str, Any] | None:
        """Read stories.json; none unless its scenarios have names, it is the milestone's, and nothing is open."""
        held = checks.read(path)
        each = [scene for story in listed(held, "stories") for scene in listed(story, "scenarios")]
        whole = bool(each) and all(isinstance(scene.get("name"), str) for scene in each)
        mine = self.milestone is None or (isinstance(held, dict) and held.get("milestone") == self.milestone)
        return held if whole and mine and not (path.parent / "open-stories.json").exists() else None

    def unready(self) -> list[str]:
        """Name each input given that can't be used as `## In` says."""
        found = super().unready()
        found += ["milestones"] if "milestones" in self.inputs and self.milestones is None else []
        return found + (["stories"] if "stories" in self.inputs and self.stories is None else [])


class Plan:
    """The tasks as the rules read them: in order, which are merged, and what each waits on."""

    def __init__(self, doc: dict[str, Any], merged: set[str]) -> None:
        """Index the tasks by id and by place."""
        self.doc = doc
        self.merged = merged
        self.tasks = listed(doc, "tasks")
        self.live = [each for each in self.tasks if each["id"] not in merged]
        self.by_id = {each["id"]: each for each in self.tasks}
        self.place = {each["id"]: place for place, each in enumerate(self.tasks)}

    def reaches(self, name: str) -> set[str]:
        """Give the ids of the tasks a task waits on, directly or through other tasks."""
        seen: set[str] = set()
        todo = [name]
        while todo:
            for each in self.by_id.get(todo.pop(), {}).get("waits", []):
                if each not in seen:
                    seen.add(each)
                    todo.append(each)
        return seen


def journeys_of(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Give each journey of these tasks."""
    return [journey for each in tasks for journey in each["journeys"]]


def merged_in(out: Path, doc: dict[str, Any]) -> set[str]:
    """Give the ids of the tasks merged: `t<k>/pull.json`, beside the tasks, says `merged`."""
    found = set()
    for each in listed(doc, "tasks"):
        number = TASK_NUMBER.fullmatch(str(each.get("id")))
        pulled = checks.read(out / f"t{number[1]}" / "pull.json") if number else None
        if "merged" in checks.strings(pulled):
            found.add(each["id"])
    return found


def names_of(tasks: list[dict[str, Any]]) -> list[str]:
    """Give the names of these tasks, their journeys, their chaos tests and their own scenarios."""
    found = [each["name"] for each in tasks]
    for each in tasks:
        found += [thing["name"] for key in ("journeys", "chaos", "own") for thing in each[key]]
    return found


def unique_names(plan: Plan) -> Broken:
    """Find an id used by two tasks, and a name used twice."""
    ids = [each["id"] for each in plan.tasks]
    names = names_of(plan.tasks)
    found: Broken = [("unique-names", name) for name in sorted({name for name in ids if ids.count(name) > 1})]
    return found + [("unique-names", name) for name in sorted({name for name in names if names.count(name) > 1})]


def plain_names(plan: Plan) -> Broken:
    """Find a name, of a task not merged, that holds an id or a number."""
    return [("plain-names", name) for name in names_of(plan.live) if NUMBERED.search(name)]


def scenarios_placed(plan: Plan, names: set[str]) -> Broken:
    """Find a scenario of the stories in no task, or in two that aren't merged, and a name the stories lack."""
    holders: dict[str, set[str]] = {}
    for each in plan.tasks:
        for name in each["scenarios"]:
            holders.setdefault(name, set()).add(each["id"])
    found: Broken = []
    for name in sorted(names):
        held = holders.get(name, set())
        if not held or len(held - plan.merged) > 1:
            found.append(("scenarios-placed", name))
    for each in plan.live:
        found += [("scenarios-placed", name) for name in each["scenarios"] if name not in names]
    return found


def task_tested(plan: Plan) -> Broken:
    """Find a task, but a `change`, with no scenario, own scenario, journey or chaos test."""
    return [
        ("task-tested", each["id"])
        for each in plan.live
        if each["kind"] != "change" and not (each["scenarios"] or each["own"] or each["journeys"] or each["chaos"])
    ]


def kind_broken(each: dict[str, Any]) -> bool:
    """Tell whether a task lists what its kind doesn't hold."""
    kind, scenarios, tests = each["kind"], len(each["scenarios"]), bool(each["journeys"] or each["chaos"])
    return (
        (kind in NO_KINDS and tests)
        or (kind == "foundation" and scenarios > 0)
        or (kind == "piece" and scenarios > 1)
        or (kind == "journeys" and (scenarios > 0 or not tests))
    )


def kinds_hold(plan: Plan) -> Broken:
    """Find a task that lists what its kind doesn't hold."""
    return [("kinds-hold", each["id"]) for each in plan.live if kind_broken(each)]


def size_limit(plan: Plan) -> Broken:
    """Find a task of more than 400 lines."""
    return [("size-limit", each["id"]) for each in plan.live if each["lines"] > MOST_LINES]


def waits_before(plan: Plan) -> Broken:
    """Find a task that waits on one that isn't before it, and a task but the first that waits on none."""
    found: Broken = []
    for place, each in enumerate(plan.tasks):
        before = all(plan.place.get(name, place) < place for name in each["waits"])
        if not before or (place > 0 and not each["waits"]):
            found.append(("waits-before", each["id"]))
    return found


def parts_known(plan: Plan, system: dict[str, Any], milestones: dict[str, Any]) -> Broken:
    """Find a part, listed or mocked, that the design lacks or that a later milestone adds."""
    each = listed(milestones, "milestones")
    here = (
        [one["id"] for one in each].index(plan.doc["milestone"])
        if plan.doc["milestone"] in {one["id"] for one in each}
        else -1
    )
    added = {name for one in each[: here + 1] for name in one["adds"]}
    known = design_names(system)
    found: Broken = []
    for task in plan.live:
        named = [*task["parts"], *(fake["part"] for fake in task["fakes"])]
        found += [("parts-known", f"{task['id']}: {name}") for name in named if name not in known or name not in added]
    return found


def foundation_only(plan: Plan) -> Broken:
    """Find a milestone 0 that isn't one foundation, and a foundation in another milestone."""
    kinds = [each["kind"] for each in plan.tasks]
    right = kinds == ["foundation"] if plan.doc["milestone"] == "M0" else "foundation" not in kinds
    return [] if right else [("foundation-only", plan.doc["milestone"])]


def mock_until(plan: Plan) -> Broken:
    """Find a mock whose part its task doesn't list, or whose `until` isn't a later task that lists the part."""
    found: Broken = []
    for each in plan.live:
        for fake in each["fakes"]:
            later = plan.by_id.get(fake["until"])
            right = fake["part"] in each["parts"] and later is not None
            right = right and plan.place[later["id"]] > plan.place[each["id"]] and fake["part"] in later["parts"]
            if not right or each["id"] not in plan.reaches(fake["until"]):
                found.append(("mock-until", f"{each['id']}: {fake['part']}"))
    return found


def inside(small: list[str], big: list[str]) -> bool:
    """Tell whether a walk is a run of steps of another."""
    return any(big[place : place + len(small)] == small for place in range(len(big) - len(small) + 1))


def part_of_another(plan: Plan) -> Broken:
    """Find a journey, of a task not merged, whose walk is part of another journey's."""
    every = journeys_of(plan.tasks)
    return [
        ("flows-walked", journey["name"])
        for journey in journeys_of(plan.live)
        if any(other is not journey and inside(journey["scenarios"], other["scenarios"]) for other in every)
    ]


def flows_walked(plan: Plan, flows: set[str] | None, names: set[str] | None) -> Broken:
    """Find a flow with no journey, a journey of another flow or of scenarios the stories lack, and a walk too short."""
    found = part_of_another(plan)
    if flows is not None:
        walked = {journey["flow"] for journey in journeys_of(plan.tasks)}
        found += [("flows-walked", flow) for flow in sorted(flows - walked)]
        found += [("flows-walked", j["name"]) for j in journeys_of(plan.live) if j["flow"] not in flows]
    if names is not None:
        for journey in journeys_of(plan.live):
            steps = journey["scenarios"]
            if any(step not in names for step in steps) or (len(steps) < SHORTEST_WALK <= len(names)):
                found.append(("flows-walked", journey["name"]))
    return found


def failures_walked(plan: Plan, failing: set[str]) -> Broken:
    """Find a scenario that shows a failure that no journey walks, and a journey that ends on one."""
    walked = {step for journey in journeys_of(plan.tasks) for step in journey["scenarios"]}
    found: Broken = [("failures-walked", name) for name in sorted(failing - walked)]
    for journey in journeys_of(plan.live):
        if len(journey["scenarios"]) > 1 and journey["scenarios"][-1] in failing:
            found.append(("failures-walked", journey["name"]))
    return found


def last_places(system: dict[str, Any], milestones: dict[str, Any]) -> dict[str, int]:
    """Give, for each failure, the place of the last milestone that adds an arrow it can come from."""
    place_of = {name: place for place, one in enumerate(listed(milestones, "milestones")) for name in one["arrows"]}
    arrows = [*listed(system, "arrows"), *(arrow for box in listed(system, "boxes") for arrow in listed(box, "arrows"))]
    last: dict[str, int] = {}
    for arrow in arrows:
        if str(arrow.get("id")) in place_of:
            for failure in texts_of(arrow, "failures"):
                last[failure] = max(last.get(failure, -1), place_of[str(arrow["id"])])
    return last


def chaos_per_failure(plan: Plan, system: dict[str, Any], milestones: dict[str, Any]) -> Broken:
    """Find a failure whose last arrow is added here with no chaos test or two, and a chaos test of any other."""
    ids = [one["id"] for one in listed(milestones, "milestones")]
    if plan.doc["milestone"] not in ids:
        return []
    last = last_places(system, milestones)
    owed = {
        str(each.get("id"))
        for each in listed(system, "failures")
        if last.get(str(each.get("id"))) == ids.index(plan.doc["milestone"])
    }
    tests = [test["failure"] for each in plan.tasks for test in each["chaos"]]
    found: Broken = [("chaos-per-failure", name) for name in sorted(owed) if tests.count(name) != 1]
    others = [test["failure"] for each in plan.live for test in each["chaos"] if test["failure"] not in owed]
    return found + [("chaos-per-failure", name) for name in sorted(set(others))]


def journeys_last(plan: Plan) -> Broken:
    """Find a milestone but 0 with no `journeys` task, and one not after, and not waiting on, the other tasks."""
    found: Broken = []
    if plan.doc["milestone"] != "M0" and not any(each["kind"] == "journeys" for each in plan.tasks):
        found.append(("journeys-last", plan.doc["milestone"]))
    others = [each for each in plan.live if each["kind"] not in {"journeys", "change"}]
    for each in (task for task in plan.live if task["kind"] == "journeys"):
        waited = plan.reaches(each["id"])
        found += [
            ("journeys-last", f"{each['id']}: {other['id']}")
            for other in others
            if plan.place[other["id"]] > plan.place[each["id"]] or other["id"] not in waited
        ]
    return found


def merged_kept(plan: Plan, out: Path) -> Broken:
    """Find a merged task gone from the list, and one whose name isn't the title of its pull request."""
    found: Broken = []
    for pulled in sorted(out.glob("t[0-9]*/pull.json")):
        number = pulled.parent.name[1:]
        if "merged" in checks.strings(checks.read(pulled)) and f"T{number}" not in plan.by_id:
            found.append(("merged-kept", f"T{number}"))
    for each in plan.tasks:
        if each["id"] in plan.merged:
            made = checks.read(out / f"t{each['id'][1:]}" / "pr.json")
            if not isinstance(made, dict) or made.get("title") != each["name"]:
                found.append(("merged-kept", each["id"]))
    return found


def page_fresh(out: Path, inputs: dict[str, str]) -> Broken:
    """Find a file the page is made from that is newer than it: the tasks, and the inputs given.

    open-tasks.json is none of them: the page doesn't show the questions.
    """
    page = out / "tasks.html"
    if not page.is_file():
        return []
    sources = [out / "tasks.json", out / "stories.json"]
    sources += [Path(inputs[name]) for name in ("stories", "milestones", "words") if name in inputs]
    sources += [Path(inputs["system"]) / "system.json"] if "system" in inputs else []
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def of_stories(plan: Plan, given: Given) -> Broken:
    """Find what is wrong with the tasks next to the milestone's stories."""
    if given.stories is None:
        return []
    scenes = [scene for story in listed(given.stories, "stories") for scene in listed(story, "scenarios")]
    names = {scene["name"] for scene in scenes}
    failing = {scene["name"] for scene in scenes if texts_of(scene, "failures")}
    return scenarios_placed(plan, names) + failures_walked(plan, failing)


def of_design(plan: Plan, given: Given) -> Broken:
    """Find what is wrong with the tasks next to the technical design and the milestones."""
    if given.system is None or given.milestones is None:
        return []
    return parts_known(plan, given.system, given.milestones) + chaos_per_failure(plan, given.system, given.milestones)


def against_files(plan: Plan, given: Given) -> Broken:
    """Find what is wrong with tasks that are sound, as far as the inputs given let it be seen."""
    found = of_stories(plan, given) + of_design(plan, given)
    flows = names = None
    if given.milestones is not None and given.milestone is not None:
        mine = next(one for one in listed(given.milestones, "milestones") if one["id"] == given.milestone)
        flows = {flow["name"] for flow in listed(mine, "flows")}
    if given.stories is not None:
        names = {scene["name"] for story in listed(given.stories, "stories") for scene in listed(story, "scenarios")}
    return found + flows_walked(plan, flows, names)


def sound(plan: Plan) -> Broken:
    """Find what is wrong with the tasks as they are, with no input."""
    found = unique_names(plan) + plain_names(plan) + task_tested(plan) + kinds_hold(plan) + size_limit(plan)
    found += waits_before(plan) + foundation_only(plan) + mock_until(plan) + journeys_last(plan)
    return found


def written(output: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Find what is wrong with the files the reply names."""
    path = checks.written_by(output)
    if path is None:
        return []
    doc = checks.read(path)
    page = checks.text_of(path.parent / "tasks.html")
    found: Broken = [] if doc is not None else [("files-there", path)]
    found += [] if page is not None else [("files-there", path.parent / "tasks.html")]
    found += page_fresh(path.parent, inputs)
    if doc is None or not checks.fits(TASKS, doc):
        return found + ([("tasks-form", path)] if doc is not None else [])
    plan = Plan(doc, merged_in(path.parent, doc))
    if "milestone" in inputs and doc["milestone"] != inputs["milestone"]:
        found.append(("milestone-named", doc["milestone"]))
    return found + sound(plan) + merged_kept(plan, path.parent) + against_files(plan, given)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks)
    given = Given(inputs, STEP)
    found += checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-tasks.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    return found + wrote_lines(output, inputs) + written(output, inputs, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
