#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check the reply of write-requirements and the files it writes, as the skill's `## Out` says it."""

import json
import re
import sys
from pathlib import Path
from typing import Any

import jsonschema
import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
STEP = "write-requirements"  # the step whose comments and answers are about these requirements
KINDS = {"said", "comment", "answer"}  # the kinds of words.json's entries that are sorted
LINE = re.compile(r"(Wrote|Nothing to change): (\S.*)")
QUESTION = re.compile(r"Q(\d+): (.+) Pick: (\S.*)")
ADDRESS = re.compile(r"(?<!\S)(?:/\S*|\w+://\S*)")  # a path or an address names one thing
TWO = re.compile(r"\bor\b|\beither\b|/", re.IGNORECASE)
CURLY = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"'})  # curly quotes to straight


def read(path: Path) -> Any:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Read a JSON file; none when it can't be read."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None


def fits(name: str, held: Any) -> bool:  # ruff: ignore[any-type]: whatever JSON the file holds
    """Tell whether JSON fits the schema `<name>.schema.json`."""
    try:
        jsonschema.validate(held, read(HERE / f"{name}.schema.json"))
    except jsonschema.ValidationError:
        return False
    return True


def norm(text: str) -> str:
    """Even out a text for comparing: curly quotes, spaces and case, and the end punctuation of a quote."""
    return re.sub(r"\s+", " ", text.translate(CURLY)).strip().lower().strip(" .,;:!")


def holds(text: str, term: str) -> bool:
    """Tell whether a text holds a term, as a whole word or phrase, whatever its case."""
    words = r"\s+".join(re.escape(word) for word in term.split())
    return bool(words) and bool(re.search(rf"(?<!\w){words}(?!\w)", text, re.IGNORECASE))


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Find what is wrong with which of the three replies this is."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        right = len(output) == 1 and bool(LINE.fullmatch(output[0])) and not missing
    return [] if right else [("reply-form", "reply")]


def out_of(output: list[str], inputs: dict[str, str]) -> Path | None:
    """Give the folder the reply's line names, or `out` when it has none."""
    match = LINE.fullmatch(output[0]) if len(output) == 1 else None
    if match:
        return Path(match[2]).parent
    return Path(inputs["out"]) if "out" in inputs else None


def wrote_line(output: list[str], inputs: dict[str, str]) -> Broken:
    """Find a line that names a file other than requirements.json, or one outside `out`."""
    match = LINE.fullmatch(output[0])
    path = Path(match[2]) if match else Path()
    right = path.name == "requirements.json"
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == path.parent.resolve())
    return [] if right else [("wrote-line", output[0])]


def open_form(asks: list[str], out: Path) -> Broken:
    """Find what is wrong with open-requirements.json: that it holds exactly the reply's questions, and no more."""
    path = out / "open-requirements.json"
    questions = [match.groups() for line in asks if (match := QUESTION.fullmatch(line))]
    if not questions:
        return [("open-form", path)] if path.exists() else []
    held = read(path)
    right = fits("open-requirements", held) and [(f"Q{n}", text, pick) for n, text, pick in questions] == [
        (each["id"], each["question"], each["pick"]) for each in held["questions"]
    ]
    return [] if right else [("open-form", path)]


def pick_one(asks: list[str]) -> Broken:
    """Find a question whose pick offers two answers."""
    picks = [(match[1], match[3]) for line in asks if (match := QUESTION.fullmatch(line))]
    return [("pick-one", f"Q{n}") for n, pick in picks if TWO.search(ADDRESS.sub("", pick))]


def from_asked(out: Path, requirements: dict[str, Any]) -> Broken:
    """Find a `question` in a `from` that open-requirements.json doesn't hold."""
    held = read(out / "open-requirements.json")
    open_ids = {each["id"] for each in held["questions"]} if fits("open-requirements", held) else set()
    return [
        ("from-asked", f"{each['id']}: {pair['question']}")
        for each in requirements["requirements"]
        for pair in each["from"]
        if "question" in pair and pair["question"] not in open_ids
    ]


def ids(requirements: dict[str, Any]) -> Broken:
    """Find an `id` that is there twice, or above `last_id`."""
    numbers = [each["id"] for each in requirements["requirements"]]
    found: Broken = [("ids", each) for each in sorted(set(numbers)) if numbers.count(each) > 1]
    found += [("ids", each) for each in numbers if int(each[1:]) > requirements["last_id"]]
    return found


def pairs_of(requirements: dict[str, Any]) -> list[tuple[str, dict[str, str]]]:
    """List each pair of a `from` or of `set_aside`, with where it stands."""
    found = [(each["id"], pair) for each in requirements["requirements"] for pair in each["from"] if "word" in pair]
    return found + [("set_aside", pair) for pair in requirements["set_aside"]]


def screens_named(design: Path, requirements: dict[str, Any]) -> Broken:
    """Find a screen of board.json no requirement names, and a name that is no screen."""
    board = read(design / "board.json")
    if not isinstance(board, dict) or not isinstance(board.get("screens"), list):
        return []
    drawn = {each["id"] for each in board["screens"] if isinstance(each, dict) and isinstance(each.get("id"), str)}
    named = {name for each in requirements["requirements"] for name in each["screens"]}
    return [("screens-named", name) for name in sorted(drawn ^ named)]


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


