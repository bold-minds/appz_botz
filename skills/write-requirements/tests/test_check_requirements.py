"""Unit test: scripts/check-requirements.py catches each of the contract's checks, one row per rule, each broken one
way; the right folder passes. No model; under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "check-requirements.py")

# the design's said.md, as design-app left it
DESIGN_SAID = """# What people said about Found It

- (msg 1, office manager) "I want a board on our phones that shows what's in the box."
- (msg 3, front desk) "When the owner picks it up, take it off the board."
- (msg 5, office manager) "Maybe one day it could text people when something of theirs turns up."
- (design board comment on One item, phone, December 7th, 2026, owner) "Call the button \\"Mark claimed\\"."
- (decision page, December 7th, 2026, owner, accepted P2) "Each item shows how many days it has been in the box."
- (decision page, December 7th, 2026, owner, accepted P4) "Items are listed by the date they were found."
- (decision page, December 7th, 2026, owner, Q1 picked) "Just the office, no sign-in"
- (chat, December 7th, 2026, owner) "List them by room instead."
- (chat, December 7th, 2026, owner) "Run it from the office laptop."
- (design board, December 7th, 2026, owner) "Approved: all"
"""
TECH_WORDS = "Run it from the office laptop."

# data/said.md: the design's, then what came back on this skill's own decision page and comments
SAID = DESIGN_SAID + """- (requirements decision page, December 8th, 2026, owner, accepted P1) "An item taken off by mistake can be put back."; note: "Yes, it happens."
- (requirements decision page, December 8th, 2026, owner, changed P3) "Found items are listed by the room they were found in."
- (requirements comment on A1, December 8th, 2026, owner) "Anyone in the office can see it, no account needed."
"""

STANDS = """# What stands: Found It

## Wants
- A board on our phones of what's in the box: "I want a board on our phones that shows what's in the box." (msg 1, office manager)
- Something happens when its owner picks it up: "When the owner picks it up" (msg 3, front desk)
- The button is called Mark claimed: "Call the button \\"Mark claimed\\"." (design board comment on One item, phone, December 7th, 2026, owner)
- Each item shows its days in the box: "Each item shows how many days it has been in the box." (decision page, December 7th, 2026, owner, accepted P2)
- Listed by room: "List them by room instead." (chat, December 7th, 2026, owner)

## Ruled out
- Signing in: "Just the office, no sign-in" (decision page, December 7th, 2026, owner, Q1 picked)
  Terms: sign in, sign-in, account

## Replaced
- "take it off the board" (msg 3, front desk): by "Call the button \\"Mark claimed\\"." (design board comment on One item, phone, December 7th, 2026, owner)
- "Items are listed by the date they were found." (decision page, December 7th, 2026, owner, accepted P4): by "List them by room instead." (chat, December 7th, 2026, owner)

## For the tech design
- "Run it from the office laptop." (chat, December 7th, 2026, owner)
"""

REQS ="""# Requirements: Found It

## What's in the box

**A1. The board shows what's in the box, on a phone.**
Said: "I want a board on our phones that shows what's in the box." (msg 1, office manager)
From: screens/list.html (1. In the box)

**A2. Each item shows how many days it has been in the box.**
Said: "Each item shows how many days it has been in the box." (decision page, December 7th, 2026, owner, accepted P2)
From: screens/list.html (1. In the box)

**A3. The button says Mark claimed.**
Said: "Call the button \\"Mark claimed\\"" (design board comment on One item, phone, December 7th, 2026, owner)
Said: "When the owner picks it up" (msg 3, front desk)
From: screens/item.html (3. One item)

**A4. One item shows its photo.**
From: screens/item.html (3. One item)

**A5. An item taken off by mistake can be put back.**
Said: "An item taken off by mistake can be put back." (accepted P1, December 8th, 2026)

**A6. Found items are listed by the room they were found in.**
Said: "Found items are listed by the room they were found in." (accepted P3, December 8th, 2026)

