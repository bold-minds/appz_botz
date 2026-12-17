#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = []
# ///
"""Lay out an app's design as a whiteboard the owner comments on: its screens, grouped, with the owner's words beside.

Usage (the first line runs it through uv, which fetches the pinned Python):
    make_whiteboard.py <design folder> <words.json>

Reads the design folder's `board.json`, each screen's `screens/<id>-phone.html` and `screens/<id>-computer.html`, and
the answers in `<words.json>` of step `design-app`. Writes `whiteboard.json` in the design folder: its `made-from`
stamp, the sha256 of board.json, the screens and the calls; its `title`; and the `ops` a whiteboard's store takes, an
element for each section, then the words and pictures over them, then a delete for each element the whiteboard.json
made before had and this one hasn't, then `board/meta` with the order.

The layout: the title and a line saying what to do; "Your calls", the last answer to each question, left off when there
is none; then a white section for each group that has a screen, a row for each screen in it: its number, name, what it
shows and the owner's words at the left, then the phone, then the computer. An element's id comes from the group or the
screen's id, so it is the same one in every version, and a screen that changed is the same element with its new file;
a screen taken off the board is taken off the whiteboard. The same files always give the same whiteboard.json.

Prints `Page: <design folder>/whiteboard.json` and exits 0; else prints one line saying what is wrong, writes nothing,
and exits 1.
"""

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

STEP = "design-app"  # the step whose answers are the calls
# each group of board.json, in the order of its sections: the section's title, and the label of a quote in it
GROUPS = {
    "asked": ("What you asked for", "You said"),
    "needed": ("Needed for those to work", "Needed for"),
    "accepted": ("You accepted", "You accepted"),
}
INTRO = "Every screen on a phone and on a computer, with your words beside it. Comment on any part you want changed."
CALLS = "**Your calls**"
PICK = " Pick: "  # what ends an answer's `about`: the pick it was asked with

LINE_H, CHAR_W = 32, 10  # how tall a line of text is on the board, and how wide a character
INTRO_Y, GAP, TEXT_WRAP = 84, 24, 1600  # the intro under the title, the gap under it, and how wide each runs
SECTION_X, SECTION_W, SECTION_GAP = -40, 2140, 110  # a section's left edge, its width, and the gap above it
ROW_TOP, ROW_GAP, ROW_BOTTOM = 36, 130, 40  # a section's space above its first row, between rows, under its last
CAPTION_WRAP = 300
PICTURES = {"phone": (340, 390, 870), "computer": (780, 1280, 826)}  # x, width and height of each picture in a row
TEXTS = ("id", "name", "shows", "group")  # the fields of a screen in board.json that are texts


