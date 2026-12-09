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


STANDARD = os.path.join(HERE, "..", "standard")


def text_of(*rel):
    with open(os.path.join(STANDARD, *rel), encoding="utf-8") as f:
        return f.read()


class WebSetup(unittest.TestCase):
    """The standard's web page (the owner, December 8th, 2026: "I want to use Astro (and Svelte as needed) for the
    front-end and ... I don't want the front-end hosted via the golang backend service"): an Astro project with the
    Svelte integration and the Node adapter in standalone mode, its own program, apart from any Go program."""

    def pins(self, which):
        p = subprocess.run(["bash", CHECKS, which], capture_output=True, text=True)
        return [l.rsplit("@", 1) for l in p.stdout.split()]

    def test_the_pins_are_exact_and_name_the_astro_stack(self):
        pins = dict(self.pins("pins"))
        for name in ("astro", "@astrojs/node", "@astrojs/svelte", "svelte", "@astrojs/check", "vitest",
                     "@vitest/coverage-v8", "eslint-plugin-astro", "eslint-plugin-svelte", "prettier-plugin-astro",
                     "prettier-plugin-svelte", "@playwright/test", "typescript-eslint", "typescript"):
            self.assertRegex(pins.get(name, ""), r"^\d+\.\d+\.\d+$", name)
        self.assertEqual(sorted(n for n, _ in self.pins("runtime-pins")),
                         ["@astrojs/node", "@astrojs/svelte", "astro", "svelte"])

    def test_astro_serves_itself_through_the_node_adapter_in_standalone_mode(self):
        config = text_of("web", "astro.config.mjs")
        for want in ('output: "server"', 'node({ mode: "standalone" })', "svelte()"):
            self.assertIn(want, config)

    def test_the_taskfile_installs_builds_and_starts_the_page_by_itself(self):
        taskfile = text_of("Taskfile.yml")
        for want in ("\n  web-install:", "\n  web-build:", "\n  web-start:", "npm ci", "astro build",
                     "node dist/server/entry.mjs"):
            self.assertIn(want, taskfile)

    def test_nothing_in_the_standard_embeds_or_serves_the_page_from_go(self):
        for root, _, files in os.walk(STANDARD):
            for f in files:
                body = text_of(os.path.relpath(os.path.join(root, f), STANDARD))
                for banned in ("go:embed", "embed.FS", "http.FileServer"):
                    self.assertNotIn(banned, body, f)

    def test_the_lint_and_the_formatter_know_astro_and_svelte(self):
        lint = text_of("web", "eslint.config.js")
        for want in ('from "eslint-plugin-astro"', 'from "eslint-plugin-svelte"', "astro.configs.recommended",
                     "svelte.configs.recommended"):
            self.assertIn(want, lint)
        prettier = text_of("web", ".prettierrc.json")
        self.assertIn("prettier-plugin-astro", prettier)
        self.assertIn("prettier-plugin-svelte", prettier)

    def test_install_sh_copies_the_astro_files_and_none_of_vite(self):
        script = text_of("install.sh")
        self.assertIn("astro.config.mjs", script)
        self.assertNotIn("vite.config", script)
        self.assertFalse(os.path.exists(os.path.join(STANDARD, "web", "vite.config.ts")))


def can_install():
    if not all(shutil.which(x) for x in ("node", "npm", "task", "git")):
        return False
    try:
        return subprocess.run(["npm", "view", "astro", "version"], capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


@unittest.skipUnless(can_install(), "node, npm, task, git and the npm registry are needed")
class WebRuns(unittest.TestCase):
    """A tiny Astro page (fixtures/web/) set up by install.sh, its steps run as CI runs them: it passes, and each way
    to break it fails the step that owns it."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="write-code-web-")
        shutil.copytree(os.path.join(HERE, "fixtures", "web"), cls.dir, dirs_exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=cls.dir, check=True)
        subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), cls.dir], check=True, capture_output=True)
        taskfile = os.path.join(cls.dir, "Taskfile.yml")
        with open(taskfile, encoding="utf-8") as f:
            text = f.read()
        text = text.replace("FILL-ME the command that builds and installs the app", "task web-build")
        text = text.replace("FILL-ME the command that starts the app", "task web-start")
        with open(taskfile, "w", encoding="utf-8") as f:
            f.write(text)
        subprocess.run(["git", "add", "-A"], cwd=cls.dir, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def steps(self, *steps):
        p = subprocess.run(["bash", "scripts/checks.sh", *steps], cwd=self.dir, capture_output=True, text=True,
                           env={**os.environ, "NO_COLOR": "1"})
        return p.returncode, p.stdout

    def broken(self, rel, change, *steps):
        """The steps run with one file changed (change(text) -> text), the file put back after."""
        path = os.path.join(self.dir, rel)
        with open(path, encoding="utf-8") as f:
            original = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(change(original))
        try:
            return self.steps(*steps)
        finally:
            with open(path, "w", encoding="utf-8") as f:
                f.write(original)

    def test_the_page_passes_install_lint_build_unit_tests_and_a_flow_on_its_own_server(self):
        code, out = self.steps("env", "lint", "build", "part", "flows")
        self.assertEqual(code, 0, out)
        self.assertIn("web: flows (playwright, on the built page and the installed build)", out)

    def test_legacy_svelte_syntax_fails_the_build(self):
        code, out = self.broken("web/src/components/Counter.svelte",
                                lambda t: t.replace("let count = $state(0);", "export let count = 0;"), "build")
        self.assertEqual(code, 1, out)
        self.assertIn("in runes mode", out)

    def test_a_type_error_fails_astro_check(self):
        code, out = self.broken("web/src/lib/greeting.ts", lambda t: "const n: number = 'a';\n" + t, "build")
        self.assertEqual(code, 1, out)
        self.assertIn("web: types (astro check)", out)
        self.assertIn("ts(2322)", out)

    def test_an_unformatted_astro_file_fails_prettier(self):
        code, out = self.broken("web/src/pages/index.astro", lambda t: t.replace("<h1>", "<h1   >"), "lint")
        self.assertEqual(code, 1, out)
        self.assertIn("index.astro", out)

    def test_an_enum_fails_eslint(self):
        code, out = self.broken("web/src/lib/greeting.ts", lambda t: t + "\nexport enum Mood {\n  Calm,\n}\n", "lint")
        self.assertEqual(code, 1, out)
        self.assertIn("Use a union of string literals", out)

    def test_a_failing_svelte_unit_test_fails_the_part_step(self):
        code, out = self.broken("web/src/components/Counter.test.ts", lambda t: t.replace('"count 1"', '"count 2"'),
                                "part")
        self.assertEqual(code, 1, out)
        self.assertIn("web: part tests (vitest)", out)

    def test_a_failing_behavior_test_fails_the_flows_step(self):
        code, out = self.broken("web/e2e/home.spec.ts", lambda t: t.replace("Hello, web", "Hello, nobody"), "flows")
        self.assertEqual(code, 1, out)
        self.assertIn("home greets and counts fails", out)


if __name__ == "__main__":
    unittest.main()
