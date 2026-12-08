"""Unit test: the plugin README's `Needs skillz` line says truly which skills call which skillz skill: each clause names
one `skillz:<skill>` and, in backticks, every skill of the README's list whose SKILL.md names it, and no other; every
skillz skill those SKILL.md files name has its clause. No model; instant.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Readme(unittest.TestCase):
    def test_needs_skillz_line_true(self):
        text = read(os.path.join(PLUGIN, "README.md"))
        listed = re.findall(r"^- `([a-z]+-[a-z]+)` - ", text, re.M)
        self.assertTrue(listed)
        calls = {}
        for s in listed:
            for x in set(re.findall(r"skillz:([a-z]+-[a-z]+)", read(os.path.join(PLUGIN, "skills", s, "SKILL.md")))):
                calls.setdefault(x, set()).add(s)
        line = next(l for l in text.splitlines() if l.startswith("**Needs `skillz` installed.**"))
        said = {}
        for clause in line.split("**", 2)[2].split(";"):
            named = re.findall(r"`skillz:([a-z]+-[a-z]+)`", clause)
            self.assertEqual(len(named), 1, f"one skillz skill per clause: {clause!r}")
            said[named[0]] = set(re.findall(r"`([a-z]+-[a-z]+)`", clause))
        self.assertEqual(said, calls)


if __name__ == "__main__":
    unittest.main()
