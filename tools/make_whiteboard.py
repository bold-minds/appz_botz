#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = []
# ///
"""Lay out an app's design as the whiteboard the owner comments on.

The screens are shown by area, with the owner's words beside each one.

Usage (the first line runs it with uv, which fetches the pinned Python version):
    make_whiteboard.py <design folder> <words.json>

It reads the design folder's `board.json`, the groups of features in its `map.json`, each screen's
`screens/<id>-phone.html` and `screens/<id>-computer.html` and the same two for each of its states, named
`<id>--<state>-phone.html` and so on, the comments and answers in `<words.json>` whose step is
`design-app`, and the address of the design's questions page in the `pages.json` next to words.json, if there is one.
It writes `whiteboard.json` in the design folder with three fields. `made-from` is a stamp: the sha256 of board.json,
the screens, which section each screen is in, the calls and the questions page's address.
`title` is the board's title. `ops` is the list of operations the whiteboard's store accepts: an element for each
section, then the text and pictures on top of them, then a delete for each element the previous whiteboard.json set or
deleted that this one doesn't have, and last `board/meta` with the order of the elements. Keeping the deletes means a
second run in the same round still removes a screen the first run removed.

The whiteboard starts with the title and a line inviting the owner to comment to agree, disagree or ask for something
else. Next comes "Your calls", a line for each decision the owner made on the design: what was decided, then their
words in quotes. An answer, or a comment that answers a question, says the question and what was picked, and only a
question's latest answer is shown. Any other comment says which part of the design it's about. A note the owner wrote
on the questions form without agreeing or disagreeing leaves its question open, so it isn't a call. "Your calls" is
left out when there are none. Then there's a white section for each of the map's groups that has a screen, in the
map's order, so the screens of one area sit together whatever their group on the board. A screen goes in the first
group with a feature on it, and the screens no feature is on come last, in a section of their own. Each section has a
row for each of its screens, in board order: the number, name, what the screen shows and the owner's words on the
left, then the phone, then the computer. Each picture is as tall as its drawing says in its `<meta name="height">`, and
never shorter than the screen, so the whole page shows. A row for each of the screen's states follows the screen's own,
numbered after it, such as 3a and 3b, with the state's name on the left and its phone and computer. Each quote is
labelled by the screen's group on the board: "You said", "Needed for" or "You accepted". A quote from an answer is
labelled "You accepted", or "You kept" when board.json marks it `kept`, whatever the screen's group. When the quote is
only Agree or Disagree, the line also says the question and what was picked. Last comes a line linking to the
questions page, while `open-board.json` is in the design folder and the page has an address. Each element's id comes
from its section's place in the map, or its screen's id and its state's, so it stays the same from one version to the
next.
A changed screen keeps its element and gets the new file, and a screen removed from the board is removed from the
whiteboard. The same files always produce the same whiteboard.json.

On success it prints `Page: <design folder>/whiteboard.json` and exits 0. Otherwise it prints one line saying what's
wrong, writes nothing, and exits 1.
"""

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from string import ascii_lowercase
from typing import Any

STEP = "design-app"  # the step whose comments and answers are shown as "Your calls"
# the groups in board.json, and the label for the owner's words behind a screen in each
GROUPS = {"asked": "You said", "needed": "Needed for", "accepted": "You accepted"}
NO_AREA = "Screens with no feature on them"  # the title of the last section, after the map's areas
ACCEPTED, KEPT = "You accepted", "You kept"  # the labels for a quote from an answer, and from one that kept a screen
FORM = "page"  # the `where` of everything the owner wrote on the questions form
INTRO = (
    "Every screen on a phone and on a computer, with your words beside it. "
    "Comment on any part to agree, disagree or ask for something else."
)
CALLS = "**Your calls**"
WHOLE = "The whole design"  # what a comment with no `about` is on
QUESTIONS = "**Questions for you** are on their own page: "
PICK = " Pick: "  # an answer's `about` ends with this and the pick the question was asked with
AGREE, DISAGREE = "Agree", "Disagree"  # how an answer from the questions form starts

