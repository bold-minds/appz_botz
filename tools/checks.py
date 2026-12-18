# Copyright 2026 Bold Minds
"""What the skills' checks share: reading the files they are given, and the rules every skill holds the same way.

A check loads this file by its path in the plugin, `tools/checks.py` beside the skills, as `checks`, so the plugin needs
no package of its own. Every function gives none, or nothing found, for what it can't read, and never raises.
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

KINDS = {"said", "comment", "answer"}  # the kinds of words.json's entries that are sorted
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")  # a reply's line that names a file it wrote, or its page
QUESTION = re.compile(r"Q(\d+): (.+) Pick: (\S.*)")
HTTP = re.compile(r"\bHTTPS?\b", re.IGNORECASE)  # an arrow's `how` that names HTTP or HTTPS as a word
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")  # the operations a path item may hold


@cache
def load(path: Path) -> ModuleType:
    """Load a module of the plugin by its path, once."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path: Path) -> Any:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Read a JSON file; none when it can't be read."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None


def text_of(path: Path) -> str | None:
    """Read a text file; none when it can't be read."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError, ValueError:
        return None


def fits(schema: Path, held: Any) -> bool:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Tell whether JSON fits a JSON schema, given by its file."""
    try:
        jsonschema.validate(held, read(schema))
    except jsonschema.ValidationError:
        return False
    return True


def slug(name: str) -> str:
    """Name a service as its folder and its drawing do: lower case, each run of other characters one hyphen."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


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


def over_http(arrow: object) -> bool:
    """Tell whether an arrow carries calls over HTTP: its `how` names HTTP or HTTPS as a word."""
    return isinstance(arrow, dict) and bool(HTTP.search(str(arrow.get("how", ""))))


def called_over_http(system: dict[str, Any]) -> set[str]:
    """Give the folder names of the services a numbered arrow over HTTP ends at: those that have an API."""
    boxes = [box for box in system.get("boxes", []) if isinstance(box, dict) and box.get("kind") == "service"]
    names = {box.get("name") for box in boxes}
    return {slug(arrow["to"]) for arrow in system.get("arrows", []) if over_http(arrow) and arrow.get("to") in names}


def texts(held: object) -> bool:
    """Tell whether a JSON value is a list of texts."""
    return isinstance(held, list) and all(isinstance(each, str) for each in held)


def listed(held: object, key: str) -> list[dict[str, Any]]:
    """Give the objects a JSON object holds in a list under a key; empty when it holds anything else there."""
    each = held.get(key) if isinstance(held, dict) else None
    return [one for one in each if isinstance(one, dict)] if isinstance(each, list) else []


def resolve(doc: Any, node: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: an OpenAPI document and a node of it
    """Follow the local `$ref`s of a node of an API to what they name; an empty object when one leads nowhere."""
    for _ in range(10):
        if not (isinstance(node, dict) and "$ref" in node):
            break
        target: Any = doc
        for part in str(node["$ref"]).removeprefix("#/").split("/"):
            target = target.get(part.replace("~1", "/").replace("~0", "~")) if isinstance(target, dict) else None
        node = target
    return node if isinstance(node, dict) else {}


def operations(doc: Any) -> list[tuple[str, str, Any]]:  # ruff: ignore[any-type]: an OpenAPI document
    """List every operation of an API: its path, its method, and the operation; none where a path isn't an object."""
    paths = doc.get("paths") if isinstance(doc, dict) else None
    items = [(path, item) for path, item in paths.items() if isinstance(item, dict)] if isinstance(paths, dict) else []
    return [(path, method, item[method]) for path, item in items for method in METHODS if method in item]


def responses(doc: Any, op: Any) -> dict[str, dict[str, Any]]:  # ruff: ignore[any-type]: an API's nodes
    """Give an operation's responses by status, each a `$ref` to `#/components/responses/...` followed."""
    held = op.get("responses") if isinstance(op, dict) else None
    return {status: resolve(doc, each) for status, each in held.items()} if isinstance(held, dict) else {}


def named_examples(doc: Any, media: Any) -> dict[str, dict[str, Any]]:  # ruff: ignore[any-type]: an API's nodes
    """Give a media type object's named examples, each a `$ref` to `#/components/examples/...` followed."""
    held = media.get("examples") if isinstance(media, dict) else None
    return {name: resolve(doc, each) for name, each in held.items()} if isinstance(held, dict) else {}


