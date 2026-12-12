"""Tests for trace.py, run through its command line (`main`): python3 -m unittest test_trace (from this folder)."""
import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("trace_under_test", os.path.join(HERE, "trace.py"))
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def swap(text, old, new):
    """The fixture with one passage changed; a passage the fixture lacks is a broken test, not a case."""
    if old not in text:
        raise ValueError(f"fixture lacks {old!r}")
    return text.replace(old, new)


def without(files, name):
    return {n: t for n, t in files.items() if n != name}


BOARD = """# Board: Notes

## What you asked for

### 1. Inbox
Shows: Every message, newest first.
You kept: "newest first"
Phone: screens/inbox.html
Computer: screens/inbox-desktop.html

## Needed for those to work

### 2. Compose
Shows: Write a message and send it.
Needed for: "send a note"
Phone: screens/compose.html
Computer: screens/compose-desktop.html

## You accepted

### 3. Compose menu
Shows: Save the message as a draft.
You accepted: "You can save a draft."
Phone: screens/compose-menu.html
Computer: screens/compose-menu-desktop.html

## Decisions
decide.html
"""

REQUIREMENTS = """# Requirements: Notes

## Messages

**A1. The Inbox shows every message, newest first.**
Said: "newest first" (whiteboard, December 5th, 2026, owner, kept)
From: screens/inbox.html (1. Inbox)

**A2. People write a message and send it.**
From: screens/compose.html (2. Compose)

**A3. You can save a draft.**
Said: "You can save a draft." (decision page, December 7th, 2026, owner, accepted P2)
From: screens/compose-menu.html (3. Compose menu)

**A4. Messages are kept after closing.**
Said: "keep my notes" (whiteboard, December 5th, 2026, owner, kept)

## Not requirements yet
- "A map someday" (whiteboard, December 5th, 2026, owner, idea)
"""

MILESTONES = """# Milestones: Notes

## Milestone 1: Read and send
After it, you can: open the Inbox, write a message and send it.
Requirements: A1, A2
Flows:
- `send-and-read`: write a message, send it, and see it in the Inbox.
Parts:
- adds `Pages` in `Web app`: the Inbox and Compose
- adds `Routes` in `Notes program`: send and list
Arrows:
- adds (1) `Web app` -> `Notes program`: requests and replies
Frame:
- open: open Notes' address in your browser (A1)

## Milestone 2: Drafts and keeping
After it, you can: save a draft and find your messages after closing.
Requirements: A3, A4
Flows:
- `draft-and-reopen`: save a draft, close Notes, and find it again.
Parts:
- adds `Store` in `Notes program`: keeps messages on disk
- changes `Routes` in `Notes program`: reads and writes the store
Arrows:
- adds (2) `Notes program` -> `Your data files`: messages.json

## Not in any milestone yet
"""

STORY_1 = """# Read the Inbox

Shows: You open the Inbox and see every message, newest first.
Design: screens/inbox.html (1. Inbox)

## Journey
Given two messages
When you open the Inbox
Then the newer is first

## Scenarios
1. Given "hi" came after "hello", When you open the Inbox, Then "hi" is first. (A1)

## Changelog
"""

STORY_2 = """# Send a message

Shows: You write a message, send it, and see it in the Inbox.
Design: screens/compose.html (2. Compose)

## Scenarios
1. Given an empty Inbox, When you send "hi", Then the Inbox shows "hi". (A1, A2)
2. Given the message can't be sent, When you send it, Then you're told, so you try again. (accepted P1, December 8th,
   2026)

## Changelog
- December 8th, 2026: scenario 2, from P1
"""

STORY_3 = """# Save a draft

Shows: You save a draft and find it after closing.
Design: screens/compose-menu.html (3. Compose menu)

## Scenarios
1. Given a half-written message, When you tap Save draft, Then it waits under Drafts. (A3)

## Changelog
"""

WHOLE = """# Shown by the whole milestone

## Shown by the whole milestone
- A4: a constraint on every milestone's data, no one action shows it
"""

DECISIONS = """# Decisions: Notes

## Proposals

### P1
Proposal: A message that can't be sent says so.
Why: people would expect it
Pick: accept
Status: accepted
Decided: December 8th, 2026

## Questions
"""

