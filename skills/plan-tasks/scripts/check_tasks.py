#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check plan-tasks' reply and the files it writes against the skill's `## Out` section."""

import importlib.util
import itertools
import sys
from pathlib import Path
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
TASKS, OPEN = HERE / "tasks.schema.json", HERE / "open-tasks.schema.json"
STORIES = HERE.parent / "write-stories" / "stories.schema.json"
LINE = checks.LINE
listed = checks.listed
MOST_LINES = 400
SHORTEST_WALK = 2  # a journey walks at least two scenarios, unless the milestone has only one
NO_KINDS = {"foundation", "scenarios", "piece"}  # the kinds of task that have no journeys and no chaos tests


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
    """Report tasks that aren't `tasks.json` in `out`, and a page that isn't `tasks.html` next to them."""
    tasks, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form makes both match LINE
    found: Broken = []
    if tasks.name != "tasks.json":
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != tasks.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != tasks.parent / "tasks.html":
        found.append(("wrote-lines", output[-1]))
    return found


def texts_of(held: object, key: str) -> list[str]:
    """Return the strings in the list under a key of a JSON object, or an empty list if there's no list there."""
    each = held.get(key) if isinstance(held, dict) else None
    return [one for one in each if isinstance(one, str)] if isinstance(each, list) else []


class Given(checks.Given):
    """The inputs the check was given, read in: the design's folder, the plan and the milestone's stories."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read everything the base class reads, plus the milestone's id, the plan and the stories."""
        super().__init__(inputs, step)
        self.milestone = inputs.get("milestone")
        self.milestones = self.milestones_at(Path(inputs["milestones"])) if "milestones" in inputs else None
        self.stories = self.stories_at(Path(inputs["stories"])) if "stories" in inputs else None

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the folder's system.json, or return None if it's incomplete, has an open question or lacks an API."""
        return checks.system_folder(path, drawings=False)

    def milestones_at(self, path: Path) -> dict[str, Any] | None:
        """Read milestones.json the way write-stories' check does, or return None if it can't be used.

        It can't be used when it doesn't fit its schema, there's an open-milestones.json next to it, or it doesn't have
        the milestone.
        """
        held = checks.plan_at(path)
        ids = [one["id"] for one in held["milestones"]] if held is not None else []
        return held if held is not None and (self.milestone is None or self.milestone in ids) else None

    def stories_at(self, path: Path) -> dict[str, Any] | None:
        """Read stories.json, or return None if it can't be used.

        It can't be used when it doesn't fit write-stories' schema, the stories are another milestone's, or there's an
        open-stories.json next to it.
        """
        held = checks.read(path)
        mine = self.milestone is None or (isinstance(held, dict) and held.get("milestone") == self.milestone)
        whole = checks.fits(STORIES, held) and mine
        return held if whole and not (path.parent / "open-stories.json").exists() else None

    def unready(self) -> list[str]:
        """List each input that was given but can't be used the way `## In` says."""
        found = super().unready()
        found += ["milestones"] if "milestones" in self.inputs and self.milestones is None else []
        return found + (["stories"] if "stories" in self.inputs and self.stories is None else [])


class Plan:
    """The tasks, indexed for the rules: their order, which are merged, and what each one waits on."""

    def __init__(self, doc: dict[str, Any], merged: set[str]) -> None:
        """Index the tasks by their ids and by their positions in the list."""
        self.doc = doc
        self.merged = merged
        self.tasks = listed(doc, "tasks")
        self.live = [each for each in self.tasks if each["id"] not in merged]
        self.by_id = {each["id"]: each for each in self.tasks}
        self.place = {each["id"]: place for place, each in enumerate(self.tasks)}

    def reaches(self, name: str) -> set[str]:
        """Return the ids of the tasks a task waits on, directly or through other tasks."""
        seen: set[str] = set()
        todo = [name]
        while todo:
            for each in self.by_id.get(todo.pop(), {}).get("waits", []):
                if each not in seen:
                    seen.add(each)
                    todo.append(each)
        return seen