def read(path: Path, kind: type) -> Any:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Read a JSON file that holds a list or an object.

    Raises:
        TypeError: The JSON is another kind; names the file.
        ValueError: It isn't UTF-8, or isn't JSON; names the file and where.

    """
    text = source(path)
    try:
        held = json.loads(text)
    except json.JSONDecodeError as error:
        message = f"{path}: isn't JSON, at line {error.lineno} column {error.colno}"
        raise ValueError(message) from error
    if not isinstance(held, kind):
        message = f"{path}: isn't a JSON {'list' if kind is list else 'object'}"
        raise TypeError(message)
    return held


def calls(words: Path) -> dict[str, str]:
    """Find each question the owner answered on the design, without its pick, and their last answer to it.

    Raises:
        TypeError: An answer lacks its `about` or `words` as a text; names the file and the entry's place in it.

    """
    found: dict[str, str] = {}
    for number, entry in enumerate(read(words, list), 1):
        if not isinstance(entry, dict) or entry.get("kind") != "answer" or entry.get("step") != STEP:
            continue
        about, said = entry.get("about"), entry.get("words")
        if not isinstance(about, str) or not isinstance(said, str):
            message = f"{words}: entry {number} is an answer with no about or words"
            raise TypeError(message)
        found[about.rsplit(PICK, 1)[0]] = said  # a question answered again keeps its place, with the last answer
    return found


def screens(board: Path) -> tuple[str, list[dict[str, Any]]]:
    """Read board.json: the app's name, and its screens in the order of the board's groups, each in its own order.

    A screen is its id, name, what it shows, its group, and the quotes of the owner's words it comes from: a question
    in its `from` isn't the owner's words, so it isn't one.

    Raises:
        TypeError: It has no `app` text or `screens` list; names the file. screen_of() raises for a screen.

    """
    held = read(board, dict)
    if not isinstance(held.get("app"), str) or not isinstance(held.get("screens"), list):
        message = f"{board}: isn't a board as design-app writes it: it needs an `app` text and a `screens` list"
        raise TypeError(message)
    listed = [screen_of(board, number, screen) for number, screen in enumerate(held["screens"], 1)]
    return held["app"], sorted(listed, key=lambda screen: list(GROUPS).index(screen["group"]))


def screen_of(board: Path, number: int, screen: object) -> dict[str, Any]:
    """Read the screen at this place in board.json.

    Raises:
        TypeError: A field of it isn't a text, or its `from` isn't a list of quotes and questions; names the file, the
            screen's place and the field.
        ValueError: Its group isn't one of GROUPS; names the file and the screen.

    """
    given = screen if isinstance(screen, dict) else {}
    for key in TEXTS:
        if not isinstance(given.get(key), str):
            message = f"{board}: screen {number}'s `{key}` isn't a text"
            raise TypeError(message)
    sources = given.get("from")
    if not isinstance(sources, list) or not all(
        isinstance(each, dict) and ("question" in each or isinstance(each.get("quote"), str)) for each in sources
    ):
        message = f"{board}: screen {number}'s `from` isn't a list of quotes and questions"
        raise TypeError(message)
    if given["group"] not in GROUPS:
        message = f"{board}: the screen {given['id']!r} has the group {given['group']!r}, which isn't one of "
        message += ", ".join(GROUPS)
        raise ValueError(message)
    return {key: given[key] for key in TEXTS} | {
        "quotes": [each["quote"] for each in sources if "question" not in each]
    }


def source(path: Path) -> str:
    """Read a file as text, byte for byte.

    Raises:
        ValueError: It isn't UTF-8; names the file and the first byte that isn't.

    """
    try:
        return path.read_bytes().decode()
    except UnicodeDecodeError as error:
        message = f"{path}: isn't UTF-8, at byte {error.start}"
        raise ValueError(message) from error


def lines_in(text: str, wrap: int) -> int:
    """Count the lines a text takes on the board at this width: each of its lines wrapped by words."""
    per = wrap // CHAR_W
    count = 0
    for line in text.replace("**", "").split("\n"):
        width = 0
        count += 1
        for word in line.split():
            if width and width + 1 + len(word) > per:
                count += 1
                width = len(word)
            else:
                width += bool(width) + len(word)
    return count


def text(words: str, wrap: int, x: int, y: int) -> dict[str, Any]:
    """Make a block of text."""
    return {"type": "text", "text": words, "wrap": wrap, "x": x, "y": y}


def caption(number: int, screen: dict[str, Any]) -> str:
    """Write a row's words: its number and name, what it shows, and each of the owner's words it comes from."""
    label = GROUPS[screen["group"]][1]
    quotes = [f'{label}: "{quote}"' for quote in screen["quotes"]]
    return "\n".join([f"**{number}. {screen['name']}**", screen["shows"], *quotes])


def layout(
    app: str, listed: list[dict[str, Any]], files: dict[str, str], answered: dict[str, str], before: list[str]
) -> list[Any]:
    """Lay out the whiteboard: its elements by id, the sections first, then the deletes, then board/meta.

    A delete takes away an element of `before`, those the last whiteboard.json set, that this one hasn't.
    """
    title = f"{app}: the design"
    sections: dict[str, dict[str, Any]] = {}
    over = {
        "title": {"type": "text", "text": title, "size": "title", "x": 0, "y": 0},
        "intro": text(INTRO, TEXT_WRAP, 0, INTRO_Y),
    }
    y = INTRO_Y + lines_in(INTRO, TEXT_WRAP) * LINE_H + GAP
    if answered:
        listing = "\n".join([CALLS, *(f'- {question} "{said}"' for question, said in answered.items())])
        over["calls"] = text(listing, TEXT_WRAP, 0, y)
        y += lines_in(listing, TEXT_WRAP) * LINE_H
    y += SECTION_GAP
    for number, screen in enumerate(listed, 1):
        group, row = screen["group"], f"r-{screen['id']}"
        if f"s-{group}" not in sections:  # a new section starts under the last one
            if sections:
                y += ROW_BOTTOM + SECTION_GAP
            sections[f"s-{group}"] = {"type": "container", "text": GROUPS[group][0], "color": "white"}
            sections[f"s-{group}"] |= {"x": SECTION_X, "y": y, "w": SECTION_W}
            y += ROW_TOP
        else:
            y += ROW_GAP
        words = caption(number, screen)
        over[f"{row}-caption"] = text(words, CAPTION_WRAP, 0, y)
        for kind, (x, w, h) in PICTURES.items():
            name = f"{screen['id']}-{kind}.html"
            over[f"{row}-{kind}"] = {"type": "html", "title": f"{screen['name']}, {kind}", "html": files[name]}
            over[f"{row}-{kind}"] |= {"x": x, "y": y, "w": w, "h": h}
        y += max(lines_in(words, CAPTION_WRAP) * LINE_H, *(h for _, _, h in PICTURES.values()))
        sections[f"s-{group}"]["h"] = y + ROW_BOTTOM - sections[f"s-{group}"]["y"]
    elements = sections | over
    ops = [{"op": "set", "path": f"elements/{name}", "data": data} for name, data in elements.items()]
    gone = [{"op": "delete", "path": f"elements/{name}"} for name in dict.fromkeys(before) if name not in elements]
    return [*ops, *gone, {"op": "set", "path": "board/meta", "data": {"v": 1, "title": title, "order": list(elements)}}]


def elements_of(out: Path) -> list[str]:
    """Read the ids of the elements the whiteboard.json made before sets; none when there is none.

    Raises:
        ValueError: Its `ops` aren't a list of ops, each with a `path`; names the file.

    """
    try:
        ops = read(out, dict).get("ops")
    except FileNotFoundError:
        return []
    if not isinstance(ops, list) or not all(isinstance(op, dict) and isinstance(op.get("path"), str) for op in ops):
        message = f"{out}: isn't a whiteboard as make-whiteboard writes it: its `ops` aren't a list of ops with a path"
        raise ValueError(message)
    return [
        op["path"].removeprefix("elements/")
        for op in ops
        if op.get("op") == "set" and op["path"].startswith("elements/")
    ]


@dataclass(frozen=True)
class Design:
    """What a whiteboard is made from: the app's name, its screens, their files by name, the calls, and its stamp."""

    app: str
    listed: list[dict[str, Any]]
    files: dict[str, str]
    answered: dict[str, str]
    stamp: str


