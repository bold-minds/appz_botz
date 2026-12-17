#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of design-app and the files it writes, as the skill's `## Out` says it."""

import importlib.util
import json
import re
import sys
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING, Any

import jsonschema
import skill_check

if TYPE_CHECKING:
    from types import ModuleType

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
TOOL = HERE.parents[1] / "tools" / "make_whiteboard.py"  # make-whiteboard, in the plugin beside its skills
STEP = "design-app"  # the step whose comments and answers are about this design
KINDS = {"said", "comment", "answer"}  # the kinds of words.json's entries that are sorted
SIDES = ("phone", "computer")
MAX_CHARS = 14_000
LINE = re.compile(r"(Wrote|Nothing to change|Page): (\S.*)")
QUESTION = re.compile(r"Q(\d+): (.+) Pick: (\S.*)")
HIDDEN = {"script", "style", "title"}  # never `head`: a page that doesn't close it shows what comes after
SHOWN_ATTRS = {"placeholder", "value", "alt", "aria-label", "label", "title"}
INSIDE = ("data:", "#")  # how an address starts that a page holds itself: its own data, or a part of the page
CSS_LOADS = (  # what a stylesheet loads, in a style element or attribute: what `@import` and `url()` name
    r"""@import\s+(?:url\(\s*)?["']?\s*([^"'\s);]+)""",
    r"""\burl\(\s*["']?\s*([^"'\s)]+)""",
)
ADDRESS = re.compile(r"[\s,]*(\S+)")  # the next address of a srcset: it runs to a space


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


def fits(name: str, held: Any) -> bool:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Tell whether JSON fits the schema `<name>.schema.json`."""
    try:
        jsonschema.validate(held, read(HERE / f"{name}.schema.json"))
    except jsonschema.ValidationError:
        return False
    return True


class Visible(HTMLParser):
    """Collect the text a page shows: its body less scripts and styles, and the attributes that show text."""

    def __init__(self) -> None:
        """Start with nothing collected."""
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Count a hidden element in, or collect the attributes of a shown one."""
        if tag in HIDDEN:
            self.hidden += 1
        elif not self.hidden:
            self.parts.extend(value for name, value in attrs if name in SHOWN_ATTRS and value)

    def handle_endtag(self, tag: str) -> None:
        """Count a hidden element out."""
        if tag in HIDDEN and self.hidden:
            self.hidden -= 1

    def handle_data(self, data: str) -> None:
        """Collect text that isn't hidden."""
        if not self.hidden:
            self.parts.append(data)


class Loads(HTMLParser):
    """Collect each address a page's elements load: every `src`, every address of a `srcset`, and a link's `href`."""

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
    """Give the addresses of a srcset: each runs to a space, then what describes it runs to a comma.

    A comma inside an address, as in a `data:` one, is part of it; a comma that ends it ends the candidate too.
    """
    found: list[str] = []
    rest = srcset
    while match := ADDRESS.match(rest):
        address, rest = match[1], rest[match.end() :]
        found.append(address.rstrip(","))
        rest = rest if address.endswith(",") else rest.partition(",")[2]
    return found


def loads(page: str) -> list[str]:
    """Give each address a page loads that isn't inside it."""
    parser = Loads()
    parser.feed(page)
    parser.close()
    styles = [found for pattern in CSS_LOADS for found in re.findall(pattern, page, re.IGNORECASE)]
    return [each for each in [*parser.addresses, *styles] if each.strip() and not each.strip().startswith(INSIDE)]


def visible(page: str) -> str:
    """Give the text a page shows."""
    parser = Visible()
    parser.feed(page)
    parser.close()
    return " ".join(parser.parts)


def holds(text: str, term: str) -> bool:
    """Tell whether a text holds a term, as a whole word or phrase, whatever its case."""
    words = r"\s+".join(re.escape(word) for word in term.split())
    return bool(words) and bool(re.search(rf"(?<!\w){words}(?!\w)", text, re.IGNORECASE))


def named(output: list[str]) -> list[tuple[str, Path]]:
    """List the files the reply's lines name, each with its kind of line."""
    return [(match[1], Path(match[2])) for line in output if (match := LINE.fullmatch(line))]


