"""Unit test: the standard checks' defaults (contract, `standard/`): coverage below COVERAGE_MIN always fails, a
pending file naming a behavior test or not; a behavior test of real components together (tagged attach) that the pending
file names must still fail, and one it doesn't name must pass. On a tiny Go module at 66.7%, with
`standard/scripts/checks.sh coverage` and `attach`. No model; the module's own Go run, a second or two.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.join(HERE, "..", "standard", "scripts", "checks.sh")
FILES = {
    "go.mod": "module example.com/m\n\ngo 1.24\n",
    "calc/calc.go": "package calc\n\n// Add adds.\nfunc Add(a, b int) int {\n\tif a > 100 {\n\t\treturn a\n\t}\n"
                    "\treturn a + b\n}\n",
    "calc/calc_test.go": "package calc\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(1, 2) != 3 {\n"
                         "\t\tt.Fatal(\"1 + 2\")\n\t}\n}\n",
}


class Coverage(unittest.TestCase):
    def coverage(self, pending):
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in FILES.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            os.makedirs(os.path.join(tmp, "scripts"))
            shutil.copy(CHECKS, os.path.join(tmp, "scripts", "checks.sh"))
            if pending:
                with open(os.path.join(tmp, "flows-pending.txt"), "w", encoding="utf-8") as f:
                    f.write(pending)
            p = subprocess.run(["bash", "scripts/checks.sh", "coverage"], cwd=tmp, capture_output=True, text=True,
                               env={**os.environ, "NO_COLOR": "1"})
            return p.returncode, p.stdout

    def test_failure_whatever_is_pending(self):
        for pending in (None, "# every behavior test passes\n", "TestAddAndSee\n"):
            with self.subTest(pending=pending):
                code, out = self.coverage(pending)
                self.assertEqual(code, 1, out)
                self.assertIn("Go coverage 66.7% is below 80%. The least-covered functions:", out)


ATTACH = {
    "go.mod": "module example.com/m\n\ngo 1.24\n",
    "calc/calc.go": "package calc\n\n// Add adds.\nfunc Add(a, b int) int {\n\treturn a + b\n}\n",
    "calc/calc_test.go": "package calc\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(1, 2) != 3 {\n"
                         "\t\tt.Fatal(\"1 + 2\")\n\t}\n}\n",
    "attach/calc_test.go": "//go:build attach\n\npackage attach_test\n\nimport (\n\t\"testing\"\n\n\t\"example.com/m/calc\"\n)\n\n"
                           "func TestAddsLikeTheOffice(t *testing.T) {\n\tif calc.Add(2, 2) != {sum} {\n"
                           "\t\tt.Fatal(\"2 + 2\")\n\t}\n}\n",
}


class Attach(unittest.TestCase):
    def attach(self, sum_, pending):
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in ATTACH.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write(text.replace("{sum}", sum_))
            os.makedirs(os.path.join(tmp, "scripts"))
            shutil.copy(CHECKS, os.path.join(tmp, "scripts", "checks.sh"))
            if pending:
                with open(os.path.join(tmp, "flows-pending.txt"), "w", encoding="utf-8") as f:
                    f.write(pending)
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
            p = subprocess.run(["bash", "scripts/checks.sh", "attach"], cwd=tmp, capture_output=True, text=True,
                               env={**os.environ, "NO_COLOR": "1"})
            return p.returncode, p.stdout

    def test_a_passing_test_passes(self):
        code, out = self.attach("4", None)
        self.assertEqual(code, 0, out)

    def test_a_failing_test_fails(self):
        code, out = self.attach("5", None)
        self.assertEqual(code, 1, out)
        self.assertIn("TestAddsLikeTheOffice fails", out)

    def test_a_failing_test_the_pending_file_names_is_expected(self):
        code, out = self.attach("5", "TestAddsLikeTheOffice\n")
        self.assertEqual(code, 0, out)
        self.assertIn("red, as flows-pending.txt expects: TestAddsLikeTheOffice", out)

    def test_a_passing_test_the_pending_file_names_fails(self):
        code, out = self.attach("4", "TestAddsLikeTheOffice\n")
        self.assertEqual(code, 1, out)
        self.assertIn("TestAddsLikeTheOffice passes now: take it off flows-pending.txt", out)


LINT = os.path.join(HERE, "..", "standard", ".golangci.yml")
TAGGED = ("// Package feeds is a probe.\npackage feeds\n\n// Feed is one feed.\ntype Feed struct {\n"
          "\tName string `json:\"{tag}\"`\n}\n")


@unittest.skipUnless(shutil.which("golangci-lint"), "golangci-lint isn't on the PATH")
class JSONNames(unittest.TestCase):
    """The standard's Go lint: every JSON field's tag snake_case (the owner, November 19th, 2026: "snake_case for
    every JSON field, browser-facing APIs included"; references/code.md)."""

    def lint(self, tag):
        with tempfile.TemporaryDirectory() as tmp:
            files = {"go.mod": "module example.com/feeds\n\ngo 1.24\n", "feeds.go": TAGGED.replace("{tag}", tag)}
            with open(LINT, encoding="utf-8") as f:
                files[".golangci.yml"] = f.read().replace("FILL-ME/module/path", "example.com/feeds")
            for rel, text in files.items():
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            p = subprocess.run(["golangci-lint", "run", "./..."], cwd=tmp, capture_output=True, text=True)
            return p.returncode, p.stdout + p.stderr

    def test_snake_case_passes(self):
        code, out = self.lint("feed_name")
        self.assertEqual(code, 0, out)

    def test_camel_case_fails(self):
        code, out = self.lint("feedName")
        self.assertNotEqual(code, 0, out)
        self.assertIn("json(snake): got 'feedName' want 'feed_name' (tagliatelle)", out)


if __name__ == "__main__":
    unittest.main()
