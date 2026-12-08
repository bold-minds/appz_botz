"""Unit test: scripts/finish.py builds decide.html and system.html, runs check-system.py, and prints the reply's fixed
lines, what failed first. One table test on copies of the revise case's frozen folder, each changed one way; the
command run as the skill runs it, from the folder above it. No model; about a second.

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
SCRIPTS = os.path.join(HERE, "..", "scripts")
FINISH = os.path.join(SCRIPTS, "finish.py")
SYSTEM_PAGE = os.path.join(SCRIPTS, "system_page.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")

spec = importlib.util.spec_from_file_location(
    "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

RND, REQ = "case/design/round-1", "case/requirements"
FILES = "Files: case/system/data/"
PUBLISH, NOTHING = "Publish: system.html; decide.html with the db capability", "Publish: system.html; nothing to decide"
Q1 = ("Q1: What should the board and its program on the office server be built with? Pick: Go, with plain HTML, CSS "
      "and JavaScript pages")
Q2 = "Q2: How does the office server keep the items and photos? Pick: One SQLite file, with the photos as files beside it"
BOARD = "Board: screens, items client"
ITEMS = "Items program: routes, items"
CHECK = "check-system.py: FAILS: 0"
OPEN = [FILES, PUBLISH, Q1, Q2, BOARD, ITEMS, CHECK, "Ready: no"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def swap(path, old, new):
    text = read(path)
    assert old in text, old
    write(path, text.replace(old, new, 1))


def change(data, how):
    """Change the copied data/ one way before finish.py runs."""
    md, decisions = os.path.join(data, "system.md"), os.path.join(data, "decisions.md")
    if how == "page unbuilt":
        os.remove(os.path.join(data, "system.html"))
    if how == "decide unbuilt":
        os.remove(os.path.join(data, "decide.html"))
    if how == "system edited":
        swap(md, "keeps what was typed", "keeps what was written")
    if how == "svg edited":
        swap(os.path.join(data, "level-1.svg"), ">claims</text>", ">and claims</text>")
    if how == "decided":
        d = dec.parse(read(decisions))
        dec.apply(d, "Q1: pick\nQ2: pick", "December 8th, 2026")
        write(decisions, dec.render(d))
    if how == "one decided":
        d = dec.parse(read(decisions))
        dec.apply(d, "Q1: pick", "December 8th, 2026")
        write(decisions, dec.render(d))
    if how == "no rests":
        swap(md, "JavaScript (Q1 picked)", "JavaScript")
    if how == "ruled-out term":
        swap(md, "and Mark claimed (A4)", "and Mark claimed, no need to confirm first (A4)")
    if how == "no parts":
        swap(md, "## Level 2: Board", "## Board")
        swap(md, "## Level 2: Items program", "## Items program")
    if how == "no decisions":
        os.remove(decisions)


# (row, how data/ is changed, exit code, the lines printed)
ROWS = [
    ("a folder that passes, questions open: the fixed lines, each open question, each part, Ready: no", None, 0, OPEN),
    ("the folder given with a trailing slash: printed once, with it", "slash", 0, OPEN),
    ("system.html missing: built", "page unbuilt", 0, OPEN),
    ("decide.html missing: built", "decide unbuilt", 0, OPEN),
    ("system.md changed after system.html: rebuilt", "system edited", 0, OPEN),
    ("a drawing changed after system.html: rebuilt", "svg edited", 0, OPEN),
    ("one question decided: only the other printed", "one decided", 0, [FILES, PUBLISH, Q2, BOARD, ITEMS, CHECK,
                                                                       "Ready: no"]),
    ("every question decided: no question line, nothing to decide, Ready: yes", "decided", 0,
     [FILES, NOTHING, BOARD, ITEMS, CHECK, "Ready: yes"]),
    ("a line resting on nothing: check-system.py's FAILs first, then its last line", "no rests", 1,
     ["FAIL check-system.py: rests: Built with `language` doesn't end `(A<n>, …)`, `(Q<n> picked)`, "
      "`(said: \"<words>\")` or `(default: <why>)`",
      "FAIL check-system.py: decisions: Q1 is a question no line of system.md or an API rests on (`Q1 picked`)",
      FILES, PUBLISH, Q1, Q2, BOARD, ITEMS, "check-system.py: FAILS: 2", "Ready: no"]),
    ("a Ruled out term: check-system.py's FAILs first", "ruled-out term", 1,
     ["FAIL check-system.py: term: system.md line 11 uses a Ruled out term: confirm first",
      "FAIL check-system.py: term: system.html's text uses a Ruled out term: confirm first",
      FILES, PUBLISH, Q1, Q2, BOARD, ITEMS, "check-system.py: FAILS: 2", "Ready: no"]),
]


class TestFinish(unittest.TestCase):
    def test_rows(self):
        for name, how, code, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                shutil.copytree(CASE, os.path.join(root, "case"))
                data = os.path.join(root, "case", "system", "data")
                change(data, how)
                p = subprocess.run([sys.executable, FINISH, "case/system/" if how == "slash" else "case/system", RND,
                                    REQ], cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(p.stdout.splitlines(), want)
                # the pages are what the scripts make of the files as they are now
                built = os.path.join(root, "built.html")
                dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), built)
                self.assertEqual(read(built), read(os.path.join(data, "decide.html")))
                subprocess.run([sys.executable, SYSTEM_PAGE, os.path.join(data, "system.md"), built], check=True,
                               capture_output=True)
                self.assertEqual(read(built), read(os.path.join(data, "system.html")))

    def test_run_from_inside(self):
        """Run from inside the folder: the Files: line gives its full path, which tells the caller where it is."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            inside = os.path.join(root, "case", "system")
            p = subprocess.run([sys.executable, FINISH, ".", "../design/round-1", "../requirements"], cwd=inside,
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(p.stdout.splitlines()[0], f"Files: {os.path.realpath(inside)}/data/")

    def test_decisions_missing(self):
        """No decisions.md: the check fails it, and so does finish.py."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            change(os.path.join(root, "case", "system", "data"), "no decisions")
            p = subprocess.run([sys.executable, FINISH, "case/system", RND, REQ], cwd=root, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn("FAIL check-system.py: decisions: no data/decisions.md", p.stdout)
            self.assertEqual(p.stdout.splitlines()[-1], "Ready: no")

    def test_no_parts(self):
        """A system.md with no component: system_page.py can't build the page, and finish.py fails."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            change(os.path.join(root, "case", "system", "data"), "no parts")
            p = subprocess.run([sys.executable, FINISH, "case/system", RND, REQ], cwd=root, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn("FAIL system_page.py: ERROR: ", p.stdout)
            self.assertEqual(p.stdout.splitlines()[-1], "Ready: no")

    def test_usage(self):
        for args in ([], ["case"], ["a", "b"], ["a", "b", "c", "d"], ["a", "b", "c", "--app-colour"], ["a", "b", "c", "--ids"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, FINISH] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