def requirements_ready(path: Path) -> dict[str, Any] | None:
    """Read requirements.json; none when its app isn't text, its lists aren't entries, or open-requirements.json is by.

    A requirement is an entry when it has an id, a text, and its screens, a list of texts. A want set aside is one when
    its word, quote and what it is for are texts.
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
    """Tell whether a design folder is ready: what every skill after design-app reads of it is there.

    That is a board.json whose screens each have a text id, a screens folder, and no open-board.json beside them.
    """
    board = read(path / "board.json")
    screens = board.get("screens") if isinstance(board, dict) else None
    listed = isinstance(screens, list) and all(
        isinstance(each, dict) and isinstance(each.get("id"), str) for each in screens
    )
    return listed and (path / "screens").is_dir() and not (path / "open-board.json").exists()


def holds(text: str, term: str) -> bool:
    """Tell whether a text holds a term, as a whole word or phrase, whatever its case."""
    words = r"\s+".join(re.escape(word) for word in term.split())
    return bool(words) and bool(re.search(rf"(?<!\w){words}(?!\w)", text, re.IGNORECASE))


def entries(path: Path) -> list[dict[str, str]] | None:
    """Read words.json; none when it isn't a list of entries, each with an id, a kind and words, all of them text."""
    held = read(path)
    keys = ("id", "kind", "words")
    ok = isinstance(held, list) and all(
        isinstance(each, dict) and all(isinstance(each.get(key), str) for key in keys) for each in held
    )
    return held if ok else None


def pair(each: object) -> bool:
    """Tell whether an entry of wants.json's `wants` or `replaced` has a `word` and a `quote`, both texts."""
    return isinstance(each, dict) and isinstance(each.get("word"), str) and isinstance(each.get("quote"), str)


def ruling(each: object) -> bool:
    """Tell whether an entry of wants.json's `ruled_out` has `terms`, a list of texts."""
    terms = each.get("terms") if isinstance(each, dict) else None
    return isinstance(terms, list) and all(isinstance(term, str) for term in terms)


def wants_of(path: Path) -> dict[str, Any] | None:
    """Read wants.json; none when its `wants`, `replaced` and `ruled_out` aren't lists of the entries read here."""
    held = read(path)
    lists = {"wants": pair, "replaced": pair, "ruled_out": ruling}
    ok = isinstance(held, dict) and all(
        isinstance(held.get(name), list) and all(map(right, held[name])) for name, right in lists.items()
    )
    return held if ok else None


def sorting_of(path: Path) -> dict[str, Any] | None:
    """Read sorted.json; none when it lacks a `through` text or an `asked` list."""
    held = read(path)
    ok = isinstance(held, dict) and isinstance(held.get("through"), str) and isinstance(held.get("asked"), list)
    return held if ok else None


def about(entry: dict[str, str], step: str) -> bool:
    """Tell whether a word is a comment or an answer about the step's own work."""
    return entry["kind"] in {"comment", "answer"} and entry.get("step") == step


def behind(held: list[dict[str, str]], sorting: dict[str, Any], step: str) -> bool:
    """Tell whether the sorting asks something, or stops before the last word that it must reach.

    That is the last word, by its place in words.json, that is no comment or answer about the step's own work; through a
    later one is ahead, not behind.
    """
    sortable = [place for place, each in enumerate(held) if each["kind"] in KINDS and not about(each, step)]
    reached = [place for place, each in enumerate(held) if each["id"] == sorting["through"]]
    return bool(sorting["asked"]) or max(reached, default=-1) < max(sortable, default=-1)


def questions_rested(rests: list[dict[str, str]], path: Path, schema: Path) -> Broken:
    """Find a question a `rests` names that the file of open questions lacks; it may hold others."""
    held = read(path)
    asked = {each["id"] for each in held["questions"]} if fits(schema, held) else set()
    named = {rest["question"] for rest in rests if "question" in rest}
    return [("open-form", question) for question in sorted(named - asked)]


def open_form(asks: list[str], path: Path, schema: Path) -> Broken:
    """Find what is wrong with a file of open questions: that it holds exactly the reply's questions, and no more."""
    questions = [match.groups() for line in asks if (match := QUESTION.fullmatch(line))]
    if not questions:
        return [("open-form", path)] if path.exists() else []
    held = read(path)
    right = fits(schema, held) and [(f"Q{n}", text, pick) for n, text, pick in questions] == [
        (each["id"], each["question"], each["pick"]) for each in held["questions"]
    ]
    return [] if right else [("open-form", path)]


