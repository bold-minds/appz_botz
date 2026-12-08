"""Unit test: scripts/check-design.py runs the contract's checks, one row per rule: a tiny round that passes, then
broken one way, must fail on that break and nothing else. No model; runs in well under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import shutil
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

# said.md holds a line someone other than the owner said (msg 9) and an approval line: neither needs a section.
SAID = """# What people said about Shelf

- (chat, December 5th, 2026, owner) "Show me every book I own, newest first."
- (chat, December 5th, 2026, owner) "Lend a book to a friend and see who has it."
- (chat, December 5th, 2026, owner) "Put the books in colour order."
- (decision page, December 6th, 2026, owner, Q1 answered) "Keep it on this  laptop only."
- (decision page, December 6th, 2026, owner, accepted P2) "Each book shows its colour on the list."
- (decision page, December 6th, 2026, owner, accepted P3) "Each book gets a printed label."
- (chat, December 6th, 2026, owner) "Call it the \\"Shelf\\" app."
- (chat, December 6th, 2026, owner) "Newest first is better than colour."
- (chat, December 6th, 2026, owner) "Forget the labels."
- (msg 9, a friend) "Could it track late books?"
- (design board, December 7th, 2026, owner) "Approved: all"

## Dropped by the owner

- dropped: Reading streaks
"""
STANDS = """# What stands: Shelf

## Wants
- Every book, newest first: "Show me every book I own, newest first." (chat, December 5th, 2026, owner)
- Lending: "Lend a book to a friend and see who has it." (chat, December 5th, 2026, owner)
- Only this laptop: "Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)
- Its name: "Call it the \\"Shelf\\" app." (chat, December 6th, 2026, owner)
- Newest first, not colour: "Newest first is better than colour." (chat, December 6th, 2026, owner)

## Ruled out
- Anything off this laptop: "Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)
  Terms: cloud, sync
- Printed labels: "Forget the labels." (chat, December 6th, 2026, owner)
  Terms: label, labels
- Reading streaks: "Reading streaks" (dropped)
  Terms: streak, streaks

## Replaced
- "Put the books in colour order." (chat, December 5th, 2026, owner): by "Newest first is better than colour." (chat, December 6th, 2026, owner)
- "Each book shows its colour on the list." (decision page, December 6th, 2026, owner, accepted P2): by "Newest first is better than colour." (chat, December 6th, 2026, owner)
- "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P3): by "Forget the labels." (chat, December 6th, 2026, owner)
"""
P3_REPLACED = '- "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P3): by "Forget the labels." (chat, December 6th, 2026, owner)\n'
P3_WANTED = '- Printed labels: "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P3)\n'
STREAKS = '- Reading streaks: "Reading streaks" (dropped)\n  Terms: streak, streaks\n'
LAPTOP_WANTED = '- Only this laptop: "Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)\n'
COLOUR_REPLACED = '- "Put the books in colour order." (chat, December 5th, 2026, owner): by "Newest first is better than colour." (chat, December 6th, 2026, owner)'
SETTLED_Q = """
### Q3
Question: Does "Put the books in colour order." still stand after "Newest first is better than colour."?
Blocks: what stands
Pick: No, the later words replace it
Why: One sort kept it as a want; the other read the later words as replacing it.
Status: answered: No, the later words replace it
Decided: December 7th, 2026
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

### P2
Proposal: Each book shows its colour on the list.
Why: You sort by colour.
Pick: accept
Status: accepted
Decided: December 6th, 2026

### P3
Proposal: Each book gets a printed label.
Why: A label finds a book's place.
Pick: accept
Status: accepted
Decided: December 6th, 2026

### P4
Proposal: Books you lend sync to the cloud.
Why: You'd see them anywhere.
Pick: reject
Status: rejected
Decided: December 6th, 2026

## Questions

### Q1
Question: Where are the books kept?
Blocks: Whether Shelf needs anything online.
Pick: On this laptop
Why: You said one laptop.
Status: open

