"""Unit test: scripts/check-design.py catches each rule for the parts of a round the next step reads, one row per
rule, and passes a right round. No model; runs in under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "check-design.py")
SAID = '- (msg 5, owner) "Just me using it, but behind a password, since it\'s on the open web."\n' \
       '- (msg 3, friend) "Check the feeds every hour, not more."\n'
SYSTEM = """![System](system.svg)

## Parts
- The page, the server, the store.

## Interface
- Feed: screens.html#feed (approved December 6th, 2026)
- Add a feed: add-feed.md#add-feed (proposed)

## Decisions
| Decision | Kind | Status | From |
|---|---|---|---|
| A password in front of every screen | hard to undo | proposed | "behind a password" (msg 5) |
| Feeds are checked once an hour | limit | approved | "Check the feeds every hour, not more." (msg 3) |
| Posts kept in SQLite | runs | proposed | * |

## Questions
- Export OPML? Pick: not now.
"""
SCREENS = '<section id="feed"><h2>Feed</h2></section>\n'
PAGE = "# Add feed\n\n## Signature\nPOST /feeds\n"

# (row, what to change: {file: text or None to delete}, the FAIL it must print; None means it passes)
ROWS = [
    ("right", {}, None),
    ("no said.md", {"../said.md": None, "system.md": SYSTEM.split("## Decisions")[0] +
                    "## Decisions\n| Decision | Kind | Status | From |\n|---|---|---|---|\n| SQLite | runs | proposed | * |\n"},
     "no said.md"),
    ("no system.md", {"system.md": None}, "no system.md"),
    ("no Interface lines", {"system.md": SYSTEM.replace("- Feed: screens.html#feed (approved December 6th, 2026)\n- Add a feed: add-feed.md#add-feed (proposed)\n", "")},
     "no `## Interface` lines"),
    ("an Interface line with no status", {"system.md": SYSTEM.replace("add-feed.md#add-feed (proposed)", "add-feed.md#add-feed")},
     "doesn't end in (proposed) or (approved <date>)"),
    ("an Interface line with no file#id", {"system.md": SYSTEM.replace("screens.html#feed", "the feed screen")},
     "points at no <file>#<id>"),
    ("a file not in the round", {"system.md": SYSTEM.replace("add-feed.md#", "remove-feed.md#")}, "not a file in the round"),
    ("an id the screens don't hold", {"system.md": SYSTEM.replace("screens.html#feed", "screens.html#posts")},
     "holds no id 'posts'"),
    ("a page anchor no heading makes", {"add-feed.md": "# Add a source\n"}, "holds no id 'add-feed'"),
    ("no Decisions table", {"system.md": SYSTEM.split("## Decisions")[0] + "## Questions\n- none\n"},
     "no `## Decisions` table"),
    ("a status that isn't proposed or approved", {"system.md": SYSTEM.replace("| runs | proposed |", "| runs | draft |")},
     "isn't proposed or approved"),
    ("a From that is neither a quote nor *", {"system.md": SYSTEM.replace("| runs | proposed | * |", "| runs | proposed | my pick |")},
     "From isn't `*`"),
    ("a quote nobody said", {"system.md": SYSTEM.replace('"behind a password"', '"behind a passphrase"')},
     "quote not in what people said"),
    ("a quote from the markup", {"system.md": SYSTEM.replace('"behind a password" (msg 5)', '"Keep the password." (note 1)'),
                                 "markup.md": '1. On the sign-in screen: "Keep the password."\n'}, None),
    ("changes.md quotes a note nobody wrote", {"changes.md": '- "Drop the search box.": removed it\n',
                                               "markup.md": '1. "Keep the password."\n'}, "changes.md quotes a note"),
]


def build(root, change):
    files = {"../said.md": SAID, "system.md": SYSTEM, "screens.html": SCREENS, "add-feed.md": PAGE}
    files.update(change)
    rnd = os.path.join(root, "design", "round-1")
    os.makedirs(rnd)
    for name, text in files.items():
        if text is not None:
            with open(os.path.normpath(os.path.join(rnd, name)), "w") as f:
                f.write(text)
    return rnd


class TestCheckDesign(unittest.TestCase):
    def test_rules(self):
        for row, change, want in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                p = subprocess.run([sys.executable, SCRIPT, build(root, change)], capture_output=True, text=True)
                fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                    self.assertIn("FAILS: 0", p.stdout)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertIn(want, fails[0])


if __name__ == "__main__":
    unittest.main()