FILES = {
    "board.md": BOARD, "requirements.md": REQUIREMENTS, "milestones.md": MILESTONES,
    "stories/01-read-the-inbox.md": STORY_1, "stories/02-send-a-message.md": STORY_2,
    "stories/03-save-a-draft.md": STORY_3, "stories/whole.md": WHOLE, "stories/decisions.md": DECISIONS,
    "stories/changes.md": '- "P1: accept": story 02 scenario 2\n', "stories/comments.md": "### 01-1\nSay it at once.\n",
}

REQ = ["requirements", "--design", "<dir>/board.md", "--requirements", "<dir>/requirements.md"]
MS = ["milestones", "--design", "<dir>/board.md", "--requirements", "<dir>/requirements.md",
      "--milestones", "<dir>/milestones.md"]


def scenarios(n, stories="<dir>/stories"):
    return ["scenarios", "--requirements", "<dir>/requirements.md", "--stories", stories,
            "--milestones", "<dir>/milestones.md", "--milestone", str(n)]


SHARED_BOARD = swap(BOARD, "## Decisions", "### 4. Reply\nShows: Answer a message.\nNeeded for: \"answer a note\"\n"
                    "Phone: screens/compose.html\nComputer: screens/compose-desktop.html\n\n## Decisions")
SHARED_REQUIREMENTS = swap(REQUIREMENTS, "## Not requirements yet",
                           "**A5. You answer a message.**\nFrom: screens/compose.html (4. Reply)\n\n## Not requirements yet")
SHARED_MILESTONES = swap(MILESTONES, "Requirements: A1, A2", "Requirements: A1, A2, A5")


def gap(stage, *msgs):
    return [f"GAP {stage}: {m}" for m in msgs]


