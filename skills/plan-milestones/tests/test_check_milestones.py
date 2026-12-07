"""Unit test: scripts/check-milestones.py catches each of the contract's form and what-stands checks, one row per rule,
each broken one way; the right folder passes. The folder is the revise case's frozen plan, with the case's design and
requirements beside it. No model; under two seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check-milestones.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")
MS, PLAN, DEC = "plan/data/milestones.md", "plan/data/plan.html", "plan/data/decisions.md"
STANDS, SAID = "design/round-1/stands.md", "design/said.md"
WANT_LINE = ('- A board on our phones of what\'s in the box: "I want a board on our phones that shows what\'s in the '
             'box." (msg 1, office manager)\n')
M1_FLOW = "- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.\n"
UPDATE_ROW = "| update | Milestone 1 | A5 | The items and photos stay on the office server across updates. |\n"

# (row, the change: (old, new) in milestones.md, (file, old, new), or a file left out; the FAIL it must print, its
# kind first; None means it passes)
ROWS = [
    ("right", None, None),
    # form
    ("a first line not `# Milestones: <app>`", ("# Milestones: Found It", "# Plan: Found It"), "form: the first line"),
    ("a heading the form doesn't have", ("## Cross-cutting", "### Notes\n\n## Cross-cutting"),
     "form: a heading the form doesn't have"),
    ("text before The whole app", ("\n## The whole app", "\nA small plan.\n\n## The whole app"),
     "form: text before `## The whole app`"),
    ("a section the form doesn't have", ("## Defaults taken", "## Risks\n\n## Defaults taken"), "form: the sections are"),
    ("milestones numbered 1, 3", ("## Milestone 2:", "## Milestone 3:"), "form: milestones are numbered [1, 3]"),
    ("The whole app with no part line", ("- `Office server`: the small server the office already has; keeps the items "
                                         "and their photos\n", ""), None),
    ("The whole app with no Parts lines at all",
     ("Parts:\n- `The board`: the web page on phones: In the box, Add a found item and One item\n- `Office server`: the "
      "small server the office already has; keeps the items and their photos\n", "Parts:\n"),
     "form: The whole app has no `Parts:` line"),
    ("The whole app with no Arrows block", ("Arrows:\n- `The board` -> `Office server`: items and photos, read and "
                                            "saved\nOutside edges:", "Outside edges:"),
     "form: The whole app has no `Arrows:` block"),
    ("a whole-app part line not in its form", ("- `The board`: the web page", "- The board: the web page"),
     "form: The whole app: `Parts:` line not in its form"),
    ("a milestone not opening `After it, <who> can:`", ("After it, the office can: open one item",
                                                        "Next, the office can: open one item"),
     "form: Milestone 2 doesn't open `After it"),
    ("a Requirements line not `A<n>, A<n>`", ("Requirements: A2, A4", "Requirements: A2 and A4"),
     "form: Milestone 2's second line isn't `Requirements:"),
    ("a milestone with no Flows: lines", ("Flows:\n" + M1_FLOW, "Flows:\n"), "form: Milestone 1 has no `Flows:` line"),
    ("a flow line not in its form", ("- `add-and-see`: Add", "- add-and-see: Add"),
     "form: Milestone 1: `Flows:` line not in its form"),
    ("a part line not in its form", ("- adds `The board`: In the box", "- builds `The board`: In the box"),
     "form: Milestone 1: `Parts:` line not in its form"),
    ("an arrow line not in its form", ("- adds `The board` -> `Office server`: items and photos",
                                       "- adds `The board` to `Office server`: items and photos"),
     "form: Milestone 1: `Arrows:` line not in its form"),
    ("a milestone with no Arrows block passes", ("Arrows:\n- changes `The board` -> `Office server`: claims too\n", ""),
     None),
    ("blocks out of order", ("Flows:\n" + M1_FLOW + "Parts:\n- adds `The board`: In the box and Add a found item\n"
                             "- adds `Office server`: keeps the items and their photos\n",
                             "Parts:\n- adds `The board`: In the box and Add a found item\n- adds `Office server`: "
                             "keeps the items and their photos\nFlows:\n" + M1_FLOW),
     "form: Milestone 1's blocks are"),
    ("two Flows: blocks", ("Parts:\n- adds `The board`: In the box",
                           "Flows:\n- `see-the-box`: Open In the box.\nParts:\n- adds `The board`: In the box"),
     "form: Milestone 1 has two `Flows:` blocks"),
    ("a line in a milestone the form doesn't have", ("Requirements: A2, A4\n", "Requirements: A2, A4\nSize: small\n"),
     "form: Milestone 2: a line the form doesn't have"),
    ("Milestone 1 with no Frame", ("Frame:\n- get the board: open its web address, shared in the office's thread, on a "
                                   "phone (A1)\n- update: a new version of the board and the server takes over the next "
                                   "time the board is opened; the items stay (A5)\n", ""),
     "form: Milestone 1 has no `Frame:` line"),
    ("a Frame block in Milestone 2", ("- changes `The board` -> `Office server`: claims too\n",
                                      "- changes `The board` -> `Office server`: claims too\nFrame:\n- open: tap it\n"),
     "form: Milestone 2: a line the form doesn't have: Frame:"),
    ("a Frame line not `- <thing>: <how>`", ("- update: a new version", "- update a new version"),
     "form: Milestone 1: `Frame:` line not in its form"),
    ("a Frame line with no Cross-cutting row", (UPDATE_ROW, ""), "form: Frame's `update` has no Cross-cutting row"),
    ("a Cross-cutting row beyond the Frame's passes", (UPDATE_ROW, UPDATE_ROW + "| first run | Milestone 1 | A3 | An "
                                                       "empty In the box points to Add a found item. |\n"), None),
    ("Cross-cutting with no head", ("| Concern | Owner | Serves | How or why |\n", ""), "form: Cross-cutting doesn't open"),
    ("Cross-cutting with the head that has no Serves", ("| Concern | Owner | Serves | How or why |\n|---|---|---|---|",
                                                        "| Concern | Owner | How or why |\n|---|---|---|"),
     "form: Cross-cutting doesn't open"),
    ("Cross-cutting with no line under its head", ("|---|---|---|---|\n", ""), "form: Cross-cutting has no `|---|"),
    ("a Cross-cutting row of three cells", ("| update | Milestone 1 | A5 | The items", "| update | Milestone 1 | The items"),
     "form: Cross-cutting: a row not"),
    # serves
    ("a Frame line naming no requirement it serves", ("the items stay (A5)", "the items stay"),
     "serves: Frame line `update` names no requirement"),
    ("a Frame line serving an id placed in no milestone", ("the items stay (A5)", "the items stay (A5, A9)"),
     "serves: Frame line `update` serves A9, placed in no milestone"),
    ("a Cross-cutting row with an empty Serves cell", ("| update | Milestone 1 | A5 |", "| update | Milestone 1 | - |"),
     "serves: Cross-cutting row `update` names no requirement"),
    ("a Cross-cutting row serving an id left out", [("Requirements: A1, A3, A5", "Requirements: A1, A3"),
                                                    ("the items stay (A5)", "the items stay (A1)"),
                                                    ("## Not in any milestone yet\n", "## Not in any milestone yet\n- A5: "
                                                     "Said: \"On a small server the office already has\" (decision "
                                                     "page, December 7th, 2026, owner, Q1 picked)\n")],
     "serves: Cross-cutting row `update` serves A5, placed in no milestone"),
    ("a default with no reason", ("## Defaults taken\n", "## Defaults taken\n- Nobody gave an order.\n"),
     "form: Defaults taken: a line not"),
    # not yet
    ("an id left out, quoting its own Said:, right", [("Requirements: A1, A3, A5", "Requirements: A1, A3"),
                                                      ("the items stay (A5)", "the items stay (A1)"),
                                                      ("| update | Milestone 1 | A5 |", "| update | Milestone 1 | A1 |"),
                                                      ("## Not in any milestone yet\n", "## Not in any milestone yet\n- A5: "
                                                       "Said: \"On a small server the office already has\" (decision "
                                                       "page, December 7th, 2026, owner, Q1 picked)\n")], None),
    ("`- none` under Not in any milestone yet", ("## Not in any milestone yet\n", "## Not in any milestone yet\n- none\n"),
     "not yet: a line not"),
    ("an id left out, quoting words its Said: lines don't hold",
     ("## Not in any milestone yet\n", "## Not in any milestone yet\n- A5: Said: \"On a server somewhere\" (decision page, "
      "December 7th, 2026, owner, Q1 picked)\n"), "not yet: A5's quote isn't one of its own Said: lines"),
    ("an id left out, its quote with another where",
     ("## Not in any milestone yet\n", "## Not in any milestone yet\n- A5: Said: \"On a small server the office already "
      "has\" (msg 1, office manager)\n"), "not yet: A5's quote isn't one of its own Said: lines"),
    ("an id left out that is no requirement",
     ("## Not in any milestone yet\n", "## Not in any milestone yet\n- A9: Said: \"later\" (msg 4, office manager)\n"),
     "not yet: A9 is no requirement"),
    ("the requirements missing", "requirements/data/requirements.md", "not yet: no "),
    # stands
    ("stands.md missing", STANDS, "stands: no stands.md in"),
    ("stands.md not in its form", (STANDS, "  Terms: confirm first\n", ""), "stands: stands.md: Ruled out"),
    ("the design's said.md missing", SAID, "stands: no said.md beside round-1/"),
    # quote
    ("a quote of a line stands.md lists under Replaced",
     ("## Defaults taken\n", "## Defaults taken\n- Claiming comes second: \"take it off the board\" (msg 3, front desk) "
      "needs an item first.\n"), "quote: \"take it off the board\" rests on words stands.md lists under ## Replaced"),
    ("a quote holding the words Replaced on a line that is also a Want, with no where",
     ("## Defaults taken\n", "## Defaults taken\n- Claiming comes second: \"When the owner picks it up, take it off the "
      "board.\" needs an item first.\n"), "quote: \"When the owner picks it up, take it off the board.\" rests on words"),
    ("a quote of a Wants line, right", ("## Defaults taken\n", "## Defaults taken\n- Claiming comes second: \"When the "
                                        "owner picks it up\" (msg 3, front desk) needs an item first.\n"), None),
    ("a quote of a line stands.md lists under Ruled out",
     ("## Defaults taken\n", "## Defaults taken\n- Paper first: \"Taking an item off the board\" was rejected.\n"),
     "quote: \"Taking an item off the board\" quotes a line stands.md lists under ## Ruled out"),
    ("a quote of a line in no section of stands.md", [(STANDS, WANT_LINE, ""),
                                                      ("## Defaults taken\n", "## Defaults taken\n- Phones first: \"I "
                                                       "want a board on our phones\" (msg 1, office manager).\n")],
     "quote: \"I want a board on our phones\" quotes a line that isn't under stands.md's ## Wants"),
    ("a quoted name on no said.md line, right", ("tap Mark claimed when", "tap \"Mark claimed\" when"), None),
    # term
    ("a Ruled out term in milestones.md", ("tap Mark claimed when its owner picks it up.\n",
                                           "tap Mark claimed when its owner picks it up; no need to confirm first.\n"),
     "term: milestones.md line"),
    ("a Ruled out term whatever its case", ("tap Mark claimed when its owner picks it up.\n",
                                            "tap Mark claimed when its owner picks it up; no Confirm First.\n"),
     "term: milestones.md line"),
    ("a term inside a longer word is no term, right", ("tap Mark claimed when its owner picks it up.\n",
                                                       "tap Mark claimed when its owner picks it up; reconfirm firstly.\n"),
     None),
    ("a Ruled out term in plan.html's text only", (PLAN, "<h1>", "<h1>Confirm first: "),
     "term: plan.html's text uses a Ruled out term"),
    ("a Ruled out term in the picture's labels only", (PLAN, '"what": "items and photos, read and saved"',
                                                       '"what": "items and photos, confirm first"'),
     "term: plan.html's text uses a Ruled out term"),
    ("plan.html missing", PLAN, "term: no data/plan.html"),
    # decisions
    ("a proposal in decisions.md", (DEC, "## Proposals\n", "## Proposals\n\n### P1\nProposal: Items can be printed.\n"
                                    "Why: For the noticeboard.\nPick: accept\nStatus: open\n"),
     "decisions: decisions.md holds proposal P1"),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestCheckMilestones(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                shutil.copytree(CASE, d, dirs_exist_ok=True)
                changes = change if isinstance(change, list) else [change] if isinstance(change, tuple) else []
                for c in changes:
                    path, old, new = c if len(c) == 3 else (MS,) + c
                    text = read(os.path.join(d, path))
                    self.assertIn(old, text, name)
                    with open(os.path.join(d, path), "w", encoding="utf-8") as f:
                        f.write(text.replace(old, new, 1))
                if isinstance(change, str):
                    os.remove(os.path.join(d, change))
                p = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "plan"), os.path.join(d, "design", "round-1"),
                                    os.path.join(d, "requirements")], capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(fails)}"), p.stdout + p.stderr)
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                    self.assertEqual(p.returncode, 0)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertIn(want, fails[0], p.stdout)
                    self.assertEqual(p.returncode, 1)

    def test_usage(self):
        p = subprocess.run([sys.executable, SCRIPT, "a", "b"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