def journeys_of(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return every journey of these tasks."""
    return [journey for each in tasks for journey in each["journeys"]]


def names_of(tasks: list[dict[str, Any]]) -> list[str]:
    """Return the names of these tasks, their journeys, their chaos tests and their own scenarios."""
    found = [each["name"] for each in tasks]
    for each in tasks:
        found += [thing["name"] for key in ("journeys", "chaos", "own") for thing in each[key]]
    return found


def unique_names(plan: Plan) -> Broken:
    """Report an id that two tasks share, and a name that's used twice."""
    ids = [each["id"] for each in plan.tasks]
    names = names_of(plan.tasks)
    found: Broken = [("unique-names", name) for name in sorted({name for name in ids if ids.count(name) > 1})]
    return found + [("unique-names", name) for name in sorted({name for name in names if names.count(name) > 1})]


def names_plain(plan: Plan) -> Broken:
    """Report each name that contains an id or a count, in the tasks that aren't merged yet."""
    return [("names-plain", name) for name in names_of(plan.live) if checks.numbered(name)]


def scenarios_placed(plan: Plan, names: set[str]) -> Broken:
    """Report a scenario in no task or in two unmerged ones, and a scenario name the stories don't have."""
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


def untested(each: dict[str, Any]) -> bool:
    """Return whether a task lacks the tests its kind calls for, or lists tests that its kind doesn't have.

    Every task but a `change` has at least one test. A foundation lists no scenario from the stories, and a piece at
    most one. A journeys task lists none, and has a journey or a chaos test. Only a journeys task or a change lists
    journeys and chaos tests.
    """
    kind, scenarios, walks = each["kind"], len(each["scenarios"]), bool(each["journeys"] or each["chaos"])
    return (
        (kind != "change" and not (scenarios or each["own"] or walks))
        or (kind in NO_KINDS and walks)
        or (kind == "foundation" and scenarios > 0)
        or (kind == "piece" and scenarios > 1)
        or (kind == "journeys" and (scenarios > 0 or not walks))
    )


def task_tested(plan: Plan) -> Broken:
    """Report each task not yet merged that lacks the tests its kind calls for, or lists ones its kind doesn't have."""
    return [("task-tested", each["id"]) for each in plan.live if untested(each)]


def size_limit(plan: Plan) -> Broken:
    """Report each unmerged task that changes more than 400 source lines, or more than the owner's higher limit."""
    return [
        ("size-limit", each["id"])
        for each in plan.live
        if each["lines"] > each.get("limit", {}).get("lines", MOST_LINES)
    ]


def limit_said(plan: Plan, held: list[dict[str, str]]) -> Broken:
    """Report a task whose higher limit doesn't quote the owner's words exactly."""
    said = {each["id"]: each["words"] for each in held}
    return [
        ("size-limit", f"{each['id']}: {each['limit']['word']}")
        for each in plan.live
        if "limit" in each and each["limit"]["quote"] not in said.get(each["limit"]["word"], "")
    ]


def waits_before(plan: Plan) -> Broken:
    """Report a task that waits on one that isn't before it, and a task after the first that waits on nothing."""
    found: Broken = []
    for place, each in enumerate(plan.tasks):
        before = all(plan.place.get(name, place) < place for name in each["waits"])
        if not before or (place > 0 and not each["waits"]):
            found.append(("waits-before", each["id"]))
    return found


def parts_known(plan: Plan, system: dict[str, Any], milestones: dict[str, Any]) -> Broken:
    """Report a part a task lists or mocks that the design doesn't have, or that a later milestone adds."""
    each = listed(milestones, "milestones")
    here = (
        [one["id"] for one in each].index(plan.doc["milestone"])
        if plan.doc["milestone"] in {one["id"] for one in each}
        else -1
    )
    added = {name for one in each[: here + 1] for name in one["adds"]}
    known, _ = checks.design_names(system)
    found: Broken = []
    for task in plan.live:
        named = [*task["parts"], *(fake["part"] for fake in task["fakes"])]
        found += [("parts-known", f"{task['id']}: {name}") for name in named if name not in known or name not in added]
    return found


def foundation_only(plan: Plan) -> Broken:
    """Report milestone 0 if its only task isn't a foundation, and any other milestone that has a foundation."""
    kinds = [each["kind"] for each in plan.tasks]
    right = kinds == ["foundation"] if plan.doc["milestone"] == "M0" else "foundation" not in kinds
    return [] if right else [("foundation-only", plan.doc["milestone"])]


def mock_until(plan: Plan) -> Broken:
    """Report a mock whose `until` isn't a later task that lists the part and waits on the task with the mock."""
    found: Broken = []
    for each in plan.live:
        for fake in each["fakes"]:
            later = plan.by_id.get(fake["until"])
            right = later is not None and plan.place[later["id"]] > plan.place[each["id"]]
            right = right and fake["part"] in later["parts"]
            if not right or each["id"] not in plan.reaches(fake["until"]):
                found.append(("mock-until", f"{each['id']}: {fake['part']}"))
    return found


def inside(small: list[str], big: list[str]) -> bool:
    """Return whether one walk appears, step for step and in order, inside another."""
    return any(big[place : place + len(small)] == small for place in range(len(big) - len(small) + 1))


def part_of_another(plan: Plan) -> Broken:
    """Report a journey in an unmerged task whose walk is part of another journey's."""
    every = journeys_of(plan.tasks)
    return [
        ("flows-walked", journey["name"])
        for journey in journeys_of(plan.live)
        if any(other is not journey and inside(journey["scenarios"], other["scenarios"]) for other in every)
    ]


def flows_walked(plan: Plan, flows: set[str] | None, names: set[str] | None) -> Broken:
    """Report a flow with no journey, and a journey that's too short or uses a flow or scenario this milestone lacks."""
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
    """Report a scenario that shows a failure and that no journey walks, and a journey that ends on such a scenario."""
    walked = {step for journey in journeys_of(plan.tasks) for step in journey["scenarios"]}
    found: Broken = [("failures-walked", name) for name in sorted(failing - walked)]
    for journey in journeys_of(plan.live):
        if len(journey["scenarios"]) > 1 and journey["scenarios"][-1] in failing:
            found.append(("failures-walked", journey["name"]))
    return found


def last_places(system: dict[str, Any], milestones: dict[str, Any]) -> dict[str, int]:
    """Return, for each failure, the position of the last milestone that adds an arrow the failure can come from."""
    place_of = {name: place for place, one in enumerate(listed(milestones, "milestones")) for name in one["arrows"]}
    arrows = [*listed(system, "arrows"), *(arrow for box in listed(system, "boxes") for arrow in listed(box, "arrows"))]
    last: dict[str, int] = {}
    for arrow in arrows:
        if str(arrow.get("id")) in place_of:
            for failure in texts_of(arrow, "failures"):
                last[failure] = max(last.get(failure, -1), place_of[str(arrow["id"])])
    return last


def chaos_per_failure(plan: Plan, system: dict[str, Any], milestones: dict[str, Any]) -> Broken:
    """Report a failure with more than one chaos test, and a chaos test in a milestone that isn't the failure's own.

    A failure's own milestone is the one that adds the last arrow it can come from. Only a failure that a requirement
    or an accepted proposal names gets a chaos test at all, which chaos_named() checks.
    """
    ids = [one["id"] for one in listed(milestones, "milestones")]
    if plan.doc["milestone"] not in ids:
        return []
    last = last_places(system, milestones)
    here = {
        str(each.get("id"))
        for each in listed(system, "failures")
        if last.get(str(each.get("id"))) == ids.index(plan.doc["milestone"])
    }
    tests = [test["failure"] for each in plan.tasks for test in each["chaos"]]
    found: Broken = [("chaos-per-failure", name) for name in sorted(set(tests)) if tests.count(name) > 1]
    others = [test["failure"] for each in plan.live for test in each["chaos"] if test["failure"] not in here]
    return found + [("chaos-per-failure", name) for name in sorted(set(others))]


def mentions(text: str, failure: dict[str, Any] | None) -> bool:
    """Return whether a text mentions a failure, by its id, such as `X1`, or by the words that say when it happens.

    When the design doesn't have the failure, there's nothing to compare with, so the text counts as mentioning it.
    """
    if failure is None:
        return True
    when = str(failure.get("when", "")).strip().rstrip(".").lower()
    return checks.holds(text, str(failure.get("id"))) or (bool(when) and when in text.lower())


def chaos_named(plan: Plan, given: Given) -> Broken:
    """Report a chaos test whose failure isn't mentioned by what its `named_by` points to.

    Each entry of its `named_by` is a requirement in the plan, or a quote from an answer in which the owner accepted a
    proposal. The requirement's text, or the answer's proposal and words, must mention the failure by its id or by the
    words that say when it happens. Only what the given inputs can show is checked.
    """
    known = {each for one in listed(given.milestones, "milestones") for each in texts_of(one, "requirements")}
    texts = {each["id"]: str(each.get("text", "")) for each in listed(given.requirements, "requirements")}
    answers = {each["id"]: each for each in given.words or [] if each["kind"] == "answer"}
    failures = {str(each.get("id")): each for each in listed(given.system, "failures")}
    found: Broken = []
    for test in (test for each in plan.live for test in each["chaos"]):
        failure = failures.get(test["failure"])
        for named in test["named_by"]:
            if "requirement" in named:
                wrong = given.milestones is not None and named["requirement"] not in known
                text = texts.get(named["requirement"])
                wrong = wrong or (text is not None and not mentions(text, failure))
            else:
                answer = answers.get(named["word"], {})
                proposal = f"{answer.get('about', '')} {answer.get('words', '')}"
                wrong = given.words is not None and named["quote"] not in answer.get("words", "")
                wrong = wrong or (bool(answer) and not mentions(proposal, failure))
            if wrong:
                found.append(("chaos-named", f"{test['name']}: {named.get('requirement', named.get('word'))}"))
    return found


def no_ruled_out(plan: Plan, wants: dict[str, Any]) -> Broken:
    """Report each term ruled out in `wants` that a task that isn't merged yet uses anywhere."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = [text for each in plan.live for text in checks.strings(each)]
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def journeys_last(plan: Plan) -> Broken:
    """Report each task that a journeys task comes before, or doesn't wait on, other than a change or journeys task."""
    found: Broken = []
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
    """Report a merged task missing from the list, and one whose name isn't the title of its pull request."""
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
    """Report any file the page is made from that's newer than it: the tasks, and the inputs that were given.

    open-tasks.json isn't one of them, because the page doesn't show the questions.
    """
    page = out / "tasks.html"
    if not page.is_file():
        return []
    sources = [out / "tasks.json", out / "stories.json"]
    sources += [Path(inputs[name]) for name in ("stories", "milestones", "words") if name in inputs]
    sources += [Path(inputs["system"]) / "system.json"] if "system" in inputs else []
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def neighbours(plan: Plan, stories: dict[str, Any]) -> Broken:
    """Report a task that shares out scenarios other than neighbours of one story, in the story's order."""
    order = {
        scene["name"]: (place, step)
        for place, story in enumerate(listed(stories, "stories"))
        for step, scene in enumerate(listed(story, "scenarios"))
    }
    found: Broken = []
    for each in plan.live:
        places = [order[name] for name in each["scenarios"] if name in order]
        one_story = len({place for place, _ in places}) <= 1
        in_a_row = all(after[1] == before[1] + 1 for before, after in itertools.pairwise(places))
        if not (one_story and in_a_row):
            found.append(("neighbours", each["id"]))
    return found


def of_stories(plan: Plan, given: Given) -> Broken:
    """Check the tasks against the milestone's stories, and report what's wrong."""
    if given.stories is None:
        return []
    scenes = [scene for story in listed(given.stories, "stories") for scene in listed(story, "scenarios")]
    names = {scene["name"] for scene in scenes}
    failing = {scene["name"] for scene in scenes if texts_of(scene, "failures")}
    return scenarios_placed(plan, names) + failures_walked(plan, failing) + neighbours(plan, given.stories)


def of_design(plan: Plan, given: Given) -> Broken:
    """Check the tasks against the technical design and the plan, and report what's wrong."""
    if given.system is None or given.milestones is None:
        return []
    return parts_known(plan, given.system, given.milestones) + chaos_per_failure(plan, given.system, given.milestones)


def against_files(plan: Plan, given: Given) -> Broken:
    """Check tasks that match their schema against whichever inputs were given, and report what's wrong."""
    found = of_stories(plan, given) + of_design(plan, given) + chaos_named(plan, given)
    found += no_ruled_out(plan, given.wants) if given.wants is not None else []
    found += limit_said(plan, given.words) if given.words is not None else []
    flows = names = None
    if given.milestones is not None and given.milestone is not None:
        mine = next(one for one in listed(given.milestones, "milestones") if one["id"] == given.milestone)
        flows = {flow["name"] for flow in listed(mine, "flows")}
    if given.stories is not None:
        names = {scene["name"] for story in listed(given.stories, "stories") for scene in listed(story, "scenarios")}
    return found + flows_walked(plan, flows, names)


def sound(plan: Plan) -> Broken:
    """Check the tasks on their own, without any input, and report what's wrong."""
    found = unique_names(plan) + names_plain(plan) + task_tested(plan) + size_limit(plan)
    found += waits_before(plan) + foundation_only(plan) + mock_until(plan) + journeys_last(plan)
    return found


def written(output: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Report what's wrong with the files the reply mentions."""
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
    plan = Plan(doc, checks.merged_in(path.parent, listed(doc, "tasks"), "T"))  # t<k>/ is next to tasks.json
    return found + sound(plan) + merged_kept(plan, path.parent) + against_files(plan, given)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Return each rule the reply breaks, as its id and where it breaks."""
    found = reply_form(output, asks)
    step = f"plan-tasks-{inputs.get('milestone', '').lower()}"  # comments and answers on the tasks are filed under it
    given = Given(inputs, step)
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