def design_of(lines: list[tuple[str, Path]]) -> Path:
    """Give the folder of the board's line, or of the first line when none names a board."""
    return next((path.parent for _, path in lines if path.name == "board.json"), lines[0][1].parent)


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the three replies this is."""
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
    """List the files a board's screens have, both of each."""
    return [design / "screens" / f"{screen['id']}-{side}.html" for screen in board["screens"] for side in SIDES]


def wrote_lines(lines: list[tuple[str, Path]], board: Any, inputs: dict[str, str]) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Find what is wrong with the files the lines name, and where they are."""
    design = design_of(lines)
    allowed = set(screen_paths(design, board)) if fits("board", board) else None
    screens = [path for kind, path in lines[1:-1] if kind == "Wrote"]
    right = lines[0][1].name == "board.json" and lines[-1] == ("Page", design / "whiteboard.json")
    right = right and len(set(screens)) == len(screens) and all(kind == "Wrote" for kind, _ in lines[1:-1])
    right = right and (allowed is None or set(screens) <= allowed)
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == design.resolve())
    return [] if right else [("wrote-lines", lines[0][1])]


def files_there(lines: list[tuple[str, Path]]) -> Broken:
    """Find a file a line names that isn't there, or can't be read."""
    found: Broken = []
    for _, path in lines:
        held = read(path) if path.suffix == ".json" else text_of(path)
        if held is None:
            found.append(("files-there", path))
    return found


def board_form(board: Any, path: Path) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Find what is wrong with board.json: its form, and an `id` or a `name` given twice."""
    if not fits("board", board):
        return [("board-form", path)]
    for key in ("id", "name"):
        keys = [screen[key] for screen in board["screens"]]
        if len(set(keys)) != len(keys):
            return [("board-form", path)]
    return []


def screen_files(design: Path, board: dict[str, Any]) -> Broken:
    """Find a screen's file that is missing or too long, and a file in `screens/` that is no screen's."""
    found: Broken = []
    paths = screen_paths(design, board)
    for path in paths:
        page = text_of(path)
        if page is None or len(page) >= MAX_CHARS:
            found.append(("screen-files", path.name))
    folder = design / "screens"
    held = sorted(folder.iterdir()) if folder.is_dir() else []
    found.extend(("screen-files", path.name) for path in held if path not in paths)
    return found


def screens_offline(design: Path, board: dict[str, Any]) -> Broken:
    """Find a screen's file that loads something from outside itself: another file or an address."""
    return [("screens-offline", path.name) for path in screen_paths(design, board) if loads(text_of(path) or "")]