## Not requirements yet
- Texting people: Said: "it could text people when something of theirs turns up" (msg 5, office manager)
"""

FILES = {"data/requirements.md": REQS, "data/said.md": SAID, "design/said.md": DESIGN_SAID,
         "design/round-1/stands.md": STANDS}
# (row, the change: (old, new) in requirements.md, (file, old, new), or a file left out; the FAIL it must print;
# None means it passes)
ROWS = [
    ("right", None, None),
    ("ids with a gap left by a dropped requirement", ("**A4. One item", "**A7. One item"), "A5 comes after A7"),
    ("a gap alone passes", ("**A6. Found", "**A9. Found"), None),
    ("a quote not in said.md", ("shows what's in the box.\" (msg 1", "shows everything in the box.\" (msg 1"),
     "A1 quotes"),
    ("a quote on another line's where", ("(msg 1, office manager)", "(msg 3, front desk)"), "A1 quotes"),
    ("a where not as said.md gives it", ("(msg 1, office manager)", "(msg 1)"), "A1 quotes"),
    ("a design proposal quoted with this skill's form", ("(decision page, December 7th, 2026, owner, accepted P2)",
                                                         "(accepted P2, December 7th, 2026)"), "A2 quotes"),
    ("an accepted proposal with the wrong date", ("(accepted P1, December 8th, 2026)", "(accepted P1, December 8, 2026)"),
     "A5 quotes"),
    ("an accepted proposal in other words", ("\"An item taken off by mistake can be put back.\" (accepted",
                                              "\"An item removed by mistake can be put back.\" (accepted"), "A5 quotes"),
    ("a quote under Not requirements yet not in said.md", ("it could text people when", "it could email people when"),
     "line "),
    ("a Said: line not in the form", ("Said: \"I want a board on our phones that shows what's in the box.\" (msg 1, office manager)",
                                      "Said: I want a board on our phones (msg 1, office manager)"), "isn't `Said:"),
    ("a requirement with no Said: and no From:", ("**A4. One item shows its photo.**\nFrom: screens/item.html (3. One item)\n",
                                                  "**A4. One item shows its photo.**\n"),
     "A4 has no `Said:` or `From:` line"),
    ("a requirement line not in the form", ("**A4. One item shows its photo.**", "**A4 One item shows its photo**"),
     "isn't `**A<n>. <sentence>.**`"),
    ("an id used twice", ("**A6. Found", "**A5. Found"), "A5 is used twice"),
    ("ids out of order", ("**A3. The button", "**A9. The button"), "A4 comes after A9"),
    ("a line ending in *", ("From: screens/item.html (3. One item)\n\n**A5", "From: screens/item.html (3. One item) *\n\n**A5"),
     "marked as added by AI"),
    ("a default", ("From: screens/item.html (3. One item)\n\n**A5", "From: screens/item.html (3. One item) (default)\n\n**A5"),
     "marked as added by AI"),
    ("a defaults section", ("## Not requirements yet", "## Defaults taken\n\n## Not requirements yet"),
     "marked as added by AI"),
    ("said.md missing", "data/said.md", "no data/said.md"),
    # what stands
    ("stands.md missing", "design/round-1/stands.md", "no stands.md in"),
    ("stands.md not in its form", ("design/round-1/stands.md", "  Terms: sign in, sign-in, account\n", ""),
     "has no `Terms:` line"),
    ("the design's said.md missing", "design/said.md", "no said.md beside round-1/"),
    ("a Said: on a line stands.md lists under Replaced", (
        "Said: \"Each item shows how many days it has been in the box.\" (decision page, December 7th, 2026, owner, accepted P2)",
        "Said: \"Items are listed by the date they were found.\" (decision page, December 7th, 2026, owner, accepted P4)"),
     "A2's Said: rests on words stands.md lists under ## Replaced"),
    ("a Said: holding the words Replaced on a line that is also a Want",
     ("Said: \"When the owner picks it up\" (msg 3", "Said: \"When the owner picks it up, take it off the board.\" (msg 3"),
     "A3's Said: rests on words stands.md lists under ## Replaced"),
    ("a Said: on a line stands.md lists under Ruled out",
     ("Said: \"Found items are listed by the room they were found in.\" (accepted P3, December 8th, 2026)",
      "Said: \"Found items are listed by the room they were found in.\" (accepted P3, December 8th, 2026)\n"
      "Said: \"Just the office\" (decision page, December 7th, 2026, owner, Q1 picked)"),
     "A6's Said: quotes words stands.md lists under ## Ruled out"),
    ("a Said: on a line in no section of stands.md",
     ("design/round-1/stands.md", "- A board on our phones of what's in the box: \"I want a board on our phones that "
      "shows what's in the box.\" (msg 1, office manager)\n", ""),
     "A1's Said: quotes a line that isn't under stands.md's ## Wants"),
    ("a Said: quoting words stands.md keeps for the tech design",
     ("**A4. One item shows its photo.**\n", "**A4. One item shows its photo.**\n"
      f"Said: \"{TECH_WORDS}\" (chat, December 7th, 2026, owner)\n"),
     "A4's Said: quotes words stands.md keeps for the tech design"),
    ("a Said: quoting part of the words kept for the tech design",
     ("**A4. One item shows its photo.**\n", "**A4. One item shows its photo.**\n"
      "Said: \"the office laptop\" (chat, December 7th, 2026, owner)\n"),
     "A4's Said: quotes words stands.md keeps for the tech design"),
    ("a line added after the design is not held to stands.md, right",
     ("Said: \"I want a board on our phones that shows what's in the box.\" (msg 1, office manager)",
      "Said: \"I want a board on our phones that shows what's in the box.\" (msg 1, office manager)\n"
      "Said: \"Anyone in the office can see it\" (requirements comment on A1, December 8th, 2026, owner)"), None),
    ("a Ruled out term in a sentence", ("**A4. One item shows its photo.**", "**A4. One item shows its photo, with no sign-in.**"),
     "A4 uses a Ruled out term: sign-in in its sentence"),
    ("a Ruled out term in a sentence, whatever its case", ("**A4. One item shows its photo.**",
                                                          "**A4. One item shows its photo to any Account.**"),
     "A4 uses a Ruled out term: account in its sentence"),
    ("a term inside a longer word is no term, right", ("**A4. One item shows its photo.**",
                                                      "**A4. One item shows its photo and what accountants call it.**"), None),
    ("a Ruled out term in a Said: quote",
     ("Said: \"I want a board on our phones that shows what's in the box.\" (msg 1, office manager)",
      "Said: \"I want a board on our phones that shows what's in the box.\" (msg 1, office manager)\n"
      "Said: \"no account needed\" (requirements comment on A1, December 8th, 2026, owner)"),
     "A1 uses a Ruled out term: account in its Said:"),
]


class TestCheckRequirements(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                files = dict(FILES)
                if isinstance(change, tuple):
                    path, old, new = change if len(change) == 3 else ("data/requirements.md",) + change
                    self.assertIn(old, files[path], name)
                    files[path] = files[path].replace(old, new, 1)
                elif change:
                    del files[change]
                for n, t in files.items():
                    os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
                    with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                        f.write(t)
                p = subprocess.run([sys.executable, SCRIPT, d, os.path.join(d, "design", "round-1")],
                                   capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(fails)}"), p.stdout + p.stderr)
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                    self.assertEqual(p.returncode, 0)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertIn(want, fails[0], p.stdout)
                    self.assertEqual(p.returncode, 1)

    def test_since(self):
        """--since <earlier round>: each want a newer design round's stands.md has that the earlier one's doesn't is
        quoted by a requirement's Said:, on its line or on a line of the same words (one note on two calls)."""
        q1 = "decision page, December 7th, 2026, owner, Q1 picked"
        note = "It stays in the office for now."
        said = DESIGN_SAID.replace('"Just the office, no sign-in"', f'"Just the office, no sign-in"; note: "{note}"')
        r2 = STANDS.replace("\n## Ruled out", f'- It stays in the office for now: "{note}" ({q1})\n\n## Ruled out')
        quoted = REQS.replace("## Not requirements yet", f'**A7. It stays in the office for now.**\nSaid: "{note}" ({q1})'
                                                         "\n\n## Not requirements yet")
        twice = said.replace("\n- (chat, December 7th, 2026, owner) \"List",
                             f'\n- (decision page, December 7th, 2026, owner, Q2 picked) "Yes"; note: "{note}"'
                             "\n- (chat, December 7th, 2026, owner) \"List")
        r2_twice = r2.replace("\n\n## Ruled out", f'\n- Still the office: "{note}" (decision page, December 7th, 2026, '
                                                  'owner, Q2 picked)\n\n## Ruled out')
        rows = [  # (row, design said.md, round-2 stands.md, requirements.md, --since, the FAIL; None passes)
            ("a want new since the earlier round that no requirement says", said, r2, REQS, True,
             f'new: "{note}" ({q1}) stands under ## Wants since round-1/'),
            ("the new want quoted by a requirement, right", said, r2, quoted, True, None),
            ("one note on two calls, quoted once, right", twice, r2_twice, quoted, True, None),
            ("no --since: not checked", said, r2, REQS, False, None),
            ("a newer round whose new words are kept for the tech design: no requirement, right", said,
             STANDS.rstrip("\n") + f'\n- "{note}" ({q1})\n', REQS, True, None),
            ("the earlier round with no stands.md", said, r2, REQS, "round-0", "new: no stands.md in form in"),
        ]
        for name, design_said, stands2, reqs, since, want in rows:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                files = dict(FILES, **{"design/said.md": design_said, "design/round-2/stands.md": stands2,
                                       "data/requirements.md": reqs, "data/said.md": SAID.replace(DESIGN_SAID, design_said)})
                for n, t in files.items():
                    os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
                    with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                        f.write(t)
                earlier = os.path.join(d, "design", since if isinstance(since, str) else "round-1")
                os.makedirs(earlier, exist_ok=True)
                p = subprocess.run([sys.executable, SCRIPT, d, os.path.join(d, "design", "round-2")]
                                   + (["--since", earlier] if since else []), capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual((fails, p.returncode), ([], 0), p.stdout)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertTrue(fails[0].startswith(want), p.stdout)

    def test_usage(self):
        for args in ([], ["a"], ["a", "b", "--since"], ["a", "b", "c"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2, p.stdout)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
