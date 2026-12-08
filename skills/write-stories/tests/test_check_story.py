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
NEWEST = "Then the newest is first (A1)"
# a second milestone holding a sixth requirement, and its story
A6 = ("## Where it's kept", "## Where it's found\n\n**A6. Each item says who found it.**\nFrom: screens/item.html "
                            "(3. One item)\n\n## Where it's kept")
M2 = ("## Not in any milestone yet", "## Milestone 2: Who found it\nAfter it, the office can: see who found an item.\n"
                                    "Requirements: A6\nFlows:\n- `who-found-it`: One item says who found it.\nParts:\n"
                                    "- changes `The board`: who found it\n\n## Not in any milestone yet")
M1_IDS = ("Requirements: A1, A2, A3, A4, A5", "Requirements: A1, A2, A3, A4, A5")
STORY_4 = ("stories/04-see-who-found-it.md", "# See who found it\n\nShows: One item says who found it.\nDesign: "
           "screens/item.html (3. One item)\n\n## Journey\nGiven an item is in the box\nWhen someone opens it\nThen it "
           "says who found it\n\n## Scenarios\n1. Given an item is in the box, When someone opens it, Then it says who "
           "found it (A6)\n\n## Changelog\n")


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


P1_SCENARIO = ("kept on the office's server (A1, A5)", "kept on the office's server (A1, A5)\n4. Given the board can't reach the office's server, When someone adds an item, "
                                    "Then it isn't added and the board says so, so they can add it again "
                                    "(accepted P1, December 9th, 2026)")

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
    ("sections out of order", [(S2, "## Scenarios\n1. Given items are waiting in the box, When anyone opens the board, "
                                    "Then In the box shows each item with what it is and how many days it has waited "
                                    "(A1, A2)\n2. Given several items are waiting, When anyone opens the board, Then the "
                                    "newest is first (A1)\n\n## Changelog\n",
                               "## Changelog\n\n## Scenarios\n1. Given items are waiting in the box, When anyone opens "
                               "the board, Then In the box shows each item with what it is and how many days it has "
                               "waited (A1, A2)\n2. Given several items are waiting, When anyone opens the board, Then "
                               "the newest is first (A1)\n")], 1,
     ["form: 02-see-whats-in-the-box.md: the sections are ['Journey', 'Changelog', 'Scenarios']"]),
    ("a Journey with no When", [(S2, "When someone opens the board on their phone\n", "")], 1,
     ["form: 02-see-whats-in-the-box.md: the Journey isn't"]),
    ("a scenario with no trace", [(S2, NEWEST, "Then the newest is first")], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: not a scenario"]),
    ("a scenario not Given … When … Then …", [(S2, "2. Given several items are waiting, When anyone opens the board, "
                                                   "Then the newest is first", "2. The newest is first")], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: scenario 2 isn't Given"]),
    ("scenario numbers not rising", [(S2, "2. Given several", "1. Given several")], 1,
     ["form: 02-see-whats-in-the-box.md: line 13: scenario 1 comes after 1"]),
    ("a scenario number dropped, the rest kept", [(S1, "2. Given someone can't take a photo, When they add what it is "
                                                       "and where they found it, Then the item is added without a photo "
                                                       "(A3)\n", "")], 1, []),
    ("a Changelog line not `- <what changed>`", [(S3, "## Changelog\n", "## Changelog\nScenario 2 reworded.\n")], 1,
     ["form: 03-mark-an-item-claimed.md: line 16: a Changelog line"]),
    ("a Changelog line, right", [(S3, "## Changelog\n", "## Changelog\n- December 9th, 2026: scenario 2 says the item "
                                                         "leaves In the box\n")], 1, []),
    # ids
    ("an id that is no requirement", [(S2, NEWEST, "Then the newest is first (A9)")], 1,
     ["ids: 02-see-whats-in-the-box.md scenario 2: A9 is no requirement"]),
    ("an id of another milestone", [(REQ,) + A6, (MS,) + M2, (S2, NEWEST, "Then the newest is first (A1, A6)")], 1,
     ["ids: 02-see-whats-in-the-box.md scenario 2: A6 isn't one of Milestone 1's requirements"]),
    ("an earlier milestone's stories beside this one's", [(REQ,) + A6, (MS,) + M2, ("write",) + STORY_4], 2, []),
    ("a later milestone's story beside this one's: its ids aren't this milestone's",
     [(REQ,) + A6, (MS,) + M2, ("write",) + STORY_4], 1,
     ["ids: 04-see-who-found-it.md scenario 1: A6 isn't one of Milestone 1's requirements"]),
    ("a trace not `(A<n>, A<n>)`", [(S2, NEWEST, "Then the newest is first (A1 and A2)")], 1,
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
    ("a number no requirement or screen gives", [(S2, NEWEST, "Then the newest is first, up to 30 items (A1)")], 1,
     ["number: 02-see-whats-in-the-box.md: 30"]),
    ("a number a screen gives, right", [(S2, NEWEST, "Then the newest is first, one 3 days old after one 1 day old (A1)")],
     1, []),
    # marks
    ("a ` *` mark on an id", [(S2, NEWEST, "Then the newest is first (A1 *)")], 1,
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
    ("a screen's words quoted, right", [(S1, "When they add what it is, where they found it and a photo,",
                                         'When they add what it is, where they found it and a photo and choose '
                                         '"Add to the board",')], 1, []),
    ("a Ruled out term", [(S3, "Then the board keeps it as claimed (A4, A5)",
                           "Then the board keeps it as claimed, with no need to confirm first (A4, A5)")], 1,
     ["term: 03-mark-an-item-claimed.md line 13 uses a Ruled out term: confirm first"]),
    ("a Ruled out term in another case, in the title", [(S3, "# Mark an item claimed", "# Mark an item claimed, Confirm "
                                                                                       "First")], 1,
     ["term: 03-mark-an-item-claimed.md line 1 uses a Ruled out term: confirm first"]),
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