@cache
def make_whiteboard() -> ModuleType:
    """Load make-whiteboard from the plugin the skill is in, so the stamp held to is the one it writes."""
    spec = importlib.util.spec_from_file_location("make_whiteboard", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def whiteboard_fresh(design: Path, board: dict[str, Any], words: Path | None) -> Broken:
    """Find a whiteboard that isn't there, or, with `words`, isn't stamped as make-whiteboard stamps the design now.

    A screen's file that can't be read is the screen rule's, so then the stamp isn't compared.
    """
    path = design / "whiteboard.json"
    if not path.is_file():
        return [("whiteboard-fresh", path)]
    if words is None or any(text_of(each) is None for each in screen_paths(design, board)):
        return []
    held = read(path)
    try:
        now = make_whiteboard().stamp(design, words)
    except OSError, TypeError, ValueError:  # make-whiteboard can't make it, so no whiteboard.json is fresh
        now = None
    fresh = now is not None and isinstance(held, dict) and held.get("made-from") == now
    return [] if fresh else [("whiteboard-fresh", path)]


def open_form(asks: list[str], design: Path) -> Broken:
    """Find what is wrong with open-board.json: that it holds exactly the reply's questions, and no more."""
    path = design / "open-board.json"
    questions = [match.groups() for line in asks if (match := QUESTION.fullmatch(line))]
    if not questions:
        return [("open-form", path)] if path.exists() else []
    held = read(path)
    right = fits("open-board", held) and [(f"Q{n}", text, pick) for n, text, pick in questions] == [
        (each["id"], each["question"], each["pick"]) for each in held["questions"]
    ]
    return [] if right else [("open-form", path)]


def from_asked(design: Path, board: dict[str, Any]) -> Broken:
    """Find a `question` in a `from` that open-board.json doesn't hold."""
    held = read(design / "open-board.json")
    open_ids = {each["id"] for each in held["questions"]} if fits("open-board", held) else set()
    return [
        ("from-asked", f"{screen['id']}: {each['question']}")
        for screen in board["screens"]
        for each in screen["from"]
        if "question" in each and each["question"] not in open_ids
    ]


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


def about_design(entry: dict[str, str]) -> bool:
    """Tell whether a word is a comment or an answer about this design."""
    return entry["kind"] in {"comment", "answer"} and entry.get("step") == STEP


def behind(held: list[dict[str, str]], sorting: dict[str, Any]) -> bool:
    """Tell whether the sorting asks something, or stops before the last word that it must reach.

    That is the last word, by its place in words.json, that is no comment or answer about this design; through a later
    one is ahead, not behind.
    """
    sortable = [place for place, each in enumerate(held) if each["kind"] in KINDS and not about_design(each)]
    reached = [place for place, each in enumerate(held) if each["id"] == sorting["through"]]
    return bool(sorting["asked"]) or max(reached, default=-1) < max(sortable, default=-1)


def reading(asks: list[str], inputs: dict[str, str]) -> tuple[Broken, list[dict[str, str]] | None, Any]:
    """Read `words` and `wants`; give what is wrong with them, the words and the wants, none for any that can't be."""
    said = {line.split(":")[1].strip() for line in asks if line.startswith("Missing:")}
    found: Broken = []
    held = entries(Path(inputs["words"])) if "words" in inputs else None
    wants = wants_of(Path(inputs["wants"])) if "wants" in inputs else None
    sorting = sorting_of(Path(inputs["wants"]).parent / "sorted.json") if "wants" in inputs else None
    if "words" in inputs and held is None and "words" not in said:
        found.append(("words-read", inputs["words"]))
    if "wants" in inputs and (wants is None or sorting is None) and "wants" not in said:
        found.append(("wants-read", inputs["wants"]))
    if held is not None and wants is not None and sorting is not None and behind(held, sorting) and "wants" not in said:
        found.append(("sorted-through", inputs["wants"]))
    return found, held, wants


def traces(board: dict[str, Any], held: list[dict[str, str]]) -> Broken:
    """Find a `from` quote that isn't in the words of the entry its `word` names."""
    said = {each["id"]: each["words"] for each in held}
    return [
        ("quotes-exact", f"{screen['id']}: {each['word']}")
        for screen in board["screens"]
        for each in screen["from"]
        if "word" in each and each["quote"] not in said.get(each["word"], "")
    ]


def good_pairs(board: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a `from` pair that no want or comment about this design backs, or that wants.json lists as replaced."""
    stands = {(each["word"], each["quote"]) for each in wants["wants"]}
    replaced = {(each["word"], each["quote"]) for each in wants["replaced"]}
    comments = {each["id"]: each["words"] for each in held if about_design(each)}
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
    """Find a screen whose name, `shows` or visible text holds a term that wants.json rules out."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    found: Broken = []
    for screen in board["screens"]:
        pages = [text_of(design / "screens" / f"{screen['id']}-{side}.html") or "" for side in SIDES]
        shown = " ".join([screen["name"], screen["shows"], *map(visible, pages)])
        found.extend(("no-ruled-out", f"{screen['id']}: {term}") for term in terms if holds(shown, term))
    return found


def drawing(
    design: Path,
    board: dict[str, Any],
    held: list[dict[str, str]] | None,
    wants: dict[str, Any] | None,
    words: Path | None,
) -> Broken:
    """Find what is wrong with the screens, as far as the inputs given let it be seen; `words` when it can be read."""
    found = screen_files(design, board) + screens_offline(design, board) + whiteboard_fresh(design, board, words)
    found += from_asked(design, board)
    if held is not None:
        found += traces(board, held)
    if held is not None and wants is not None:
        found += good_pairs(board, held, wants)
    if wants is not None:
        found += ruled_out(design, board, wants)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks)
    read_found, held, wants = reading(asks, inputs)
    found += read_found
    lines = named(output)
    design = design_of(lines) if lines else Path(inputs["out"]) if "out" in inputs else None
    if design is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += open_form(asks, design)
    if not lines:
        return found
    board = read(design / "board.json")
    found += wrote_lines(lines, board, inputs) + files_there(lines) + board_form(board, design / "board.json")
    if not fits("board", board):
        return found
    return found + drawing(design, board, held, wants, Path(inputs["words"]) if held is not None else None)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
