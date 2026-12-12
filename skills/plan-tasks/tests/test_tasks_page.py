"""Unit test: tasks_page.py builds the owner's page from tasks.md and the stories: a simple ordered list of the tasks,
each a chip linking to its card; one card per task with its scenarios' words, its behavior tests, the components it
touches and its size; the defaults when there are any; no drawing, nothing runs or is fetched. On the revise case's
folder. No model; seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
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
            return p, page

    def test_page(self):
        p, page = self.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        order = re.search(r'<ol class="order">(.*?)</ol>', page, re.S).group(1)
        self.assertEqual(re.findall(r'<a class="tid" href="#(t\d)">', order), ["t1", "t2", "t3", "t4", "t5", "t6"])
        self.assertEqual(len(re.findall(r'<li class="task ', page)), 6)
        self.assertEqual(re.findall(r'<li class="task (\w+)"', page), ["foundation", "scenario", "scenario", "scenario",
                                                                         "scenario", "e2e"])
        self.assertEqual(len(re.findall(r'<span class="sid">', page)), 6)
        self.assertIn("Given &quot;Grey wool scarf&quot; was added after &quot;Blue umbrella&quot;, When anyone opens "
                      "the board, Then &quot;Grey wool scarf&quot; is listed first", page)
        self.assertNotIn("<img", page)
        self.assertNotIn("<svg", page)
        self.assertNotIn("<script", page)
        self.assertNotRegex(page, r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""")
        self.assertNotIn('id="defaults"', page)
        self.assertIn("prefers-color-scheme" if "prefers-color-scheme" in page else "light-dark", page)
        self.assertIn("max-width:640px", page)

    def test_card(self):
        _, page = self.build()
        card = re.search(r'<li class="task scenario" id="t5">(.*?)</li>\n<li class="task', page, re.S).group(1)
        self.assertIn("about 170 source lines", card)
        self.assertIn('<span class="sid">02-1</span>', card)  # a grouped task shows each of its scenarios
        self.assertIn('<span class="sid">02-2</span>', card)
        self.assertIn('<code class="tn">The newest item is listed first</code>', card)
        self.assertIn('<span class="for sc">02-2</span>', card)  # each behavior test with the scenario it proves
        self.assertIn("web/features/in-the-box.feature", card)
        self.assertIn('<span class="nm">items client</span><span class="in"> in Board</span>', card)
        self.assertIn('href="#t3"', card)
        self.assertIn("Grey wool scarf", card)

    def test_limit_shown_on_its_card_only(self):
        def lift(data):
            p = os.path.join(data, "tasks.md")
            text = read(p)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text.replace("Lines: about 170\n", 'Lines: about 800\nLimit: 900 lines (chat, December 10th, '
                                     '2026, owner) "go"\n', 1))
        _, page = self.build(lift)
        card = re.search(r'<li class="task scenario" id="t5">(.*?)</li>\n<li class="task', page, re.S).group(1)
        self.assertIn("Line limit lifted to 900 for this task, in the owner's words: (chat, December 10th, 2026, "
                      'owner) &quot;go&quot;', card)
        self.assertEqual(page.count("Line limit lifted"), 1)
        _, plain = self.build()
        self.assertNotIn("Line limit lifted", plain)

    def test_e2e_and_failures_shown(self):
        _, page = self.build()
        card = re.search(r'<li class="task e2e" id="t6">(.*?)</li></ol>', page, re.S).group(1)
        self.assertIn("Last stage", page)
        self.assertIn("E2E tests it writes", card)
        self.assertIn("add-and-see", card)
        self.assertIn('<span class="pt">01-4</span> → <span class="st">01-2</span>', card)
        self.assertIn("recovers 01-4", card)
        self.assertIn("Recovered by", page)

    def test_foundation_card(self):
        _, page = self.build()
        card = re.search(r'<li class="task foundation" id="t1">(.*?)</li>\n<li class="task', page, re.S).group(1)
        self.assertIn("The app installs, starts and opens at its address", card)
        self.assertIn("the app opens", card)
        self.assertIn('<span class="none">nothing</span>', card)

    def test_split_parts_shown(self):
        def split(d):
            p = os.path.join(d, "tasks.md")
            text = read(p)
            i = text.index("### T5:")
            box = text[i:text.index("### T6:")]
            first = box.replace("### T5: 02-1, 02-2: see what's in the box", "### T5: 02-1, 02-2: see what's in the "
                                "box, part 1 of 2")
            second = box.replace("### T5: 02-1, 02-2: see what's in the box", "### T6: 02-1, 02-2: see what's in the "
                                 "box, part 2 of 2").replace("Waits on: T1, T2, T3", "Waits on: T1, T5")
            with open(p, "w", encoding="utf-8") as f:
                f.write(text[:i] + first.rstrip("\n") + "\n\n" + second.rstrip("\n") + "\n\n" + text[text.index("### T6:"):]
                        .replace("### T6:", "### T7:"))
        _, page = self.build(split)
        self.assertEqual(re.findall(r'<li class="task (\w+)"', page)[-3:], ["part", "part", "e2e"])
        self.assertIn("Part 1 of 2", page)
        self.assertEqual(page.count("Behavior tests it writes"), 6)  # each part has its own, as each task does
        self.assertNotIn("Shares all their new code", page)
        self.assertIn('<li class="task part" id="t6">', page)

    def test_defaults_shown(self):
        def add(d):
            with open(os.path.join(d, "tasks.md"), "a", encoding="utf-8") as f:
                f.write("\n## Defaults taken\n- The board's behavior tests run in a headless browser: the tech design "
                        "says so.\n")
        _, page = self.build(add)
        self.assertIn('id="defaults"', page)
        self.assertIn("The tech design says so.", page)

    def test_no_stories_still_a_page(self):
        p, page = self.build(stories=False)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(len(re.findall(r'<span class="sid">', page)), 6)
        self.assertEqual(len(re.findall(r'<p class="said"></p>', page)), 6)

    def test_no_task(self):
        def empty(d):
            with open(os.path.join(d, "tasks.md"), "w", encoding="utf-8") as f:
                f.write("# Tasks: Found It, Milestone 1: Add\n")
        p, _ = self.build(empty)
        self.assertEqual(p.returncode, 1)
        self.assertIn("no `### T<n>:` task", p.stderr)

    def test_colour_checked(self):
        p = subprocess.run([sys.executable, PAGE, "a", "b", "--app-colour", "green"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_colour_given(self):
        def go(colour):
            with tempfile.TemporaryDirectory() as tmp:
                p = subprocess.run([sys.executable, PAGE, os.path.join(CASE, "tasks", "data", "tasks.md"),
                                    os.path.join(tmp, "o.html"), "--app-colour", colour], capture_output=True,
                                   text=True)
                return p.returncode, read(os.path.join(tmp, "o.html"))
        code, page = go("#7a3cff")
        self.assertEqual(code, 0)
        self.assertIn("--app:light-dark(#7a3cff,#7a3cff)", page)


if __name__ == "__main__":
    unittest.main()
