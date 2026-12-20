# Copyright 2026 Bold Minds
"""Code the skills' checks share: reading the files a check is given, and the rules that work the same in every skill.

A check loads this file by its path in the plugin (`tools/checks.py`, next to the skills) as the module `checks`, so the
plugin doesn't need a package of its own. When a function can't read something, it returns None or an empty result
instead of raising an error.
"""

import importlib.util
import json
import re
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import jsonschema

if TYPE_CHECKING:
    from collections.abc import Iterator
    from types import ModuleType

type Broken = list[tuple[str, object]]

KINDS = {"said", "comment", "answer"}  # the kinds of entry in words.json that get sorted
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")  # a reply line giving a file the skill wrote, or its page
QUESTION = re.compile(r"Q(\d+): (.+) Pick: (\S.*)")
HTTP = re.compile(r"\bHTTPS?\b", re.IGNORECASE)  # an arrow's `how` that mentions HTTP or HTTPS as a whole word
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")  # the HTTP methods a path can have
# An id or a count in a name, such as `A4`, `T3`, `01-3`, `part 2` or `scenario 5`. Scenarios and tasks are named in
# plain words, because later steps and the tests refer to them by name.
NUMBERED = re.compile(r"\b[A-Z][0-9]+\b|\b[0-9]+-[0-9]+\b|\b(?:part|scenario) [0-9]+\b", re.IGNORECASE)
SKILLS = Path(__file__).resolve().parents[1] / "skills"
# The schemas of the plan, a milestone's stories and its tasks, which the skills after the ones that write them read
PLAN = SKILLS / "plan-milestones" / "milestones.schema.json"
STORIES = SKILLS / "write-stories" / "stories.schema.json"
TASKS = SKILLS / "plan-tasks" / "tasks.schema.json"


@cache
def load(path: Path) -> ModuleType:
    """Load one of the plugin's modules from its path, and only once."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path: Path) -> Any:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read a JSON file, or return None if it can't be read."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None


def text_of(path: Path) -> str | None:
    """Read a text file, or return None if it can't be read."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError, ValueError:
        return None


def fits(schema: Path, held: Any) -> bool:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Return whether a JSON value matches the JSON schema in the given file."""
    try:
        jsonschema.validate(held, read(schema))
    except jsonschema.ValidationError:
        return False
    return True


def slug(name: str) -> str:
    """Turn a service's name into the form its folder and drawing use: lower case, with hyphens between words.

    Each run of characters other than a-z and 0-9 becomes a single hyphen.
    """
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def strings(held: Any) -> Iterator[str]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Go through every string inside a JSON value, leaving out object keys.

    Yields:
        Each string, in the order it appears in the value.

    """
    if isinstance(held, str):
        yield held
    elif isinstance(held, list):
        for each in held:
            yield from strings(each)
    elif isinstance(held, dict):
        for each in held.values():
            yield from strings(each)


def over_http(arrow: object) -> bool:
    """Return whether an arrow's calls go over HTTP, meaning its `how` mentions HTTP or HTTPS as a whole word."""
    return isinstance(arrow, dict) and bool(HTTP.search(str(arrow.get("how", ""))))


def called_over_http(system: dict[str, Any]) -> set[str]:
    """Return the folder names of the services that a numbered HTTP arrow points to, which are the ones with an API."""
    boxes = [box for box in system.get("boxes", []) if isinstance(box, dict) and box.get("kind") == "service"]
    names = {box.get("name") for box in boxes}
    return {slug(arrow["to"]) for arrow in system.get("arrows", []) if over_http(arrow) and arrow.get("to") in names}


def called_by_calls(system: dict[str, Any]) -> set[str]:
    """Return the folder names of the services that a numbered arrow reaches some other way than over HTTP.

    Those arrows have a `calls` field that says how, and each of those services has an interface that design-api
    designs.
    """
    boxes = [box for box in system.get("boxes", []) if isinstance(box, dict) and box.get("kind") == "service"]
    names = {box.get("name") for box in boxes}
    arrows = [arrow for arrow in system.get("arrows", []) if isinstance(arrow, dict) and "calls" in arrow]
    return {slug(arrow["to"]) for arrow in arrows if arrow.get("to") in names}


def texts(held: object) -> bool:
    """Return whether a JSON value is a list of strings."""
    return isinstance(held, list) and all(isinstance(each, str) for each in held)


