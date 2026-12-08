"""Unit test: stories_page.py builds the owner's page from a milestone's story files, its requirements and the design
board: a header with the counts, one card per story in order (title, Shows, Journey and each scenario as Given / When /
Then, its id and requirement chips with the sentence as the chip's title, the screen's name), the Requirement ->
scenarios table; nothing runs, nothing is fetched, nothing escapes unescaped. On the revise case's folder. No model;
seconds.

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
PAGE = os.path.join(HERE, "..", "scripts", "stories_page.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def swap(path, old, new):
    text = read(path)
    assert old in text, old
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new, 1))


class StoriesPage(unittest.TestCase):
    def build(self, change=None, milestone="1"):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(CASE, os.path.join(tmp, "case"))
            c = os.path.join(tmp, "case")
            if change:
                change(c)
            p = subprocess.run([sys.executable, PAGE, os.path.join(c, "stories"), os.path.join(c, "plan"), milestone,
                                os.path.join(c, "requirements"), os.path.join(c, "design", "round-1"),
                                os.path.join(tmp, "out.html")], capture_output=True, text=True)
            out = os.path.join(tmp, "out.html")
            return p, read(out) if os.path.isfile(out) else ""

    def test_page(self):
        p, page = self.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Wrote", p.stdout)
        self.assertIn("The stories for Found It, Milestone 1", page)
        self.assertIn("3 stories · 7 scenarios · 6 requirements · 1 shown by the whole milestone", page)
        self.assertEqual(re.findall(r'<li class="story" id="story-(\d+)"', page), ["01", "02", "03"])
        self.assertEqual(re.findall(r'<span class="sid">([\d-]+)</span>', page),
                         ["01-1", "01-2", "01-3", "02-1", "02-2", "03-1", "03-2"])
        # a story's title, Shows line and the screen's name; a scenario as three labelled parts
        self.assertIn("See what&#x27;s in the box", page)
        self.assertIn("Anyone in the office opens the board on their phone", page)
        self.assertIn("<span class=\"v\">1. In the box</span>", page)
        self.assertIn("<dt>Given</dt><dd>&quot;Grey wool scarf&quot; was added today and &quot;Blue umbrella&quot; 3 "
                      "days ago.</dd>", page)
        self.assertIn("<dt>When</dt><dd>Anyone opens the board.</dd>", page)
        self.assertIn("<dt>Then</dt><dd>&quot;Grey wool scarf&quot; is listed above &quot;Blue umbrella&quot;.</dd>",
                      page)
        self.assertEqual(page.count('class="gwt jny"'), 3)
        self.assertNotIn("<script", page)
        self.assertNotRegex(page, r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""")

    def test_order_within_page(self):
        _, page = self.build()
        at = [page.index(x) for x in ('id="stories"', 'id="story-01"', 'id="story-02"', 'id="story-03"', 'id="trace"')]
        self.assertEqual(at, sorted(at))

    def test_chip_title_is_the_requirements_sentence(self):
        _, page = self.build()
        self.assertIn('title="Each item shows how many days it has been in the box."', page)
        self.assertRegex(page, r'<a class="rid" href="#req-a2" title="Each item shows[^"]*">A2</a>')

    def test_requirement_table(self):
        _, page = self.build()
        table = page[page.index('id="trace"'):]
        self.assertEqual(re.findall(r'<tr id="req-(a\d)">', table), ["a1", "a2", "a3", "a4", "a5", "a6"])
        row = re.search(r'<tr id="req-a2">(.*?)</tr>', table, re.S).group(1)
        self.assertIn("Each item shows how many days it has been in the box.", row)
        self.assertEqual(re.findall(r'href="#s-([\d-]+)"', row), ["02-1", "03-1"])
        self.assertNotIn("no scenario yet", table)

    def test_whole_milestone_list(self):
        # the requirements no behaviour shows, each with its reason, in a card of their own the table points to
        _, page = self.build()
        card = page[page.index('id="whole"'):page.index('id="trace"')]
        self.assertIn("Shown by the whole milestone", card)
        self.assertIn("The board is for the office team.", card)
        self.assertIn("who the board is for is a goal, and nobody does anything that shows it", card)
        self.assertIn('<a href="#whole">Shown by the whole milestone</a>', page)
        row = re.search(r'<tr id="req-a6">(.*?)</tr>', page[page.index('id="trace"'):], re.S).group(1)
        self.assertIn('href="#whole"', row)
        self.assertNotIn("no scenario yet", row)

    def test_no_whole_milestone_list_no_card(self):
        def drop(c):
            os.remove(os.path.join(c, "stories", "whole.md"))
        _, page = self.build(drop)
        self.assertNotIn('id="whole"', page)
        self.assertIn("3 stories · 7 scenarios · 6 requirements<", page)
        row = re.search(r'<tr id="req-a6">(.*?)</tr>', page, re.S).group(1)
        self.assertIn("no scenario yet", row)

    def test_unproved_requirement_says_so(self):
        def drop(c):
            s3 = os.path.join(c, "stories", "03-mark-an-item-claimed.md")
            swap(s3, "(A4, A5)", "(A4)")
            swap(os.path.join(c, "stories", "01-add-a-found-item.md"), "(A1, A5)", "(A1)")
        _, page = self.build(drop)
        row = re.search(r'<tr id="req-a5">(.*?)</tr>', page, re.S)
        self.assertIn("no scenario yet", row.group(1))

    def test_accepted_proposal_scenario(self):
        def add(c):
            line = 'Then "Grey wool scarf" is listed above "Blue umbrella" (A1)\n'
            swap(os.path.join(c, "stories", "02-see-whats-in-the-box.md"), line,
                 line + "3. Given the server is down, When anyone opens the board, Then it "
                        "says so (accepted P1, December 9th, 2026)\n")
        _, page = self.build(add)
        self.assertIn("Accepted P1", page)
        self.assertIn("December 9th, 2026", page)
        self.assertIn("02-3", page)

    def test_nothing_escapes(self):
        def evil(c):
            swap(os.path.join(c, "stories", "02-see-whats-in-the-box.md"), "# See what's in the box",
                 "# <script>alert(1)</script> & \"box\"")
            swap(os.path.join(c, "stories", "02-see-whats-in-the-box.md"),
                 'Then "Grey wool scarf" is listed above "Blue umbrella" (A1)',
                 "Then <img src=x onerror=alert(2)> is first (A1)")
            swap(os.path.join(c, "requirements", "data", "requirements.md"),
                 "**A1. The board on a phone shows what's in the box.**",
                 "**A1. The board shows \"<b>x</b>\" & more.**")
        p, page = self.build(evil)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("<script", page)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("<b>x</b>", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;box&quot;", page)
        self.assertIn("&lt;img src=x onerror=alert(2)&gt;", page)
        self.assertIn('title="The board shows &quot;&lt;b&gt;x&lt;/b&gt;&quot; &amp; more."', page)

    def test_no_story(self):
        def empty(c):
            for f in os.listdir(os.path.join(c, "stories")):
                if f[:1].isdigit():
                    os.remove(os.path.join(c, "stories", f))
        p, _ = self.build(empty)
        self.assertEqual(p.returncode, 1)
        self.assertIn("holds no story", p.stderr)

    def test_unknown_milestone(self):
        p, _ = self.build(milestone="9")
        self.assertEqual(p.returncode, 1)
        self.assertIn("no `## Milestone 9:`", p.stderr)

    def test_usage(self):
        p = subprocess.run([sys.executable, PAGE, "a"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
