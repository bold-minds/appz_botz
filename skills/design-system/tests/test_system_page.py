"""Unit test: system_page.py puts each level's drawing in the page only as an image, so nothing inside a drawing can
run; it shows Level 1, then each Level 2, each picture before its flow table, then Built with, the data, how it
runs and how it's tested; and the endpoints of a service's API, from design-api's api-<service>.md beside system.md,
are tabs in the card of the component serving them, after the API's rules and its error shape."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "system_page.py")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "data")
DRAWINGS = ("level-1.svg", "level-2-web-app.svg", "level-2-feedling-program.svg")

BAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script>'
       '<a href="javascript:alert(2)"><rect onload="alert(3)" width="5" height="5"/></a>'
       '<foreignObject><div onclick="alert(4)">x</div></foreignObject></svg>')


def build(tmp, bad=None):
    shutil.copy(os.path.join(FEEDLING, "system.md"), tmp)
    for d in DRAWINGS:
        if d == bad:
            with open(os.path.join(tmp, d), "w", encoding="utf-8") as f:
                f.write(BAD)
        else:
            shutil.copy(os.path.join(FEEDLING, d), tmp)
    out = os.path.join(tmp, "system.html")
    subprocess.run([sys.executable, SCRIPT, os.path.join(tmp, "system.md"), out], check=True, capture_output=True)
    with open(out, encoding="utf-8") as f:
        return f.read()


class TestSystemPage(unittest.TestCase):
    def test_drawing_cannot_run(self):
        for d in DRAWINGS:
            with self.subTest(d), tempfile.TemporaryDirectory() as tmp:
                page = build(tmp, d)
                self.assertEqual(page.count('<img class="drawing" src="data:image/svg+xml;base64,'), 3)
                for bad in ("alert(", "onload=", "onclick=", "javascript:", "<foreignObject", "<svg"):
                    self.assertNotIn(bad, page, bad)

    def test_request_example_as_sent(self):
        """An HTTP example request reads as it is sent: path params filled in, query on the URL, the rest as a body."""
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(os.path.join(FEEDLING, "api-feedling-program.md"), tmp)
            page = build(tmp)
        self.assertIn('<span class="verb get">GET</span> /api/items?unread=true&amp;sort=newest</code>', page)
        self.assertIn('<span class="verb delete">DELETE</span> /api/feeds/orbit-notes</code>', page)
        self.assertRegex(page, r'<span class="verb patch">PATCH</span> /api/items/i-4097\n\n<span class="jp">\{')

    def test_order(self):
        """Level 1's picture, its flows; each Level 2's picture, its flows; then the rest, in that order."""
        with tempfile.TemporaryDirectory() as tmp:
            page = build(tmp)
        marks = ['id="level-1"', 'class="drawing"', 'class="flows"', 'id="level-2-web-app"', 'class="drawing"',
                 'class="flows"', 'id="level-2-feedling-program"', 'class="drawing"', 'class="flows"',
                 'id="built-with"', 'id="data"', 'id="runs"', 'id="tested"']
        at = 0
        for m in marks:
            i = page.find(m, at)
            self.assertGreaterEqual(i, 0, f"{m} after {at}")
            at = i + 1


def build_found(tmp, api=None):
    """The revise case's frozen system (its routes serve the four endpoints of its API, from design-api), the API
    changed by api when given; api returning None takes the API away."""
    src = os.path.join(HERE, "cases", "revise-found-it", "case", "system", "data")
    for n in os.listdir(src):
        shutil.copy(os.path.join(src, n), tmp)
    if api:
        p = os.path.join(tmp, "api-items-program.md")
        with open(p, encoding="utf-8") as f:
            text = api(f.read())
        if text is None:
            os.remove(p)
        else:
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)
    out = os.path.join(tmp, "system.html")
    subprocess.run([sys.executable, SCRIPT, os.path.join(tmp, "system.md"), out], check=True, capture_output=True)
    with open(out, encoding="utf-8") as f:
        return f.read()


class TestEndpointTabs(unittest.TestCase):
    """A component's endpoints are tabs in its card: one per endpoint, its method and path on the tab, the ARIA tab
    pattern; each panel its request and response as tables, its examples laid out, how it fails."""

    def setUp(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.page = build_found(tmp)

    def test_tabs_in_the_component_card(self):
        import re
        card = self.page[self.page.index("<h3>routes</h3>"):]
        card = card[:card.index("</article>")]
        self.assertEqual(self.page.count('role="tablist"'), 1)
        self.assertIn('role="tablist"', card)
        tabs = re.findall(r'<button type="button" role="tab" id="([^"]+)" aria-controls="([^"]+)" aria-selected="(\w+)" '
                          r'tabindex="(-?\d)">(.*?)</button>', card)
        self.assertEqual([re.sub(r"<[^>]+>", " ", t[4]).split() for t in tabs],
                         [["GET", "/items"], ["POST", "/items"], ["GET", "/items/{id}/photo"],
                          ["PATCH", "/items/{id}"]])
        self.assertEqual([(t[2], t[3]) for t in tabs], [("true", "0")] + [("false", "-1")] * 3)
        for i, (tid, pid, sel, _, _) in enumerate(tabs):
            panel = re.search(r'<div role="tabpanel" id="' + re.escape(pid) + r'" aria-labelledby="' + re.escape(tid)
                              + r'" tabindex="0" class="panel"( hidden)?>', card)
            self.assertTrue(panel, pid)
            self.assertEqual(bool(panel.group(1)), i > 0, pid)

    def test_panel_tables_examples_fails(self):
        card = self.page[self.page.index('id="panel-items-program-routes-1"'):]
        card = card[:card.index('role="tabpanel"', 10)]
        self.assertEqual(card.count('<table class="fields"'), 2)  # request and response
        for cell in ('<code>what</code>', '<td role="cell" class="ft">string</td>', '<span class="req">required</span>',
                     '<span class="opt">optional</span>', "What it is"):
            self.assertIn(cell, card)
        self.assertIn('<span class="jk">&quot;what&quot;</span>: <span class="js">&quot;A blue umbrella&quot;</span>',
                      card)  # laid out, two spaces a level
        self.assertIn('<span class="jp">{</span>\n  <span class="jk">', card)
        self.assertIn('<span class="st">422</span><code class="ec">invalid</code>', card)  # a failure, its code
        self.assertIn('<h5>Response <span class="ok">201</span></h5>', card)  # the response's status
        first = self.page[self.page.index('id="panel-items-program-routes-0"'):]
        self.assertIn('<span class="par">items[].<wbr></span>id', first)  # a nested field under its parent
        self.assertIn("Nothing is sent.", first)  # Request: none.
        photo = self.page[self.page.index('id="panel-items-program-routes-2"'):]
        self.assertIn('<code>id <span class="loc">in the path</span></code>', photo)  # where a field goes

    def test_api_rules_and_errors_in_the_card(self):
        """The API's rules, its one error shape and its codes sit in the serving component's card, before its tabs."""
        card = self.page[self.page.index("<h3>routes</h3>"):]
        card = card[:card.index("</article>")]
        at = [card.index(m) for m in ('class="api"', "How its API works", '<ul class="rules">',
                                      "When something fails", '<code class="ec">not_found</code>', 'role="tablist"')]
        self.assertEqual(at, sorted(at))
        self.assertIn('<span class="rest dflt">default</span>', card)  # a rule's rest
        self.assertNotIn('class="api"', self.page[:self.page.index("<h3>routes</h3>")])

    def test_keyboard_script_in_the_page(self):
        """One small script written in the page, nothing fetched; it moves between tabs with the arrow keys, Home and
        End. How it behaves in a browser is looked at headless when the page changes."""
        import re
        self.assertEqual(self.page.count("<script"), 1)
        self.assertFalse(re.search(r"<script[^>]*\bsrc\s*=", self.page))
        for key in ("ArrowRight", "ArrowLeft", "Home", "End", "aria-selected", ".hidden", "tabIndex"):
            self.assertIn(key, self.page)

    def test_no_endpoints_no_tabs(self):
        """A system with no API beside it has no tabs, no API rules and no script."""
        with tempfile.TemporaryDirectory() as tmp:
            page = build_found(tmp, lambda api: None)
        self.assertNotIn('role="tab', page)
        self.assertNotIn('class="api"', page)
        self.assertNotIn("<script", page)


if __name__ == "__main__":
    unittest.main()
