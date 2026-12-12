"""Rules of SKILL.md that no script can check, held by the words being there."""
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SKILL.md")


class Cost(unittest.TestCase):
    def setUp(self):
        with open(SKILL, encoding="utf-8") as f:
            self.text = f.read()

    def test_the_run_names_its_model(self):
        self.assertIn("Run on Sonnet at high effort: whoever starts this skill names that model", self.text)
        self.assertIn("Step 4's address-review round runs in this session, so on the same model", self.text)


if __name__ == "__main__":
    unittest.main()
