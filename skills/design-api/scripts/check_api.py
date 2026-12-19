#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "openapi-spec-validator==0.9.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check design-api's reply and the files it writes against the skill's `## Out` section."""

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
checks = importlib.util.module_from_spec(SHARED)  # the plugin's shared check helpers, loaded by path
SHARED.loader.exec_module(checks)
API, OPEN = HERE / "api.schema.json", HERE / "open-api.schema.json"
INTERFACE = HERE / "interface.schema.json"
STEP = "design-system"  # the step whose comments and answers are about the technical design and its APIs
LINE = checks.LINE
resolve, responses, named_examples = checks.resolve, checks.responses, checks.named_examples  # these follow `$ref`s
operations = checks.operations  # lists every operation with its path and method
# an API, for a service called over HTTP, or an interface, for one reached any other way
FILE = re.compile(r"(api|interface)-([a-z0-9]+(?:-[a-z0-9]+)*)\.json")
SERVICE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SNAKE = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
SUCCESS = {"get": "200", "put": "200", "patch": "200", "post": "201", "delete": "204"}  # what statuses-fit expects
ONE_THING = ("put", "patch", "delete")
WORDS = json.loads((HERE / "scripts" / "path_words.json").read_text(encoding="utf-8"))
ACTIONS = frozenset(WORDS["actions"])  # action words, which a path segment must never end with
PLURALS = frozenset(WORDS["plurals"])  # plurals that don't end in s
NO_S = ("ss", "us", "is")  # endings of words that end in s but aren't plural


def load(path: Path) -> tuple[Any, list[str]]:
    """Read a JSON file and list any key that appears twice in one object; None when the file can't be read."""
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


def subschemas(schema: Any) -> Iterator[dict[str, Any]]:  # ruff: ignore[any-type]: a node of the document
    """Yield a schema and every schema nested inside it, without following any `$ref`.

    Yields:
        Each schema, starting with the one given.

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


def parameters(doc: dict[str, Any], path: str, op: dict[str, Any]) -> list[dict[str, Any]]:
    """List an operation's parameters, including the ones declared on its path."""
    return [resolve(doc, each) for each in [*doc["paths"][path].get("parameters", []), *op.get("parameters", [])]]


def request_body(doc: dict[str, Any], op: dict[str, Any]) -> dict[str, Any]:
    """Return an operation's request body, following a `$ref` to `#/components/requestBodies/...`; empty if none."""
    return resolve(doc, op.get("requestBody"))


