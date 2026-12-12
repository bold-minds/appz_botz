"""Rules of SKILL.md that no script can check, held by the words being there."""
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SKILL.md")


class TasteContent(unittest.TestCase):
    def setUp(self):
        with open(SKILL, encoding="utf-8") as f:
            self.text = f.read()

    def test_taste_content_comes_from_an_approved_list(self):
        for words in ("never invented in a task",
                      "a list the owner approved first",
                      "a sourced proposal"):
            self.assertIn(words, self.text)

    def test_think_asks_it(self):
        self.assertIn("ship content that depends on the owner's taste", self.text)


class BuildAhead(unittest.TestCase):
    """The owner, December 12th, 2026: build ahead on a mock is a known pattern, used only when needed."""
    def setUp(self):
        with open(SKILL, encoding="utf-8") as f:
            self.text = f.read()

    def test_named_with_its_limit(self):
        for words in ("Build ahead on a mock: dependencies first is the default",
                      "Never plan a mock when a plain order works",
                      "every behavior test stays as planned"):
            self.assertIn(words, self.text)

    def test_think_asks_it(self):
        self.assertIn("If a plain order works, no mock.", self.text)


if __name__ == "__main__":
    unittest.main()