LINE_H, CHAR_W = 32, 10  # the height of a line of text on the board, and the width of a character
INTRO_Y, GAP, TEXT_WRAP = 84, 24, 1600  # where the intro sits under the title, the gap below it, and the text width
SECTION_X, SECTION_W, SECTION_GAP = -40, 2140, 110  # a section's left edge, its width, and the gap above it
ROW_TOP, ROW_GAP, ROW_BOTTOM = 36, 130, 40  # space in a section above its first row, between rows, and below its last
CAPTION_WRAP = 300
PICTURES = {"phone": (340, 390, 844), "computer": (780, 1280, 800)}  # x, width and least height of a row's pictures
FRAME = 26  # what the whiteboard adds to a picture's height for the title above it
STATE = "--"  # joins a screen's id and a state's id in the state's file names; an id never has two hyphens in a row
TALL = re.compile(r"[0-9]+")  # the height a drawing gives in its `<meta name="height">`, in pixels
TEXTS = ("id", "name", "shows", "group")  # the fields of a screen in board.json that must be strings


class Height(HTMLParser):
    """Find the height a drawing says it is, in `<meta name="height" content="1460">`."""

    def __init__(self) -> None:
        """Start with no height found."""
        super().__init__()
        self.found: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Keep the height from a meta element named height."""
        held = dict(attrs)
        if tag == "meta" and held.get("name") == "height" and TALL.fullmatch(held.get("content") or ""):
            self.found = int(held["content"] or "")


def height(page: str) -> int | None:
    """Return the full height a drawing says it is, or None when it doesn't say."""
    parser = Height()
    parser.feed(page)
    parser.close()
    return parser.found


