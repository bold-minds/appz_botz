# Copyright 2026 Bold Minds
"""What the skills' checks share: reading the files they are given, and the rules every skill holds the same way.

A check loads this file by its path in the plugin, `tools/checks.py` beside the skills, as `checks`, so the plugin needs
no package of its own. Every function gives none, or nothing found, for what it can't read, and never raises.
"""

import importlib.util
import json
import re
from functools import cache
from typing import TYPE_CHECKING, Any

import jsonschema

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

type Broken = list[tuple[str, object]]

KINDS = {"said", "comment", "answer"}  # the kinds of words.json's entries that are sorted
QUESTION = re.compile(r"Q(\d+): (.+) Pick: (\S.*)")
ONE_THING = re.compile(r"\w+://\S*|`[^`]*`")  # an address, or a path in backticks: each names one thing
TWO = re.compile(r"\bor\b|[^\W\d_]\s*/\s*[^\W\d_]", re.IGNORECASE)  # `or`, or a `/` between words, not in 12/17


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


def pick_one(asks: list[str]) -> Broken:
    """Find a question whose pick offers two answers."""
    picks = [(match[1], match[3]) for line in asks if (match := QUESTION.fullmatch(line))]
    return [("pick-one", f"Q{n}") for n, pick in picks if TWO.search(ONE_THING.sub("", pick))]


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
