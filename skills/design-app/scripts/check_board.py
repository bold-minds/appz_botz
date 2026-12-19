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
BOARD, OPEN = HERE / "board.schema.json", HERE / "open-board.schema.json"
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
        first, middle, last = output[0], output[1:-1], output[-1]
        wrote = bool(LINE.fullmatch(first)) and first.startswith("Wrote: ")
        wrote = wrote and all(line.startswith("Wrote: ") and LINE.fullmatch(line) for line in middle)
        nothing = first.startswith("Nothing to change: ") and bool(LINE.fullmatch(first)) and not middle
        right = len(output) > 1 and last.startswith("Page: ") and (wrote or nothing) and not missing
    return [] if right else [("reply-form", "reply")]


def screen_paths(design: Path, board: dict[str, Any]) -> list[Path]:
    """List both files of every screen on the board."""
    return [design / "screens" / f"{screen['id']}-{side}.html" for screen in board["screens"] for side in SIDES]


def wrote_lines(lines: list[tuple[str, Path]], board: Any, inputs: dict[str, str]) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Check the files the lines mention, and where they are."""
    design = design_of(lines)
    allowed = set(screen_paths(design, board)) if checks.fits(BOARD, board) else None
    screens = [path for kind, path in lines[1:-1] if kind == "Wrote"]
    right = lines[0][1].name == "board.json" and lines[-1] == ("Page", design / "whiteboard.json")
    right = right and all(kind == "Wrote" for kind, _ in lines[1:-1])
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
    """Check board.json against its schema, and look for an `id` or a `name` used twice."""
    if not checks.fits(BOARD, board):
        return [("board-form", path)]
    for key in ("id", "name"):
        keys = [screen[key] for screen in board["screens"]]
        if len(set(keys)) != len(keys):
            return [("board-form", path)]
    return []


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


def good_pairs(board: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a quote in a screen's `from` that no want or comment on this design backs, or that's listed as replaced."""
    stands = {(each["word"], each["quote"]) for each in wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in wants["replaced"]}
    comments = {each["id"]: each["words"] for each in held if checks.about(each, STEP)}
    found: Broken = []
    for screen in board["screens"]:
        for each in screen["from"]:
            pair = (each.get("word"), each.get("quote"))
            if "word" not in each:
                continue
            backed = pair in stands or each["quote"] in comments.get(each["word"], "")
            if not backed or pair in replaced:
                found.append(("from-good", f"{screen['id']}: {each['word']}"))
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
        found += good_pairs(board, held, wants)
    if wants is not None:
        found += ruled_out(design, board, wants)
    return found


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
    found += wrote_lines(lines, board, inputs) + files_there(lines) + board_form(board, design / "board.json")
    if not checks.fits(BOARD, board):
        return found
    return found + drawing(design, board, held, wants, Path(inputs["words"]) if held is not None else None)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