def design_of(design: Path, words: Path) -> Design:
    """Read the design folder and the owner's words; the stamp is the sha256 of board.json, the screens and the calls.

    What it reads raises an OSError for a file that isn't there, and a TypeError or ValueError for one that isn't as it
    must be, each naming the file.
    """
    board = design / "board.json"
    app, listed = screens(board)
    names = [f"{screen['id']}-{kind}.html" for screen in listed for kind in PICTURES]
    files = {name: source(design / "screens" / name) for name in names}
    answered = calls(words)
    made = {"board.json": source(board), "calls": list(answered.items())}
    made |= {f"screens/{name}": files[name] for name in names}
    stamp = hashlib.sha256(json.dumps(made, sort_keys=True).encode()).hexdigest()
    return Design(app, listed, files, answered, stamp)


def stamp(design: Path, words: Path) -> str:
    """Give the `made-from` that make-whiteboard writes for this design now; raises as design_of() does."""
    return design_of(design, words).stamp


def whiteboard(design: Path, words: Path) -> dict[str, Any]:
    """Make whiteboard.json's content from the design folder and the owner's words."""
    made = design_of(design, words)
    before = elements_of(design / "whiteboard.json")
    ops = layout(made.app, made.listed, made.files, made.answered, before)
    return {"made-from": made.stamp, "title": f"{made.app}: the design", "ops": ops}


def encoded(out: Path, made: dict[str, Any]) -> bytes:
    """Give whiteboard.json's bytes, before it is opened, so one that can't be made leaves the last one as it was.

    Raises:
        ValueError: A text in it isn't UTF-8, such as one JSON gave as a lone surrogate; names the file.

    """
    try:
        return (json.dumps(made, indent=2, ensure_ascii=False) + "\n").encode()
    except UnicodeEncodeError as error:
        message = f"{out}: {error.object[error.start : error.end]!r} can't be written as UTF-8"
        raise ValueError(message) from error


def main(argv: list[str] | None = None) -> int:
    """Write the whiteboard of the design named on the command line; prints its path, or what is wrong."""
    parser = argparse.ArgumentParser(prog="make-whiteboard", description="Lay out a design as a whiteboard.")
    parser.add_argument("design", type=Path, help="the design folder: board.json and screens/")
    parser.add_argument("words", metavar="words.json", type=Path, help="the owner's words, their answers among them")
    args = parser.parse_args(argv)
    out = args.design / "whiteboard.json"
    line, code = f"Page: {out}", 0
    try:
        out.write_bytes(encoded(out, whiteboard(args.design, args.words)))
    except OSError as error:
        line, code = f"make-whiteboard: {error.filename}: {error.strerror}", 1
    except (TypeError, ValueError) as error:
        line, code = f"make-whiteboard: {error}", 1
    sys.stdout.write(f"{line}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
