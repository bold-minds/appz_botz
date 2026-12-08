"""Unit test: the standard checks' coverage default (contract, `standard/`): while the pending file names a flow, the
milestone is being built and coverage below COVERAGE_MIN is a warning; once no flow is pending, it fails. On a tiny Go
module at 66.7%, with `standard/scripts/checks.sh coverage`. No model; the module's own Go run, a second or two.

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

    def test_warning_while_a_flow_is_pending(self):
        code, out = self.coverage("TestAddAndSee\n")
        self.assertEqual(code, 0, out)
        self.assertIn("Go coverage 66.7% is below 80%; held back while flows-pending.txt names a flow", out)

    def test_failure_once_no_flow_is_pending(self):
        for pending in (None, "# every flow passes\n"):
            with self.subTest(pending=pending):
                code, out = self.coverage(pending)
                self.assertEqual(code, 1, out)
                self.assertIn("Go coverage 66.7% is below 80%. The least-covered functions:", out)


if __name__ == "__main__":
    unittest.main()
