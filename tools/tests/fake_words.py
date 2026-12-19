# Copyright 2026 Bold Minds
"""A stand-in for skillz's `words` in the tests, with the three commands pull-request runs: add, version and approve.

`call` answers one call, which the `words` on the tests' path sends to the stand-in in stand_in.py. It keeps words.json
as skillz's `words` does, except that `at` is left empty so the files can be compared, and a version is the sha256 of
the one file it's of.
"""

import hashlib
import json
import os
from pathlib import Path

GIVEN = ("where", "step", "kind", "about", "version", "words")


class StoppedError(Exception):
    """words fails: what it prints, and exit 1."""


def kept(words: Path) -> list[dict[str, str]]:
    """Read words.json.

    Raises:
        StoppedError: It isn't JSON.

    """
    try:
        return json.loads(words.read_text(encoding="utf-8")) if words.exists() else []
    except ValueError as error:
        message = f"words: {words}: isn't JSON"
        raise StoppedError(message) from error


def keep(words: Path, entry: dict[str, str]) -> str:
    """Add an entry to words.json, with the next id, and return its id."""
    there = kept(words)
    made = {"id": f"W{len(there) + 1}", "at": ""} | entry
    words.write_text(json.dumps([*there, made], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return made["id"]


def version(path: Path) -> str:
    """Return the version of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def answer(args: list[str]) -> str:
    """Run the command and return what it prints.

    Raises:
        StoppedError: The file approved changed since the version the owner was shown.

    """
    words = Path(args[1])
    kept(words)
    if args[0] == "add":
        ids = []
        for entry in json.loads(Path(args[2]).read_text(encoding="utf-8")):
            there = [old["id"] for old in kept(words) if all(old[key] == entry[key] for key in GIVEN)]
            ids.append(there[0] if there else keep(words, entry))
        return "\n".join(ids)
    if args[0] == "version":
        return version(Path(args[2]))
    given = dict(zip(args[2:-1:2], args[3:-1:2], strict=True))
    path = Path(args[-1])
    if version(path) != given["--shown"]:
        message = "Changed since shown"
        raise StoppedError(message)
    about = os.path.relpath(path.resolve(), words.resolve().parent)
    said = Path(given["--words"]).read_text(encoding="utf-8")
    entry = {"where": given["--where"], "step": given["--step"], "kind": "approval", "about": about}
    entry |= {"version": given["--shown"], "words": said}
    return f"Approved: {keep(words, entry)}"


def call(args: list[str]) -> tuple[int, str, str, bool]:
    """Answer one call: its exit code, what it prints and says on stderr, and whether it wrote to words.json."""
    try:
        return 0, answer(args) + "\n", "", args[0] != "version"
    except StoppedError as stopped:
        return 1, f"{stopped}\n", "", False
