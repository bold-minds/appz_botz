"""Unit test: scripts/check-design.py runs the contract's checks, one row per rule: a tiny round that passes, then
broken one way, must fail on that break and nothing else. No model; runs in well under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
CHECK = os.path.join(SCRIPTS, "check-design.py")
BOARD = os.path.join(SCRIPTS, "board.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check_design = load("check_design", CHECK)
board = load("board", BOARD)

SAID = """# What people said about Shelf

- (chat, December 5th, 2026, owner) "Show me every book I own, newest first."
- (chat, December 5th, 2026, owner) "Lend a book to a friend and see who has it."
- (decision page, December 6th, 2026, owner, Q1 answered) "Keep it on this  laptop only."
- (chat, December 6th, 2026, owner) "Call it the \\"Shelf\\" app."
"""
BOARD_MD = """# Board: Shelf

## Your calls
- It stays on one laptop: "Keep it on this laptop only."

## What you asked for

### 1. Your books
Shows: Every book you own, newest first.
You said: "Show me every book I own, newest first."
Phone: screens/books.html
Computer: screens/books-desktop.html

## Needed for those to work

### 2. Lending
Shows: Who has each book you lent.
Needed for: "Lend a book to a friend"
Phone: screens/lend.html
Computer: screens/lend-desktop.html

## You accepted

## How it runs

### 3. System
Shows: Shelf runs in the browser on one laptop and keeps its books there.
Diagram: system.svg

## Decisions
https://claude.ai/artifact/shelf-decisions
"""
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">'
       '<rect x="20" y="20" width="200" height="80" rx="12" fill="#fff" stroke="#333"/>'
       '<text x="40" y="66" font-family="Inter" font-size="15">Shelf</text></svg>\n')
DECISIONS = """# Decisions: Shelf

## Proposals

### P1
Proposal: A lent book shows the day it was lent.
Why: You'd see how long it has been away.
Pick: accept
Status: open

## Questions

