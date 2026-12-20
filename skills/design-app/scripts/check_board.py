#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check design-app's reply and the files it writes against the skill's `## Out`."""

import importlib.util
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the checks the plugin's skills share, loaded by path
SHARED.loader.exec_module(checks)
BOARD, OPEN, MAP = HERE / "board.schema.json", HERE / "open-board.schema.json", HERE / "map.schema.json"
PAGES = ("whiteboard.json", "features.html", "flows.html")  # the files on the reply's `Page:` lines, in their order
TAGS = {"gap", "part"}  # the tags every app has; an app adds its own in the map's `tags`
TOOL = HERE.parents[1] / "tools" / "make_whiteboard.py"  # make-whiteboard, which sits in the plugin next to its skills
STEP = "design-app"  # comments and answers tagged with this step are about this design
SIDES = ("phone", "computer")
MAX_CHARS = 14_000
LINE = checks.LINE
HIDDEN = {"script", "style", "title"}  # not `head`: if a page never closes it, what comes after is still shown
SHOWN_ATTRS = {"placeholder", "value", "alt", "aria-label", "label", "title"}
INSIDE = ("data:", "#")  # how addresses that stay inside the page start: inline data, or a link to part of the page
CSS_LOADS = (  # what a style element or attribute loads: whatever `@import` and `url()` point to
    r"""@import\s+(?:url\(\s*)?["']?\s*([^"'\s);]+)""",
    r"""\burl\(\s*["']?\s*([^"'\s)]+)""",
)
ADDRESS = re.compile(r"[\s,]*(\S+)")  # the next address in a srcset, which runs up to a space
GESTURES = re.compile(r"(?<!\w)(swip(?:e|es|ed|ing)|tap(?:s|ped|ping)?|pinch(?:es|ed|ing)?)(?!\w)", re.IGNORECASE)
PRONOUNS = re.compile(r"(?<!\w)(he|she|him|her|his|hers)(?!\w)", re.IGNORECASE)


class Visible(HTMLParser):
    """Collect the text a page shows: its body without scripts and styles, plus the attributes that display text."""

    def __init__(self) -> None:
        """Start with nothing collected."""
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Note that a hidden element has started, or collect the text attributes of a visible one."""
        if tag in HIDDEN:
            self.hidden += 1
        elif not self.hidden:
            self.parts.extend(value for name, value in attrs if name in SHOWN_ATTRS and value)

    def handle_endtag(self, tag: str) -> None:
        """Note that a hidden element has ended."""
        if tag in HIDDEN and self.hidden:
            self.hidden -= 1

    def handle_data(self, data: str) -> None:
        """Collect text that isn't hidden."""
        if not self.hidden:
            self.parts.append(data)


class Loads(HTMLParser):
    """Collect every address a page's elements load: each `src`, each address in a `srcset`, and a link's `href`."""

    def __init__(self) -> None:
        """Start with nothing collected."""
        super().__init__()
        self.addresses: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Collect what an element loads."""
        for name, value in attrs:
            if name == "src" or (tag == "link" and name == "href"):
                self.addresses.append(value or "")
            elif name == "srcset":
                self.addresses.extend(candidates(value or ""))


def candidates(srcset: str) -> list[str]:
    """Return the addresses in a srcset. Each address runs up to a space, and its descriptor then runs up to a comma.

    A comma inside an address, as in a `data:` address, is part of it; a comma at the end of an address also ends
    that candidate.
    """
    found: list[str] = []
    rest = srcset
    while match := ADDRESS.match(rest):
        address, rest = match[1], rest[match.end() :]
        found.append(address.rstrip(","))
        rest = rest if address.endswith(",") else rest.partition(",")[2]
    return found


def loads(page: str) -> list[str]:
    """Return every address a page loads from outside itself."""
    parser = Loads()
    parser.feed(page)
    parser.close()
    styles = [found for pattern in CSS_LOADS for found in re.findall(pattern, page, re.IGNORECASE)]
    return [each for each in [*parser.addresses, *styles] if each.strip() and not each.strip().startswith(INSIDE)]


def visible(page: str) -> str:
    """Return the text a page shows."""
    parser = Visible()
    parser.feed(page)
    parser.close()
    return " ".join(parser.parts)


def named(output: list[str]) -> list[tuple[str, Path]]:
    """List the files the reply mentions, each with the kind of line it's on."""
    return [(match[1], Path(match[2])) for line in output if (match := LINE.fullmatch(line))]


