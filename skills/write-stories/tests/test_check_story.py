"""Unit test: scripts/check-story.py catches each of the contract's checks, one row per rule, each broken one way; the
right folder passes. The folder is the revise case's frozen stories, with the case's plan, requirements and design
beside it. No model; about two seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check-story.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")
S1, S2, S3 = "stories/01-add-a-found-item.md", "stories/02-see-whats-in-the-box.md", "stories/03-mark-an-item-claimed.md"
DEC, MS, REQ = "stories/decisions.md", "plan/data/milestones.md", "requirements/data/requirements.md"
STANDS, SAID = "design/round-1/stands.md", "design/said.md"
WHEN_2 = "When anyone opens the board,"
SC_2 = ('Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago, ' + WHEN_2 +
        ' Then "Grey wool scarf" is listed above "Blue umbrella"')
SC_1 = ('1. Given the box holds "Blue umbrella" for 3 days and "Car keys on a red ring" for 1 day, ' + WHEN_2 +
        ' Then In the box shows "Blue umbrella" with 3 days and "Car keys on a red ring" with 1 day (A1, A2)')
SC_1_2 = ('Given someone found "Car keys on a red ring" in "Meeting room B" and can\'t take a photo, When they add what '
          'it is and where they found it, Then "Car keys on a red ring" is added without a photo')
NEWEST = 'Then "Grey wool scarf" is listed above "Blue umbrella" (A1)'
UNTRACED = 'Then "Grey wool scarf" is listed above "Blue umbrella"'
WHOLE = "stories/whole.md"
WH = "- A6: who the board is for is a goal, no one does anything"
WHOLE_OK = "# Whole milestone\n\n## Shown by the whole milestone\n" + WH + "\n"
# a second milestone holding a seventh requirement, and its story
A7 = ("## Where it's kept", "## Where it's found\n\n**A7. Each item says who found it.**\nFrom: screens/item.html "
                            "(3. One item)\n\n## Where it's kept")
M2 = ("## Not in any milestone yet", "## Milestone 2: Who found it\nAfter it, the office can: see who found an item.\n"
                                    "Requirements: A7\nFlows:\n- `who-found-it`: One item says who found it.\nParts:\n"
                                    "- changes `The board`: who found it\n\n## Not in any milestone yet")
# a second milestone that builds a control the first doesn't: its plan lines name Print label (and a part, Label printer)
M2_PRINT = ("## Not in any milestone yet", "## Milestone 2: Print a label\nAfter it, the office can: print an item's "
            "label.\nRequirements: A7\nFlows:\n- `print-a-label`: Tap Print label on One item.\nParts:\n- adds `Label "
            "printer`: Print label on One item\nArrows:\n- changes `The board` -> `Office server`: nothing\n\n## Not in "
            "any milestone yet")
M2_ARROW = ("## Not in any milestone yet", "## Milestone 2: Print a label\nAfter it, the office can: print an item's "
            "label.\nRequirements: A7\nFlows:\n- `print-a-label`: Tap it on One item.\nParts:\n- changes `The board`: "
            "its one item\nArrows:\n- changes `The board` -> `Office server`: Print label's text\n\n## Not in any "
            "milestone yet")
CLAIMED = "Then the board keeps it as claimed (A4, A5)"
WITH_PRINT = "Then the board keeps it as claimed and shows Print label (A4, A5)"
M1_PRINT = ("picks it up.", "picks it up, then Print label.")
STORY_4_PRINT = ("stories/04-print-a-label.md", "# Print a label\n\nShows: One item prints its label.\nDesign: "
                 "screens/item.html (3. One item)\n\n## Journey\nGiven \"Blue umbrella\" is in the box\nWhen someone taps "
                 "Print label\nThen its label prints\n\n## Scenarios\n1. Given \"Blue umbrella\" is in the box, When "
                 "someone taps Print label, Then its label prints (A7)\n\n## Changelog\n")
STORY_4 = ("stories/04-see-who-found-it.md", "# See who found it\n\nShows: One item says who found it.\nDesign: "
           "screens/item.html (3. One item)\n\n## Journey\nGiven \"Blue umbrella\" is in the box\nWhen someone opens it\n"
           "Then it says who found it\n\n## Scenarios\n1. Given \"Blue umbrella\" is in the box, When someone opens it, "
           "Then it says who found it (A7)\n\n## Changelog\n")


def accept(d, date):
    """decisions.md with P1 accepted on date, as decisions.py apply writes it."""
    spec = importlib.util.spec_from_file_location(
        "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
    dec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dec)
    path = os.path.join(d, DEC)
    parsed = dec.parse(read(path))
    dec.apply(parsed, "P1: accept", date)
    with open(path, "w", encoding="utf-8") as f:
        f.write(dec.render(parsed))


P1_SCENARIO = ("kept on the office's server (A1, A5)",
               "kept on the office's server (A1, A5)\n4. Given the board can't reach the office's server as someone "
               "adds \"Blue umbrella\", When they choose \"Add to the board\", Then it isn't added and the board says "
               "so, so they can add it again (accepted P1, December 9th, 2026)")

# (row, the changes: (file, old, new), ("rename", from, to), ("remove", file), ("write", file, text) or ("accept",
# date); the milestone checked; the FAILs it must print, each by its start; [] means it passes)
ROWS = [
    ("right", [], 1, []),
    # form
    ("a file name of one digit", [("rename", S1, "stories/1-add-a-found-item.md")], 1,
     ["form: 1-add-a-found-item.md: not `<NN>-<action>.md`"]),
    ("a file name with capitals", [("rename", S1, "stories/01-Add-a-found-item.md")], 1,
     ["form: 01-Add-a-found-item.md: not `<NN>-<action>.md`"]),
    ("two stories with one number", [("rename", S3, "stories/02-mark-an-item-claimed.md")], 1,
     ["form: 02-see-whats-in-the-box.md and 02-mark-an-item-claimed.md share the number 02"]),
    ("no story", [("remove", S1), ("remove", S2), ("remove", S3)], 1, ["form: no story"]),
    ("a first line not `# <the action>`", [(S1, "# Add a found item", "Add a found item")], 1,
     ["form: 01-add-a-found-item.md: the first line isn't"]),
    ("no Shows: line", [(S1, "Shows: Whoever finds", "Summary: Whoever finds")], 1,
     ["form: 01-add-a-found-item.md: line 3: a line the form doesn't have before",
      "form: 01-add-a-found-item.md: no `Shows: <the happy path>` line"]),
    ("Shows: left out", [(S1, "Shows: Whoever finds something adds what it is, where they found it and a photo, and the "
                              "board shows it.\n", "")], 1,
     ["form: 01-add-a-found-item.md: no `Shows: <the happy path>` line"]),
    ("a Design: line not in its form", [(S1, "Design: screens/report.html (2. Add a found item)",
                                         "Design: screens/report.html")], 1,
     ["form: 01-add-a-found-item.md: line 4: `Design:` not"]),
    ("no Design: line", [(S1, "Design: screens/report.html (2. Add a found item)\n", "")], 1,
     ["form: 01-add-a-found-item.md: no `Design:"]),
    ("a heading the form doesn't have", [(S2, "## Changelog", "## Notes\n\n## Changelog")], 1,
     ["form: 02-see-whats-in-the-box.md: line 15: a heading the form doesn't have"]),
    ("sections out of order", [(S2, "## Scenarios\n" + SC_1 + "\n2. " + SC_2 + " (A1)\n\n## Changelog\n",
                               "## Changelog\n\n## Scenarios\n" + SC_1 + "\n2. " + SC_2 + " (A1)\n")], 1,
     ["form: 02-see-whats-in-the-box.md: the sections are ['Journey', 'Changelog', 'Scenarios']"]),
    ("a Journey with no When", [(S2, "When someone opens the board on their phone\n", "")], 1,
     ["form: 02-see-whats-in-the-box.md: the Journey isn't"]),
    ("a scenario with no trace", [(S2, NEWEST, UNTRACED)], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: not a scenario"]),
    ("a scenario not Given … When … Then …", [(S2, "2. " + SC_2, "2. The scarf is listed first")], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: scenario 2 isn't Given"]),
    ("scenario numbers not rising", [(S2, '2. Given "Grey wool scarf"', '1. Given "Grey wool scarf"')], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: scenario 1 comes after 1"]),
    ("a scenario number dropped, the rest kept", [(S1, "2. " + SC_1_2 + " (A3)\n", "")], 1, []),
    ("a Changelog line not `- <what changed>`", [(S3, "## Changelog\n", "## Changelog\nScenario 2 reworded.\n")], 1,
     ["form: 03-mark-an-item-claimed.md: line 16: a Changelog line"]),
    ("a Changelog line, right", [(S3, "## Changelog\n", "## Changelog\n- December 9th, 2026: scenario 2 says the item "
                                                         "leaves In the box\n")], 1, []),
    # ids
    ("an id that is no requirement", [(S2, NEWEST, UNTRACED + " (A9)")], 1,
     ["ids: 02-see-whats-in-the-box.md scenario 2: A9 is no requirement"]),
    ("an id of another milestone", [(REQ,) + A7, (MS,) + M2, (S2, NEWEST, UNTRACED + " (A1, A7)")], 1,
     ["ids: 02-see-whats-in-the-box.md scenario 2: A7 isn't one of Milestone 1's requirements"]),
    ("an earlier milestone's stories beside this one's", [(REQ,) + A7, (MS,) + M2, ("write",) + STORY_4], 2, []),
    ("a later milestone's story beside this one's: its ids aren't this milestone's",
     [(REQ,) + A7, (MS,) + M2, ("write",) + STORY_4], 1,
     ["ids: 04-see-who-found-it.md scenario 1: A7 isn't one of Milestone 1's requirements"]),
    ("a trace not `(A<n>, A<n>)`", [(S2, NEWEST, UNTRACED + " (A1 and A2)")], 1,
     ["ids: 02-see-whats-in-the-box.md scenario 2: `(A1 and A2)` isn't"]),
    ("a proposal still open, traced as accepted", [(S1,) + P1_SCENARIO], 1,
     ["ids: 01-add-a-found-item.md scenario 4: P1 isn't a proposal the owner accepted on December 9th, 2026"]),
    ("an accepted proposal, traced with its date, right", [("accept", "December 9th, 2026"), (S1,) + P1_SCENARIO], 1,
     []),
    ("an accepted proposal traced with another date", [("accept", "2026-12-09"), (S1,) + P1_SCENARIO], 1,
     ["ids: 01-add-a-found-item.md scenario 4: P1 isn't a proposal the owner accepted on December 9th, 2026"]),
    ("no milestone N in the plan", [], 3, ["ids: milestones.md has no Milestone 3"]),
    # design
    ("Design: naming another row's number", [(S1, "(2. Add a found item)", "(1. Add a found item)")], 1,
     ["design: 01-add-a-found-item.md"]),
    ("Design: naming the computer's file", [(S1, "screens/report.html", "screens/report-desktop.html")], 1,
     ["design: 01-add-a-found-item.md"]),
    ("Design: naming the row by another name", [(S1, "(2. Add a found item)", "(2. Add an item)")], 1,
     ["design: 01-add-a-found-item.md"]),
    # number
    ("a number no requirement or screen gives", [(S2, NEWEST, UNTRACED + ", up to 30 items (A1)")], 1,
     ["number: 02-see-whats-in-the-box.md: 30"]),
    ("a number a screen gives, right", [(S2, NEWEST, UNTRACED + ", 3 days after 1 day (A1)")], 1, []),
    # marks
    ("a ` *` mark on an id", [(S2, NEWEST, UNTRACED + " (A1 *)")], 1,
     ["marks: 02-see-whats-in-the-box.md line 13: a ` *` mark"]),
    ("a ` *` mark on a scenario", [(S2, NEWEST, NEWEST + " *")], 1,
     ["marks: 02-see-whats-in-the-box.md line 13: a ` *` mark"]),
    ("Defaults taken", [(S2, "## Changelog", "Defaults taken: newest first, as nobody said\n\n## Changelog")], 1,
     ["marks: 02-see-whats-in-the-box.md line 15: `Defaults taken`"]),
    # what stands
    ("stands.md missing", [("remove", STANDS)], 1, ["stands: no stands.md"]),
    ("said.md missing", [("remove", SAID)], 1, ["stands: no said.md beside round-1/"]),
    ("a quote of words a later line replaced", [(S3, "Then the board keeps it as claimed (A4, A5)",
                                                 'Then the board keeps it as claimed, not "take it off the board" (A4, A5)')],
     1, ["quote: 03-mark-an-item-claimed.md: \"take it off the board\" rests on words"]),
    ("a quote of a Ruled out line, holding its term", [(S3, "Then the board keeps it as claimed (A4, A5)",
                                                        'Then the board keeps it as claimed, though "Taking an item off '
                                                        'the board asks you to confirm first." (A4, A5)')], 1,
     ["quote: 03-mark-an-item-claimed.md: \"Taking an item off the board asks you to confirm first.\" quotes a line",
      "term: 03-mark-an-item-claimed.md line 13 uses a Ruled out term: confirm first"]),
    ("a quote of a line in no section of stands.md", [(S3, "Then the board keeps it as claimed (A4, A5)",
                                                       'Then the board keeps it as claimed, "Maybe one day it could text '
                                                       'people" (A4, A5)')], 1,
     ["quote: 03-mark-an-item-claimed.md: \"Maybe one day it could text people\" quotes a line that isn't"]),
    ("a quote of a Wants line, right", [(S3, "Then the board keeps it as claimed (A4, A5)",
                                         "Then the board keeps it as claimed, as \"Call the button 'Mark claimed'.\" "
                                         "says (A4, A5)")], 1, []),
    ("a screen's words quoted, right", [(S1, 'and choose "Add to the board", Then',
                                         'and choose "Add to the board" or "Take a photo", Then')], 1, []),
    ("a Ruled out term", [(S3, "Then the board keeps it as claimed (A4, A5)",
                           "Then the board keeps it as claimed, with no need to confirm first (A4, A5)")], 1,
     ["term: 03-mark-an-item-claimed.md line 13 uses a Ruled out term: confirm first"]),
    ("a Ruled out term in another case, in the title", [(S3, "# Mark an item claimed", "# Mark an item claimed, Confirm "
                                                                                       "First")], 1,
     ["term: 03-mark-an-item-claimed.md line 1 uses a Ruled out term: confirm first"]),
    # action: a When is something someone or something does, never only looking
    ("a When that only looks", [(S2, SC_2, SC_2.replace(WHEN_2, "When anyone looks at what the box holds,"))], 1,
     ["action: 02-see-whats-in-the-box.md scenario 2: the When \"anyone looks at what the box holds\""]),
    ("a When that only sees", [(S2, SC_2, SC_2.replace(WHEN_2, "When anyone sees the board,"))], 1,
     ["action: 02-see-whats-in-the-box.md scenario 2: the When \"anyone sees the board\""]),
    ("a When that does something, then looks, right",
     [(S2, SC_2, SC_2.replace(WHEN_2, "When anyone opens the board and looks at it,"))], 1, []),
    ("a When holding `view` as a noun, right",
     [(S2, SC_2, SC_2.replace(WHEN_2, "When anyone scrolls the scarf out of view,"))], 1, []),
    ("a When holding `to see` as its purpose, right",
     [(S2, SC_2, SC_2.replace(WHEN_2, "When anyone opens the board to see it,"))], 1, []),
    ("the Journey's When only looks", [(S2, "When someone opens the board on their phone\n",
                                       "When someone looks at the board on their phone\n")], 1,
     ["action: 02-see-whats-in-the-box.md the Journey: the When \"someone looks at the board on their phone\""]),
    # layout: a Then that is only where things sit or how they look is folded into a behaviour scenario
    ("a Then that is only where things sit", [(S2, 'Then "Grey wool scarf" is listed above "Blue umbrella"',
                                               'Then "Grey wool scarf" sits at the top of the list and "Blue umbrella" '
                                               'sits below it')], 1,
     ["layout: 02-see-whats-in-the-box.md scenario 2: the Then \"\"Grey wool scarf\" sits at the top"]),
    ("a Then that is only how text wraps", [(S2, 'Then "Grey wool scarf" is listed above "Blue umbrella"',
                                             'Then a name longer than the line wraps onto several lines instead of '
                                             'being cut off')], 1,
     ["layout: 02-see-whats-in-the-box.md scenario 2: the Then \"a name longer"]),
    ("a Then with placement and a behaviour, right",
     [(S2, 'Then "Grey wool scarf" is listed above "Blue umbrella"',
       'Then "Grey wool scarf" is listed first and sits at the top of the list')], 1, []),
    ("the Journey's Then only says where things sit",
     [(S2, "Then In the box shows the three items, each with how long it has waited",
       "Then the three items sit at the left of the screen")], 1,
     ["layout: 02-see-whats-in-the-box.md the Journey: the Then \"the three items sit at the left"]),
    # concrete: a Given carries a number, a quoted text or a name from the design
    ("a Given with nothing concrete", [(S2, 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago',
                                       "Given an item was added today")], 1,
     ["concrete: 02-see-whats-in-the-box.md scenario 2: the Given \"an item was added today\""]),
    ("a Given naming only the app", [(S2, 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago',
                                      "Given Found It is open")], 1,
     ["concrete: 02-see-whats-in-the-box.md scenario 2: the Given \"Found It is open\""]),
    ("a Given with a number, right", [(S2, 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago',
                                      "Given 3 items are waiting")], 1, []),
    ("a Given with a board row's name, right", [(S2, 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 '
                                                    'days ago', "Given the board is open on In the box")], 1, []),
    ("a Given with a name a screen shows, right", [(S2, 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 '
                                                       'days ago', "Given someone added Blue umbrella today")], 1, []),
    ("the Journey's Given with nothing concrete",
     [(S2, 'Given the box holds "Blue umbrella" for 3 days, "Car keys on a red ring" for 1 day and "Grey wool scarf" '
           'from today', "Given things left behind have been added")], 1,
     ["concrete: 02-see-whats-in-the-box.md the Journey: the Given \"things left behind have been added\""]),
    # duplicate: one moment is one scenario
    ("two scenarios with one Given and one When",
     [(S2, "2. " + SC_2 + " (A1)", '2. Given the box holds "Blue umbrella" for 3 days and "Car keys on a red ring" for '
                                   '1 day, ' + WHEN_2 + ' Then "Blue umbrella" is listed above "Car keys on a red '
                                                        'ring" (A1)')], 1,
     ["duplicate: 02-see-whats-in-the-box.md scenario 2 has the Given and the When of 02-see-whats-in-the-box.md "
      "scenario 1"]),
    ("a scenario of another story with that Given and When",
     [(S3, "(A4, A5)\n\n## Changelog", '(A4, A5)\n3. Given the box holds "Blue umbrella" for 3 days and "Car keys on a '
                                      'red ring" for 1 day, ' + WHEN_2 + ' Then it shows the two items (A2, A4)\n\n'
                                                                         '## Changelog')], 1,
     ["duplicate: 03-mark-an-item-claimed.md scenario 3 has the Given and the When of 02-see-whats-in-the-box.md "
      "scenario 1"]),
    # later: a scenario shows only what this milestone builds, whatever a requirement's sentence mentions
    ("a scenario naming a control only a later milestone's lines name",
     [(REQ,) + A7, (MS,) + M2_PRINT, (S3, CLAIMED, WITH_PRINT)], 1,
     ["later: 03-mark-an-item-claimed.md: \"Print label\" in"]),
    ("a Journey naming a control only a later milestone's lines name",
     [(REQ,) + A7, (MS,) + M2_PRINT, (S3, 'Then the board keeps "Blue umbrella" as claimed\n',
                                      'Then the board keeps "Blue umbrella" as claimed and shows Print label\n')], 1,
     ["later: 03-mark-an-item-claimed.md: \"Print label\" in"]),
    ("a scenario naming a part only a later milestone's lines name",
     [(REQ,) + A7, (MS,) + M2_PRINT, (S3, CLAIMED, "Then the board keeps it as claimed, sending nothing to Label "
                                                   "printer (A4, A5)")], 1,
     ["later: 03-mark-an-item-claimed.md: \"Label printer\" in"]),
    ("a control the first milestone's lines name too, right",
     [(REQ,) + A7, (MS,) + M2_PRINT, (MS,) + M1_PRINT, (S3, CLAIMED, WITH_PRINT)], 1, []),
    ("a control only a later milestone's Arrows line names, right",
     [(REQ,) + A7, (MS,) + M2_ARROW, (S3, CLAIMED, WITH_PRINT)], 1, []),
    ("the later milestone's own story naming its control, right",
     [(REQ,) + A7, (MS,) + M2_PRINT, ("write",) + STORY_4_PRINT], 2, []),
    ("a milestone's story naming a control of one still later",
     [(REQ,) + A7, (MS,) + M2_PRINT, ("write",) + STORY_4_PRINT], 1,
     ["ids: 04-print-a-label.md scenario 1: A7 isn't one of Milestone 1's requirements",
      "later: 04-print-a-label.md: \"Print label\" in", "later: 04-print-a-label.md: \"Print label\" in"]),
    # whole: a requirement no behaviour shows, listed with an id and a reason
    ("whole.md, right", [("write", WHOLE, WHOLE_OK)], 1, []),
    ("a whole line with no reason", [("write", WHOLE, WHOLE_OK.replace(WH, "- A6:"))], 1,
     ["whole: whole.md line 4: not `- A<n>: <why>`"]),
    ("a whole line with a one-word reason", [("write", WHOLE, WHOLE_OK.replace(WH, "- A6: goal"))], 1,
     ["whole: whole.md line 4: not `- A<n>: <why>`"]),
    ("a whole line with no id", [("write", WHOLE, WHOLE_OK.replace(WH, "- who it is for is a goal"))], 1,
     ["whole: whole.md line 4: not `- A<n>: <why>`"]),
    ("a whole id that is no requirement", [("write", WHOLE, WHOLE_OK.replace("A6", "A9"))], 1,
     ["whole: whole.md line 4: A9 is no requirement"]),
    ("a whole id of a later milestone", [(REQ,) + A7, (MS,) + M2, ("write", WHOLE, WHOLE_OK.replace("A6", "A7"))], 1,
     ["whole: whole.md line 4: A7 isn't one of Milestone 1's requirements"]),
    ("a whole id listed twice", [("write", WHOLE, WHOLE_OK + WH + "\n")], 1,
     ["whole: whole.md line 5: A6 is listed twice"]),
    ("a whole.md heading the form doesn't have", [("write", WHOLE, WHOLE_OK + "\n## Notes\n")], 1,
     ["whole: whole.md line 6: a heading the form doesn't have"]),
    ("a whole.md without its heading", [("write", WHOLE, "# Whole milestone\n\n" + WH + "\n")], 1,
     ["whole: whole.md has 0 `## Shown by the whole milestone` headings"]),
    ("a whole.md without a title", [("write", WHOLE, "## Shown by the whole milestone\n" + WH + "\n")], 1,
     ["whole: whole.md line 1: the first line isn't `# <title>`"]),
    ("a Ruled out term in a whole reason", [("write", WHOLE, WHOLE_OK.replace("no one does anything",
                                                                             "no need to confirm first"))], 1,
     ["term: whole.md line 4 uses a Ruled out term: confirm first"]),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def change(d, c):
    if c[0] == "rename":
        os.rename(os.path.join(d, c[1]), os.path.join(d, c[2]))
    elif c[0] == "remove":
        os.remove(os.path.join(d, c[1]))
    elif c[0] == "write":
        with open(os.path.join(d, c[1]), "w", encoding="utf-8") as f:
            f.write(c[2])
    elif c[0] == "accept":
        accept(d, c[1])
    else:
        path, old, new = c
        text = read(os.path.join(d, path))
        assert old in text, (path, old)
        with open(os.path.join(d, path), "w", encoding="utf-8") as f:
            f.write(text.replace(old, new, 1))


def run(d, n):
    return subprocess.run([sys.executable, SCRIPT, os.path.join(d, "stories"), os.path.join(d, "plan"), str(n),
                           os.path.join(d, "requirements"), os.path.join(d, "design", "round-1")],
                          capture_output=True, text=True)


class TestCheckStory(unittest.TestCase):
    def test_rules(self):
        for name, changes, n, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                shutil.copytree(CASE, d, dirs_exist_ok=True)
                for c in changes:
                    change(d, c)
                p = run(d, n)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(fails)}"), p.stdout + p.stderr)
                self.assertEqual(len(fails), len(want), p.stdout)
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in fails), f"{w!r} not in {fails}")
                self.assertEqual(p.returncode, 1 if want else 0)

    def test_usage(self):
        p = subprocess.run([sys.executable, SCRIPT, "a", "b", "x", "c", "d"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
