"""Unit test: tasks_page.py builds the owner's page from tasks.md, tasks.svg and the stories: the graph as an <img>
data URL holding the drawing as written, one card per task, one map row per scenario with its words, the defaults
when there are any; nothing runs or is fetched. On the revise case's folder. No model; seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import base64
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "scripts", "tasks_page.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TasksPage(unittest.TestCase):
    def build(self, change=None, stories=True):
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, "data")
            shutil.copytree(os.path.join(CASE, "tasks", "data"), data)
            if change:
                change(data)
            args = [os.path.join(data, "tasks.md"), os.path.join(tmp, "out.html")]
            if stories:
                args += ["--stories", os.path.join(CASE, "stories")]
            p = subprocess.run([sys.executable, PAGE, *args], capture_output=True, text=True)
            page = read(os.path.join(tmp, "out.html")) if p.returncode == 0 else ""
            svg = read(os.path.join(data, "tasks.svg")) if os.path.isfile(os.path.join(data, "tasks.svg")) else ""
            return p, page, svg

    def test_page(self):
        p, page, svg = self.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        img = re.search(r'<img class="drawing" src="data:image/svg\+xml;base64,([^"]+)"', page)
        self.assertEqual(base64.b64decode(img.group(1)).decode("utf-8"), svg)
        self.assertEqual(len(re.findall(r'<li class="task ', page)), 9)
        self.assertEqual(len(re.findall(r'<span class="sid">', page)), 6)
        self.assertIn("Given &quot;Grey wool scarf&quot; was added after &quot;Blue umbrella&quot;, When anyone opens "
                      "the board, Then &quot;Grey wool scarf&quot; is listed first", page)
        self.assertIn("See what&#x27;s in the box", page)
        self.assertNotIn("<script", page)
        self.assertNotRegex(page, r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""")
        self.assertNotIn('id="defaults"', page)

    def test_card(self):
        _, page, _ = self.build()
        card = re.search(r'<li class="task attach" id="t7">(.*?)</li>\n', page, re.S).group(1)
        self.assertIn("about 70 lines", card)
        self.assertIn("TestAnItemWhosePhotoCantBeWrittenIsNotSaved", card)
        self.assertIn("how it fails", card)
        self.assertIn('href="#t5"', card)

    def test_frame_parts_shown(self):
        _, page, _ = self.build()
        card = re.search(r'<li class="task frame" id="t1">(.*?)</li>\n', page, re.S).group(1)
        self.assertEqual(len(re.findall(r'<li><span class="pw">', card)), 4)
        self.assertIn("The flow test written with Playwright, red", card)
        self.assertIn("about 30 lines", card)
        self.assertNotIn("Its parts", re.search(r'<li class="task part" id="t2">(.*?)</li>\n', page, re.S).group(1))

    def test_defaults_shown(self):
        def add(d):
            with open(os.path.join(d, "tasks.md"), "a", encoding="utf-8") as f:
                f.write("\n## Defaults taken\n- The board's part tests run in a headless browser: the tech design says "
                        "so.\n")
        _, page, _ = self.build(add)
        self.assertIn('id="defaults"', page)
        self.assertIn("The tech design says so.", page)

    def test_no_stories_no_drawing(self):
        p, page, _ = self.build(lambda d: os.remove(os.path.join(d, "tasks.svg")), stories=False)
        self.assertEqual(p.returncode, 0)
        self.assertIn("No drawing yet.", page)
        self.assertEqual(len(re.findall(r'<span class="sid">', page)), 6)

    def test_no_task(self):
        def empty(d):
            with open(os.path.join(d, "tasks.md"), "w", encoding="utf-8") as f:
                f.write("# Tasks: Found It, Milestone 1: Add\n")
        p, _, _ = self.build(empty)
        self.assertEqual(p.returncode, 1)
        self.assertIn("no `### T<n>:` task", p.stderr)

    def test_colour_checked(self):
        p = subprocess.run([sys.executable, PAGE, "a", "b", "--app-colour", "green"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