def design_of(lines: list[tuple[str, Path]]) -> Path:
    """Return the folder of the board.json line, or of the first line if no line mentions a board."""
    return next((path.parent for _, path in lines if path.name == "board.json"), lines[0][1].parent)


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Check that the reply takes exactly one of the three allowed forms."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        head, pages = output[: -len(PAGES)], output[-len(PAGES) :]
        paged = len(head) > 0 and all(line.startswith("Page: ") and LINE.fullmatch(line) for line in pages)
        wrote = all(line.startswith("Wrote: ") and LINE.fullmatch(line) for line in head)
        nothing = len(head) == 1 and head[0].startswith("Nothing to change: ") and bool(LINE.fullmatch(head[0]))
        right = paged and (wrote or nothing) and not missing
    return [] if right else [("reply-form", "reply")]


def screen_paths(design: Path, board: dict[str, Any]) -> list[Path]:
    """List both files of every screen on the board."""
    return [design / "screens" / f"{screen['id']}-{side}.html" for screen in board["screens"] for side in SIDES]


def wrote_lines(lines: list[tuple[str, Path]], board: Any, inputs: dict[str, str]) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Check the files the lines mention, and where they are."""
    design = design_of(lines)
    allowed = set(screen_paths(design, board)) if checks.fits(BOARD, board) else None
    head, pages = lines[: -len(PAGES)], lines[-len(PAGES) :]
    wrote = [path for _, path in head[1:]]
    right = lines[0][1].name == "board.json" and pages == [("Page", design / name) for name in PAGES]
    right = right and all(kind == "Wrote" for kind, _ in head[1:])
    screens = wrote[:-1] if wrote[-1:] == [design / "map.json"] else wrote  # map.json comes last, when it changed
    right = right and (allowed is None or set(screens) <= allowed)
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == design.resolve())
    return [] if right else [("wrote-lines", lines[0][1])]


def files_there(lines: list[tuple[str, Path]]) -> Broken:
    """Find any file a line mentions that doesn't exist or can't be read."""
    found: Broken = []
    for _, path in lines:
        held = checks.read(path) if path.suffix == ".json" else checks.text_of(path)
        if held is None:
            found.append(("files-there", path))
    return found


def board_form(board: Any, path: Path) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Check board.json against its schema, and look for an `id` or a `name` used twice.

    Each shared part's first drawing, and every page it's on, has to be a screen on the board, because every page with
    the part copies it from there.
    """
    if not checks.fits(BOARD, board):
        return [("board-form", path)]
    for key in ("id", "name"):
        keys = [screen[key] for screen in board["screens"]]
        if len(set(keys)) != len(keys):
            return [("board-form", path)]
    ids = {screen["id"] for screen in board["screens"]}
    pages = {page for part in board.get("parts", []) for page in [part["source"], *part["on"]]}
    return [("board-form", path)] if pages - ids else []


def screen_files(design: Path, board: dict[str, Any]) -> Broken:
    """Find screen files that are missing or too long, and files in `screens/` that don't belong to any screen."""
    found: Broken = []
    paths = screen_paths(design, board)
    for path in paths:
        page = checks.text_of(path)
        if page is None or len(page) >= MAX_CHARS:
            found.append(("screen-files", path.name))
    folder = design / "screens"
    held = sorted(folder.iterdir()) if folder.is_dir() else []
    found.extend(("screen-files", path.name) for path in held if path not in paths)
    return found


