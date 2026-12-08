"""Unit test: scripts/decisions.py reads and checks the decisions file, writes the owner's calls into it, and builds
the decision page from the template. One row per rule; no model; runs in under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "decisions.py")
FILE = """# Decisions: Feedling

## Proposals

### P1
Proposal: A feed that fails three checks in a row is marked as failing.
Why: People would want to know a feed stopped working.
Pick: accept
Status: open

### P2
Proposal: Posts older than 90 days are removed.
Why: Keeps the store small.
Pick: reject
Status: open

## Questions

### Q1
Question: Which store keeps the feeds and posts?
Blocks: the server can't be written until it is chosen
Pick: SQLite in one file
Why: one user, easy to back up
Status: open
"""

# (row, decisions file, the FAIL `check` must print; None means it passes)
CHECKS = [
    ("right", FILE, None),
    ("no title", FILE.replace("# Decisions: Feedling", "# Feedling"), "no `# Decisions: <app>` title"),
    ("a proposal with no Why", FILE.replace("Why: Keeps the store small.\n", ""), "P2 has no `Why:` line"),
    ("a question with no Blocks", FILE.replace("Blocks: the server can't be written until it is chosen\n", ""),
     "Q1 has no `Blocks:` line"),
    ("a status the file doesn't allow", FILE.replace("Status: open\n\n### P2", "Status: maybe\n\n### P2"),
     "P1 Status 'maybe'"),
    ("decided with no date", FILE.replace("Status: open\n\n### P2", "Status: accepted\n\n### P2"),
     "P1 is decided but has no `Decided:` date"),
    ("a proposal pick that isn't accept or reject", FILE.replace("Pick: reject", "Pick: later"), "P2 Pick isn't accept"),
    ("a question with two picks", FILE.replace("Pick: SQLite in one file", "Pick: SQLite or Postgres"),
     "Q1 Pick isn't one named answer"),
    ("a question with two picks split by a slash", FILE.replace("Pick: SQLite in one file", "Pick: SQLite/Postgres"),
     "Q1 Pick isn't one named answer"),
    ("a pick naming a path or an address is one answer",
     FILE.replace("Pick: SQLite in one file", "Pick: No version: paths stay /items, as at https://x.example/a"), None),
    ("an id used twice", FILE.replace("### P2", "### P1"), "proposal id 'P1'"),
]


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


class TestDecisions(unittest.TestCase):
    def test_check(self):
        for row, text, want in CHECKS:
            with self.subTest(row), tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "decisions.md")
                with open(path, "w") as f:
                    f.write(text)
                p = run("check", path)
                fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual(fails, [], p.stdout)
                else:
                    self.assertTrue(any(want in f for f in fails), p.stdout)

    def test_apply(self):
        with tempfile.TemporaryDirectory() as d:
            path, calls = os.path.join(d, "decisions.md"), os.path.join(d, "calls.txt")
            with open(path, "w") as f:
                f.write(FILE)
            with open(calls, "w") as f:
                f.write("P1: change: A feed that fails three checks shows \"Not loading\".\nP2: reject\nQ1: pick\n")
            p = run("apply", path, calls, "December 6th, 2026")
            self.assertIn("FAILS: 0", p.stdout, p.stdout)
            text = open(path).read()
            self.assertIn('Status: changed: A feed that fails three checks shows "Not loading".', text)
            self.assertIn("Status: rejected", text)
            self.assertIn("Status: answered: SQLite in one file", text)
            self.assertEqual(text.count("Decided: December 6th, 2026"), 3)

    def test_apply_refuses_a_bad_call(self):
        with tempfile.TemporaryDirectory() as d:
            path, calls = os.path.join(d, "decisions.md"), os.path.join(d, "calls.txt")
            with open(path, "w") as f:
                f.write(FILE)
            with open(calls, "w") as f:
                f.write("P9: accept\nP1: change:\n")
            p = run("apply", path, calls, "December 6th, 2026")
            self.assertIn("can't read the call 'P9: accept'", p.stdout)
            self.assertIn("P1: change with no words", p.stdout)
            self.assertEqual(open(path).read(), FILE)  # nothing written

    def test_page(self):
        with tempfile.TemporaryDirectory() as d:
            path, out = os.path.join(d, "decisions.md"), os.path.join(d, "page.html")
            with open(path, "w") as f:
                f.write(FILE.replace("one user, easy to back up", "one user </script><b>easy</b>"))
            run("page", path, out)
            html = open(out).read()
            data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S).group(1))
            self.assertEqual([p["id"] for p in data["proposals"]], ["P1", "P2"])
            self.assertEqual(data["questions"][0]["pick"], "SQLite in one file")
            self.assertNotIn("</script><b>", html.split('id="data">')[1].split("</script>")[0])


if __name__ == "__main__":
    unittest.main()
