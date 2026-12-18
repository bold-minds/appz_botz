#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "openapi-spec-validator==0.9.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of design-api and the files it writes, as the skill's `## Out` says it."""

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import jsonschema
import skill_check
from openapi_spec_validator import validate
from openapi_spec_validator.exceptions import OpenAPISpecValidatorError

if TYPE_CHECKING:
    from collections.abc import Iterator

type Broken = list[tuple[str, object]]
type Operation = tuple[str, str, dict[str, Any]]  # the path, the method in lower case, the operation

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # what the plugin's checks share, loaded by its path in the plugin
SHARED.loader.exec_module(checks)
API, OPEN = HERE / "api.schema.json", HERE / "open-api.schema.json"
STEP = "design-system"  # the step whose comments and answers are about the technical design and its APIs
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")
FILE = re.compile(r"api-([a-z0-9]+(?:-[a-z0-9]+)*)\.json")
SERVICE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SNAKE = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
METHODS = ("get", "put", "post", "delete", "patch", "head")
SUCCESS = {"get": "200", "head": "200", "put": "200", "patch": "200", "post": "201", "delete": "204"}
ONE_THING = ("put", "patch", "delete")
ACTIONS = frozenset(
    [
        "accept",
        "activate",
        "add",
        "apply",
        "approve",
        "archive",
        "assign",
        "attach",
        "block",
        "calculate",
        "cancel",
        "change",
        "check",
        "claim",
        "clear",
        "close",
        "compute",
        "confirm",
        "connect",
        "copy",
        "create",
        "deactivate",
        "decline",
        "delete",
        "detach",
        "disable",
        "disconnect",
        "do",
        "download",
        "duplicate",
        "edit",
        "enable",
        "execute",
        "fetch",
        "find",
        "flag",
        "generate",
        "get",
        "hide",
        "insert",
        "invite",
        "join",
        "leave",
        "list",
        "load",
        "lock",
        "login",
        "logout",
        "make",
        "mark",
        "merge",
        "modify",
        "move",
        "mute",
        "open",
        "pause",
        "perform",
        "post",
        "preview",
        "process",
        "publish",
        "purge",
        "put",
        "read",
        "refresh",
        "register",
        "reject",
        "reload",
        "remove",
        "rename",
        "reorder",
        "replace",
        "reset",
        "resolve",
        "restore",
        "resume",
        "retrieve",
        "revoke",
        "run",
        "save",
        "search",
        "select",
        "send",
        "set",
        "share",
        "show",
        "signin",
        "signout",
        "signup",
        "sort",
        "start",
        "stop",
        "submit",
        "subscribe",
        "suspend",
        "sync",
        "toggle",
        "trigger",
        "undo",
        "unlock",
        "unmark",
        "unmute",
        "unpublish",
        "unstar",
        "unsubscribe",
        "update",
        "upload",
        "upsert",
        "validate",
        "verify",
        "write",
    ],
)
PLURALS = frozenset([
    "people",
    "children",
    "men",
    "women",
    "data",
    "media",
    "criteria",
    "feet",
    "teeth",
    "mice",
    "geese",
])
NO_S = ("ss", "us", "is")  # a word that ends in s and is no plural


def slug(name: str) -> str:
    """Name a service as its folder does: lower case, each run of other characters one hyphen."""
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


def keys_of(held: Any) -> Iterator[str]:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Give every key of every object a JSON value holds, at any depth.

    Yields:
        Each key, in the order the value holds them.

    """
    if isinstance(held, list):
        for each in held:
            yield from keys_of(each)
    elif isinstance(held, dict):
        for key, each in held.items():
            yield key
            yield from keys_of(each)


def load(path: Path) -> tuple[Any, list[str]]:
    """Read a JSON file, and the keys an object of it holds twice; none when it can't be read."""
    twice: list[str] = []

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        keys = [key for key, _ in items]
        twice.extend(sorted({key for key in keys if keys.count(key) > 1}))
        return dict(items)

    text = checks.text_of(path)
    try:
        return json.loads(text or "", object_pairs_hook=pairs), twice
    except ValueError:
        return None, twice