def bodies(doc: dict[str, Any], op: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List each body an operation receives or responds with: where it is, and its media type object."""
    found = [("request", media) for media in request_body(doc, op).get("content", {}).values()]
    for status, response in responses(doc, op).items():
        found += [(status, media) for media in response.get("content", {}).values()]
    return found


def examples_of(doc: dict[str, Any], media: dict[str, Any]) -> list[tuple[str, Any]]:
    """List a media type object's examples, each with its name and value."""
    found: list[tuple[str, Any]] = [("example", media["example"])] if "example" in media else []
    return found + [(name, each.get("value")) for name, each in named_examples(doc, media).items()]


def all_schemas(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """List every schema the document declares, in its components, parameters and bodies."""
    roots = list(doc.get("components", {}).get("schemas", {}).values())
    for path, _, op in operations(doc):
        roots += [each.get("schema") for each in parameters(doc, path, op)]
        roots += [media.get("schema") for _, media in bodies(doc, op)]
    return [found for root in roots for found in subschemas(root)]


def success_of(op: dict[str, Any]) -> list[str]:
    """List the statuses an operation returns when it succeeds."""
    return [status for status in op.get("responses", {}) if status.startswith("2")]


def failures_of(doc: dict[str, Any], op: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """List each of an operation's responses that isn't a success, with its status."""
    return [(status, each) for status, each in responses(doc, op).items() if not status.startswith("2")]


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Check that the reply takes one of the three allowed forms."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        kinds = [match[1] for line in output if (match := LINE.fullmatch(line))]
        right = (
            len(kinds) == len(output) and kinds in (["Wrote", "Page"], ["Nothing to change", "Page"]) and not missing
        )
    return [] if right else [("reply-form", "reply")]


def service_of(output: list[str], inputs: dict[str, str]) -> str | None:
    """Return the service from the name of the reply's API or interface file, or else from the `service` input."""
    path = checks.written_by(output)
    named = FILE.fullmatch(path.name) if path else None
    return named[2] if named else inputs.get("service")


def wrote_lines(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find a file in the wrong place or with the wrong name, and a page other than `system.html` next to it.

    The file is `api-<service>.json` or `interface-<service>.json`, in `out`.
    """
    api, page = Path(LINE.fullmatch(output[0])[2]), LINE.fullmatch(output[-1])  # reply_form checked both
    named = FILE.fullmatch(api.name)
    found: Broken = []
    if not named or ("service" in inputs and named[2] != inputs["service"]):
        found.append(("wrote-lines", output[0]))
    if "out" in inputs and Path(inputs["out"]).resolve() != api.parent.resolve():
        found.append(("wrote-lines", output[0]))
    if not page or page[1] != "Page" or Path(page[2]) != api.parent / "system.html":
        found.append(("wrote-lines", output[-1]))
    return found


def numbered_into(system: dict[str, Any], service: str, *, http: bool = True) -> tuple[str, set[str]] | None:
    """Return the service's box name and the parts numbered arrows point to; None if there is no such arrow.

    With `http`, those are the arrows over HTTP, which the API covers. Otherwise they're the arrows with `calls`,
    which reach the service some other way and which the interface covers.
    """
    boxes = [
        box
        for box in system.get("boxes", [])
        if checks.slug(str(box.get("name", ""))) == service and box.get("kind") == "service"
    ]
    if not boxes:
        return None
    name = boxes[0]["name"]
    arrows = [
        each
        for each in system.get("arrows", [])
        if each.get("to") == name and (checks.over_http(each) if http else "calls" in each)
    ]
    return (name, {part for each in arrows for part in each.get("to_parts", [])}) if arrows else None


class Given(checks.Given):
    """The inputs given to the check, read in, plus the service, which a numbered arrow must point to."""

    def unready(self) -> list[str]:
        """List each given input that can't be used the way `## In` describes."""
        found = super().unready()
        return [*found, "service"] if "service" in self.inputs and not self.called(self.inputs["service"]) else found

    def called(self, service: str) -> bool:
        """Tell whether the service is a folder name and, when `system` is given, a numbered arrow points to it.

        The arrow goes over HTTP, or has `calls` because it reaches the service some other way.
        """
        if not SERVICE.fullmatch(service):
            return False
        if self.system is None:
            return True
        return any(numbered_into(self.system, service, http=http) is not None for http in (True, False))


def api_problems(doc: Any, twice: list[str]) -> list[str]:  # ruff: ignore[any-type]: whatever JSON the file holds
    """List the problems that the validator, the schema or a repeated key reveals in the document."""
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
    """Find problems with the document's form; the validator catches an operationId used twice."""
    return [("api-form", f"{path.name}: {each}") for each in api_problems(doc, twice)]


def service_parts(
    title: str, used: set[str], service: str, system: dict[str, Any] | None, *, http: bool = True
) -> Broken:
    """Find a title that isn't the service's name, or a part that no arrow of the right kind points to.

    `used` is the parts the API's operations or the interface's entries name. With `http`, the arrows are the ones over
    HTTP, and every part they point to must handle an operation. Otherwise they're the arrows with `calls`, and an
    entry doesn't have to name its part, so a part they point to may have no entry.
    """
    found: Broken = []
    into = numbered_into(system, service, http=http) if system is not None else None
    if checks.slug(title) != service or (into is not None and title != into[0]):
        found.append(("service-parts", f"title: {title}"))
    if into is None:
        return found
    field = "x-part" if http else "part"
    found += [("service-parts", f"{field}: {each}") for each in sorted(used - into[1])]
    return found + ([("service-parts", f"no operation: {each}") for each in sorted(into[1] - used)] if http else [])


def rests_of(doc: dict[str, Any]) -> list[dict[str, str]]:
    """List every entry of every `rests` in the API's `x-choices` or the interface's `choices`."""
    return [rest for choice in doc.get("x-choices", doc.get("choices", [])) for rest in choice["rests"]]


def failure_ids(doc: dict[str, Any]) -> list[str]:
    """List the `x-failure` of every example of the document."""
    return [
        each["x-failure"]
        for _, _, op in operations(doc)
        for _, media in bodies(doc, op)
        for each in named_examples(doc, media).values()
        if "x-failure" in each
    ]


def ids_there(doc: dict[str, Any], given: Given) -> Broken:
    """Find requirement ids missing from the requirements, and failure ids missing from the system's failures.

    The ids come from the API's operations and examples, or from the interface's entries, and from the choices.
    """
    if "calls" in doc:
        requirements = {req for call in doc["calls"] for req in call.get("requirements", [])}
        failures = {each["failure"] for call in doc["calls"] for each in call.get("failures", []) if "failure" in each}
    else:
        requirements = {req for _, _, op in operations(doc) for req in op["x-requirements"]}
        failures = set(failure_ids(doc))
    requirements |= {rest["requirement"] for rest in rests_of(doc) if "requirement" in rest}
    found: Broken = []
    if given.requirements is not None:
        known = {each["id"] for each in given.requirements["requirements"]}
        found += [("names-there", each) for each in sorted(requirements - known)]
    if given.system is not None:
        known = {each.get("id") for each in given.system.get("failures", []) if isinstance(each.get("id"), str)}
        found += [("names-there", each) for each in sorted(failures - known)]
    return found


def rests_good(doc: dict[str, Any], given: Given) -> Broken:
    """Find a quote that isn't exact, isn't a want or from a comment on the design, or has been replaced."""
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
            found.append(("names-there", f"{each['word']}: {each['quote']}"))
    return found


def last_word(segment: str) -> str:
    """Return the last word of a path segment, in lower case."""
    return re.split(r"[-_]", segment.lower())[-1]


def plural(word: str) -> bool:
    """Tell whether a word is plural: an irregular plural, or over two letters and ending in s but not ss, us or is."""
    return word in PLURALS or (len(word) > 2 and word.endswith("s") and not word.endswith(NO_S))  # ruff: ignore[magic-value-comparison]


def is_id(segment: str) -> bool:
    """Tell whether a path segment is a parameter such as `{<name>}`."""
    return segment.startswith("{") and segment.endswith("}")


def segments(path: str) -> list[str]:
    """List the segments of a path."""
    return [each for each in path.split("/") if each]


def collections(ops: list[Operation]) -> set[str]:
    """Return the paths that are collections: ones another path extends with an id, and ones a POST creates in."""
    found = set()
    for path, _, _ in ops:
        parts = segments(path)
        if len(parts) > 1 and is_id(parts[-1]) and not is_id(parts[-2]):
            found.add("/" + "/".join(parts[:-1]))
    return found | {path for path, method, _ in ops if method == "post" and not is_id((segments(path) or [""])[-1])}


def path_names(doc: dict[str, Any]) -> Broken:
    """Find path segments named for an action, and collections whose last segment isn't plural."""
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
    """Return the schema of an operation's request body, or an empty object when it has none."""
    media = next(iter(request_body(doc, op).get("content", {}).values()), {})
    return resolve(doc, media.get("schema"))


def method_of_one(path: str, method: str, collection: set[str]) -> bool:
    """Tell whether a method meant for a single thing is used on one: the path ends in an id or isn't a collection."""
    parts = segments(path)
    return bool(parts) and (is_id(parts[-1]) or path not in collection) if method in ONE_THING else True


def methods_fit(doc: dict[str, Any]) -> Broken:
    """Find a GET with a body, a POST on one thing, a PUT, PATCH or DELETE on a collection, or a wrong `required`."""
    ops = operations(doc)
    collection = collections(ops)
    found: Broken = []
    for path, method, op in ops:
        schema = body_schema(doc, op)
        required = set(schema.get("required", []))
        if method == "get" and "requestBody" in op:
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


def failure_status(doc: dict[str, Any], path: str, method: str, op: dict[str, Any], status: str) -> bool:
    """Tell whether a failure's status is a number of 400 or above, with 404, 409 and 422 only where they apply."""
    if not (status.isdigit() and len(status) == 3 and int(status) >= 400):  # ruff: ignore[magic-value-comparison]
        return False
    sent = bool(op.get("requestBody")) or any(each.get("in") == "query" for each in parameters(doc, path, op))
    return {
        "404": any(is_id(part) for part in segments(path)),
        "409": method != "get",
        "422": sent,
    }.get(status, True)


def statuses_fit(doc: dict[str, Any]) -> Broken:
    """Find a success status that doesn't fit the method, a 204 with a body, or a failure status in the wrong place.

    Only the methods the rule covers have a success status they must use, so a HEAD, say, can return any success.
    """
    found: Broken = []
    for path, method, op in operations(doc):
        label = f"{method.upper()} {path}"
        if method in SUCCESS and success_of(op) != [SUCCESS[method]]:
            found.append(("statuses-fit", f"{label}: {success_of(op)}"))
        elif SUCCESS.get(method) == "204" and "content" in responses(doc, op)["204"]:
            found.append(("statuses-fit", f"{label}: 204 body"))
        found += [
            ("statuses-fit", f"{label}: {status}")
            for status, _ in failures_of(doc, op)
            if not failure_status(doc, path, method, op, status)
        ]
    return found


def code_of(each: dict[str, Any]) -> object:
    """Return the `code` of a failure's example, or None when its value doesn't follow the Error schema."""
    value = each.get("value")
    error = value.get("error") if isinstance(value, dict) else None
    return error.get("code") if isinstance(error, dict) else None


def error_example(label: str, status: str, name: str, each: dict[str, Any]) -> Broken:
    """Check one example of a failure: that its code matches its key, that it has a summary, and its `x-failure`."""
    found: Broken = []
    if code_of(each) != name:
        found.append(("error-shape", f"{label} {status}: {name}"))
    if not str(each.get("summary", "")).strip():
        found.append(("error-shape", f"{label} {status} {name}: summary"))
    if ("x-failure" in each) != status.startswith("5"):  # 500 and above
        found.append(("error-shape", f"{label} {status} {name}: x-failure"))
    return found


def error_shape(doc: dict[str, Any]) -> Broken:
    """Find a failure not using the Error schema, an example whose code isn't its key, or a code with two statuses."""
    found: Broken = []
    statuses: dict[str, set[str]] = {}
    for path, method, op in operations(doc):
        label = f"{method.upper()} {path}"
        for status, response in failures_of(doc, op):
            media = response.get("content", {}).get("application/json", {})
            if media.get("schema") != {"$ref": "#/components/schemas/Error"} or "examples" not in media:
                found.append(("error-shape", f"{label} {status}"))
                continue
            for name, each in named_examples(doc, media).items():
                found += error_example(label, status, name, each)
                statuses.setdefault(name, set()).add(status)
    return found + [
        ("error-shape", f"{name}: {sorted(each)}") for name, each in sorted(statuses.items()) if len(each) > 1
    ]


def fits_schema(doc: dict[str, Any], schema: dict[str, Any], value: Any) -> bool:  # ruff: ignore[any-type]: an example
    """Tell whether an example matches its schema, using the document's components to resolve `$ref`s."""
    try:
        return jsonschema.Draft202012Validator({**schema, "components": doc.get("components", {})}).is_valid(value)
    except Exception:  # ruff: ignore[catch-exception-or-base-exception]: a schema that can't be used is one no example fits
        return False


def examples_fit(doc: dict[str, Any]) -> Broken:
    """Find a body with no example, an example that doesn't match its schema, or an object allowing unlisted fields."""
    found: Broken = [
        ("examples-fit", f"schema: {each.get('type')}")
        for each in all_schemas(doc)
        if (each.get("type") == "object" or "properties" in each) and each.get("additionalProperties") is not False
    ]
    for path, method, op in operations(doc):
        for where, media in bodies(doc, op):
            held = examples_of(doc, media)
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
        found += [name for _, media in bodies(doc, op) for name in media.get("examples", {})]
    return found


def snake_case(doc: dict[str, Any]) -> Broken:
    """Find a name that isn't snake_case."""
    return [("snake-case", each) for each in sorted(set(names_of(doc))) if not SNAKE.fullmatch(each)]


def ruled_out(doc: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find any term in the document's text that wants.json rules out."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    texts = list(checks.strings(doc))
    return [("no-ruled-out", term) for term in terms if any(checks.holds(text, term) for text in texts)]


def page_fresh(out: Path, inputs: dict[str, str]) -> Broken:
    """Find any file the page is built from that is newer than the page."""
    page = out / "system.html"
    if not page.is_file():
        return []
    names = ("system.json", "open-system.json", "open-api-*.json", "api-*.json", "interface-*.json", "level-*.svg")
    sources = [path for name in names for path in out.glob(name)]
    sources += [Path(inputs["requirements"])] if "requirements" in inputs else []
    return [("page-fresh", path) for path in sources if path.is_file() and path.stat().st_mtime > page.stat().st_mtime]


def against_doc(doc: dict[str, Any], service: str, given: Given) -> Broken:
    """Find problems in a well-formed API, as far as the given inputs make it possible to tell."""
    found = path_names(doc) + methods_fit(doc) + statuses_fit(doc) + error_shape(doc) + examples_fit(doc)
    used = {op["x-part"] for _, _, op in operations(doc)}
    found += snake_case(doc) + service_parts(doc["info"]["title"], used, service, given.system)
    found += ids_there(doc, given) + rests_good(doc, given)
    return found + (ruled_out(doc, given.wants) if given.wants is not None else [])


def against_interface(doc: dict[str, Any], service: str, given: Given) -> Broken:
    """Find problems in a well-formed interface, as far as the given inputs make it possible to tell."""
    used = {call["part"] for call in doc["calls"] if "part" in call}
    found = service_parts(doc["title"], used, service, given.system, http=False)
    found += ids_there(doc, given) + rests_good(doc, given)
    return found + (ruled_out(doc, given.wants) if given.wants is not None else [])


def interface_form(doc: Any, twice: list[str], path: Path) -> Broken:  # ruff: ignore[any-type]: whatever JSON it holds
    """Find a repeated key, or an interface that doesn't match its schema."""
    found = [("api-form", f"{path.name}: key twice: {key}") for key in twice]
    if not checks.fits(INTERFACE, doc):
        found.append(("api-form", f"{path.name}: does not fit {INTERFACE.name}"))
    return found


def written(output: list[str], inputs: dict[str, str], given: Given) -> Broken:
    """Find problems with the files the reply mentions."""
    api = checks.written_by(output)
    if api is None:
        return []
    doc, twice = load(api)
    named = FILE.fullmatch(api.name)
    interface = bool(named) and named[1] == "interface"
    found: Broken = []
    if doc is None:
        found.append(("files-there", api))
    else:
        found += interface_form(doc, twice, api) if interface else api_form(doc, twice, api)
    if checks.text_of(api.parent / "system.html") is None:
        found.append(("files-there", api.parent / "system.html"))
    found += page_fresh(api.parent, inputs)
    if doc is not None and not any(rule == "api-form" for rule, _ in found):
        service = service_of(output, inputs) or ""
        found += against_interface(doc, service, given) if interface else against_doc(doc, service, given)
        found += checks.questions_rested(rests_of(doc), api.parent / f"open-api-{service}.json", OPEN)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it breaks."""
    found = reply_form(output, asks)
    given = Given(inputs, STEP)
    found += checks.inputs_ready(asks, given)
    out, service = checks.out_of(output, inputs), service_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    if service is not None:
        found += checks.open_form(asks, out / f"open-api-{service}.json", OPEN)
    if not output or not LINE.fullmatch(output[0]) or LINE.fullmatch(output[0])[1] == "Page":
        return found
    return found + wrote_lines(output, inputs) + written(output, inputs, given)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