### Q1
Question: Where are the books kept?
Blocks: Whether Shelf needs anything online.
Pick: On this laptop
Why: You said one laptop.
Status: open
"""


def page(title):
    return f"<!doctype html><html><head><meta charset=\"utf-8\"><title>{title}</title></head><body><h1>{title}</h1></body></html>\n"


BASE = {
    "said.md": SAID,
    "round-1/board.md": BOARD_MD,
    "round-1/system.svg": SVG,
    "round-1/decisions.md": DECISIONS,
    "round-1/screens/books.html": page("Books"),
    "round-1/screens/books-desktop.html": page("Books, computer"),
    "round-1/screens/lend.html": page("Lending"),
    "round-1/screens/lend-desktop.html": page("Lending, computer"),
}


def edit_writes(fn):
    """A change to board-writes.json after board.py wrote it."""
    def go(rnd):
        p = os.path.join(rnd, "board-writes.json")
        with open(p, encoding="utf-8") as f:
            ops = json.load(f)
        ops = fn(ops)
        with open(p, "w", encoding="utf-8") as f:
            f.write(ops if isinstance(ops, str) else json.dumps(ops))
    return go


def set_data(path, key, value):
    def fn(ops):
        for o in ops:
            if o["path"] == path:
                o["data"][key] = value
        return ops
    return fn


# (row, files changed before board.py runs, files deleted or edited after it runs, the FAIL it must print; None passes)
ROWS = [
    ("right", {}, {}, None),
    ("a quote matches across whitespace and \\\" escapes",
     {"round-1/board.md": BOARD_MD.replace("- It stays", '- Its name: "Call it the \\"Shelf\\" app."\n- It stays')}, {}, None),
    ("a title and decisions link given to board.py are taken as given", {}, {"argv": ["--title", "Shelf, round one", "--decisions-link", "https://example.com/d"]}, None),
    ("a phone file that doesn't exist", {}, {"round-1/screens/books.html": None}, "row 1's phone file screens/books.html doesn't exist"),
    ("a computer file that doesn't exist", {}, {"round-1/screens/lend-desktop.html": None}, "row 2's computer file screens/lend-desktop.html doesn't exist"),
    ("a screen row with no Phone line",
     {"round-1/board.md": BOARD_MD.replace("Phone: screens/books.html\n", "")}, {"round-1/screens/books.html": None},
     "row 1 has no `Phone:` file"),
    ("a screen file of 14,000 characters", {"round-1/screens/lend.html": "x" * 14000}, {}, "not under 14,000"),
    ("a screen file just under 14,000 characters", {"round-1/screens/lend.html": "x" * 13999}, {}, None),
    ("no System row", {"round-1/board.md": BOARD_MD.replace("### 3. System\nShows: Shelf runs in the browser on one laptop and keeps its books there.\nDiagram: system.svg\n", "")},
     {}, "no System row"),
    ("system.svg missing", {}, {"round-1/system.svg": None}, "diagram system.svg doesn't exist"),
    ("system.svg that isn't SVG", {"round-1/system.svg": "<html><body><img src=\"system.png\"></body></html>\n"}, {}, "isn't SVG"),
    ("system.svg holding Mermaid", {"round-1/system.svg": SVG.replace("<rect", '<g class="mermaid"></g><rect')}, {}, "holds Mermaid"),
    ("a screen file in no row", {"round-1/screens/extra.html": page("Extra")}, {}, "screens/extra.html is in no row"),
    ("a trace quote nobody said", {"round-1/board.md": BOARD_MD.replace('"Lend a book to a friend"', '"Lend a book to anyone"')}, {},
     "row 2 quotes words not in said.md"),
    ("one of two trace quotes nobody said",
     {"round-1/board.md": BOARD_MD.replace('newest first."\nPhone', 'newest first.", "Sort by colour"\nPhone')}, {},
     "row 1 quotes words not in said.md: \"Sort by colour\""),
    ("a Your calls quote nobody said", {"round-1/board.md": BOARD_MD.replace('"Keep it on this laptop only."', '"Keep it in the cloud."')}, {},
     "Your calls quotes words not in said.md"),
    ("a Your calls line with no quote", {"round-1/board.md": BOARD_MD.replace('- It stays on one laptop: "Keep it on this laptop only."', '- It stays on one laptop')}, {},
     "Your calls line doesn't end with the owner's words in quotes"),
    ("a trace line with no quote", {"round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: lending')}, {},
     "has a trace line with no quote"),
    ("no said.md", {}, {"said.md": None}, "no said.md"),
    ("rows with a gap", {"round-1/board.md": BOARD_MD.replace("### 3. System", "### 4. System")}, {}, "not 1 up with no gaps"),
    ("rows not starting at 1", {"round-1/board.md": BOARD_MD.replace("### 1. Your", "### 0. Your")}, {}, "not 1 up with no gaps"),
    ("decisions.md that fails decisions.py check", {"round-1/decisions.md": DECISIONS.replace("Pick: On this laptop", "Pick: laptop or cloud")}, {},
     "decisions.md: Q1 Pick isn't one named answer"),
    ("no decisions.md", {}, {"round-1/decisions.md": None}, "no decisions.md"),
    ("no board-writes.json", {}, {"round-1/board-writes.json": None}, "no board-writes.json"),
    ("board-writes.json that isn't a list of set ops", {}, {"edit": edit_writes(lambda ops: "{\"op\": 1}")}, "isn't a JSON list"),
    ("an embed whose html isn't its file",
     {}, {"edit": edit_writes(set_data("elements/r-lend-phone", "html", page("Lending, old")))},
     "elements/r-lend-phone's html doesn't match screens/lend.html by hash"),
    ("the diagram embed not matching system.svg",
     {}, {"edit": edit_writes(set_data("elements/r-system-diagram", "html", "<svg></svg>"))},
     "elements/r-system-diagram's html doesn't match system.svg by hash"),
    ("an embed out of place", {}, {"edit": edit_writes(set_data("elements/r-books-computer", "x", 700))},
     "elements/r-books-computer isn't where or as board.md puts it"),
    ("a caption that isn't board.md's", {}, {"edit": edit_writes(set_data("elements/r-books-caption", "text", "**1. Books**"))},
     "elements/r-books-caption doesn't match board.md"),
    ("board.md changed after board.py ran", {}, {"round-1/board.md": BOARD_MD.replace("Who has each book you lent.", "Who has each book.")},
     "elements/r-lend-caption doesn't match board.md"),
    ("a row's embed missing from board-writes.json",
     {}, {"edit": edit_writes(lambda ops: [o for o in ops if o["path"] != "elements/r-lend-computer"])},
     "lacks elements/r-lend-computer (screens/lend-desktop.html)"),
    ("an element board.md doesn't give",
     {}, {"edit": edit_writes(lambda ops: ops + [{"op": "set", "path": "elements/note", "data": {"type": "text", "text": "hi", "x": 0, "y": 0}}])},
     "has elements/note, which board.md doesn't give"),
    ("an order that leaves an element out",
     {}, {"edit": edit_writes(lambda ops: [dict(o, data=dict(o["data"], order=o["data"]["order"][:-1])) if o["path"] == "board/meta" else o for o in ops])},
     "board/meta doesn't match board.md"),
]


def build(root, before, after):
    for name, text in {**BASE, **before}.items():
        p = os.path.join(root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    rnd = os.path.join(root, "round-1")
    ops, _ = board.build(rnd, *_opts(after.get("argv", [])))
    with open(os.path.join(rnd, "board-writes.json"), "w", encoding="utf-8") as f:
        json.dump(ops, f, ensure_ascii=False)
    for name, text in after.items():
        if name == "edit":
            text(rnd)
        elif name != "argv":
            p = os.path.join(root, name)
            if text is None:
                os.remove(p)
            else:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
    return rnd


def _opts(argv):
    o = dict(zip(argv[::2], argv[1::2]))
    return o.get("--decisions-link"), o.get("--title")


class TestCheckDesign(unittest.TestCase):
    def test_rules(self):
        for row, before, after, want in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                fails = check_design.check(build(root, before, after))
                if want is None:
                    self.assertEqual(fails, [])
                else:
                    self.assertEqual(len(fails), 1, fails)
                    self.assertIn(want, fails[0])

    def test_prints_each_fail_then_the_count(self):
        with tempfile.TemporaryDirectory() as root:
            rnd = build(root, {"round-1/screens/extra.html": page("Extra")}, {"round-1/decisions.md": None})
            p = subprocess.run([sys.executable, CHECK, rnd], capture_output=True, text=True)
            lines = p.stdout.splitlines()
            self.assertEqual(p.returncode, 1)
            self.assertEqual(lines[-1], "FAILS: 2")
            self.assertEqual(sum(l.startswith("FAIL ") for l in lines), 2)
            rnd = build(os.path.join(root, "ok"), {}, {})
            p = subprocess.run([sys.executable, CHECK, rnd], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout), (0, "FAILS: 0\n"))


if __name__ == "__main__":
    unittest.main()
