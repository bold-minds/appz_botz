#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = []
# ///
"""Lay out an app's design as the whiteboard the owner comments on.

The screens are shown in groups, with the owner's words beside each one.

Usage (the first line runs it with uv, which fetches the pinned Python version):
    make_whiteboard.py <design folder> <words.json>

It reads the design folder's `board.json`, each screen's `screens/<id>-phone.html` and `screens/<id>-computer.html`,
and the answers in `<words.json>` whose step is `design-app`. It writes `whiteboard.json` in the design folder with
three fields. `made-from` is a stamp: the sha256 of board.json, the screens and the calls. `title` is the board's
title. `ops` is the list of operations the whiteboard's store accepts: an element for each section, then the text and
pictures on top of them, then a delete for each element the previous whiteboard.json had that this one doesn't, and
last `board/meta` with the order of the elements.

The whiteboard starts with the title and a line saying what to do. Next comes "Your calls", the owner's last answer to
each question, which is left out when there are no answers. Then there's a white section for each group that has a
screen, with a row for each of its screens: the number, name, what the screen shows and the owner's words on the left,
then the phone, then the computer. Each element's id comes from its group's or screen's id, so it stays the same from
one version to the next. A changed screen keeps its element and gets the new file, and a screen removed from the board
is removed from the whiteboard. The same files always produce the same whiteboard.json.

On success it prints `Page: <design folder>/whiteboard.json` and exits 0. Otherwise it prints one line saying what's
wrong, writes nothing, and exits 1.
"""

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

STEP = "design-app"  # the step whose answers are shown as "Your calls"
# the groups in board.json, in the order their sections appear: each section's title, and the label for quotes in it
GROUPS = {
    "asked": ("What you asked for", "You said"),
    "needed": ("Needed for those to work", "Needed for"),
    "accepted": ("You accepted", "You accepted"),
}
INTRO = "Every screen on a phone and on a computer, with your words beside it. Comment on any part you want changed."
CALLS = "**Your calls**"
PICK = " Pick: "  # an answer's `about` ends with this and the pick the question was asked with

LINE_H, CHAR_W = 32, 10  # the height of a line of text on the board, and the width of a character
INTRO_Y, GAP, TEXT_WRAP = 84, 24, 1600  # where the intro sits under the title, the gap below it, and the text width
SECTION_X, SECTION_W, SECTION_GAP = -40, 2140, 110  # a section's left edge, its width, and the gap above it
ROW_TOP, ROW_GAP, ROW_BOTTOM = 36, 130, 40  # space in a section above its first row, between rows, and below its last
CAPTION_WRAP = 300
PICTURES = {"phone": (340, 390, 870), "computer": (780, 1280, 826)}  # x, width and height of each picture in a row
TEXTS = ("id", "name", "shows", "group")  # the fields of a screen in board.json that must be strings


def read(path: Path, kind: type) -> Any:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read a JSON file that should contain a list or an object, whichever `kind` says.

    Raises:
        TypeError: The JSON is some other type. The message gives the file.
        ValueError: The file isn't UTF-8 or isn't JSON. The message gives the file and where the problem is.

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
    """Find each question the owner answered about the design (without its pick) and their last answer to it.

    Raises:
        TypeError: An answer's `about` or `words` is missing or isn't a string. The message gives the file and the
            entry's position in it.

    """
    found: dict[str, str] = {}
    for number, entry in enumerate(read(words, list), 1):
        if not isinstance(entry, dict) or entry.get("kind") != "answer" or entry.get("step") != STEP:
            continue
        about, said = entry.get("about"), entry.get("words")
        if not isinstance(about, str) or not isinstance(said, str):
            message = f"{words}: entry {number} is an answer with no about or words"
            raise TypeError(message)
        # a question answered twice keeps its first position but takes the latest answer
        found[about.rsplit(PICK, 1)[0]] = said
    return found


def screens(board: Path) -> tuple[str, list[dict[str, Any]]]:
    """Read board.json and return the app's name and its screens, sorted by group but in board order within a group.

    Each screen has its id, name, what it shows, its group, and the quotes of the owner's words it's based on. A
    question in its `from` isn't the owner's words, so it isn't included as a quote.

    Raises:
        TypeError: There's no `app` string or no `screens` list. The message gives the file. For a screen that's
            wrong, screen_of() raises instead.

    """
    held = read(board, dict)
    if not isinstance(held.get("app"), str) or not isinstance(held.get("screens"), list):
        message = f"{board}: isn't a board as design-app writes it: it needs an `app` string and a `screens` list"
        raise TypeError(message)
    listed = [screen_of(board, number, screen) for number, screen in enumerate(held["screens"], 1)]
    return held["app"], sorted(listed, key=lambda screen: list(GROUPS).index(screen["group"]))