def resolve(doc: dict[str, Any], node: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: a node of the document
    """Follow the local `$ref`s of a node to what they name; an empty object when one leads nowhere."""
    for _ in range(10):
        if not (isinstance(node, dict) and "$ref" in node):
            break
        target: Any = doc
        for part in str(node["$ref"]).removeprefix("#/").split("/"):
            target = target.get(part.replace("~1", "/").replace("~0", "~")) if isinstance(target, dict) else None
        node = target
    return node if isinstance(node, dict) else {}


def subschemas(schema: Any) -> Iterator[dict[str, Any]]:  # ruff: ignore[any-type]: a node of the document
    """Give a schema and every schema inside it, without following a `$ref`.

    Yields:
        Each schema, the one given first.

    """
    if not isinstance(schema, dict):
        return
    yield schema
    for each in schema.get("properties", {}).values():
        yield from subschemas(each)
    for key in ("items", "additionalProperties", "not"):
        yield from subschemas(schema.get(key))
    for key in ("allOf", "anyOf", "oneOf"):
        for each in schema.get(key, []):
            yield from subschemas(each)


def operations(doc: dict[str, Any]) -> list[Operation]:
    """List every operation of the document, with its path and method."""
    return [(path, method, item[method]) for path, item in doc["paths"].items() for method in METHODS if method in item]


def parameters(doc: dict[str, Any], path: str, op: dict[str, Any]) -> list[dict[str, Any]]:
    """List the parameters of an operation, those of its path included."""
    return [resolve(doc, each) for each in [*doc["paths"][path].get("parameters", []), *op.get("parameters", [])]]


def bodies(op: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List each body an operation takes or answers with: where it is, and its media type object."""
    found = [("request", media) for media in op.get("requestBody", {}).get("content", {}).values()]
    for status, response in op.get("responses", {}).items():
        found += [(status, media) for media in response.get("content", {}).values()]
    return found


def examples_of(media: dict[str, Any]) -> list[tuple[str, Any]]:
    """List the examples of a media type object: the name of each, and its value."""
    found: list[tuple[str, Any]] = [("example", media["example"])] if "example" in media else []
    return found + [(name, each.get("value")) for name, each in media.get("examples", {}).items()]


def all_schemas(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """List every schema the document declares, in the components, the parameters and the bodies."""
    roots = list(doc.get("components", {}).get("schemas", {}).values())
    for path, _, op in operations(doc):
        roots += [each.get("schema") for each in parameters(doc, path, op)]
        roots += [media.get("schema") for _, media in bodies(op)]
    return [found for root in roots for found in subschemas(root)]


def success_of(op: dict[str, Any]) -> list[str]:
    """List the statuses an operation answers with when it works."""
    return [status for status in op.get("responses", {}) if status.startswith("2")]


def failures_of(op: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List each answer of an operation that isn't a success: its status and its response."""
    return [(status, each) for status, each in op.get("responses", {}).items() if not status.startswith("2")]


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
    """Give the API file the reply's first line names, none when the reply names none."""
    match = LINE.fullmatch(output[0]) if output else None
    return Path(match[2]) if match and match[1] != "Page" else None


def service_of(output: list[str], inputs: dict[str, str]) -> str | None:
    """Give the service, as the reply's API file names it, or else as `service` does."""
    path = written_by(output)
    named = FILE.fullmatch(path.name) if path else None
    return named[1] if named else inputs.get("service")


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Give the folder the reply's first line names, or `out` when it has none."""
    path = written_by(output)
    if path:
        return path.parent
    return Path(inputs["out"]) if "out" in inputs else None


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find an API file that isn't `api-<service>.json` in `out`, and a page that isn't `system.html` beside it."""
    api, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form holds both to LINE
    found: Broken = []
    if not FILE.fullmatch(api.name) or ("service" in inputs and api.name != f"api-{inputs['service']}.json"):
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != api.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != api.parent / "system.html":
        found.append(("wrote-lines", output[-1]))
    return found


def numbered_into(system: dict[str, Any], service: str) -> tuple[str, set[str]] | None:
    """Give the name of the service's box and the parts a numbered HTTP arrow comes into; none with no such arrow."""
    boxes = [
        box for box in system.get("boxes", []) if slug(box.get("name", "")) == service and box.get("kind") == "service"
    ]
    if not boxes:
        return None
    name = boxes[0]["name"]
    arrows = [
        each
        for each in system.get("arrows", [])
        if each.get("to") == name and str(each.get("how", "")).upper() in {"HTTP", "HTTPS"}
    ]
    return (name, {part for each in arrows for part in each.get("to_parts", [])}) if arrows else None


def system_of(path: Path) -> dict[str, Any] | None:
    """Read system.json; none when it isn't an object with boxes and arrows, or an open-system.json is beside it."""
    held = checks.read(path)
    ok = isinstance(held, dict) and isinstance(held.get("boxes"), list) and isinstance(held.get("arrows"), list)
    return held if ok and not (path.parent / "open-system.json").exists() else None


def requirements_ready(path: Path) -> dict[str, Any] | None:
    """Read requirements.json; none when its lists aren't entries, or an open-requirements.json is beside it."""
    held = checks.read(path)
    lists = (
        isinstance(held, dict)
        and isinstance(held.get("requirements"), list)
        and isinstance(held.get("set_aside"), list)
    )
    ok = lists and all(isinstance(each, dict) and isinstance(each.get("id"), str) for each in held["requirements"])
    return held if ok and not (path.parent / "open-requirements.json").exists() else None


def design_ready(path: Path) -> bool:
    """Tell whether a design folder holds a board.json with screens and no open-board.json."""
    board = checks.read(path / "board.json")
    screens = board.get("screens") if isinstance(board, dict) else None
    return isinstance(screens, list) and not (path / "open-board.json").exists()


class Given:
    """The inputs the check was given, read: each is none when it wasn't given or can't be used as `## In` says."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Read each input given."""
        self.inputs = inputs
        self.words = checks.entries(Path(inputs["words"])) if "words" in inputs else None
        self.wants = checks.wants_of(Path(inputs["wants"])) if "wants" in inputs else None
        self.sorting = checks.sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
        self.requirements = requirements_ready(Path(inputs["requirements"])) if "requirements" in inputs else None
        self.system = system_of(Path(inputs["system"])) if "system" in inputs else None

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
        if "service" in self.inputs and not self.called(self.inputs["service"]):
            found.append("service")
        return found

    def wants_behind(self) -> bool:
        """Tell whether wants.json can't be used, or its sorting asks something or stops short of the last word."""
        if self.wants is None or self.sorting is None or self.sorting["asked"]:
            return True
        return self.words is not None and checks.behind(self.words, self.sorting, STEP)

    def called(self, service: str) -> bool:
        """Tell whether the service is named as a folder is and, with `system`, a numbered HTTP arrow ends at it."""
        if not SERVICE.fullmatch(service):
            return False
        return self.system is None or numbered_into(self.system, service) is not None


def inputs_ready(asks: list[str], given: Given) -> Broken:
    """Find an input given that can't be used as `## In` says, with no `Missing:` line for it."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    return [("inputs-ready", name) for name in given.unready() if name not in said]


def api_problems(doc: Any, twice: list[str]) -> list[str]:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Name what is wrong with the document that the validator, the schema or a repeated name finds."""
    if not isinstance(doc, dict):
        return ["not an object"]
    found = [f"key twice: {key}" for key in twice]
    if not str(doc.get("openapi", "")).startswith("3.1"):
        found.append("not 3.1")
    try:
        validate(doc)
    except (jsonschema.ValidationError, OpenAPISpecValidatorError) as error:
        found.append(str(error).splitlines()[0])
    if not checks.fits(API, doc):
        found.append(f"does not fit {API.name}")
    return found


def api_form(doc: Any, twice: list[str], path: Path) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Find what is wrong with the document's form, and an operationId used twice."""
    found: Broken = [("api-form", f"{path.name}: {each}") for each in api_problems(doc, twice)]
    if not found:
        ids = [op["operationId"] for _, _, op in operations(doc)]
        found = [
            ("api-form", f"{path.name}: operationId twice: {each}") for each in sorted(set(ids)) if ids.count(each) > 1
        ]
    return found


def service_parts(doc: dict[str, Any], service: str, system: dict[str, Any] | None) -> Broken:
    """Find a title that isn't the service, an `x-part` no HTTP arrow comes into, or a part with no operation."""
    title = doc["info"]["title"]
    found: Broken = []
    into = numbered_into(system, service) if system is not None else None
    if slug(title) != service or (into is not None and title != into[0]):
        found.append(("service-parts", f"title: {title}"))
    if into is None:
        return found
    used = {op["x-part"] for _, _, op in operations(doc)}
    found += [("service-parts", f"x-part: {each}") for each in sorted(used - into[1])]
    return found + [("service-parts", f"no operation: {each}") for each in sorted(into[1] - used)]


def rests_of(doc: dict[str, Any]) -> list[dict[str, str]]:
    """List every entry of every `rests` in the document."""
    return [rest for choice in doc["x-choices"] for rest in choice["rests"]]


def failure_ids(doc: dict[str, Any]) -> list[str]:
    """List the `x-failure` of every example of the document."""
    return [
        each["x-failure"]
        for _, _, op in operations(doc)
        for _, media in bodies(op)
        for each in media.get("examples", {}).values()
        if "x-failure" in each
    ]


def ids_there(doc: dict[str, Any], given: Given) -> Broken:
    """Find a requirement the requirements lack, and an `x-failure` that the system's failures lack."""
    found: Broken = []
    if given.requirements is not None:
        known = {each["id"] for each in given.requirements["requirements"]}
        named = {req for _, _, op in operations(doc) for req in op["x-requirements"]}
        named |= {rest["requirement"] for rest in rests_of(doc) if "requirement" in rest}
        found += [("ids-there", each) for each in sorted(named - known)]
    if given.system is not None:
        known = {each.get("id") for each in given.system.get("failures", [])}
        found += [("ids-there", each) for each in sorted(set(failure_ids(doc)) - known)]
    return found


def rests_good(doc: dict[str, Any], given: Given) -> Broken:
    """Find a pair of a word and a quote that isn't exact, no want or comment about the design backs, or is replaced."""
    if given.words is None or given.wants is None:
        return []
    said = {each["id"]: each["words"] for each in given.words}
    stands = {(each["word"], each["quote"]) for each in given.wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in given.wants["replaced"]}
    comments = {each["id"] for each in given.words if checks.about(each, STEP)}
    found: Broken = []
    for each in (rest for rest in rests_of(doc) if "word" in rest):
        pair = (each["word"], each["quote"])
        exact = bool(each["quote"].strip()) and each["quote"] in said.get(each["word"], "")
        if not exact or pair in replaced or (pair not in stands and each["word"] not in comments):
            found.append(("rests-good", f"{each['word']}: {each['quote']}"))
    return found


def last_word(segment: str) -> str:
    """Give the last word of a path segment, in lower case."""
    return re.split(r"[-_]", segment.lower())[-1]


def plural(word: str) -> bool:
    """Tell whether a word is plural: an irregular one, or over two letters and ends in s but not ss, us or is."""
    return word in PLURALS or (len(word) > 2 and word.endswith("s") and not word.endswith(NO_S))  # ruff: ignore[magic-value-comparison]


def is_id(segment: str) -> bool:
    """Tell whether a path segment is a `{<name>}`."""
    return segment.startswith("{") and segment.endswith("}")


def segments(path: str) -> list[str]:
    """List the segments of a path."""
    return [each for each in path.split("/") if each]


def collections(ops: list[Operation]) -> set[str]:
    """Give the paths that are collections: another route continues them with an id, or a POST makes in them."""
    found = set()
    for path, _, _ in ops:
        parts = segments(path)
        if len(parts) > 1 and is_id(parts[-1]) and not is_id(parts[-2]):
            found.add("/" + "/".join(parts[:-1]))
    return found | {path for path, method, _ in ops if method == "post" and not is_id((segments(path) or [""])[-1])}


def path_names(doc: dict[str, Any]) -> Broken:
    """Find a path segment named for what is done, and the last segment of a collection that isn't plural."""
    ops = operations(doc)
    found: Broken = []
    for path in sorted({path for path, _, _ in ops}):
        for each in (part for part in segments(path) if not is_id(part)):
            words = re.split(r"[-_]", each.lower())
            if words[-1] in ACTIONS or (words[0] in ACTIONS and not plural(words[-1])):
                found.append(("path-names", f"{path}: {each}"))
    for path in sorted(collections(ops)):
        last = segments(path)[-1] if segments(path) else ""
        if last and not is_id(last) and last_word(last) not in ACTIONS and not plural(last_word(last)):
            found.append(("path-names", f"{path}: {last}"))
    return found


def body_schema(doc: dict[str, Any], op: dict[str, Any]) -> dict[str, Any]:
    """Give the schema of an operation's request body, an empty object when it has none."""
    media = next(iter(op.get("requestBody", {}).get("content", {}).values()), {})
    return resolve(doc, media.get("schema"))


def method_of_one(path: str, method: str, collection: set[str]) -> bool:
    """Tell whether a method that acts on one thing is on one: the path ends in an id or isn't a collection."""
    parts = segments(path)
    return bool(parts) and (is_id(parts[-1]) or path not in collection) if method in ONE_THING else True


def methods_fit(doc: dict[str, Any]) -> Broken:
    """Find a body on a GET, a POST on one thing, a PUT, PATCH or DELETE on a collection, or a field the wrong way."""
    ops = operations(doc)
    collection = collections(ops)
    found: Broken = []
    for path, method, op in ops:
        schema = body_schema(doc, op)
        required = set(schema.get("required", []))
        if method in {"get", "head"} and "requestBody" in op:
            found.append(("methods-fit", f"{method.upper()} {path}: body"))
        if method == "post" and is_id((segments(path) or [""])[-1]):
            found.append(("methods-fit", f"POST {path}: on one thing"))
        if not method_of_one(path, method, collection):
            found.append(("methods-fit", f"{method.upper()} {path}: on a collection"))
        if method == "patch" and required:
            found.append(("methods-fit", f"PATCH {path}: required {sorted(required)}"))
        if method == "put" and set(schema.get("properties", {})) - required:
            found.append(("methods-fit", f"PUT {path}: optional {sorted(set(schema['properties']) - required)}"))
    return found


def failure_status(path: str, method: str, op: dict[str, Any], status: str) -> bool:
    """Tell whether a failure's status is 400 or above, and 404, 409 and 422 are only where they apply."""
    if not (status.isdigit() and len(status) == 3 and int(status) >= 400):  # ruff: ignore[magic-value-comparison]
        return False
    sent = bool(op.get("requestBody")) or any(each.get("in") == "query" for each in op.get("parameters", []))
    return {
        "404": any(is_id(part) for part in segments(path)),
        "409": method not in {"get", "head"},
        "422": sent,
    }.get(status, True)


def statuses_fit(doc: dict[str, Any]) -> Broken:
    """Find a status the method doesn't take, a body a 204 has or another lacks, or a failure out of place."""
    found: Broken = []
    for path, method, op in operations(doc):
        label = f"{method.upper()} {path}"
        if success_of(op) != [SUCCESS[method]]:
            found.append(("statuses-fit", f"{label}: {success_of(op)}"))
        else:
            has_body = "content" in op["responses"][SUCCESS[method]]
            if has_body == (SUCCESS[method] == "204") and method != "head":
                found.append(("statuses-fit", f"{label}: {SUCCESS[method]} body"))
        found += [
            ("statuses-fit", f"{label}: {status}")
            for status, _ in failures_of(op)
            if not failure_status(path, method, op, status)
        ]
    return found


def error_example(label: str, status: str, name: str, each: dict[str, Any]) -> Broken:
    """Find what is wrong with one example of a failure: its code and key, its summary, and its `x-failure`."""
    code = each.get("value", {}).get("error", {}).get("code") if isinstance(each.get("value"), dict) else None
    found: Broken = []
    if code != name:
        found.append(("error-shape", f"{label} {status}: {name}"))
    if not str(each.get("summary", "")).strip():
        found.append(("error-shape", f"{label} {status} {name}: summary"))
    if ("x-failure" in each) != (int(status) >= 500):  # ruff: ignore[magic-value-comparison]
        found.append(("error-shape", f"{label} {status} {name}: x-failure"))
    return found


def error_shape(doc: dict[str, Any]) -> Broken:
    """Find a failure that doesn't answer in the Error shape, an example off its key, and a code with two statuses."""
    found: Broken = []
    statuses: dict[str, set[str]] = {}
    for path, method, op in operations(doc):
        label = f"{method.upper()} {path}"
        for status, response in failures_of(op):
            media = response.get("content", {}).get("application/json", {})
            if media.get("schema") != {"$ref": "#/components/schemas/Error"} or "examples" not in media:
                found.append(("error-shape", f"{label} {status}"))
                continue
            for name, each in media["examples"].items():
                found += error_example(label, status, name, each)
                statuses.setdefault(name, set()).add(status)
    return found + [
        ("error-shape", f"{name}: {sorted(each)}") for name, each in sorted(statuses.items()) if len(each) > 1
    ]


def fits_schema(doc: dict[str, Any], schema: dict[str, Any], value: Any) -> bool:  # ruff: ignore[any-type]: an example
    """Tell whether an example fits its schema, with the document's components for the `$ref`s."""
    try:
        return jsonschema.Draft202012Validator({**schema, "components": doc.get("components", {})}).is_valid(value)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception]: a schema that can't be used is one no example fits
        return False


def examples_fit(doc: dict[str, Any]) -> Broken:
    """Find a body with no example, an example off its schema, and an object that allows a field it doesn't list."""
    found: Broken = [
        ("examples-fit", f"schema: {each.get('type')}")
        for each in all_schemas(doc)
        if (each.get("type") == "object" or "properties" in each) and each.get("additionalProperties") is not False
    ]
    for path, method, op in operations(doc):
        for where, media in bodies(op):
            held = examples_of(media)
            if not held:
                found.append(("examples-fit", f"{method.upper()} {path} {where}: no example"))
            found += [
                ("examples-fit", f"{method.upper()} {path} {where}: {name}")
                for name, value in held
                if not fits_schema(doc, media.get("schema", {}), value)
            ]
    return found


def names_of(doc: dict[str, Any]) -> list[str]:
    """List every name that has to be snake_case: fields, parameters, codes and operation ids."""
    found = [key for each in all_schemas(doc) for key in each.get("properties", {})]
    for path, _, op in operations(doc):
        found += [each.get("name", "") for each in parameters(doc, path, op)] + [op["operationId"]]
        for _, media in bodies(op):
            found += [key for _, value in examples_of(media) for key in keys_of(value)]
            found += list(media.get("examples", {}))
    return found + re.findall(r"\{([^}]*)\}", " ".join(doc["paths"]))


def snake_case(doc: dict[str, Any]) -> Broken:
    """Find a name that isn't snake_case."""
    return [("snake-case", each) for each in sorted(set(names_of(doc))) if not SNAKE.fullmatch(each)]


def ruled_out(doc: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a term that wants.json rules out in the document's text."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = list(strings(doc))
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def page_fresh(out: Path, inputs: dict[str, str]) -> Broken:
    """Find a file the page is made from that is newer than it."""
    page = out / "system.html"
    if not page.is_file():
        return []
    names = ("system.json", "open-system.json", "open-api-*.json", "api-*.json", "level-*.svg")
    sources = [path for name in names for path in out.glob(name)]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def questions_rested(doc: dict[str, Any], path: Path) -> Broken:
    """Find a question a `rests` names that the open file lacks."""
    held = checks.read(path)
    asked = {each["id"] for each in held["questions"]} if checks.fits(OPEN, held) else set()
    named = {rest["question"] for rest in rests_of(doc) if "question" in rest}
    return [("open-form", question) for question in sorted(named - asked)]


def against_doc(doc: dict[str, Any], service: str, given: Given) -> Broken:
    """Find what is wrong with a document that is sound, as far as the inputs given let it be seen."""
    found = path_names(doc) + methods_fit(doc) + statuses_fit(doc) + error_shape(doc) + examples_fit(doc)
    found += (
        snake_case(doc) + service_parts(doc, service, given.system) + ids_there(doc, given) + rests_good(doc, given)
    )
    return found + (ruled_out(doc, given.wants) if given.wants is not None else [])


def written(output: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Find what is wrong with the files the reply names."""
    api = written_by(output)
    if api is None:
        return []
    doc, twice = load(api)
    found: Broken = []
    if doc is None:
        found.append(("files-there", api))
    else:
        found += api_form(doc, twice, api)
    if checks.text_of(api.parent / "system.html") is None:
        found.append(("files-there", api.parent / "system.html"))
    found += page_fresh(api.parent, inputs)
    if doc is not None and not any(rule == "api-form" for rule, _ in found):
        found += against_doc(doc, service_of(output, inputs) or "", given) + questions_rested(
            doc, api.parent / f"open-api-{service_of(output, inputs)}.json"
        )
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks) + checks.pick_one(asks)
    given = Given(inputs)
    found += inputs_ready(asks, given)
    out, service = out_of(output, inputs), service_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    if service is not None:
        found += checks.open_form(asks, out / f"open-api-{service}.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    return found + wrote_lines(output, inputs) + written(output, inputs, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