class Trace(unittest.TestCase):
    def check(self, cases):
        for name, files, argv, want, code in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                # Arrange
                for rel, text in files.items():
                    path = os.path.join(d, rel)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text)
                args = [a.replace("<dir>", d) for a in argv]
                out = io.StringIO()

                # Act
                with contextlib.redirect_stdout(out):
                    got = trace.main(args)

                # Assert
                self.assertEqual(out.getvalue(), "".join(l.replace("<dir>", d) + "\n" for l in want))
                self.assertEqual(got, code)

    def test_requirements_succeeds(self):
        self.check([
            ("every board row named by a From: line", FILES, REQ, ["GAPS: 0"], 0),
            ("a row named by two requirements", {**FILES, "requirements.md": swap(
                REQUIREMENTS, 'Said: "keep my notes"', 'From: screens/inbox.html (1. Inbox)\nSaid: "keep my notes"')},
             REQ, ["GAPS: 0"], 0),
            ("rows sharing one file, each named by its name",
             {**FILES, "board.md": SHARED_BOARD, "requirements.md": SHARED_REQUIREMENTS}, REQ, ["GAPS: 0"], 0),
        ])

    def test_requirements_fails(self):
        self.check([
            ("a row named by no From: line",
             {**FILES, "requirements.md": swap(REQUIREMENTS, "From: screens/compose.html (2. Compose)\n", "")}, REQ,
             gap("requirements", "board row 2. Compose (`screens/compose.html`) is named by no requirement's From: line")
             + ["GAPS: 1"], 1),
            ("a From: line naming the computer file", {**FILES, "requirements.md": swap(
                REQUIREMENTS, "From: screens/compose.html (2. Compose)",
                "From: screens/compose.html (2. Compose)\nFrom: screens/compose-desktop.html (2. Compose)")}, REQ,
             gap("requirements", "A2: `From: screens/compose-desktop.html (2. Compose)` names no board row")
             + ["GAPS: 1"], 1),
            ("a stem inside a longer stem names no row", {**FILES, "requirements.md": swap(
                REQUIREMENTS, "From: screens/compose.html (2. Compose)",
                "From: screens/compose-menu.html (3. Compose menu)")}, REQ,
             gap("requirements", "board row 2. Compose (`screens/compose.html`) is named by no requirement's From: line")
             + ["GAPS: 1"], 1),
            ("rows sharing one file, one named only by the file", {
                **FILES, "board.md": SHARED_BOARD,
                "requirements.md": swap(SHARED_REQUIREMENTS, "From: screens/compose.html (4. Reply)",
                                        "From: screens/compose.html")}, REQ,
             gap("requirements", "board row 4. Reply (`screens/compose.html`) is named by no requirement's From: line",
                 "A5: `From: screens/compose.html` names no board row") + ["GAPS: 2"], 1),
            ("a board with no screen row",
             {**FILES, "board.md": "# Board: Notes\n\n## What you asked for\n\n## Decisions\ndecide.html\n"}, REQ,
             gap("requirements", "the board has no `### <n>. <name>` row with a `Phone: screens/<stem>.html` line")
             + ["GAPS: 1"], 1),
            ("requirements with no `**A<n>.` line",
             {**FILES, "requirements.md": "# Requirements: Notes\n\n## Not requirements yet\n"}, REQ,
             gap("requirements", "the requirements hold no line that starts with an id",
                 "board row 1. Inbox (`screens/inbox.html`) is named by no requirement's From: line",
                 "board row 2. Compose (`screens/compose.html`) is named by no requirement's From: line",
                 "board row 3. Compose menu (`screens/compose-menu.html`) is named by no requirement's From: line")
             + ["GAPS: 4"], 1),
        ])

    def test_milestones_succeeds(self):
        self.check([
            ("every id placed once, every row reached", FILES, MS, ["GAPS: 0"], 0),
            ("an id with no row waiting under Not in any milestone yet", {**FILES, "milestones.md": swap(
                swap(MILESTONES, "Requirements: A3, A4", "Requirements: A3"),
                "## Not in any milestone yet\n", "## Not in any milestone yet\n- A4: Said: \"keep my notes\" (later)\n")},
             MS, ["GAPS: 0"], 0),
            ("no Frame: lines", {**FILES, "milestones.md": swap(
                MILESTONES, "Frame:\n- open: open Notes' address in your browser (A1)\n", "")}, MS, ["GAPS: 0"], 0),
            ("no Arrows: lines", {**FILES, "milestones.md": swap(
                MILESTONES, "Arrows:\n- adds (2) `Notes program` -> `Your data files`: messages.json\n", "")},
             MS, ["GAPS: 0"], 0),
            ("parts and arrows with no service or number", {**FILES, "milestones.md": swap(swap(swap(swap(
                MILESTONES, "- adds `Store` in `Notes program`:", "- adds `Store`:"),
                "- changes `Routes` in `Notes program`:", "- changes `Routes`:"),
                "- adds `Routes` in `Notes program`:", "- adds `Routes`:"),
                "- adds (2) `Notes program`", "- adds `Notes program`")}, MS, ["GAPS: 0"], 0),
            ("rows sharing one file, each reached",
             {**FILES, "board.md": SHARED_BOARD, "requirements.md": SHARED_REQUIREMENTS,
              "milestones.md": SHARED_MILESTONES}, MS, ["GAPS: 0"], 0),
        ])

    def test_milestones_fails(self):
        self.check([
            ("an id in no milestone", {**FILES, "milestones.md": swap(
                MILESTONES, "Requirements: A3, A4", "Requirements: A3")}, MS,
             gap("milestones", "requirement A4 is in no milestone and not under Not in any milestone yet")
             + ["GAPS: 1"], 1),
            ("an id placed twice", {**FILES, "milestones.md": swap(
                MILESTONES, "Requirements: A3, A4", "Requirements: A3, A4, A1")}, MS,
             gap("milestones", "requirement A1 is placed 2 times: Milestone 1, Milestone 2") + ["GAPS: 1"], 1),
            ("an id placed and waiting", {**FILES, "milestones.md": swap(
                MILESTONES, "## Not in any milestone yet\n", "## Not in any milestone yet\n- A4: later\n")}, MS,
             gap("milestones", "requirement A4 is placed 2 times: Milestone 2, Not in any milestone yet")
             + ["GAPS: 1"], 1),
            ("an id that is no requirement", {**FILES, "milestones.md": swap(
                MILESTONES, "Requirements: A3, A4", "Requirements: A3, A4, A9")}, MS,
             gap("milestones", "A9 is in Milestone 2 but is not a requirement id") + ["GAPS: 1"], 1),
            ("a row whose only requirement waits", {**FILES, "milestones.md": swap(
                swap(MILESTONES, "Requirements: A3, A4", "Requirements: A4"),
                "## Not in any milestone yet\n", "## Not in any milestone yet\n- A3: later\n")}, MS,
             gap("milestones", "board row 3. Compose menu (`screens/compose-menu.html`) is reached by no requirement "
                 "placed in a milestone") + ["GAPS: 1"], 1),
            ("a row whose requirement waits, named by a flow", {**FILES, "milestones.md": swap(swap(swap(
                MILESTONES, "Requirements: A3, A4", "Requirements: A4"),
                "## Not in any milestone yet\n", "## Not in any milestone yet\n- A3: later\n"),
                "find it again.", "find it again from the Compose menu.")}, MS,
             gap("milestones", "board row 3. Compose menu (`screens/compose-menu.html`) is reached by no requirement "
                 "placed in a milestone") + ["GAPS: 1"], 1),
            ("milestones numbered out of order", {**FILES, "milestones.md": swap(
                MILESTONES, "## Milestone 2:", "## Milestone 3:")}, MS,
             gap("milestones", "milestones are numbered [1, 3], not 1 to 2 in order") + ["GAPS: 1"], 1),
            ("no milestone section", {**FILES, "milestones.md": "# Milestones: Notes\n\n## Not in any milestone yet\n"},
             MS, gap("milestones", "the milestones file has no `## Milestone N: <name>` section") + ["GAPS: 1"], 1),
            ("a milestone with no flows or parts", {**FILES, "milestones.md": swap(MILESTONES, (
                "Flows:\n- `draft-and-reopen`: save a draft, close Notes, and find it again.\nParts:\n"
                "- adds `Store` in `Notes program`: keeps messages on disk\n"
                "- changes `Routes` in `Notes program`: reads and writes the store\n"), "")}, MS,
             gap("milestones", "Milestone 2 has no `Flows:` lines: name each flow it makes work",
                 "Milestone 2 has no `Parts:` lines: name each part it adds or changes") + ["GAPS: 2"], 1),
            ("lines not in their forms", {**FILES, "milestones.md": swap(swap(swap(
                MILESTONES, "- `send-and-read`: write", "- send-and-read: write"),
                "- adds `Pages` in `Web app`:", "- `Pages`:"),
                "- adds (1) `Web app` -> `Notes program`:", "- `Web app` to `Notes program`:")}, MS,
             gap("milestones", "Milestone 1: flow line not in the form - `name`: <sentence>: "
                               "- send-and-read: write a message, send it, and see it in the Inbox.",
                 "Milestone 1: part line not in the form - adds `part`: <what> (or changes): "
                 "- `Pages`: the Inbox and Compose",
                 "Milestone 1: arrow line not in the form - adds `a` -> `b`: <what crosses>: "
                 "- `Web app` to `Notes program`: requests and replies") + ["GAPS: 3"], 1),
            ("a flow named in two milestones", {**FILES, "milestones.md": swap(
                MILESTONES, "- `draft-and-reopen`:", "- `send-and-read`:")}, MS,
             gap("milestones", "flow `send-and-read` is named in Milestone 1 and Milestone 2") + ["GAPS: 1"], 1),
            ("a part added twice", {**FILES, "milestones.md": swap(
                MILESTONES, "- changes `Routes` in `Notes program`:", "- adds `Routes` in `Notes program`:")}, MS,
             gap("milestones", "part `Routes` in `Notes program` is added in Milestone 1 and again in Milestone 2")
             + ["GAPS: 1"], 1),
            ("a part changed before it is added", {**FILES, "milestones.md": swap(
                MILESTONES, "- adds `Routes` in `Notes program`: send and list",
                "- adds `Routes` in `Notes program`: send and list\n- changes `Store` in `Notes program`: early")}, MS,
             gap("milestones", "Milestone 1 changes `Store` in `Notes program`, which no milestone up to it adds")
             + ["GAPS: 1"], 1),
            ("a part changed in another service", {**FILES, "milestones.md": swap(
                MILESTONES, "- changes `Routes` in `Notes program`:", "- changes `Routes` in `Web app`:")}, MS,
             gap("milestones", "Milestone 2 changes `Routes` in `Web app`, which no milestone up to it adds")
             + ["GAPS: 1"], 1),
        ])

    def test_scenarios_succeeds(self):
        self.check([
            ("every id of milestone 1 named by a scenario", FILES, scenarios(1), ["GAPS: 0"], 0),
            ("an id listed as shown by the whole milestone", FILES, scenarios(2), ["GAPS: 0"], 0),
            ("one story file given", FILES, scenarios(1, "<dir>/stories/02-send-a-message.md"), ["GAPS: 0"], 0),
        ])

    def test_scenarios_fails(self):
        self.check([
            ("an id named by no scenario", {**FILES, "stories/02-send-a-message.md": swap(STORY_2, "(A1, A2)", "(A1)")},
             scenarios(1),
             gap("scenarios", "requirement A2 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 1"], 1),
            ("an id named only inside a longer id", {**FILES, "stories/02-send-a-message.md": swap(
                STORY_2, "(A1, A2)", "(A1, A21)")}, scenarios(1),
             gap("scenarios", "requirement A2 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 1"], 1),
            ("a whole-milestone line with no reason", {**FILES, "stories/whole.md": swap(
                WHOLE, "- A4: a constraint on every milestone's data, no one action shows it", "- A4:\n- A4")},
             scenarios(2),
             gap("scenarios", "requirement A4 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 1"], 1),
            ("a whole-milestone list under another heading", {**FILES, "stories/whole.md": swap(
                WHOLE, "## Shown by the whole milestone", "## Notes")}, scenarios(2),
             gap("scenarios", "requirement A4 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 1"], 1),
            ("a story with no number", {**without(FILES, "stories/03-save-a-draft.md"),
                                        "stories/save-a-draft.md": STORY_3}, scenarios(2),
             gap("scenarios", "story <dir>/stories/save-a-draft.md has no number at the start of its file name "
                              "(`03-<action>.md`), so its scenarios can't be traced",
                 "requirement A3 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 2"], 1),
            ("two stories sharing a number", {**FILES, "stories/01-other.md": STORY_3}, scenarios(1),
             gap("scenarios", "stories <dir>/stories/01-other.md and <dir>/stories/01-read-the-inbox.md share the "
                              "number 01") + ["GAPS: 1"], 1),
            ("a milestone the file lacks", FILES, scenarios(3),
             gap("scenarios", "the milestones file has no Milestone 3") + ["GAPS: 1"], 1),
            ("stories with no numbered scenario", {**without(without(without(
                FILES, "stories/01-read-the-inbox.md"), "stories/02-send-a-message.md"), "stories/03-save-a-draft.md")},
             scenarios(1),
             gap("scenarios", "the stories hold no numbered scenario",
                 "requirement A1 is named by no scenario nor by the `## Shown by the whole milestone` list",
                 "requirement A2 is named by no scenario nor by the `## Shown by the whole milestone` list")
             + ["GAPS: 3"], 1),
        ])

    def test_main_with_missing_arguments_fails(self):
        self.check([
            ("milestones with no requirements or milestones", FILES, ["milestones", "--design", "<dir>/board.md"],
             ["ERROR: milestones needs --requirements, --milestones", trace.__doc__], 2),
            ("scenarios with no milestone", FILES, scenarios(1)[:-2],
             ["ERROR: scenarios needs --milestone", trace.__doc__], 2),
        ])

    def test_main_with_unreadable_input_fails(self):
        self.check([
            ("a board that isn't there", FILES, [a.replace("board.md", "nope.md") for a in REQ],
             ["ERROR: cannot read <dir>/nope.md: [Errno 2] No such file or directory: '<dir>/nope.md'"], 2),
            ("a stories folder that isn't there", FILES, scenarios(1, "<dir>/nope"),
             ["ERROR: cannot read <dir>/nope: no such file or folder"], 2),
        ])


if __name__ == "__main__":
    unittest.main()