def screen_of(board: Path, number: int, screen: object) -> dict[str, Any]:
    """Read the screen at this position in board.json.

    Raises:
        TypeError: One of its fields isn't a string, or its `from` isn't a list of quotes and questions. The message
            gives the file, the screen's position and the field.
        ValueError: Its group isn't one of GROUPS. The message gives the file and the screen.

    """
    given = screen if isinstance(screen, dict) else {}
    for key in TEXTS:
        if not isinstance(given.get(key), str):
            message = f"{board}: screen {number}'s `{key}` isn't a string"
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
    """Read a file as text, exactly as it is.

    Raises:
        ValueError: The file isn't UTF-8. The message gives the file and the first byte that isn't.

    """
    try:
        return path.read_bytes().decode()
    except UnicodeDecodeError as error:
        message = f"{path}: isn't UTF-8, at byte {error.start}"
        raise ValueError(message) from error


def lines_in(text: str, wrap: int) -> int:
    """Count how many lines a text takes up on the board at this width, wrapping each of its lines between words."""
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
    """Write a row's caption: the screen's number and name, what it shows, and each of the owner's quotes behind it."""
    label = GROUPS[screen["group"]][1]
    quotes = [f'{label}: "{quote}"' for quote in screen["quotes"]]
    return "\n".join([f"**{number}. {screen['name']}**", screen["shows"], *quotes])


def layout(
    app: str, listed: list[dict[str, Any]], files: dict[str, str], answered: dict[str, str], before: list[str]
) -> list[Any]:
    """Lay out the whiteboard as ops: set each element by its id, sections first, then any deletes, then board/meta.

    `before` lists the elements the previous whiteboard.json set, and any of them this layout doesn't have is deleted.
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
        if f"s-{group}" not in sections:  # a new section starts below the previous one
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
    """Read the ids of the elements the previous whiteboard.json sets, or an empty list if there isn't one.

    Raises:
        ValueError: Its `ops` aren't a list of ops that each have a `path`. The message gives the file.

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
    """Everything a whiteboard is made from: the app's name, its screens, their files, the calls and the stamp."""

    app: str
    listed: list[dict[str, Any]]
    files: dict[str, str]
    answered: dict[str, str]
    stamp: str


def design_of(design: Path, words: Path) -> Design:
    """Read the design folder and the owner's words. The stamp is the sha256 of board.json, the screens and the calls.

    The functions it calls raise an OSError for a missing file, and a TypeError or ValueError for a file that isn't in
    the right form. Each error says which file it was.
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
    """Return the `made-from` stamp make-whiteboard would write for this design now; raises what design_of() raises."""
    return design_of(design, words).stamp


def whiteboard(design: Path, words: Path) -> dict[str, Any]:
    """Build the content of whiteboard.json from the design folder and the owner's words."""
    made = design_of(design, words)
    before = elements_of(design / "whiteboard.json")
    ops = layout(made.app, made.listed, made.files, made.answered, before)
    return {"made-from": made.stamp, "title": f"{made.app}: the design", "ops": ops}


def encoded(out: Path, made: dict[str, Any]) -> bytes:
    """Encode whiteboard.json before the file is opened, so if that fails the previous file is left as it was.

    Raises:
        ValueError: A string in it can't be written as UTF-8, such as a lone surrogate read from JSON. The message
            gives the file.

    """
    try:
        return (json.dumps(made, indent=2, ensure_ascii=False) + "\n").encode()
    except UnicodeEncodeError as error:
        message = f"{out}: {error.object[error.start : error.end]!r} can't be written as UTF-8"
        raise ValueError(message) from error


def main(argv: list[str] | None = None) -> int:
    """Write the whiteboard for the design given on the command line, and print its path or what went wrong."""
    parser = argparse.ArgumentParser(prog="make-whiteboard", description="Lay out a design as a whiteboard.")
    parser.add_argument("design", type=Path, help="the design folder, with board.json and screens/")
    parser.add_argument("words", metavar="words.json", type=Path, help="the owner's words, including their answers")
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