### Q2
Question: Should Shelf sync to the cloud?
Blocks: Whether Shelf needs anything online.
Pick: No
Why: You said one laptop.
Status: answered: No
Decided: December 6th, 2026
"""


# a call with a note on it: the note is the owner's words, a line of its own with the call's where
NOTED_WHERE = "decision page, December 6th, 2026, owner, rejected P4"
SAID_NOTED = SAID.replace("\n\n## Dropped", f'\n- ({NOTED_WHERE}) "Books you lend sync to the cloud."; note: "Only I will '
                                           f'ever use it."\n\n## Dropped')
SYNC_NO = f'- Syncing lent books: "Books you lend sync to the cloud." ({NOTED_WHERE})\n  Terms: cloud, sync\n'
STANDS_CALL = STANDS.replace("## Replaced", SYNC_NO + "\n## Replaced")
NOTE_WANT = f'- Only the owner uses it: "Only I will ever use it." ({NOTED_WHERE})\n'
NOTE_RULED = f'- Other people\'s accounts: "Only I will ever use it." ({NOTED_WHERE})\n  Terms: account, accounts\n'

# a call's note about how the app is built: the owner's words, placed for the tech design, never designed here
TECH_NOTE = "Make it a web page I open from my desktop."
SAID_TECH = SAID.replace("\n\n## Dropped", f'\n- ({NOTED_WHERE}) "Books you lend sync to the cloud."; note: "{TECH_NOTE}"'
                                           "\n\n## Dropped")
TECH_PLACED = f'\n## For the tech design\n- "{TECH_NOTE}" ({NOTED_WHERE})\n'
STANDS_TECH = STANDS_CALL + TECH_PLACED
TRACED_TECH = BOARD_MD.replace('Needed for: "Lend a book to a friend"', f'Needed for: "Lend a book to a friend", "{TECH_NOTE}"')
SYSTEM_ROW = "## How it runs\n\n### 3. System\nShows: Shelf runs in the browser on one laptop.\nDiagram: system.svg\n\n"


RM_LENDING ='Remove "Lending"? It rests on "Put the books in colour order.", which "Newest first is better than colour." replaced.'


def removal(question=RM_LENDING, status="open", pick="No, keep it", why="The owner approved a round after the later words. Nothing changes until you answer."):
    """decisions.md with a removal asked on the decision page."""
    return DECISIONS + f"""
