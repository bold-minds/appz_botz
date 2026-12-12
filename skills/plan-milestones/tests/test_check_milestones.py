"""Unit test: scripts/check-milestones.py catches each of the contract's checks, one row per rule, each broken one way;
the right folder passes. The folder is the revise case's frozen plan, with the case's design, requirements and tech
design beside it. Also `--approved`: whether the owner's approval stands for the plan as it is. No model; a few
seconds.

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
SYS, SYS_DEC = "system/data/system.md", "system/data/decisions.md"
WANT_LINE = ('- A board on our phones of what\'s in the box: "I want a board on our phones that shows what\'s in the '
             'box." (msg 1, office manager)\n')
M1_FLOW = "- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.\n"
M1_PARTS = ("Parts:\n- adds `screens` in `Board`: In the box and Add a found item\n"
            "- adds `items client` in `Board`: asks for the list and sends each new item with its photo\n"
            "- adds `routes` in `Items program`: answers the board's list and new items\n"
            "- adds `items` in `Items program`: keeps the items and their photos\n")
ADD_CLIENT = "- adds `items client` in `Board`: asks for the list and sends each new item with its photo\n"
ADD_ITEMS = "- adds `items` in `Items program`: keeps the items and their photos\n"
CHANGE_CLIENT = "- changes `items client` in `Board`: sends a claim\n"
CHANGE_ITEMS = "- changes `items` in `Items program`: keeps which items are claimed\n"
NOT_YET = "## Not in any milestone yet\n"
CROSS = ("## Cross-cutting\n| Concern | Owner | Serves | How or why |\n|---|---|---|---|\n| update | Milestone 1 | A5 | "
         "The items and photos stay on the office server across updates. |\n\n")
OPEN_Q1 = ("Status: answered: Go, with plain HTML, CSS and JavaScript pages\nDecided: December 7th, 2026\n",
           "Status: open\n")
GO = "Go, with plain HTML, CSS and JavaScript pages"
SQLITE = "One SQLite file, with the photos as files beside it"
PLAN_Q1_WHY = "Why: Everyone in the office reads the thread.\n"
A5_LATER = ('- A5: Said: "On a small server the office already has" (decision page, December 7th, 2026, owner, Q1 '
            'picked)')

# (row, the change: (old, new) in milestones.md, (file, old, new), or a file left out; the FAIL it must print, its
# kind first; None means it passes)
ROWS = [
    ("right", None, None),
    # form
    ("a first line not `# Milestones: <app>`", ("# Milestones: Found It", "# Plan: Found It"), "form: the first line"),
    ("a heading the form doesn't have", (NOT_YET, "### Notes\n\n" + NOT_YET), "form: a heading the form doesn't have"),
    ("text before Milestone 1", ("\n## Milestone 1:", "\nA small plan.\n\n## Milestone 1:"),
     "form: text before `## Milestone 1`"),
    ("a section the form doesn't have", ("## Defaults taken", "## Risks\n\n## Defaults taken"), "form: the sections are"),
    ("milestones numbered 1, 3", ("## Milestone 2:", "## Milestone 3:"), "form: milestones are numbered [1, 3]"),
    # the whole app is the tech design's system.md (owner, December 8th, 2026: the plan cuts milestones against it)
    ("a `## The whole app` section left in", ("## Milestone 1:", "## The whole app\nParts:\n- `Board`: the web page\n\n"
                                              "## Milestone 1:"), "form: a `## The whole app` section"),
    ("a milestone not opening `After it, <who> can:`", ("After it, the office can: open one item",
                                                        "Next, the office can: open one item"),
     "form: Milestone 2 doesn't open `After it"),
    ("a Requirements line not `A<n>, A<n>`", ("Requirements: A2, A4", "Requirements: A2 and A4"),
     "form: Milestone 2's second line isn't `Requirements:"),
    ("a milestone with no Flows: lines", ("Flows:\n" + M1_FLOW, "Flows:\n"), "form: Milestone 1 has no `Flows:` line"),
    ("a flow line not in its form", ("- `add-and-see`: Add", "- add-and-see: Add"),
     "form: Milestone 1: `Flows:` line not in its form"),
    ("a part line not in its form", (CHANGE_CLIENT, "- edits `items client` in `Board`: sends a claim\n"),
     "form: Milestone 2: `Parts:` line not in its form"),
    ("a part line without its service", (CHANGE_CLIENT, "- changes `items client`: sends a claim\n"),
     "form: Milestone 2: `Parts:` line not in its form"),
    ("an arrow line not in its form", ("- changes (b) `routes` -> `items`:", "- changes (b) `routes` to `items`:"),
     "form: Milestone 2: `Arrows:` line not in its form"),
    ("an arrow line without its number or letter", ("- changes (b) `routes` -> `items`:",
                                                    "- changes `routes` -> `items`:"),
     "form: Milestone 2: `Arrows:` line not in its form"),
    ("a milestone with no Arrows block passes",
     ("Arrows:\n- changes (1) `Board` -> `Items program`: claims too\n- changes (a) `screens` -> `items client`: "
      "claim(id)\n- changes (b) `routes` -> `items`: Claim(id)\n", ""), None),
    ("blocks out of order", ("Flows:\n" + M1_FLOW + M1_PARTS, M1_PARTS + "Flows:\n" + M1_FLOW),
     "form: Milestone 1's blocks are"),
    ("two Flows: blocks", ("Parts:\n- adds `screens` in `Board`: In the box",
                           "Flows:\n- `see-the-box`: Open In the box.\nParts:\n- adds `screens` in `Board`: In the box"),
     "form: Milestone 1 has two `Flows:` blocks"),
    ("a line in a milestone the form doesn't have", ("Requirements: A2, A4\n", "Requirements: A2, A4\nSize: small\n"),
     "form: Milestone 2: a line the form doesn't have"),
    ("Milestone 1 with no Frame", ("Frame:\n- get the board: open its web address, shared in the office's thread, on a "
                                   "phone (A1)\n- update: a new version of the board and the server takes over the next "
                                   "time the board is opened; the items stay (A5)\n", ""),
     "form: Milestone 1 has no `Frame:` line"),
    ("a Frame block in Milestone 2", ("- changes (b) `routes` -> `items`: Claim(id)\n",
                                      "- changes (b) `routes` -> `items`: Claim(id)\nFrame:\n- open: tap it\n"),
     "form: Milestone 2: a line the form doesn't have: Frame:"),
    ("a Frame line not `- <thing>: <how>`", ("- update: a new version", "- update a new version"),
     "form: Milestone 1: `Frame:` line not in its form"),
    # owner, December 7th, 2026: "remove it": its rows only repeated Frame lines and requirements already placed
    ("a `## Cross-cutting` section, as the form had it", (NOT_YET, CROSS + NOT_YET),
     "form: a `## Cross-cutting` section"),
    ("a `## Cross-cutting` section at the end", ("## Defaults taken\n", CROSS + "## Defaults taken\n"),
     "form: a `## Cross-cutting` section"),
    # system: the tech design there and ready, as design-system's finish.py prints Ready: yes
    ("no system.md", SYS, "system: no "),
    ("the tech design with a question open", (SYS_DEC,) + OPEN_Q1,
     "system: the tech design isn't ready: open in its decisions.md: Q1"),
    ("the tech design failing check-system.py", (SYS, " (default: every phone browser has it, nothing to install)", ""),
     "system: the tech design isn't ready: check-system.py finds"),
    # parts
    ("a part naming a component the tech design lacks", (CHANGE_CLIENT, "- changes `claims` in `Board`: sends a claim\n"),
     "parts: Milestone 2 names `claims` in `Board`: the tech design's `Board` has no component `claims`"),
    ("a component in a service it doesn't sit in", (CHANGE_CLIENT,
                                                    "- changes `items client` in `Items program`: sends a claim\n"),
     "parts: Milestone 2 names `items client` in `Items program`"),
    ("a part in a service the tech design lacks", (CHANGE_CLIENT, "- changes `items client` in `Phone app`: sends a "
                                                                  "claim\n"),
     "parts: Milestone 2 names `items client` in `Phone app`: the tech design has no service `Phone app`"),
    # arrows
    ("an arrow with a letter the tech design lacks", ("- changes (b) `routes` -> `items`:",
                                                      "- changes (c) `routes` -> `items`:"),
     "arrows: Milestone 2 names (c): the tech design has no Level 2 arrow (c)"),
    ("an arrow with a number the tech design lacks", ("- changes (1) `Board` -> `Items program`:",
                                                      "- changes (3) `Board` -> `Items program`:"),
     "arrows: Milestone 2 names (3): the tech design has no Level 1 arrow (3)"),
    ("an arrow whose ends aren't its letter's", ("- changes (a) `screens` -> `items client`:",
                                                 "- changes (a) `items client` -> `screens`:"),
     "arrows: Milestone 2 names (a) `items client` -> `screens`: the tech design's (a) is (a) `screens` -> `items client`"),
    ("an arrow whose ends aren't its number's", ("- changes (1) `Board` -> `Items program`:",
                                                 "- changes (1) `screens` -> `routes`:"),
     "arrows: Milestone 2 names (1) `screens` -> `routes`"),
    # built
    ("a component no milestone adds and nothing lists", (ADD_CLIENT, ""),
     "built: `items client` in `Board` is added by no milestone"),
    ("an arrow no milestone adds and nothing lists",
     ("- adds (2) `Items program` -> `Item files`: each item as it is saved, its photo beside it\n", ""),
     "built: (2) `Items program` -> `Item files` is added by no milestone"),
    ("a component added and listed under Not in any milestone yet",
     (NOT_YET, NOT_YET + "- `items client` in `Board`: later\n"),
     "built: `items client` in `Board` is added in Milestone 1 and listed under Not in any milestone yet"),
    ("an arrow added and listed under Not in any milestone yet",
     (NOT_YET, NOT_YET + "- (b) `routes` -> `items`: later\n"),
     "built: (b) `routes` -> `items` is added in Milestone 1 and listed"),
    ("a component waiting under Not in any milestone yet, added nowhere, right",
     [(ADD_CLIENT, ""), (CHANGE_CLIENT, ""), (NOT_YET, NOT_YET + "- `items client` in `Board`: nothing asks for it yet\n")],
     None),
    ("a not-yet component the tech design lacks", (NOT_YET, NOT_YET + "- `cache` in `Board`: later\n"),
     "parts: Not in any milestone yet names `cache` in `Board`"),
    ("a requirement placed before the milestone adding the component owning it",
     [(ADD_ITEMS, ""), (CHANGE_ITEMS, ADD_ITEMS)],
     "built: A5 sits in Milestone 1, but `items` in `Items program`, which owns it, comes in Milestone 2"),
    ("a requirement placed while the component owning it waits",
     [(ADD_ITEMS, ""), (CHANGE_ITEMS, ""), (NOT_YET, NOT_YET + "- `items` in `Items program`: later\n")],
     "built: A5 sits in Milestone 1, but `items` in `Items program`, which owns it, waits under Not in any milestone yet"),
    # serves
    ("a Frame line naming no requirement it serves", ("the items stay (A5)", "the items stay"),
     "serves: Frame line `update` names no requirement"),
    ("a Frame line serving an id placed in no milestone", ("the items stay (A5)", "the items stay (A5, A9)"),
     "serves: Frame line `update` serves A9, placed in no milestone"),
    ("a Frame line serving an id left out", [("Requirements: A1, A3, A5", "Requirements: A1, A3"),
                                             (NOT_YET, NOT_YET + "- A5: Said: \"On a small server the office already "
                                              "has\" (decision page, December 7th, 2026, owner, Q1 picked)\n")],
     "serves: Frame line `update` serves A5, placed in no milestone"),
    ("a default with no reason", ("## Defaults taken\n", "## Defaults taken\n- Nobody gave an order.\n"),
     "form: Defaults taken: a line not"),
    # not yet
    ("an id left out, quoting its own Said:, right", [("Requirements: A1, A3, A5", "Requirements: A1, A3"),
                                                      ("the items stay (A5)", "the items stay (A1)"),
                                                      (NOT_YET, NOT_YET + "- A5: Said: \"On a small server the office "
                                                       "already has\" (decision page, December 7th, 2026, owner, Q1 "
                                                       "picked)\n")], None),
    ("`- none` under Not in any milestone yet", (NOT_YET, NOT_YET + "- none\n"), "not yet: a line not"),
    ("a component under Not in any milestone yet with no service", (NOT_YET, NOT_YET + "- `items client`: later\n"),
     "not yet: a line not"),
    ("an id left out, quoting words its Said: lines don't hold",
     (NOT_YET, NOT_YET + "- A5: Said: \"On a server somewhere\" (decision page, December 7th, 2026, owner, Q1 "
      "picked)\n"), "not yet: A5's quote isn't one of its own Said: lines"),
    ("an id left out, its quote with another where",
     (NOT_YET, NOT_YET + "- A5: Said: \"On a small server the office already has\" (msg 1, office manager)\n"),
     "not yet: A5's quote isn't one of its own Said: lines"),
    ("an id left out that is no requirement", (NOT_YET, NOT_YET + "- A9: Said: \"later\" (msg 4, office manager)\n"),
     "not yet: A9 is no requirement"),
    ("an id left out, its own Said: and the tech design's answer that settles it, right",
     [("Requirements: A1, A3, A5", "Requirements: A1, A3"), ("the items stay (A5)", "the items stay (A1)"),
      (NOT_YET, NOT_YET + A5_LATER + f"; settled by the tech design's Q2 ({SQLITE})\n")], None),
    # settled (owner, December 8th, 2026): what the tech design's answered question settles is applied, never re-asked
    ("an open question an answered tech-design question settles",
     (DEC, PLAN_Q1_WHY, "Why: The board is a web page (the tech design's Q1).\n"),
     "settled: Q1 is open, but the tech design's Q1 answers it"),
    ("a citation of the tech design's question with another answer",
     (DEC, "Status: open\n", "Status: answered: settled by the tech design's Q1 (Python)\nDecided: December 8th, "
                             "2026\n"), "settled: decisions.md cites the tech design's Q1 (Python)"),
    ("a question answered as the tech design's question settles it, right",
     (DEC, "Status: open\n", f"Status: answered: settled by the tech design's Q1 ({GO})\nDecided: December 8th, "
                             f"2026\n"), None),
    ("the requirements missing", "requirements/data/requirements.md", "not yet: no "),
    # stands
    # check-system.py reads what stands too; its stands FAIL is this one, reported once, under stands:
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
    ("a Ruled out term in the picture's labels only", (PLAN, '"text": "items and photos"',
                                                       '"text": "items and photos, confirm first"'),
     "term: plan.html's text uses a Ruled out term"),
    ("plan.html missing", PLAN, "term: no data/plan.html"),
    # decisions
    ("a proposal in decisions.md", (DEC, "## Proposals\n", "## Proposals\n\n### P1\nProposal: Items can be printed.\n"
                                    "Why: For the noticeboard.\nPick: accept\nStatus: open\n"),
     "decisions: decisions.md holds proposal P1"),
]

APPROVAL = '- (plan page, December 8th, 2026, owner) "Approved: all"\n'
# A5 waits: moved out of Milestone 1, its Frame line serving A1 instead, as the tech design's answered Q2 settles
SETTLED_MOVE = [("Requirements: A1, A3, A5", "Requirements: A1, A3"), ("the items stay (A5)", "the items stay (A1)"),
                (NOT_YET, NOT_YET + A5_LATER + f"; settled by the tech design's Q2 ({SQLITE})\n")]
SETTLED_M1 = f"- settled by the tech design's Q2 ({SQLITE}), M1: A5 waits; the update line serves A1\n"
SETTLED_NOT_YET = f"- settled by the tech design's Q2 ({SQLITE}), Not in any milestone yet: A5 waits there\n"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def apply(d, change):
    changes = change if isinstance(change, list) else [change] if isinstance(change, tuple) else []
    for c in changes:
        path, old, new = c if len(c) == 3 else (MS,) + c
        if old is None:  # a file the change writes whole
            write(os.path.join(d, path), new)
            continue
        text = read(os.path.join(d, path))
        assert old in text, (path, old)
        write(os.path.join(d, path), text.replace(old, new, 1))
    if isinstance(change, str):
        os.remove(os.path.join(d, change))


class TestCheckMilestones(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                shutil.copytree(CASE, d, dirs_exist_ok=True)
                apply(d, change)
                p = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "plan"), os.path.join(d, "design", "round-1"),
                                    os.path.join(d, "requirements"), os.path.join(d, "system")],
                                   capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(fails)}"), p.stdout + p.stderr)
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                    self.assertEqual(p.returncode, 0)
                else:
                    wants = want if isinstance(want, list) else [want]
                    self.assertEqual(len(fails), len(wants), p.stdout)
                    for w, f in zip(wants, fails):
                        self.assertIn(w, f, p.stdout)
                    self.assertEqual(p.returncode, 1)

    def test_approved(self):
        """`--approved`: the owner's approval stands while the plan is approved-milestones.md but for its parts and
        arrows; any other change, a missing copy or no owner's line, and it doesn't."""
        rows = [
            ("the plan as approved", [], True, 'Approved: yes: "Approved: all" in approved.md; the plan is as approved'),
            ("only parts and arrows renamed", [("- changes `items` in `Items program`: keeps which items are claimed",
                                                "- changes `items` in `Items program`: keeps the claims"),
                                               ("- changes (a) `screens` -> `items client`: claim(id)",
                                                "- changes (a) `screens` -> `items client`: claims")],
             True, "Approved: yes: carried over; only parts and arrows renamed to the tech design's since"),
            ("a component waiting under Not yet, added nowhere", [(ADD_CLIENT, ""), (CHANGE_CLIENT, ""),
                                                                   (NOT_YET, NOT_YET + "- `items client` in `Board`: "
                                                                    "later\n")],
             True, "Approved: yes: carried over"),
            # owner, December 8th, 2026: what their answer on the tech design settles drops out downstream, unasked
            ("only the tech design's answered question applied, each change cited in changes.md",
             SETTLED_MOVE + [("plan/data/changes.md", None, SETTLED_M1 + SETTLED_NOT_YET)],
             True, "Approved: yes: carried over; only parts and arrows renamed to the tech design's, and its answered "
                   "Q2 applied, since"),
            ("the tech design's answer applied, a changed section not cited",
             SETTLED_MOVE + [("plan/data/changes.md", None, SETTLED_M1)], False,
             "Approved: no: \"" + A5_LATER[:30]),
            ("a flow changed", [("- `add-and-see`: Add a found item", "- `add-and-see`: Add an item")], False,
             "Approved: no: \"- `add-and-see`: Add an item"),
            ("a requirement moved", [("Requirements: A2, A4", "Requirements: A4"),
                                     ("Requirements: A1, A3, A5", "Requirements: A1, A2, A3, A5")], False, "Approved: no:"),
            ("a default added", [("## Defaults taken\n", "## Defaults taken\n- Photos first: nobody asked.\n")], False,
             "Approved: no:"),
            ("no approved-milestones.md", "copy", False, "Approved: no: no data/approved-milestones.md"),
            ("no owner's line", "line", False, "Approved: no: no `- (<where>, <date>, owner) \"Approved: all\"` line"),
            ("no approved.md", "none", False, "Approved: no: no data/approved.md"),
        ]
        for name, change, ok, want in rows:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                shutil.copytree(CASE, d, dirs_exist_ok=True)
                data = os.path.join(d, "plan", "data")
                shutil.copy(os.path.join(data, "milestones.md"), os.path.join(data, "approved-milestones.md"))
                write(os.path.join(data, "approved.md"), APPROVAL)
                if change == "copy":
                    os.remove(os.path.join(data, "approved-milestones.md"))
                elif change == "line":
                    write(os.path.join(data, "approved.md"), "Approved: all\n")
                elif change == "none":
                    os.remove(os.path.join(data, "approved.md"))
                else:
                    apply(d, change)
                p = subprocess.run([sys.executable, SCRIPT, "--approved", os.path.join(d, "plan")],
                                   capture_output=True, text=True)
                self.assertEqual(p.stdout.count("\n"), 1, p.stdout)
                self.assertTrue(p.stdout.startswith(want), p.stdout)
                self.assertEqual(p.returncode, 0 if ok else 1, p.stdout)

    def test_usage(self):
        for args in (["a", "b"], ["a", "b", "c"], ["--approved"]):
            p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, args)
            self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