def screens_offline(design: Path, board: dict[str, Any]) -> Broken:
    """Find screen files that load something from outside themselves, such as another file or a web address."""
    return [("screens-offline", path.name) for path in screen_paths(design, board) if loads(checks.text_of(path) or "")]


def whiteboard_fresh(design: Path, board: dict[str, Any], words: Path | None) -> Broken:
    """Find a whiteboard that is missing, or that was made before the last change to the design.

    With `words`, its stamp has to match the one make-whiteboard would give the design now. If a screen file can't be
    read, the screen rule already reports it, so the stamps aren't compared. Without `words`, as in the hook,
    board.json and the screens mustn't be newer than the whiteboard.
    """
    path = design / "whiteboard.json"
    if not path.is_file():
        return [("whiteboard-fresh", path)]
    if words is None:
        sources = [design / "board.json", *screen_paths(design, board)]
        made = path.stat().st_mtime
        newer = any(each.is_file() and each.stat().st_mtime > made for each in sources)
        return [("whiteboard-fresh", path)] if newer else []
    if any(checks.text_of(each) is None for each in screen_paths(design, board)):
        return []
    held = checks.read(path)
    try:
        now = checks.load(TOOL).stamp(design, words)
    except OSError, TypeError, ValueError:  # make-whiteboard can't build a stamp, so no whiteboard.json counts as fresh
        now = None
    fresh = now is not None and isinstance(held, dict) and held.get("made-from") == now
    return [] if fresh else [("whiteboard-fresh", path)]


def from_asked(design: Path, board: dict[str, Any]) -> Broken:
    """Find a `question` in a screen's `from` that isn't in open-board.json."""
    named = [each for screen in board["screens"] for each in screen["from"]]
    return checks.questions_rested(named, design / "open-board.json", OPEN)


def good_pairs(quoted: list[tuple[str, Any]], held: list[dict[str, str]], wants: dict[str, Any], rule: str) -> Broken:
    """Find a quote that no want or comment on this design backs, or that's listed as replaced, after what it's in."""
    stands = {(each["word"], each["quote"]) for each in wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in wants["replaced"]}
    comments = {each["id"]: each["words"] for each in held if checks.about(each, STEP)}
    found: Broken = []
    for where, quotes in quoted:
        for each in quotes:
            pair = (each.get("word"), each.get("quote"))
            if "word" not in each:
                continue
            backed = pair in stands or each["quote"] in comments.get(each["word"], "")
            if not backed or pair in replaced:
                found.append((rule, f"{where}: {each['word']}"))
    return found