### Q3
Question: {question}
Blocks: what stands
Pick: {pick}
Why: {why}
Status: {status}
"""


# row 2 resting on a Replaced line, a Ruled out term in its Shows and on its screen: what a removal would take away
LENDING_REPLACED = BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Put the books in colour order."') \
    .replace("Who has each book you lent.", "Who has each book you lent, in sync.")


def page(title):
    return f"<!doctype html><html><head><meta charset=\"utf-8\"><title>{title}</title></head><body><h1>{title}</h1></body></html>\n"


BASE = {
    "said.md": SAID,
    "round-1/board.md": BOARD_MD,
    "round-1/decisions.md": DECISIONS,
    "round-1/stands.md": STANDS,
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
    ("a System row: how the app runs is design-system's", {"round-1/board.md": BOARD_MD.replace("## Decisions", SYSTEM_ROW + "## Decisions")},
     {}, "row 3 is a System row (`Diagram: system.svg`)"),
    ("a system.svg in the round", {"round-1/system.svg": SVG}, {}, "system.svg is in the round"),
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
    ("rows with a gap", {"round-1/board.md": BOARD_MD.replace("### 2. Lending", "### 3. Lending")}, {}, "not 1 up with no gaps"),
    ("rows not starting at 1", {"round-1/board.md": BOARD_MD.replace("### 1. Your", "### 0. Your")}, {}, "not 1 up with no gaps"),
    ("decisions.md that fails decisions.py check", {"round-1/decisions.md": DECISIONS.replace("Pick: On this laptop", "Pick: laptop or cloud")}, {},
     "decisions.md: Q1 Pick isn't one named answer"),
    ("no decisions.md", {}, {"round-1/decisions.md": None}, "no decisions.md"),
    ("no board-writes.json", {}, {"round-1/board-writes.json": None}, "no board-writes.json"),
    ("board-writes.json that isn't a list of set ops", {}, {"edit": edit_writes(lambda ops: "{\"op\": 1}")}, "isn't a JSON list"),
    ("an embed whose html isn't its file",
     {}, {"edit": edit_writes(set_data("elements/r-lend-phone", "html", page("Lending, old")))},
     "elements/r-lend-phone's html doesn't match screens/lend.html by hash"),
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
    # what stands
    ("no stands.md", {}, {"round-1/stands.md": None}, "no stands.md"),
    ("stands.md titled for another app", {"round-1/stands.md": STANDS.replace("stands: Shelf", "stands: Shelves")}, {},
     "stands.md doesn't open `# What stands: Shelf`"),
    ("stands.md with no ## Replaced section", {"round-1/stands.md": STANDS.split("## Replaced")[0]}, {},
     "not Wants, Ruled out, Replaced"),
    ("a stands.md line not in its form", {"round-1/stands.md": STANDS.replace('- Lending: "Lend a book to a friend and see who has it." (chat, December 5th, 2026, owner)', "- Lending")}, {},
     "stands.md has a line not in its form: - Lending"),
    ("a Ruled out entry with no Terms line", {"round-1/stands.md": STANDS.replace("  Terms: streak, streaks\n", "")}, {},
     "Ruled out \"Reading streaks\" has no `Terms:` line"),
    ("an entry no line of said.md says, by quote and where",
     {"round-1/stands.md": STANDS.replace("## Ruled out", '- Late books: "Could it track late books?" (chat, December 5th, 2026, owner)\n\n## Ruled out')}, {},
     "is no line of said.md, by its quote and where"),
    ("an entry whose quote and where match two lines",
     {"round-1/stands.md": STANDS.replace("## Ruled out", '- Books: "book" (chat, December 5th, 2026, owner)\n\n## Ruled out')}, {},
     "matches more than one line of said.md"),
    ("an owner line in no section", {"round-1/stands.md": STANDS.replace('- Its name: "Call it the \\"Shelf\\" app." (chat, December 6th, 2026, owner)\n', "")}, {},
     "said.md's line (chat, December 6th, 2026, owner) \"Call it the"),
    ("an owner line under both Wants and Replaced",
     {"round-1/stands.md": STANDS.replace("\n## Ruled out", '- Colour order: "Put the books in colour order." (chat, December 5th, 2026, owner)\n\n## Ruled out')}, {},
     "is under both ## Wants and ## Replaced"),
    ("a Wants line quoted under Ruled out, and one line backing two Ruled out entries",
     {"round-1/stands.md": STANDS.replace("  Terms: cloud, sync\n", "  Terms: cloud, sync\n- Anyone else: \"Keep it on this laptop only.\" (decision page, December 6th, 2026, owner, Q1 answered)\n  Terms: other users\n")}, {}, None),
    ("a line that only says no, under Ruled out alone",
     {"round-1/stands.md": STANDS.replace(LAPTOP_WANTED, "")}, {}, None),
    ("a Ruled out entry quoting a Replaced line",
     {"round-1/stands.md": STANDS.replace("## Replaced", '- Colour order: "Put the books in colour order." (chat, December 5th, 2026, owner)\n  Terms: colour order\n\n## Replaced')}, {},
     "is under ## Replaced and quoted under ## Ruled out"),
    ("a dropped item in no section", {"round-1/stands.md": STANDS.replace(STREAKS, "")}, {},
     "said.md's line (dropped) Reading streaks is in no section"),
    ("a dropped item under Wants",
     {"round-1/stands.md": STANDS.replace(STREAKS, "").replace("\n## Ruled out", '- Streaks: "Reading streaks" (dropped)\n\n## Ruled out')}, {},
     "dropped item Reading streaks is under ## Wants: it only says no"),
    ("a dropped item under Wants and quoted under Ruled out",
     {"round-1/stands.md": STANDS.replace("\n## Ruled out", '- Streaks: "Reading streaks" (dropped)\n\n## Ruled out')}, {},
     "dropped item Reading streaks is under ## Wants: it only says no"),
    ("an answer to a question on what stands, in no section",
     {"said.md": SAID.replace("\n## Dropped", '- (decision page, December 7th, 2026, owner, Q3 picked) "No, the later words replace it"\n\n## Dropped'),
      "round-1/decisions.md": DECISIONS + SETTLED_Q}, {}, None),
    ("an answer to a question on something else, in no section",
     {"said.md": SAID.replace("\n## Dropped", '- (decision page, December 7th, 2026, owner, Q3 picked) "No, the later words replace it"\n\n## Dropped'),
      "round-1/decisions.md": DECISIONS + SETTLED_Q.replace("Blocks: what stands", "Blocks: the list")}, {},
     "\"No, the later words replace it\" is in no section of stands.md"),
    ("a call's note in no section, the call itself sorted", {"said.md": SAID_NOTED, "round-1/stands.md": STANDS_CALL}, {},
     f'said.md\'s note ({NOTED_WHERE}) "Only I will ever use it." is in no section of stands.md'),
    ("a call's note under Wants, quoting the note with the call's where",
     {"said.md": SAID_NOTED, "round-1/stands.md": STANDS_CALL.replace("\n## Ruled out", NOTE_WANT + "\n## Ruled out")}, {}, None),
    ("a call's note quoted under Ruled out alone",
     {"said.md": SAID_NOTED, "round-1/stands.md": STANDS_CALL.replace(SYNC_NO, SYNC_NO + NOTE_RULED)}, {}, None),
    ("a call's note on a question on what stands, in no section: a note is sorted whatever its call answered",
     {"said.md": SAID.replace("\n\n## Dropped", '\n- (decision page, December 7th, 2026, owner, Q3 picked) "No, the later '
                              'words replace it"; note: "Only I will ever use it."\n\n## Dropped'),
      "round-1/decisions.md": DECISIONS + SETTLED_Q}, {},
     'said.md\'s note (decision page, December 7th, 2026, owner, Q3 picked) "Only I will ever use it." is in no section'),
    ("a row traced to a call's note under Wants",
     {"said.md": SAID_NOTED, "round-1/stands.md": STANDS_CALL.replace("\n## Ruled out", NOTE_WANT + "\n## Ruled out"),
      "round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Only I will ever use it."')}, {}, None),
    ("a row traced to a call's note that only says no",
     {"said.md": SAID_NOTED, "round-1/stands.md": STANDS_CALL.replace(SYNC_NO, SYNC_NO + NOTE_RULED),
      "round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Only I will ever use it."')}, {},
     'row 2 quotes words not under ## Wants: "Only I will ever use it."'),
    # words about how the app is built or runs: placed for the tech design, never a want, ruled out, drawn or asked
    ("a call's note on how the app is built, under For the tech design", {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH}, {}, None),
    ("a call's note on how the app is built, in no section", {"said.md": SAID_TECH, "round-1/stands.md": STANDS_CALL}, {},
     f'said.md\'s note ({NOTED_WHERE}) "{TECH_NOTE}" is in no section of stands.md'),
    ("For the tech design before Replaced",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_CALL.replace("\n## Replaced", TECH_PLACED + "\n## Replaced")}, {},
     "not Wants, Ruled out, Replaced (then For the tech design)"),
    ("words for the tech design also under Wants",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH.replace("\n## Ruled out", f'- A web page: "{TECH_NOTE}" ({NOTED_WHERE})\n\n## Ruled out')}, {},
     "## Wants quotes words kept for the tech design"),
    ("words for the tech design ruling something out",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH.replace(SYNC_NO, SYNC_NO + f'- Installing it: "{TECH_NOTE}" ({NOTED_WHERE})\n  Terms: installer\n')}, {},
     'Ruled out "Installing it" rests on words kept for the tech design'),
    ("a row traced to words for the tech design", {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH, "round-1/board.md": TRACED_TECH}, {},
     f'row 2 rests on words kept for the tech design: "{TECH_NOTE}"'),
    ("a Your calls line quoting words for the tech design",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH, "round-1/board.md": BOARD_MD.replace("- It stays", f'- A web page: "{TECH_NOTE}"\n- It stays')}, {},
     f'Your calls rests on words kept for the tech design: "{TECH_NOTE}"'),
    ("an open question asking about words for the tech design",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH, "round-1/decisions.md": DECISIONS.replace("Pick: On this laptop", f"Pick: {TECH_NOTE}")}, {},
     "decisions.md Q1 asks about words kept for the tech design"),
    ("an answered question holding words for the tech design",
     {"said.md": SAID_TECH, "round-1/stands.md": STANDS_TECH, "round-1/decisions.md": DECISIONS.replace("Pick: No\n", f"Pick: {TECH_NOTE}\n")}, {}, None),
    ("a row traced to a Replaced line",{"round-1/board.md": BOARD_MD.replace('newest first."\nPhone', 'newest first.", "Put the books in colour order."\nPhone')}, {},
     "row 1 rests on words listed under ## Replaced: \"Put the books in colour order.\""),
    ("a row traced to an accepted proposal listed under Replaced",
     {"round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend"\nYou accepted: "Each book shows its colour on the list."')}, {},
     "row 2 still traces P2, an accepted proposal listed under ## Replaced"),
    ("a row traced to a line that only says no",
     {"round-1/stands.md": STANDS.replace(LAPTOP_WANTED, ""),
      "round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Keep it on this laptop only."')}, {},
     "row 2 quotes words not under ## Wants: \"Keep it on this laptop only.\""),
    ("a row traced to a want that rules something out",
     {"round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Keep it on this laptop only."')}, {}, None),
    ("a row traced to a line in no section",
     {"round-1/board.md": BOARD_MD.replace('Needed for: "Lend a book to a friend"', 'Needed for: "Lend a book to a friend", "Could it track late books?"')}, {},
     "row 2 quotes words not under ## Wants: \"Could it track late books?\""),
    ("a Your calls line quoting a Replaced line",
     {"round-1/board.md": BOARD_MD.replace("- It stays", '- Colour order: "Put the books in colour order."\n- It stays')}, {},
     "Your calls rests on words listed under ## Replaced"),
    ("a Your calls line naming a Ruled out term and quoting the ruling",
     {"round-1/board.md": BOARD_MD.replace("- It stays", '- No labels and no sync: "Forget the labels."\n- It stays')}, {}, None),
    ("a Ruled out term in a row's name", {"round-1/board.md": BOARD_MD.replace("### 2. Lending", "### 2. Lending and sync")}, {},
     "row 2 uses a Ruled out term: sync in its name"),
    ("a Ruled out term in a row's Shows", {"round-1/board.md": BOARD_MD.replace("newest first.\nYou said", "newest first, each with its label.\nYou said")}, {},
     "row 1 uses a Ruled out term: label in its Shows"),
    ("a Ruled out term in a row's trace line", {"round-1/stands.md": STANDS.replace("Terms: cloud, sync", "Terms: cloud, sync, show me")}, {},
     "row 1 uses a Ruled out term: show me in its trace"),
    ("a Ruled out term in another case", {"round-1/board.md": BOARD_MD.replace("newest first.\nYou said", "newest first. SYNC\nYou said")}, {},
     "row 1 uses a Ruled out term: sync in its Shows"),
    ("a Ruled out term only inside longer words", {"round-1/board.md": BOARD_MD.replace("newest first.\nYou said", "newest first, asynchronous, labelled.\nYou said")}, {}, None),
    ("a Ruled out term on a screen", {"round-1/screens/books.html": page("Books").replace("</h1>", "</h1><button>Sync now</button>")}, {},
     "screens/books.html shows a Ruled out term: sync"),
    ("a Ruled out term in a screen's placeholder", {"round-1/screens/lend.html": page("Lending").replace("</h1>", '</h1><input placeholder="Search the cloud">')}, {},
     "screens/lend.html shows a Ruled out term: cloud"),
    ("a Ruled out term only in a screen's tags, scripts, styles and title",
     {"round-1/screens/books.html": '<!doctype html><html><head><title>Sync</title><style>.sync{color:red}</style></head>'
      '<body class="sync"><script>var cloud = 1;</script><!-- cloud --><h1 data-x="sync">Books</h1></body></html>\n'}, {}, None),
    ("a Ruled out term in an open proposal", {"round-1/decisions.md": DECISIONS.replace("A lent book shows the day it was lent.", "A lent book is kept in the cloud.")}, {},
     "decisions.md P1 (open) uses a Ruled out term: cloud"),
    ("a Ruled out term in the Why of an open proposal", {"round-1/decisions.md": DECISIONS.replace("how long it has been away", "how long it has been away, with a streak")}, {},
     "decisions.md P1 (open) uses a Ruled out term: streak"),
    ("a Ruled out term in an accepted proposal not listed under Replaced",
     {"round-1/stands.md": STANDS.replace(P3_REPLACED, "").replace("\n## Ruled out", P3_WANTED + "\n## Ruled out")}, {},
     "decisions.md P3 (accepted) uses a Ruled out term: label"),
    # a removal what stands would force, asked instead: the round keeps the row until the owner answers
    ("a removal asked and open: its row kept as it is, unchecked against what stands",
     {"round-1/board.md": LENDING_REPLACED, "round-1/decisions.md": removal(),
      "round-1/screens/lend.html": page("Lending").replace("</h1>", "</h1><button>Sync now</button>")}, {}, None),
    ("a removal asked and open: a Ruled out term in its row's name isn't flagged on other screens",
     {"round-1/board.md": BOARD_MD.replace("### 2. Lending", "### 2. Lending and sync"),
      "round-1/decisions.md": removal(RM_LENDING.replace('"Lending"', '"Lending and sync"')),
      "round-1/screens/books.html": page("Books").replace("</h1>", "</h1><button>Sync now</button>")}, {}, None),
    ("a removal answered remove: the row is checked again",
     {"round-1/board.md": LENDING_REPLACED.replace(", in sync.", "."),
      "round-1/decisions.md": removal(status="answered: Yes, remove it\nDecided: December 8th, 2026", pick="Yes, remove it")}, {},
     'row 2 rests on words listed under ## Replaced: "Put the books in colour order."'),
    ("a removal asked of a row not on the board",
     {"round-1/decisions.md": removal(RM_LENDING.replace('"Lending"', '"Lending list"'))}, {},
     'decisions.md Q3 asks to remove "Lending list", which no row of the board is named'),
    ("a removal resting on words no one said",
     {"round-1/decisions.md": removal(RM_LENDING.replace("colour order", "size order"))}, {},
     'decisions.md Q3: "Put the books in size order." is no line of said.md'),
    ("a removal not in its form", {"round-1/decisions.md": removal("Remove the Lending row?")}, {},
     "decisions.md Q3: a removal not in its form"),
    ("a removal whose Pick isn't remove or keep", {"round-1/decisions.md": removal(pick="Keep lending")}, {},
     "decisions.md Q3: a removal's Pick is"),
    ("a removal whose Why doesn't say nothing changes", {"round-1/decisions.md": removal(why="It was replaced.")}, {},
     "decisions.md Q3: a removal's Why ends"),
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

    def test_approved(self):
        """--approved: the owner's "Approved: all" stands for a round when nothing after it but calls that revisions
        logged, each drawing what the round before it drew (Your calls lines, decisions.md and the decision page
        aside); a redraw, a board comment, or a call no round gave, and the owner approves again."""
        approval = '- (design board, December 7th, 2026, owner) "Approved: all"\n'
        call = '- (decision page, December 8th, 2026, owner, Q8 picked) "No, the later words replace it"\n'

        def said(*after, approved=True):
            text = SAID if approved else SAID.replace(approval, "")
            return text.replace(approval, approval + "".join(after)) if approved else text

        def redo(field, old, new):
            def edit(rnd):
                p = os.path.join(rnd, field)
                with open(p, encoding="utf-8") as f:
                    text = f.read()
                assert old in text, old
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text.replace(old, new, 1))
            return edit

        calls_line = redo("board.md", "# Board: Shelf\n", '# Board: Shelf\n\n## Your calls\n- Q8: "No, the later words '
                                                          'replace it"\n')

        def take_off_system(rnd):
            redo("board.md", SYSTEM_ROW, "")(rnd)
            os.remove(os.path.join(rnd, "system.svg"))

        # (row, said.md, the revisions after round 1: [(calls.md, edit)], the round asked about, exit code, line,
        #  and round 1's files when not BASE's)
        rows = [
            ("no approval line", said(approved=False), [], "round-1", 1,
             'Approved: no: no "Approved: all" line in said.md'),
            ("approved, nothing after it", said(), [], "round-1", 0,
             'Approved: yes: "Approved: all" in said.md, nothing after it'),
            ("a call after it, its revision adding only a Your calls line and a decisions link", said(call),
             [("Q8: pick\n", calls_line), (None, redo("board.md", "shelf-decisions", "shelf-decide"))], "round-3", 0,
             "Approved: yes: carried over from round-1/; nothing drawn changed since"),
            ("a call after it, its revision changing a row's Shows", said(call),
             [("Q8: pick\n", redo("board.md", "Shows: Every book", "Shows: All the books"))], "round-2", 1,
             "Approved: no: round-2/ redraws round-1/ (row 1's Shows); the owner approves it again"),
            ("a call after it, its revision changing a row's trace", said(call),
             [("Q8: pick\n", redo("board.md", 'You said: "Show me every book', 'You said: "every book'))], "round-2", 1,
             "Approved: no: round-2/ redraws round-1/ (row 1's traces)"),
            ("a call after it, its revision changing a screen", said(call),
             [("Q8: pick\n", redo("screens/books.html", "</body>", "<p>More</p></body>"))], "round-2", 1,
             "Approved: no: round-2/ redraws round-1/ (screens/books.html changed)"),
            ("a call after it, its revision taking off an older round's System row and system.svg", said(call),
             [("Q8: pick\n", take_off_system)], "round-2", 0,
             "Approved: yes: carried over from round-1/; nothing drawn changed since",
             {"round-1/board.md": BOARD_MD.replace("## Decisions", SYSTEM_ROW + "## Decisions"), "round-1/system.svg": SVG}),
            ("a board comment after it", said('- (design board comment on Every book, phone, December 8th, 2026, owner)'
                                              ' "Bigger covers"\n'), [(None, calls_line)], "round-2", 1,
             "Approved: no: a board comment after"),
            ("a call after it that no round's calls.md gave", said(call), [(None, calls_line)], "round-2", 1,
             "Approved: no: a decision-page line after"),
        ]
        for row, said_text, revisions, asked, code, want, *first in rows:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                build(root, first[0] if first else {}, {"said.md": said_text})
                for k, (calls, edit) in enumerate(revisions, 2):
                    rnd = os.path.join(root, f"round-{k}")
                    shutil.copytree(os.path.join(root, f"round-{k - 1}"), rnd)
                    if os.path.isfile(os.path.join(rnd, "calls.md")):
                        os.remove(os.path.join(rnd, "calls.md"))
                    if calls:
                        with open(os.path.join(rnd, "calls.md"), "w", encoding="utf-8") as f:
                            f.write(calls)
                    edit(rnd)
                p = subprocess.run([sys.executable, CHECK, "--approved", os.path.join(root, asked)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout)
                self.assertTrue(p.stdout.startswith(want), p.stdout)
                self.assertEqual(len(p.stdout.splitlines()), 1, p.stdout)

    def test_stands_only(self):
        """--stands runs only the What stands checks: a round's other FAILs don't show."""
        with tempfile.TemporaryDirectory() as root:
            rnd = build(root, {"round-1/screens/extra.html": page("Sync")}, {"round-1/decisions.md": None})
            p = subprocess.run([sys.executable, CHECK, "--stands", rnd], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout),
                             (1, "FAIL screens/extra.html shows a Ruled out term: sync\nFAILS: 1\n"))


if __name__ == "__main__":
    unittest.main()