def written_by(output: list[str]) -> Path | None:
    """Give the file the reply's first line names, none when the reply names none."""
    match = LINE.fullmatch(output[0]) if output else None
    return Path(match[2]) if match and match[1] != "Page" else None


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Give the folder the reply's first line names, or `out` when it has none."""
    path = written_by(output)
    if path:
        return path.parent
    return Path(inputs["out"]) if "out" in inputs else None


def names_whole(system: dict[str, Any]) -> bool:
    """Tell whether the names a system.json holds, as the checks read them, are texts.

    Those are each box's name, the two ends of an arrow between boxes, and the lists: `start`'s programs, each rule's
    and each kept thing's requirements, and the parts at the ends of an arrow between boxes.
    """
    boxes, arrows = listed(system, "boxes"), listed(system, "arrows")
    rules = [rule for box in boxes for part in listed(box, "parts") for rule in listed(part, "rules")]
    named = [each.get("requirements", []) for each in [*rules, *listed(system, "kept")]]
    named += [arrow.get(end, []) for arrow in arrows for end in ("from_parts", "to_parts")]
    named.append([box.get("name") for box in boxes])
    named.append([arrow.get(end) for arrow in arrows for end in ("from", "to")])
    start = system.get("start", {})
    return isinstance(start, dict) and texts(start.get("programs", [])) and all(map(texts, named))


def system_of(path: Path) -> dict[str, Any] | None:
    """Read system.json; none when it isn't whole, or open-system.json is by.

    It is whole when its boxes, arrows, failures and kept things are lists of objects, and its lists of names are texts.
    """
    held = read(path)
    ok = isinstance(held, dict) and all(
        isinstance(held.get(name, []), list) and all(isinstance(each, dict) for each in held.get(name, []))
        for name in ("boxes", "arrows", "failures", "kept")
    )
    ok = ok and isinstance(held.get("boxes"), list) and isinstance(held.get("arrows"), list) and names_whole(held)
    return held if ok and not (path.parent / "open-system.json").exists() else None


def system_folder(path: Path, *, drawings: bool) -> dict[str, Any] | None:
    """Read a technical design's folder: its system.json; none unless it is whole and no `open-*.json` is there.

    Each service called over HTTP has its API there. With `drawings`, Level 1 and each service's Level 2 are there too.
    """
    held = system_of(path / "system.json")
    if held is None or any(path.glob("open-*.json")):
        return None
    needed = [path / f"api-{name}.json" for name in called_over_http(held)]
    if drawings:
        services = [slug(box["name"]) for box in listed(held, "boxes") if box.get("kind") == "service"]
        needed += [path / "level-1.svg", *(path / f"level-2-{name}.svg" for name in services)]
    return held if all(each.is_file() for each in needed) else None


class Given:
    """The inputs a check was given, read: each is none when it wasn't given or can't be used as `## In` says."""

    def __init__(self, inputs: dict[str, str], step: str) -> None:
        """Read each input given, for the step whose comments and answers are about the work."""
        self.inputs = inputs
        self.step = step
        self.words = entries(Path(inputs["words"])) if "words" in inputs else None
        self.wants = wants_of(Path(inputs["wants"])) if "wants" in inputs else None
        self.sorting = sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
        self.requirements = requirements_ready(Path(inputs["requirements"])) if "requirements" in inputs else None
        self.system = self.system_at(Path(inputs["system"])) if "system" in inputs else None

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the technical design `system` names: its system.json. A check given a folder reads it its own way."""
        return system_of(path)

    def unready(self) -> list[str]:
        """Name each input given that can't be used as `## In` says."""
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
        """Tell whether wants.json can't be used, or its sorting asks something or stops short of the last word."""
        if self.wants is None or self.sorting is None or self.sorting["asked"]:
            return True
        return self.words is not None and behind(self.words, self.sorting, self.step)


def inputs_ready(asks: list[str], given: Given) -> Broken:
    """Find an input given that can't be used as `## In` says, with no `Missing:` line for it."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    return [("inputs-ready", name) for name in given.unready() if name not in said]