def ruled_out(design: Path, board: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a screen whose name, `shows` or visible text, or a question in open-board.json, has a ruled-out term."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    found: Broken = []
    for screen in board["screens"]:
        pages = [checks.text_of(design / "screens" / f"{screen['id']}-{side}.html") or "" for side in SIDES]
        shown = " ".join([screen["name"], screen["shows"], *map(visible, pages)])
        found.extend(("no-ruled-out", f"{screen['id']}: {term}") for term in terms if checks.holds(shown, term))
    asked = checks.read(design / "open-board.json")
    if not checks.fits(OPEN, asked):  # open-form reports a file in the wrong form, or one that shouldn't be there
        return found
    for question in asked["questions"]:
        said = " ".join([question["question"], question["pick"], question["why"]])
        found.extend(("no-ruled-out", f"{question['id']}: {term}") for term in terms if checks.holds(said, term))
    return found


def flagged(design: Path, board: dict[str, Any], side: str, words: re.Pattern[str], rule: str) -> Broken:
    """Find each word from `words` in the text shown on one side of every screen, once per file, in lower case."""
    found: Broken = []
    for screen in board["screens"]:
        path = design / "screens" / f"{screen['id']}-{side}.html"
        seen = dict.fromkeys(each.lower() for each in words.findall(visible(checks.text_of(path) or "")))
        found.extend((rule, f"{path.name}: {each}") for each in seen)
    return found


def drawing(
    design: Path,
    board: dict[str, Any],
    held: list[dict[str, str]] | None,
    wants: dict[str, Any] | None,
    words: Path | None,
) -> Broken:
    """Check the screens as far as the given inputs allow. `words` is passed only when it can be read."""
    found = screen_files(design, board) + screens_offline(design, board) + whiteboard_fresh(design, board, words)
    found += from_asked(design, board) + flagged(design, board, "computer", GESTURES, "no-phone-gestures")
    found += [each for side in SIDES for each in flagged(design, board, side, PRONOUNS, "no-pronouns")]
    if held is not None and wants is not None:
        found += good_pairs([(screen["id"], screen["from"]) for screen in board["screens"]], held, wants, "from-good")
    if wants is not None:
        found += ruled_out(design, board, wants)
    return found


def features_of(the_map: dict[str, Any]) -> list[dict[str, Any]]:
    """List the map's features, group after group, in the order they're numbered."""
    return [feature for group in the_map["groups"] for feature in group["features"]]


def map_form(the_map: Any, path: Path) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Check map.json against its schema, and look for two features or two flows with the same name."""
    if not checks.fits(MAP, the_map):
        return [("map-form", path)]
    for listed in (features_of(the_map), the_map["flows"]):
        names = [each["name"] for each in listed]
        if len(set(names)) != len(names):
            return [("map-form", path)]
    return []


def map_names(the_map: dict[str, Any], board: dict[str, Any]) -> Broken:
    """Find each page, flow and tag the map mentions that doesn't exist, after the feature or flow that mentions it."""
    ids, flows = {screen["id"] for screen in board["screens"]}, the_map["flows"]
    known = {"pages": ids, "flows": {flow["name"] for flow in flows}, "tags": TAGS | set(the_map.get("tags", {}))}
    named = [("pages", page, ids) for page in the_map["pages"]]
    named += [(each["name"], name, known[key]) for each in features_of(the_map) for key in known for name in each[key]]
    named += [(flow["name"], step["page"], ids) for flow in flows for step in flow["steps"] if "page" in step]
    return [("map-names", f"{where}: {name}") for where, name, among in named if name not in among]


def features_placed(the_map: dict[str, Any]) -> Broken:
    """Find each feature that's missing, and each feature whose `gap` mark doesn't match whether it's missing.

    A feature is missing when it's on no page and the owner didn't put it off for later. It should be marked `gap`
    then, and only then. A feature for later is listed on its own at the end of the features page, never as missing.
    """
    placed = [(each, each["pages"] or "later" in each) for each in features_of(the_map)]
    missing = [(each, ok, not each["pages"] and "later" not in each) for each, ok in placed]
    marked = [(each, ok and ("gap" in each["tags"]) == gone) for each, ok, gone in missing]
    return [("features-placed", each["name"]) for each, ok in marked if not ok]


def pages_needed(design: Path, the_map: dict[str, Any], board: dict[str, Any]) -> Broken:
    """Find each page with no short name, feature or flow, unless the owner is asked about removing it or kept it."""
    on = {page for each in features_of(the_map) for page in each["pages"]}
    walked = {step.get("page") for flow in the_map["flows"] for step in flow["steps"]}
    asked = checks.read(design / "open-board.json")
    questions = {each["id"]: each["question"] for each in asked["questions"]} if checks.fits(OPEN, asked) else {}
    found: Broken = []
    for screen in board["screens"]:
        removal = f'Remove "{screen["name"]}"'
        asking = any(questions.get(each.get("question"), "").startswith(removal) for each in screen["from"])
        asking = asking or any(each.get("kept") for each in screen["from"])
        if not asking and not (screen["id"] in the_map["pages"] and screen["id"] in on and screen["id"] in walked):
            found.append(("pages-needed", screen["id"]))
    return found


def flows_have_features(the_map: dict[str, Any]) -> Broken:
    """Find each flow that no feature is part of."""
    used = {name for each in features_of(the_map) for name in each["flows"]}
    return [("flows-have-features", flow["name"]) for flow in the_map["flows"] if flow["name"] not in used]


def map_words(the_map: dict[str, Any], wants: dict[str, Any] | None) -> Broken:
    """Find each guessed pronoun in the map's flows, and each ruled-out term in its text apart from what it quotes.

    A feature the owner put off can be named with a term they ruled out for now, when its `later` quotes the same
    entry that ruled the term out, because the features page lists it only as something for later.
    """
    flows = the_map["flows"]
    told = [flow[key] for flow in flows for key in ("name", "starts", "ends")]
    told += [step[key] for flow in flows for step in flow["steps"] for key in ("who", "does")]
    said = dict.fromkeys(each.lower() for each in PRONOUNS.findall(" ".join(told)))
    found: Broken = [("no-pronouns", f"map.json: {each}") for each in said]
    shown = [the_map["who"], *the_map["pages"].values(), *the_map.get("tags", {}).values(), *told]
    shown += [group["name"] for group in the_map["groups"]]
    named = [
        (f"{each['name']} {each['does']}", {q["word"] for q in each.get("later", [])}) for each in features_of(the_map)
    ]
    rulings = [(term, each.get("word")) for each in wants["ruled_out"] for term in each["terms"]] if wants else []
    hit = [
        term
        for term, word in rulings
        if checks.holds(" ".join(shown), term)
        or any(checks.holds(text, term) for text, off in named if word not in off)
    ]
    return found + [("no-ruled-out", f"map.json: {term}") for term in dict.fromkeys(hit)]


def mapped(design: Path, board: dict[str, Any], given: checks.Given) -> Broken:
    """Check map.json against the board and the owner's words, as far as the given inputs allow."""
    the_map = checks.read(design / "map.json")
    found = map_form(the_map, design / "map.json")
    if found:
        return found
    found = map_names(the_map, board) + features_placed(the_map) + pages_needed(design, the_map, board)
    found += flows_have_features(the_map)
    if given.words is not None and given.wants is not None:
        quoted = [(each["name"], each["from"]) for each in features_of(the_map)]
        found += good_pairs(quoted, given.words, given.wants, "features-from-wants") + put_off(the_map, given)
    return found + map_words(the_map, given.wants)


def put_off(the_map: dict[str, Any], given: checks.Given) -> Broken:
    """Find each quote putting a feature off for later that isn't the owner's exact words, or that they replaced.

    The owner can put something off anywhere, in the chat as well as on the design, so the quote can come from any
    entry in words.json.
    """
    said = {each["id"]: each["words"] for each in given.words or []}
    replaced = {(each["word"], each["quote"]) for each in (given.wants or {}).get("replaced", [])}
    return [
        ("features-from-wants", f"{feature['name']}: {each['word']}")
        for feature in features_of(the_map)
        for each in feature.get("later", [])
        if each["quote"] not in said.get(each["word"], "") or (each["word"], each["quote"]) in replaced
    ]


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find every rule the reply breaks, with the rule's id and where it's broken."""
    given = checks.Given(inputs, STEP)
    found = reply_form(output, asks) + checks.inputs_ready(asks, given)
    held, wants = given.words, given.wants
    lines = named(output)
    design = design_of(lines) if lines else Path(inputs["out"]) if "out" in inputs else None
    if design is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, design / "open-board.json", OPEN)
    if not lines:
        return found
    board = checks.read(design / "board.json")
    formed = board_form(board, design / "board.json")
    found += wrote_lines(lines, board, inputs) + files_there(lines) + formed
    if not checks.fits(BOARD, board):
        return found
    found += drawing(design, board, held, wants, Path(inputs["words"]) if held is not None else None)
    return found if formed else found + mapped(design, board, given)  # the map's names need each screen's own id


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
