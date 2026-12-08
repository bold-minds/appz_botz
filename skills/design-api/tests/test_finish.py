"""Unit test: scripts/finish.py builds decide.html, runs check-api.py, and prints the reply's fixed lines, what failed
first. One table test on copies of the revise case's frozen folder, each changed one way; the command run as the skill
runs it, from the folder above it. No model; about a second.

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
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
CASE = os.path.join(HERE, "cases", "revise-items-program", "case")

spec = importlib.util.spec_from_file_location(
    "decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)

SERVICE, RND, REQ = "Items program", "case/design/round-1/", "case/requirements"
FILE = "File: case/system/data/api-items-program.md"
ROUTES = "routes: GET /items, POST /items, GET /items/{id}/photo, PATCH /items/{id}"
CHECK = "check-api.py: FAILS: 0"
# a question on versions, as the skill would ask it, and the rule that rests on it
VERSION_Q = ("### Q3\nQuestion: Do the API's paths carry a version, so apps the other offices build keep working when it "
             "changes?\nBlocks: Every path of the items program's API.\nPick: No version until another office's app "
             "calls it\nWhy: The board ships with the items program, so nothing calls an older API today; the other "
             "way is a version on every path now.\nStatus: open\n")
Q3 = ("Q3: Do the API's paths carry a version, so apps the other offices build keep working when it changes? Pick: No "
      "version until another office's app calls it")
VERSION_RULE = "- versions: no version in the paths until another office's app calls it (Q3 picked)\n"
NO_REST = ("FAIL check-api.py: rests: the rule `answers` doesn't end `(A<n>, …)`, `(Q<n> picked)`, "
           "`(said: \"<words>\")` or `(default: <why>)`")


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
    api, decisions = os.path.join(data, "api-items-program.md"), os.path.join(data, "decisions.md")
    if how in ("asked", "asked unrested", "answered", "asked and failing"):
        write(decisions, read(decisions).rstrip("\n") + "\n\n" + VERSION_Q)
    if how in ("asked", "answered", "asked and failing"):
        swap(api, "\n## Errors", "\n" + VERSION_RULE + "\n## Errors")
    if how == "answered":
        d = dec.parse(read(decisions))
        dec.apply(d, "Q3: pick", "December 8th, 2026")
        write(decisions, dec.render(d))
    if how == "decide unbuilt":
        os.remove(os.path.join(data, "decide.html"))
    if how in ("no rests", "asked and failing"):
        swap(api, " (default: the status says what happened before the body is read)", "")
    if how == "no api":
        os.remove(api)


# (row, how data/ is changed, exit code, the lines printed)
ROWS = [
    ("a folder that passes, nothing it rests on open: File, the component, the check line, Ready: yes", None, 0,
     [FILE, ROUTES, CHECK, "Ready: yes"]),
    ("the folder given with a trailing slash: printed once, with it", "slash", 0, [FILE, ROUTES, CHECK, "Ready: yes"]),
    ("decide.html missing: built", "decide unbuilt", 0, [FILE, ROUTES, CHECK, "Ready: yes"]),
    ("an open question a rule rests on: printed with its pick, Ready: no", "asked", 0,
     [FILE, Q3, ROUTES, CHECK, "Ready: no"]),
    ("an open question no rule rests on: not printed", "asked unrested", 0, [FILE, ROUTES, CHECK, "Ready: yes"]),
    ("the question a rule rests on answered: not printed, Ready: yes", "answered", 0,
     [FILE, ROUTES, CHECK, "Ready: yes"]),
    ("a rule resting on nothing: check-api.py's FAIL first, then its last line, Ready: no", "no rests", 1,
     [NO_REST, FILE, ROUTES, "check-api.py: FAILS: 1", "Ready: no"]),
    ("a FAIL and an open question rested on: both printed", "asked and failing", 1,
     [NO_REST, FILE, Q3, ROUTES, "check-api.py: FAILS: 1", "Ready: no"]),
    ("no API: the check's FAIL, no component line", "no api", 1,
     ["FAIL check-api.py: form: no data/api-items-program.md: Items program's API", FILE, "check-api.py: FAILS: 1",
      "Ready: no"]),
]


class TestFinish(unittest.TestCase):
    def test_rows(self):
        for name, how, code, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                shutil.copytree(CASE, os.path.join(root, "case"))
                data = os.path.join(root, "case", "system", "data")
                change(data, how)
                p = subprocess.run([sys.executable, FINISH, "case/system/" if how == "slash" else "case/system",
                                    SERVICE, RND, REQ], cwd=root, capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                self.assertEqual(p.stdout.splitlines(), want)
                # decide.html is what decisions.py page makes of decisions.md as it is now
                built = os.path.join(root, "built.html")
                dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), built)
                self.assertEqual(read(built), read(os.path.join(data, "decide.html")))

    def test_run_from_inside(self):
        """Run from inside the folder: the File: line gives its full path, which tells the caller where it is."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            inside = os.path.join(root, "case", "system")
            p = subprocess.run([sys.executable, FINISH, ".", SERVICE, "../design/round-1", "../requirements"],
                               cwd=inside, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(p.stdout.splitlines()[0], f"File: {os.path.realpath(inside)}/data/api-items-program.md")

    def test_decisions_missing(self):
        """No decisions.md: no page to build; the check still runs."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copytree(CASE, os.path.join(root, "case"))
            data = os.path.join(root, "case", "system", "data")
            os.remove(os.path.join(data, "decisions.md"))
            os.remove(os.path.join(data, "decide.html"))
            p = subprocess.run([sys.executable, FINISH, "case/system", SERVICE, RND, REQ], cwd=root,
                               capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout.splitlines()), (0, [FILE, ROUTES, CHECK, "Ready: yes"]))
            self.assertFalse(os.path.exists(os.path.join(data, "decide.html")))

    def test_usage(self):
        for args in ([], ["case"], ["a", "b", "c"], ["a", "b", "c", "d", "e"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, FINISH] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