def letter(index: int) -> str:
    """Letter a screen's states in order after its number: a to z, then aa to zz, and so on."""
    return ascii_lowercase[index % 26] * (index // 26 + 1)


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


def decided(about: str, said: str) -> str:
    """Say in one line what an answer decided: the question, then the pick, or what the owner turned down instead.

    A comment that answers a question is said the same way, and any other comment is left as the part it's about.
    """
    question, _, pick = about.rpartition(PICK)
    if not question:
        return about
    if said.startswith(DISAGREE):
        return f"{question} Instead of {pick}"
    if said.startswith(AGREE):
        return f"{question} {pick}"
    return question


def owner_words(words: Path) -> tuple[dict[str, dict[str, Any]], list[tuple[str, str]]]:
    """Read the owner's words: their design answers by id, and each call on the design with the owner's words for it.

    A call is a comment on the design, or the last answer to a question about it, which keeps the place of the first.
    A comment from the questions form is a note the owner wrote without agreeing or disagreeing. It leaves the question
    open, so it isn't a call.

    Raises:
        TypeError: An answer's `about` or a comment's or answer's `words` is missing or isn't a string, or a comment's
            `about` isn't a string. The message gives the file and the entry's position in it.

    """
    answers: dict[str, dict[str, Any]] = {}
    found: dict[str, tuple[str, str]] = {}
    for number, entry in enumerate(read(words, list), 1):
        if not isinstance(entry, dict) or entry.get("kind") not in {"comment", "answer"} or entry.get("step") != STEP:
            continue
        about, said = entry.get("about"), entry.get("words")
        if entry["kind"] == "comment":
            if not isinstance(said, str) or not isinstance(about, str | None):
                message = f"{words}: entry {number} is a comment with no words, or with an about that isn't a string"
                raise TypeError(message)
            # a note on the questions form isn't a call, and a comment that isn't on any one part is on the whole design
            if entry.get("where") != FORM:
                found[f"{number}"] = (decided(about or WHOLE, said), said)
            continue
        if not isinstance(about, str) or not isinstance(said, str):
            message = f"{words}: entry {number} is an answer with no about or words"
            raise TypeError(message)
        answers[f"{entry.get('id')}"] = entry
        found[about.rpartition(PICK)[0] or about] = (decided(about, said), said)
    return answers, list(found.values())


def questions_page(design: Path, words: Path) -> str | None:
    """Find the address of the design's questions page in the pages.json next to words.json, if it has one.

    The board links to the page only while a question is open, which is while the design folder has an
    open-board.json. If pages.json isn't a JSON object, read() raises and its message says which file it is.
    """
    pages = words.parent / "pages.json"
    if not (design / "open-board.json").is_file() or not pages.is_file():
        return None
    step = read(pages, dict).get(STEP)
    shown = step.get("pages") if isinstance(step, dict) else None
    page = shown.get(f"pages/{STEP}-questions.html") if isinstance(shown, dict) else None
    address = page.get("address") if isinstance(page, dict) else None
    return address if isinstance(address, str) and address else None


def screens(board: Path) -> tuple[str, list[dict[str, Any]]]:
    """Read board.json and return the app's name and its screens, in board order.

    Each screen has its id, name, what it shows, its group, the quotes of the owner's words it's based on, and the id
    and name of each of its states. Each quote comes with the id of the entry it's from and whether it's marked `kept`.
    A question in the screen's `from` isn't the owner's words, so it isn't included.

    Raises:
        TypeError: There's no `app` string or no `screens` list. The message gives the file. For a screen that's
            wrong, screen_of() raises instead.

    """
    held = read(board, dict)
    if not isinstance(held.get("app"), str) or not isinstance(held.get("screens"), list):
        message = f"{board}: isn't a board as design-app writes it: it needs an `app` string and a `screens` list"
        raise TypeError(message)
    return held["app"], [screen_of(board, number, screen) for number, screen in enumerate(held["screens"], 1)]


def screen_of(board: Path, number: int, screen: object) -> dict[str, Any]:
    """Read the screen at this position in board.json.

    Raises:
        TypeError: One of its fields isn't a string, its `from` isn't a list of quotes and questions, or its `states`
            isn't a list of states that each have an `id` and a `name` string. The message gives the file, the
            screen's position and the field.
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
    states = given.get("states", [])
    if not isinstance(states, list) or not all(
        isinstance(each, dict) and isinstance(each.get("id"), str) and isinstance(each.get("name"), str)
        for each in states
    ):
        message = f"{board}: screen {number}'s `states` isn't a list of states, each with an `id` and a `name`"
        raise TypeError(message)
    if given["group"] not in GROUPS:
        message = f"{board}: the screen {given['id']!r} has the group {given['group']!r}, which isn't one of "
        message += ", ".join(GROUPS)
        raise ValueError(message)
    quotes = [each for each in sources if "question" not in each]
    return {key: given[key] for key in TEXTS} | {
        "quotes": [(f"{each.get('word')}", each["quote"], each.get("kept") is True) for each in quotes],
        "states": [(each["id"], each["name"]) for each in states],
    }


def drawings(screen: dict[str, Any]) -> list[str]:
    """List the names a screen's drawings start with: the screen's id, then each state's after it, in order."""
    return [screen["id"], *(f"{screen['id']}{STATE}{state}" for state, _ in screen["states"])]


def areas(path: Path, listed: list[dict[str, Any]]) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Sort the screens into the map's groups, which are the app's areas named by what people do there.

    A screen goes in the first group, in the map's order, that has a feature on it, and a screen no feature is on goes
    in a last section of its own. Each section comes with its element's id, its title and its screens in board order,
    and a section with no screens is left out. The id is the group's place in the map, so it stays the same from one
    version to the next while the groups do.

    Raises:
        TypeError: map.json's `groups` aren't a list of groups that each have a `name` string and `features`, each
            with a `pages` list of strings. The message gives the file.

    """
    groups = read(path, dict).get("groups")
    if not isinstance(groups, list) or not all(map(lists_pages, groups)):
        message = f"{path}: isn't a map as design-app writes it: "
        message += "each of its `groups` needs a `name` and `features` that each list their `pages`"
        raise TypeError(message)
    first: dict[str, int] = {}
    for place, group in enumerate(groups):
        for page in (page for feature in group["features"] for page in feature["pages"]):
            first.setdefault(page, place)
    titles = [*(group["name"] for group in groups), NO_AREA]
    found = [
        (f"s-{place + 1}", title, [screen for screen in listed if first.get(screen["id"], len(groups)) == place])
        for place, title in enumerate(titles)
    ]
    return [section for section in found if section[2]]


def lists_pages(group: object) -> bool:
    """Say whether a group from map.json has a name, and features that each list the pages they're on."""
    features = group.get("features") if isinstance(group, dict) else None
    listed = features if isinstance(features, list) else []
    pages = [each.get("pages") if isinstance(each, dict) else None for each in listed]
    return (
        isinstance(group, dict)
        and isinstance(group.get("name"), str)
        and isinstance(features, list)
        and all(isinstance(each, list) and all(isinstance(page, str) for page in each) for each in pages)
    )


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


def trace(group: str, quote: tuple[str, str, bool], answers: dict[str, dict[str, Any]]) -> str:
    """Write one of the owner's quotes behind a screen, with a label that says where it came from.

    A quote marked `kept` is "You kept", because design-app marks the answer that kept a screen the owner was asked
    about removing. Any other quote from an answer on the design is "You accepted". When the quote is only the word
    Agree or Disagree, the line goes on to say the question and what was picked, so the reader knows what was agreed.
    """
    word, said, kept = quote
    answer = answers.get(word)
    label = KEPT if kept else ACCEPTED if answer else GROUPS[group]
    if answer and said in {AGREE, DISAGREE}:
        return f'{label} "{said}" to: {decided(answer["about"], answer["words"])}'
    return f'{label}: "{said}"'


def caption(number: int, screen: dict[str, Any], answers: dict[str, dict[str, Any]]) -> str:
    """Write a row's caption: the screen's number and name, what it shows, and each of the owner's quotes behind it."""
    quotes = [trace(screen["group"], quote, answers) for quote in screen["quotes"]]
    return "\n".join([f"**{number}. {screen['name']}**", screen["shows"], *quotes])


def rows(number: int, screen: dict[str, Any], answers: dict[str, dict[str, Any]]) -> list[tuple[str, str, str]]:
    """List a screen's rows: its own, then one for each of its states, numbered after it, such as 3a and 3b.

    Each row comes with the name its drawings' files start with, the title of its pictures, and its caption.
    """
    found = [(screen["id"], screen["name"], caption(number, screen, answers))]
    for index, ((_, name), drawing) in enumerate(zip(screen["states"], drawings(screen)[1:], strict=True)):
        found.append((drawing, f"{screen['name']}: {name}", f"**{number}{letter(index)}. {name}**"))
    return found


@dataclass(frozen=True)
class Design:
    """Everything a whiteboard is made from.

    That's the app's name, its screens by area and their files, the owner's answers on the design by id, the calls, the
    questions page's address, and the stamp.
    """

    app: str
    sections: list[tuple[str, str, list[dict[str, Any]]]]
    files: dict[str, str]
    answers: dict[str, dict[str, Any]]
    calls: list[tuple[str, str]]
    questions: str | None
    stamp: str


def put_rows(over: dict[str, Any], listed: list[tuple[str, str, str]], files: dict[str, str], y: int) -> int:
    """Put each row's caption, phone and computer on the board, one row under another from `y`, and return the end.

    Each picture is as tall as its drawing says, plus the frame, and never shorter than the screen it's drawn for.
    """
    for index, (drawing, name, words) in enumerate(listed):
        y += ROW_GAP if index else 0
        over[f"r-{drawing}-caption"] = text(words, CAPTION_WRAP, 0, y)
        tallest = lines_in(words, CAPTION_WRAP) * LINE_H
        for kind, (x, w, least) in PICTURES.items():
            page = files[f"{drawing}-{kind}.html"]
            h = max(height(page) or least, least) + FRAME
            over[f"r-{drawing}-{kind}"] = {"type": "html", "title": f"{name}, {kind}", "html": page}
            over[f"r-{drawing}-{kind}"] |= {"x": x, "y": y, "w": w, "h": h}
            tallest = max(tallest, h)
        y += tallest
    return y


def layout(made: Design, before: list[str]) -> list[Any]:
    """Lay out the whiteboard as ops: set each element by its id, sections first, then any deletes, then board/meta.

    `before` lists the elements the previous whiteboard.json set or deleted, and any of them this layout doesn't have is
    deleted. Deleting an element the whiteboard no longer has does nothing, so a delete can safely be sent again.
    """
    title = f"{made.app}: the design"
    sections: dict[str, dict[str, Any]] = {}
    over = {
        "title": {"type": "text", "text": title, "size": "title", "x": 0, "y": 0},
        "intro": text(INTRO, TEXT_WRAP, 0, INTRO_Y),
    }
    y = INTRO_Y + lines_in(INTRO, TEXT_WRAP) * LINE_H + GAP
    if made.calls:
        # a call that's only a question is followed by the owner's words, and any other call by a colon and their words
        lines = (f'- {what}{" " if what.endswith("?") else ": "}"{said}"' for what, said in made.calls)
        listing = "\n".join([CALLS, *lines])
        over["calls"] = text(listing, TEXT_WRAP, 0, y)
        y += lines_in(listing, TEXT_WRAP) * LINE_H
    y += SECTION_GAP
    number = 0
    for key, heading, shown in made.sections:  # each section starts below the previous one
        top = y
        y += ROW_TOP
        listed = [row for place, screen in enumerate(shown, number + 1) for row in rows(place, screen, made.answers)]
        number += len(shown)  # the screens are numbered straight through the sections
        y = put_rows(over, listed, made.files, y)
        sections[key] = {"type": "container", "text": heading, "color": "white", "x": SECTION_X, "y": top}
        sections[key] |= {"w": SECTION_W, "h": y + ROW_BOTTOM - top}
        y += ROW_BOTTOM + SECTION_GAP
    if made.questions:  # the link to the questions page goes below the last section
        over["questions"] = text(f"{QUESTIONS}{made.questions}", TEXT_WRAP, 0, y)
    elements = sections | over
    ops = [{"op": "set", "path": f"elements/{name}", "data": data} for name, data in elements.items()]
    gone = [{"op": "delete", "path": f"elements/{name}"} for name in dict.fromkeys(before) if name not in elements]
    return [*ops, *gone, {"op": "set", "path": "board/meta", "data": {"v": 1, "title": title, "order": list(elements)}}]


def elements_of(out: Path) -> list[str]:
    """Read the ids of the elements the previous whiteboard.json sets or deletes, or an empty list if there isn't one.

    Its deletes count too, because it may never have been shown. When make-whiteboard runs twice before the owner sees
    the board, the second run still deletes what the first one did.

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
        if op.get("op") in {"set", "delete"} and op["path"].startswith("elements/")
    ]


def design_of(design: Path, words: Path) -> Design:
    """Read the design folder and the owner's words.

    The stamp is the sha256 of board.json, the screens, which section each screen is in, the calls, and the questions
    page's address when there is one. The functions it calls raise an OSError for a missing file, and a TypeError or
    ValueError for a file that isn't in the right form. Each error says which file it was.
    """
    board = design / "board.json"
    app, listed = screens(board)
    placed = areas(design / "map.json", listed)
    names = [f"{drawing}-{kind}.html" for screen in listed for drawing in drawings(screen) for kind in PICTURES]
    files = {name: source(design / "screens" / name) for name in names}
    answers, calls = owner_words(words)
    questions = questions_page(design, words)
    made: dict[str, Any] = {"board.json": source(board), "calls": calls}
    made["sections"] = [[key, title, [screen["id"] for screen in shown]] for key, title, shown in placed]
    made |= {f"screens/{name}": files[name] for name in names}
    if questions:
        made["questions"] = questions
    stamp = hashlib.sha256(json.dumps(made, sort_keys=True).encode()).hexdigest()
    return Design(app, placed, files, answers, calls, questions, stamp)


def stamp(design: Path, words: Path) -> str:
    """Return the `made-from` stamp make-whiteboard would write for this design now; raises what design_of() raises."""
    return design_of(design, words).stamp


def whiteboard(design: Path, words: Path) -> dict[str, Any]:
    """Build the content of whiteboard.json from the design folder and the owner's words."""
    made = design_of(design, words)
    before = elements_of(design / "whiteboard.json")
    ops = layout(made, before)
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