def listed(held: object, key: str) -> list[dict[str, Any]]:
    """Return the objects in the list under a key of a JSON object, or an empty list if there's no list there."""
    each = held.get(key) if isinstance(held, dict) else None
    return [one for one in each if isinstance(one, dict)] if isinstance(each, list) else []


def resolve(doc: Any, node: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: an OpenAPI document and a node of it
    """Follow a node's local `$ref`s in an API to what they point to, or return an empty object if one leads nowhere."""
    for _ in range(10):
        if not (isinstance(node, dict) and "$ref" in node):
            break
        target: Any = doc
        for part in str(node["$ref"]).removeprefix("#/").split("/"):
            target = target.get(part.replace("~1", "/").replace("~0", "~")) if isinstance(target, dict) else None
        node = target
    return node if isinstance(node, dict) else {}


def operations(doc: Any) -> list[tuple[str, str, Any]]:  # ruff: ignore[any-type]: an OpenAPI document
    """List every operation in an API as its path, its method and the operation, skipping paths that aren't objects."""
    paths = doc.get("paths") if isinstance(doc, dict) else None
    items = [(path, item) for path, item in paths.items() if isinstance(item, dict)] if isinstance(paths, dict) else []
    return [(path, method, item[method]) for path, item in items for method in METHODS if method in item]


def responses(doc: Any, op: Any) -> dict[str, dict[str, Any]]:  # ruff: ignore[any-type]: an API's nodes
    """Return an operation's responses by status code, following any `$ref` to `#/components/responses/...`."""
    held = op.get("responses") if isinstance(op, dict) else None
    return {status: resolve(doc, each) for status, each in held.items()} if isinstance(held, dict) else {}


def named_examples(doc: Any, media: Any) -> dict[str, dict[str, Any]]:  # ruff: ignore[any-type]: an API's nodes
    """Return a media type object's examples by name, following any `$ref` to `#/components/examples/...`."""
    held = media.get("examples") if isinstance(media, dict) else None
    return {name: resolve(doc, each) for name, each in held.items()} if isinstance(held, dict) else {}


def requirements_ready(path: Path) -> dict[str, Any] | None:
    """Read requirements.json, or return None if it isn't complete or there's an open-requirements.json next to it.

    It's complete when its `app` is a string and its `requirements` and `set_aside` lists contain only well-formed
    entries. A requirement is well formed when its id is a string and its screens are a list of strings. An entry in
    `set_aside` is well formed when its `word`, its `quote` and its `for` (what it's set aside for) are all strings.
    """
    held = read(path)
    lists = (
        isinstance(held, dict)
        and isinstance(held.get("app"), str)
        and isinstance(held.get("requirements"), list)
        and isinstance(held.get("set_aside"), list)
    )
    ok = lists and all(
        isinstance(each, dict) and isinstance(each.get("id"), str) and texts(each.get("screens"))
        for each in held["requirements"]
    )
    ok = ok and all(
        isinstance(each, dict) and texts([each.get("word"), each.get("quote"), each.get("for")])
        for each in held["set_aside"]
    )
    return held if ok and not (path.parent / "open-requirements.json").exists() else None


def design_ready(path: Path) -> bool:
    """Return whether a design folder is ready, meaning it has everything the skills after design-app read from it.

    That's a board.json in which every screen has a string id, a screens folder, and no open-board.json next to them.
    """
    board = read(path / "board.json")
    screens = board.get("screens") if isinstance(board, dict) else None
    listed = isinstance(screens, list) and all(
        isinstance(each, dict) and isinstance(each.get("id"), str) for each in screens
    )
    return listed and (path / "screens").is_dir() and not (path / "open-board.json").exists()


def holds(text: str, term: str) -> bool:
    """Return whether a text contains a term as a whole word or phrase.

    A term in lower case matches in any case. A term with a capital letter, such as an app's name, matches only as
    it is written, so "LINE" doesn't match the everyday word "line". sort-words writes terms the same way.
    """
    words = r"\s+".join(re.escape(word) for word in term.split())
    flags = 0 if term != term.lower() else re.IGNORECASE
    return bool(words) and bool(re.search(rf"(?<!\w){words}(?!\w)", text, flags))


def numbered(name: str) -> bool:
    """Return whether a name contains an id or a count, such as `A4`, `T3`, `01-3`, `part 2` or `scenario 5`."""
    return bool(NUMBERED.search(name))


def entries(path: Path) -> list[dict[str, str]] | None:
    """Read words.json, or return None unless it's a list of entries that each have a string id, kind and words."""
    held = read(path)
    keys = ("id", "kind", "words")
    ok = isinstance(held, list) and all(
        isinstance(each, dict) and all(isinstance(each.get(key), str) for key in keys) for each in held
    )
    return held if ok else None


def pair(each: object) -> bool:
    """Return whether an entry in the `wants` or `replaced` list of wants.json has a string `word` and `quote`."""
    return isinstance(each, dict) and isinstance(each.get("word"), str) and isinstance(each.get("quote"), str)


def among(quote: dict[str, Any], items: list[dict[str, Any]]) -> bool:
    """Return whether a quote of the owner's words is the same want as one of the items, such as those in `replaced`.

    It's the same want when it quotes the same words from the same entry. A short yes to something long backs several
    wants with the same quote, and sort-words tells them apart by `agreed`, the part of the entry's `about` each one
    comes from. So when the quote and the item both have an `agreed`, it has to match as well.
    """
    return any(
        (quote.get("word"), quote.get("quote")) == (each.get("word"), each.get("quote"))
        and ("agreed" not in quote or "agreed" not in each or quote["agreed"] == each["agreed"])
        for each in items
    )


def replaced(quote: dict[str, Any], wants: dict[str, Any]) -> bool:
    """Return whether a quote of the owner's words is a want that wants.json lists as replaced.

    A quote with an `agreed` is replaced when it's among() the replaced items. One without, such as a quote made before
    sort-words wrote `agreed`, can match a replaced line of a long yes and a line that still stands. That's ambiguous,
    so it counts as replaced only when no want that still stands matches it.
    """
    gone = among(quote, wants["replaced"])
    return gone and ("agreed" in quote or not among(quote, wants["wants"]))


def ruling(each: object) -> bool:
    """Return whether an entry in the `ruled_out` list of wants.json has `terms` that are a list of strings."""
    terms = each.get("terms") if isinstance(each, dict) else None
    return isinstance(terms, list) and all(isinstance(term, str) for term in terms)


def wants_of(path: Path) -> dict[str, Any] | None:
    """Read wants.json, or return None if `wants`, `replaced` or `ruled_out` isn't a list of well-formed entries.

    The entries of `wants` and `replaced` must pass pair(), and those of `ruled_out` must pass ruling().
    """
    held = read(path)
    lists = {"wants": pair, "replaced": pair, "ruled_out": ruling}
    ok = isinstance(held, dict) and all(
        isinstance(held.get(name), list) and all(map(right, held[name])) for name, right in lists.items()
    )
    return held if ok else None


def sorting_of(path: Path) -> dict[str, Any] | None:
    """Read sorted.json, or return None if it doesn't have a string `through` and an `asked` list."""
    held = read(path)
    ok = isinstance(held, dict) and isinstance(held.get("through"), str) and isinstance(held.get("asked"), list)
    return held if ok else None


def about(entry: dict[str, str], step: str) -> bool:
    """Return whether an entry in words.json is a comment or an answer about this step's own work."""
    return entry["kind"] in {"comment", "answer"} and entry.get("step") == step


def behind(held: list[dict[str, str]], sorting: dict[str, Any], step: str) -> bool:
    """Return whether the sorting asked the owner something, or stopped before the last entry it has to reach.

    That entry is the last one in words.json of a kind that gets sorted, not counting comments and answers about this
    step's own work. If the sorting reaches a later entry than that, it's ahead, not behind.
    """
    sortable = [place for place, each in enumerate(held) if each["kind"] in KINDS and not about(each, step)]
    reached = [place for place, each in enumerate(held) if each["id"] == sorting["through"]]
    return bool(sorting["asked"]) or max(reached, default=-1) < max(sortable, default=-1)


def questions_rested(rests: list[dict[str, str]], path: Path, schema: Path) -> Broken:
    """Find each question named in `rests` (what a choice is based on) that the file of open questions doesn't have.

    The file may have other questions as well.
    """
    held = read(path)
    asked = {each["id"] for each in held["questions"]} if fits(schema, held) else set()
    named = {rest["question"] for rest in rests if "question" in rest}
    return [("open-form", question) for question in sorted(named - asked)]


def open_form(asks: list[str], path: Path, schema: Path) -> Broken:
    """Check that the file of open questions contains exactly the reply's questions and no others; flag it if not."""
    questions = [match.groups() for line in asks if (match := QUESTION.fullmatch(line))]
    if not questions:
        return [("open-form", path)] if path.exists() else []
    held = read(path)
    right = fits(schema, held) and [(f"Q{n}", text, pick) for n, text, pick in questions] == [
        (each["id"], each["question"], each["pick"]) for each in held["questions"]
    ]
    return [] if right else [("open-form", path)]


def written_by(output: list[str]) -> Path | None:
    """Return the file named on the reply's first line (`Wrote:` or `Nothing to change:`), or None if there's none."""
    match = LINE.fullmatch(output[0]) if output else None
    return Path(match[2]) if match and match[1] != "Page" else None


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Return the folder of the file named on the reply's first line, or else the `out` input, or None if neither."""
    path = written_by(output)
    if path:
        return path.parent
    return Path(inputs["out"]) if "out" in inputs else None


def names_whole(system: dict[str, Any]) -> bool:
    """Return whether every name the checks read from a system.json is a string.

    Those names are each box's name and the two ends of each arrow between boxes, plus these lists of names: the
    programs in `start`, the requirements of each rule and of each kind of data in `kept`, and the parts at each end of
    an arrow.
    """
    boxes, arrows = listed(system, "boxes"), listed(system, "arrows")
    rules = [rule for box in boxes for part in listed(box, "parts") for rule in listed(part, "rules")]
    named = [each.get("requirements", []) for each in [*rules, *listed(system, "kept")]]
    named += [arrow.get(end, []) for arrow in arrows for end in ("from_parts", "to_parts")]
    named.append([box.get("name") for box in boxes])
    named.append([arrow.get(end) for arrow in arrows for end in ("from", "to")])
    start = system.get("start", {})
    return isinstance(start, dict) and texts(start.get("programs", [])) and all(map(texts, named))


def plan_at(path: Path) -> dict[str, Any] | None:
    """Read milestones.json, or return None if it doesn't fit its schema or has an open-milestones.json next to it."""
    held = read(path)
    ok = fits(PLAN, held) and not (path.parent / "open-milestones.json").exists()
    return held if ok else None


def milestone_file(path: Path, schema: Path, milestone: str | None) -> dict[str, Any] | None:
    """Read a milestone's stories.json or tasks.json, or return None if it can't be used.

    It can't be used when it doesn't fit its schema, it's another milestone's (when `milestone` is given), or its
    `open-` file, such as open-stories.json, is next to it.
    """
    held = read(path)
    mine = milestone is None or (isinstance(held, dict) and held.get("milestone") == milestone)
    return held if fits(schema, held) and mine and not (path.parent / f"open-{path.name}").exists() else None


def stories_at(path: Path, milestone: str | None = None) -> dict[str, Any] | None:
    """Read a milestone's stories.json as write-stories wrote it, or return None if it can't be used."""
    return milestone_file(path, STORIES, milestone)


def tasks_at(path: Path, milestone: str | None = None) -> dict[str, Any] | None:
    """Read a milestone's tasks.json as plan-tasks wrote it, or return None if it can't be used."""
    return milestone_file(path, TASKS, milestone)


def limit_quoted(limit: dict[str, Any], held: list[dict[str, str]]) -> bool:
    """Return whether the owner's words lift a task's size limit the way the task's `limit` says.

    They do when the entry in words.json that the limit points to contains its quote exactly, and the quote contains
    the limit's number of lines. Commas in a number don't count, so `1,000` is the same as `1000`.
    """
    said = next((each["words"] for each in held if each["id"] == limit["word"]), "")
    numbers = {each.replace(",", "") for each in re.findall(r"[0-9][0-9,]*", limit["quote"])}
    return limit["quote"] in said and str(limit["lines"]) in numbers


def merged_in(folder: Path, items: list[dict[str, Any]], letter: str) -> set[str]:
    """Return the ids of the merged milestones or tasks among the items.

    An item's id is the letter and a number, such as `M2` or `T2`. It's merged when the `pull.json` in the folder's
    subfolder for it, such as `m2/` or `t2/`, says `merged`.
    """
    found = set()
    for each in items:
        number = re.fullmatch(rf"{letter}([0-9]+)", str(each.get("id")))
        pulled = read(folder / f"{letter.lower()}{number[1]}" / "pull.json") if number else None
        if "merged" in strings(pulled):
            found.add(each["id"])
    return found


def design_names(system: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Return the names of the design's boxes and parts, and the ids of its arrows."""
    boxes = listed(system, "boxes")
    names = {str(each.get("name")) for each in boxes}
    names |= {str(part.get("name")) for box in boxes for part in listed(box, "parts")}
    ids = {str(each.get("id")) for each in listed(system, "arrows")}
    return names, ids | {str(each.get("id")) for box in boxes for each in listed(box, "arrows")}


def system_of(path: Path) -> dict[str, Any] | None:
    """Read system.json, or return None if it's incomplete or there's an open-system.json next to it.

    It's complete when it has a list of boxes and a list of arrows, when `failures` and `kept` are lists if they're
    there, when those four lists contain only objects, and when all its names are strings.
    """
    held = read(path)
    ok = isinstance(held, dict) and all(
        isinstance(held.get(name, []), list) and all(isinstance(each, dict) for each in held.get(name, []))
        for name in ("boxes", "arrows", "failures", "kept")
    )
    ok = ok and isinstance(held.get("boxes"), list) and isinstance(held.get("arrows"), list) and names_whole(held)
    return held if ok and not (path.parent / "open-system.json").exists() else None


def system_folder(path: Path, *, drawings: bool) -> dict[str, Any] | None:
    """Read the system.json in a technical design's folder, or return None if the folder isn't complete.

    The folder is complete when its system.json is, when there's no `open-*.json` file in it, and when it has an API
    file for each service called over HTTP and an interface file for each service a numbered arrow with `calls` reaches.
    With `drawings`, it also needs the Level 1 drawing and each service's Level 2 drawing.
    """
    held = system_of(path / "system.json")
    if held is None or any(path.glob("open-*.json")):
        return None
    needed = [path / f"api-{name}.json" for name in called_over_http(held)]
    needed += [path / f"interface-{name}.json" for name in called_by_calls(held)]
    if drawings:
        services = [slug(box["name"]) for box in listed(held, "boxes") if box.get("kind") == "service"]
        needed += [path / "level-1.svg", *(path / f"level-2-{name}.svg" for name in services)]
    return held if all(each.is_file() for each in needed) else None


class Given:
    """The inputs a check was given, already read. Each is None if it wasn't given or can't be used as `## In` says."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read each input that was given.

        `step` is the skill being checked, so the comments and answers marked with it are about its own work.
        """
        self.inputs = inputs
        self.step = step
        self.words = entries(Path(inputs["words"])) if "words" in inputs else None
        self.wants = wants_of(Path(inputs["wants"])) if "wants" in inputs else None
        self.sorting = sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
        self.requirements = requirements_ready(Path(inputs["requirements"])) if "requirements" in inputs else None
        self.system = self.system_at(Path(inputs["system"])) if "system" in inputs else None

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the system.json the `system` input points to. A check whose `system` is a folder overrides this."""
        return system_of(path)

    def unready(self) -> list[str]:
        """List each input that was given but can't be used the way `## In` says."""
        found = []
        if "words" in self.inputs and self.words is None:
            found.append("words")
        if "wants" in self.inputs and self.wants_behind():
            found.append("wants")
        if "design" in self.inputs and not design_ready(Path(self.inputs["design"])):
            found.append("design")
        if "requirements" in self.inputs and self.requirements is None:
            found.append("requirements")
        if "system" in self.inputs and self.system is None:
            found.append("system")
        return found

    def wants_behind(self) -> bool:
        """Return whether wants.json can't be used, or its sorting asked something or stops short of the last entry."""
        if self.wants is None or self.sorting is None or self.sorting["asked"]:
            return True
        return self.words is not None and behind(self.words, self.sorting, self.step)


def inputs_ready(asks: list[str], given: Given) -> Broken:
    """Find each input that was given but can't be used as `## In` says, and has no `Missing:` line in the reply."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    return [("inputs-ready", name) for name in given.unready() if name not in said]
