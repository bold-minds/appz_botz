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

SAID = """# What people said about Found It

- (msg 1, office manager) "I want a board on our phones that shows what's in the box."
- (msg 3, front desk) "When the owner picks it up, take it off the board."
- (msg 5, office manager) "Maybe one day it could text people when something of theirs turns up."
- (design board comment on One item, phone, December 7th, 2026, owner) "Call the button \\"Mark claimed\\"."
- (decision page, December 7th, 2026, owner, accepted P2) "Each item shows how many days it has been in the box."
- (design board, December 7th, 2026, owner) "Approved: all"
- (requirements decision page, December 8th, 2026, owner, accepted P1) "An item taken off by mistake can be put back."; note: "Yes, it happens."
- (requirements decision page, December 8th, 2026, owner, changed P3) "Found items are listed by the room they were found in."
"""

REQS = """# Requirements: Found It

## What's in the box

**A1. The board shows what's in the box, on a phone.**
Said: "I want a board on our phones that shows what's in the box." (msg 1, office manager)
From: screens/list.html (1. In the box)

**A2. Each item shows how many days it has been in the box.**
Said: "Each item shows how many days it has been in the box." (decision page, December 7th, 2026, owner, accepted P2)
From: screens/list.html (1. In the box)

**A3. The button says Mark claimed.**
Said: "Call the button \\"Mark claimed\\"" (design board comment on One item, phone, December 7th, 2026, owner)
From: screens/item.html (3. One item)

**A4. The board runs on a small server.**
From: system.svg (4. System)

**A5. An item taken off by mistake can be put back.**
Said: "An item taken off by mistake can be put back." (accepted P1, December 8th, 2026)

**A6. Found items are listed by the room they were found in.**
Said: "Found items are listed by the room they were found in." (accepted P3, December 8th, 2026)

## Not requirements yet
- Texting people: Said: "it could text people when something of theirs turns up" (msg 5, office manager)
"""

# (row, the change to REQS (old, new) or a file left out, the FAIL it must print; None means it passes)
ROWS = [
    ("right", None, None),
    ("ids with a gap left by a dropped requirement", ("**A4. The board", "**A7. The board"), "A5 comes after A7"),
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
    ("a requirement with no Said: and no From:", ("From: system.svg (4. System)\n", ""),
     "A4 has no `Said:` or `From:` line"),
    ("a requirement line not in the form", ("**A4. The board runs on a small server.**", "**A4 The board runs on a small server**"),
     "isn't `**A<n>. <sentence>.**`"),
    ("an id used twice", ("**A6. Found", "**A5. Found"), "A5 is used twice"),
    ("ids out of order", ("**A3. The button", "**A9. The button"), "A4 comes after A9"),
    ("a line ending in *", ("From: system.svg (4. System)", "From: system.svg (4. System) *"),
     "marked as added by AI"),
    ("a default", ("From: system.svg (4. System)", "From: system.svg (4. System) (default)"), "marked as added by AI"),
    ("a defaults section", ("## Not requirements yet", "## Defaults taken\n\n## Not requirements yet"),
     "marked as added by AI"),
    ("said.md missing", "said.md", "no data/said.md"),
]


class TestCheckRequirements(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, "data"))
                files = {"requirements.md": REQS, "said.md": SAID}
                if isinstance(change, tuple):
                    self.assertIn(change[0], REQS, name)
                    files["requirements.md"] = REQS.replace(change[0], change[1], 1)
                elif change:
                    del files[change]
                for n, t in files.items():
                    with open(os.path.join(d, "data", n), "w", encoding="utf-8") as f:
                        f.write(t)
                p = subprocess.run([sys.executable, SCRIPT, d], capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(fails)}"), p.stdout + p.stderr)
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                    self.assertEqual(p.returncode, 0)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertIn(want, fails[0], p.stdout)
                    self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()