def design_ready(path: Path) -> bool:
    """Tell whether a design folder holds a board.json with screens, a screens folder, and no open-board.json."""
    board = read(path / "board.json")
    screens = board.get("screens") if isinstance(board, dict) else None
    listed = isinstance(screens, list) and all(
        isinstance(each, dict) and isinstance(each.get("id"), str) for each in screens
    )
    return listed and (path / "screens").is_dir() and not (path / "open-board.json").exists()


def about_requirements(entry: dict[str, str]) -> bool:
    """Tell whether a word is a comment or an answer about the requirements."""
    return entry["kind"] in {"comment", "answer"} and entry.get("step") == STEP


def behind(held: list[dict[str, str]], sorting: dict[str, Any]) -> bool:
    """Tell whether the sorting asks something, or stops before the last word that it must reach.

    That is the last word, by its place in words.json, that is no comment or answer about the requirements; through a
    later one is ahead, not behind.
    """
    sortable = [place for place, each in enumerate(held) if each["kind"] in KINDS and not about_requirements(each)]
    reached = [place for place, each in enumerate(held) if each["id"] == sorting["through"]]
    return bool(sorting["asked"]) or max(reached, default=-1) < max(sortable, default=-1)


def reading(asks: list[str], inputs: dict[str, str]) -> tuple[Broken, list[dict[str, str]] | None, Any]:
    """Read the inputs; give what is wrong with them, the words and the wants, none for any that can't be read."""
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
    if "design" in inputs and "design" not in said and not design_ready(Path(inputs["design"])):
        found.append(("design-read", inputs["design"]))
    return found, held, wants


def quotes_exact(requirements: dict[str, Any], held: list[dict[str, str]]) -> Broken:
    """Find a quote that is empty or isn't in the words of the entry its `word` names."""
    said = {each["id"]: norm(each["words"]) for each in held}
    return [
        ("quotes-exact", f"{where}: {each['word']}")
        for where, each in pairs_of(requirements)
        if not norm(each["quote"]) or norm(each["quote"]) not in said.get(each["word"], "")
    ]


def good_pairs(requirements: dict[str, Any], held: list[dict[str, str]], wants: dict[str, Any]) -> Broken:
    """Find a pair no want or comment about the requirements backs, or that holds words wants.json lists as replaced."""
    stands = {(each["word"], norm(each["quote"])) for each in wants["wants"]}
    replaced = [(each["word"], norm(each["quote"])) for each in wants["replaced"]]
    comments = {each["id"]: norm(each["words"]) for each in held if about_requirements(each)}
    found: Broken = []
    for where, each in pairs_of(requirements):
        quote = norm(each["quote"])
        backed = (each["word"], quote) in stands or (bool(quote) and quote in comments.get(each["word"], ""))
        moot = any(word == each["word"] and (said in quote or quote in said) for word, said in replaced)
        if not backed or moot:
            found.append(("from-good", f"{where}: {each['word']}"))
    return found


def wants_covered(requirements: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a want of wants.json that no `from` and no `set_aside` holds."""
    held = {(each["word"], norm(each["quote"])) for _, each in pairs_of(requirements)}
    return [
        ("wants-covered", each["word"]) for each in wants["wants"] if (each["word"], norm(each["quote"])) not in held
    ]


def ruled_out(requirements: dict[str, Any], wants: dict[str, Any]) -> Broken:
    """Find a requirement whose `text`, `area` or quotes hold a term that wants.json rules out."""
    terms = [term for each in wants["ruled_out"] for term in each["terms"]]
    found: Broken = []
    for each in requirements["requirements"]:
        shown = " ".join([each["text"], each["area"], *(pair["quote"] for pair in each["from"] if "quote" in pair)])
        found.extend(("no-ruled-out", f"{each['id']}: {term}") for term in terms if holds(shown, term))
    return found


def listed(requirements: dict[str, Any], held: list[dict[str, str]] | None, wants: dict[str, Any] | None) -> Broken:
    """Find what is wrong with the requirements, as far as the inputs given let it be seen."""
    found: Broken = []
    if held is not None:
        found += quotes_exact(requirements, held)
    if held is not None and wants is not None:
        found += good_pairs(requirements, held, wants)
    if wants is not None:
        found += wants_covered(requirements, wants) + ruled_out(requirements, wants)
    return found


def written(
    out: Path,
    inputs: dict[str, str],
    held: list[dict[str, str]] | None,
    wants: dict[str, Any] | None,
) -> Broken:
    """Find what is wrong with requirements.json."""
    path = out / "requirements.json"
    requirements = read(path)
    if requirements is None:
        return [("files-there", path)]
    if not fits("requirements", requirements):
        return [("requirements-form", path)]
    found = ids(requirements) + from_asked(out, requirements) + listed(requirements, held, wants)
    if "design" in inputs and design_ready(Path(inputs["design"])):
        found += screens_named(Path(inputs["design"]), requirements)
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Find each rule the reply breaks: its id, and where."""
    found = reply_form(output, asks) + pick_one(asks)
    read_found, held, wants = reading(asks, inputs)
    found += read_found
    out = out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += open_form(asks, out)
    if len(output) != 1 or not LINE.fullmatch(output[0]):
        return found
    return found + wrote_line(output, inputs) + written(out, inputs, held, wants)


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
