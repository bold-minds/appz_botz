"""Unit test: the standard checks (contract, `standard/`): coverage below COVERAGE_MIN always fails; behavior and e2e
tests, Go test files tagged `behavior` and `e2e`, must pass; a repo with no README fails lint; install.sh adds an MIT LICENSE held by Bold Minds when the repo has
none and keeps its own; the Go lint fails a
camelCase JSON tag, a dropped error and a web framework but Fiber v3; the site's setup (Astro with Tailwind v4 by its
Vite plugin, the packages install.sh adds, Playwright run against Docker Compose's programs, the Taskfile's entry
points); and, with npm's registry and Docker with Compose v2 reachable, `fixtures/web/` set up by install.sh, its
steps passing and each broken one way failing the step that owns it, and a tiny Go program under Compose whose data
the restart empties before each scenario (the owner, December 10th, 2026, on Feedling PR 29: "I'm more accustom to
running the services via a Docker compose and then running the test against the real web server"). Tiny Go modules in
temporary folders; no model.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STANDARD = os.path.join(HERE, "..", "standard")
CHECKS = os.path.join(STANDARD, "scripts", "checks.sh")
LINT = os.path.join(STANDARD, ".golangci.yml")
GO_MOD = "module example.com/m\n\ngo 1.24\n"
CALC = "package calc\n\n// Add adds.\nfunc Add(a, b int) int {\n\tif a > 100 {\n\t\treturn a\n\t}\n\treturn a + b\n}\n"
CALC_TEST = ("package calc\n\nimport \"testing\"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(1, 2) != 3 {\n"
             "\t\tt.Fatal(\"1 + 2\")\n\t}\n}\n")


def text_of(*rel):
    with open(os.path.join(STANDARD, *rel), encoding="utf-8") as f:
        return f.read()


def checks(files, *steps):
    """The standard's checks.sh run with the steps given on a scratch git repo holding files ({path: text})."""
    with tempfile.TemporaryDirectory() as tmp:
        for rel, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(tmp, rel)) or tmp, exist_ok=True)
            with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                f.write(text)
        os.makedirs(os.path.join(tmp, "scripts"))
        shutil.copy(CHECKS, os.path.join(tmp, "scripts", "checks.sh"))
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        p = subprocess.run(["bash", "scripts/checks.sh", *steps], cwd=tmp, capture_output=True, text=True)
        return p.returncode, p.stdout


class Coverage(unittest.TestCase):
    def test_failure_below_the_minimum(self):
        code, out = checks({"go.mod": GO_MOD, "calc/calc.go": CALC, "calc/calc_test.go": CALC_TEST}, "coverage")
        self.assertEqual(code, 1, out)
        self.assertIn("Go coverage 66.7% is below 80%. The least-covered functions:", out)


TAGGED = ("//go:build {tag}\n\npackage calc_test\n\nimport (\n\t\"testing\"\n\n\t\"example.com/m/calc\"\n)\n\n"
          "func TestAddsLikeTheOffice(t *testing.T) {{\n\tif calc.Add(2, 2) != {sum} {{\n\t\tt.Fatal(\"2 + 2\")\n\t}}\n}}\n")


class TaggedTests(unittest.TestCase):
    """Behavior and e2e tests: Go test files starting `//go:build behavior` or `//go:build e2e`, each run by its step."""

    def run_tag(self, tag, sum_):
        return checks({"go.mod": GO_MOD, "calc/calc.go": CALC, "calc/calc_test.go": CALC_TEST,
                       f"{tag}/calc_test.go": TAGGED.format(tag=tag, sum=sum_)}, tag)

    def test_a_passing_test_passes(self):
        for tag in ("behavior", "e2e"):
            code, out = self.run_tag(tag, "4")
            self.assertEqual(code, 0, out)
            self.assertIn(f"✅ go: {tag} tests", out)

    def test_a_failing_test_fails(self):
        for tag in ("behavior", "e2e"):
            code, out = self.run_tag(tag, "5")
            self.assertEqual(code, 1, out)
            self.assertIn("--- FAIL: TestAddsLikeTheOffice", out)


class Docs(unittest.TestCase):
    def test_no_readme_fails_lint(self):
        code, out = checks({}, "lint")
        self.assertEqual(code, 1, out)
        self.assertIn("❌ docs: README.md", out)
        code, out = checks({"README.md": "# m\n\nStart it with `task run`.\n"}, "lint")
        self.assertEqual(code, 0, out)


class License(unittest.TestCase):
    """install.sh adds the owner's open-source license, MIT held by Bold Minds, when the repo has none (the owner,
    December 10th, 2026, on PR 2: "Looking for OSS level quality README"), and keeps the repo's own."""

    def install(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in files.items():
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            p = subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), tmp], capture_output=True, text=True)
            with open(os.path.join(tmp, "LICENSE"), encoding="utf-8") as f:
                return p.returncode, p.stdout, f.read()

    def test_a_repo_with_none_gets_mit_held_by_bold_minds_this_year(self):
        code, out, text = self.install({})
        self.assertEqual(code, 0, out)
        self.assertIn("added  LICENSE", out)
        year = subprocess.run(["date", "+%Y"], capture_output=True, text=True).stdout.strip()
        self.assertTrue(text.startswith(f"MIT License\n\nCopyright (c) {year} Bold Minds\n\nPermission is hereby"), text)
        self.assertNotIn("<year>", text)

    def test_a_repo_with_its_own_keeps_it(self):
        code, out, text = self.install({"LICENSE": "Apache License 2.0\n"})
        self.assertEqual(code, 0, out)
        self.assertIn("kept   LICENSE", out)
        self.assertEqual(text, "Apache License 2.0\n")


@unittest.skipUnless(shutil.which("golangci-lint"), "golangci-lint isn't on the PATH")
class GoLint(unittest.TestCase):
    """The standard's Go lint: snake_case JSON tags (the owner, November 19th, 2026: "snake_case for every JSON field,
    browser-facing APIs included"), no error dropped to quiet a linter and Fiber v3 as the web framework (the owner,
    December 9th, 2026, on PR 2: "Go with your picks")."""

    def lint(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            files = {"go.mod": "module example.com/feeds\n\ngo 1.24\n", ".golangci.yml": text_of(".golangci.yml"),
                     **files}
            for rel, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)) or tmp, exist_ok=True)
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            p = subprocess.run(["golangci-lint", "run", "./..."], cwd=tmp, capture_output=True, text=True,
                               env={**os.environ, "GOFLAGS": "-mod=mod", "GOPROXY": "off"})
            return p.returncode, p.stdout + p.stderr

    def tagged(self, tag):
        return self.lint({"feeds.go": "// Package feeds is a probe.\npackage feeds\n\n// Feed is one feed.\n"
                                      f"type Feed struct {{\n\tName string `json:\"{tag}\"`\n}}\n"})

    def test_snake_case_passes(self):
        code, out = self.tagged("feed_name")
        self.assertEqual(code, 0, out)

    def test_camel_case_fails(self):
        code, out = self.tagged("feedName")
        self.assertNotEqual(code, 0, out)
        self.assertIn("json(snake): got 'feedName' want 'feed_name' (tagliatelle)", out)

    def test_a_dropped_error_fails(self):
        code, out = self.lint({"feeds.go": "// Package feeds is a probe.\npackage feeds\n\nimport \"io\"\n\n"
                                           "// Say writes a reply.\nfunc Say(w io.Writer) {\n"
                                           "\t_, _ = io.WriteString(w, \"not found\")\n}\n"})
        self.assertNotEqual(code, 0, out)
        self.assertIn("(errcheck)", out)

    def test_a_web_framework_but_fiber_v3_fails(self):
        code, out = self.lint({
            "go.mod": "module example.com/feeds\n\ngo 1.24\n\nrequire github.com/gofiber/fiber/v2 v2.0.0\n\n"
                      "replace github.com/gofiber/fiber/v2 => ./v2\n",
            "v2/go.mod": "module github.com/gofiber/fiber/v2\n\ngo 1.24\n",
            "v2/fiber.go": "// Package fiber stands in for Fiber v2.\npackage fiber\n\n// Name names it.\n"
                           "const Name = \"fiber\"\n",
            "feeds.go": "// Package feeds is a probe.\npackage feeds\n\nimport \"github.com/gofiber/fiber/v2\"\n\n"
                        "// Name is the framework's name.\nconst Name = fiber.Name\n"})
        self.assertNotEqual(code, 0, out)
        self.assertIn("Fiber v3 (github.com/gofiber/fiber/v3) is the web framework (depguard)", out)


    STUTTER = ("// Package subscriptions is a probe.\npackage subscriptions\n\n"
               "// {name} is a set of subscriptions.\ntype {name} struct{{}}\n")

    def test_a_name_that_stutters_fails(self):
        """An exported name that starts with its package's name says it twice (revive's `exported`; a name that is
        only the package's name is not one it flags)."""
        code, out = self.lint({"subscriptions.go": self.STUTTER.format(name="SubscriptionsStore")})
        self.assertNotEqual(code, 0, out)
        self.assertIn("will be used as subscriptions.SubscriptionsStore by other packages, and that stutters", out)
        self.assertIn("(revive)", out)
        code, out = self.lint({"subscriptions.go": self.STUTTER.format(name="Store")})
        self.assertEqual(code, 0, out)

    # testify, stood in for by a module of the same path (the lint reads names and paths, and no network is needed)
    TESTIFY = {"go.mod": "module example.com/feeds\n\ngo 1.24\n\nrequire github.com/stretchr/testify v1.11.1\n\n"
                         "replace github.com/stretchr/testify => ./testify\n",
               "testify/go.mod": "module github.com/stretchr/testify\n\ngo 1.24\n",
               "testify/assert/assert.go": "// Package assert stands in for testify's.\npackage assert\n\n"
                                           "// TestingT is what a test hands over.\ntype TestingT interface{ Errorf(string, ...any) }\n\n"
                                           "// Equal compares.\nfunc Equal(t TestingT, expected, actual any, msg ...any) bool {\n"
                                           "\treturn expected == actual\n}\n"}

    def test_testify_used_the_wrong_way_round_fails(self):
        test = ("package feeds_test\n\nimport (\n\t\"testing\"\n\n\t\"github.com/stretchr/testify/assert\"\n)\n\n"
                "func TestIt(t *testing.T) {{\n\tgot := 2 + 3\n\tassert.Equal(t, {a}, {b})\n}}\n")
        code, out = self.lint({**self.TESTIFY, "feeds_test.go": test.format(a="got", b="5")})
        self.assertNotEqual(code, 0, out)
        self.assertIn("(testifylint)", out)
        code, out = self.lint({**self.TESTIFY, "feeds_test.go": test.format(a="5", b="got")})
        self.assertEqual(code, 0, out)


class SiteSetup(unittest.TestCase):
    """The site (the owner, December 8th, 2026: "I want to use Astro (and Svelte as needed) for the front-end and ...
    I don't want the front-end hosted via the golang backend service"; December 9th, 2026, Tailwind v4 wired as
    Astro's docs say, behavior tests in Gherkin; December 10th, 2026, its programs started by Docker Compose, not
    Playwright's webServer): an Astro program of its own."""

    def pins(self):
        p = subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), "--pins"], capture_output=True, text=True)
        return [(kind, *pin.rsplit("@", 1)) for kind, pin in (l.split(" ", 1) for l in p.stdout.splitlines())]

    def test_the_packages_are_exact_and_name_the_stack(self):
        pins = {name: version for _, name, version in self.pins()}
        for name in ("astro", "@astrojs/node", "@astrojs/svelte", "svelte", "tailwindcss", "@tailwindcss/vite",
                     "@astrojs/check", "vitest", "@vitest/coverage-v8", "@testing-library/dom", "@playwright/test",
                     "playwright-bdd", "eslint-plugin-astro", "prettier-plugin-astro", "typescript"):
            self.assertRegex(pins.get(name, ""), r"^\d+\.\d+\.\d+$", name)
        self.assertNotIn("@astrojs/tailwind", pins)

    def test_the_standards_go_modules_are_listed_in_one_place(self):
        p = subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), "--go"], capture_output=True, text=True)
        self.assertEqual(p.stdout.split(), ["github.com/gofiber/fiber/v3", "github.com/cucumber/godog", "github.com/stretchr/testify"])

    def test_tailwind_runs_as_astros_vite_plugin_and_astro_serves_itself(self):
        config = text_of("web", "astro.config.mjs")
        for want in ('import tailwindcss from "@tailwindcss/vite"', "vite: { plugins: [tailwindcss()], ssr: { noExternal: true } }",
                     'output: "server"', 'node({ mode: "standalone" })', "svelte()"):
            self.assertIn(want, config)

    def test_playwright_runs_against_the_compose_address_and_starts_nothing(self):
        config = text_of("web", "playwright.config.ts")
        self.assertNotIn("webServer:", re.sub(r"//[^\n]*", "", config))
        self.assertIn("process.env.SITE_URL", config)
        self.assertIn("defineBddConfig", config)
        self.assertIn('name: "e2e"', config)

    def test_compose_runs_each_program_from_a_pinned_multi_stage_image_on_a_tmpfs(self):
        compose = text_of("compose.yaml")
        self.assertIn("tmpfs:", compose)
        self.assertIn("healthcheck:", compose)
        for dockerfile in ("Dockerfile", os.path.join("web", "Dockerfile")):
            froms = re.findall(r"^FROM (\S+)", text_of(dockerfile), re.M)
            self.assertGreaterEqual(len(froms), 2, dockerfile)
            for image in froms:
                if image not in ("deps", "build"):
                    self.assertRegex(image, r"^[a-z0-9./-]+:[\w.-]+@sha256:[0-9a-f]{64}$", dockerfile)
        for line in compose.splitlines():
            if "image:" in line:
                self.assertRegex(line, r"@sha256:[0-9a-f]{64}")

    def test_the_ci_workflow_checks_for_compose_v2(self):
        workflow = text_of(".github", "workflows", "checks.yml")
        self.assertIn("runs-on: ubuntu-24.04", workflow)
        self.assertIn("docker compose version", workflow)

    def test_the_taskfile_has_the_entry_points_and_no_others(self):
        tasks = re.findall(r"^  ([a-z0-9-]+):", text_of("Taskfile.yml").split("\ntasks:\n", 1)[1], re.M)
        self.assertEqual(sorted(tasks), sorted(["setup", "run", "validate", "lint", "build", "unit", "behavior", "e2e",
                                                "coverage"]))

    def test_nothing_in_the_standard_embeds_or_serves_the_site_from_go(self):
        for root, _, files in os.walk(STANDARD):
            for f in files:
                body = text_of(os.path.relpath(os.path.join(root, f), STANDARD))
                for banned in ("go:embed", "embed.FS", "http.FileServer"):
                    self.assertNotIn(banned, body, f)


def can_install():
    if not all(shutil.which(x) for x in ("node", "npm", "git")):
        return False
    try:
        return subprocess.run(["npm", "view", "astro", "version"], capture_output=True, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


@unittest.skipUnless(can_install(), "node, npm, git and the npm registry are needed")
class SiteRuns(unittest.TestCase):
    """A tiny Astro site (fixtures/web/) set up by install.sh, its steps run as CI runs them: they pass, the Taskfile's
    `run` still a FILL-ME (the checks check the code, not the builder), and each way to break it fails its step."""

    @classmethod
    def setUpClass(cls):
        # The folder ends in "_" on purpose: Compose's default project name would then give an image name Docker
        # refuses; the standard's scripts name the project themselves, so it still comes up.
        cls.dir = tempfile.mkdtemp(prefix="write-code-web-", suffix="_")
        shutil.copytree(os.path.join(HERE, "fixtures", "web"), cls.dir, dirs_exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=cls.dir, check=True)
        subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), cls.dir], check=True, capture_output=True)
        subprocess.run(["npx", "playwright", "install", "chromium"], cwd=os.path.join(cls.dir, "web"),
                       capture_output=True)
        subprocess.run(["git", "add", "-A"], cwd=cls.dir, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def steps(self, *steps):
        p = subprocess.run(["bash", "scripts/checks.sh", *steps], cwd=self.dir, capture_output=True, text=True)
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

    def test_the_site_passes_lint_build_unit_behavior_and_e2e(self):
        code, out = self.steps("lint", "build", "unit", "behavior", "e2e")
        self.assertEqual(code, 0, out)
        for want in ("✅ web: behavior tests (playwright-bdd)", "✅ web: e2e tests (playwright)"):
            self.assertIn(want, out)

    def test_legacy_svelte_syntax_fails_the_build(self):
        code, out = self.broken("web/src/components/Counter.svelte",
                                lambda t: t.replace("let count = $state(0);", "export let count = 0;"), "build")
        self.assertEqual(code, 1, out)
        self.assertIn("in runes mode", out)

    def test_a_type_error_fails_astro_check(self):
        code, out = self.broken("web/src/lib/greeting.ts", lambda t: "const n: number = 'a';\n" + t, "build")
        self.assertEqual(code, 1, out)
        self.assertIn("❌ web: astro check", out)

    def test_an_unformatted_astro_file_fails_prettier(self):
        code, out = self.broken("web/src/pages/index.astro", lambda t: t.replace("<h1 ", "<h1   "), "lint")
        self.assertEqual(code, 1, out)
        self.assertIn("index.astro", out)

    def test_an_enum_fails_eslint(self):
        code, out = self.broken("web/src/lib/greeting.ts", lambda t: t + "\nexport enum Mood {\n  Calm,\n}\n", "lint")
        self.assertEqual(code, 1, out)
        self.assertIn("Use a union of string literals", out)

    def test_a_component_unlike_its_snapshot_fails_the_unit_step(self):
        code, out = self.broken("web/src/components/Banner.astro", lambda t: t.replace("<h2", "<h3").replace("</h2",
                                                                                                         "</h3"), "unit")
        self.assertEqual(code, 1, out)
        self.assertIn("❌ web: unit tests (vitest)", out)

    def test_a_failing_scenario_fails_the_behavior_step(self):
        code, out = self.broken("web/features/home.feature", lambda t: t.replace("count 1", "count 2"), "behavior")
        self.assertEqual(code, 1, out)
        self.assertIn("home counts a press", out)

    def test_a_failing_journey_fails_the_e2e_step(self):
        code, out = self.broken("web/e2e/home.spec.ts", lambda t: t.replace("Hello, web", "Hello, nobody"), "e2e")
        self.assertEqual(code, 1, out)
        self.assertIn("home greets in the brand colour and counts", out)

    def test_a_program_that_does_not_come_up_fails_the_step_and_runs_no_test(self):
        code, out = self.broken("web/Dockerfile", lambda t: t.replace("dist/server/entry.mjs", "dist/server/none.mjs"),
                                "behavior")
        self.assertEqual(code, 1, out)
        self.assertIn("❌ compose: programs up", out)
        self.assertNotIn("playwright-bdd", out.replace("⏭️  tests: the programs did not come up", ""))

    def test_programs_sh_runs_one_scenario_against_the_programs(self):
        p = subprocess.run(["bash", "scripts/programs.sh", "sh", "-c", "cd web && npx bddgen && "
                            "npx playwright test --project behavior --grep 'home counts a press'"],
                           cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("home counts a press", p.stdout)

    def test_the_programs_are_taken_down_after_the_tests(self):
        self.steps("behavior")
        p = subprocess.run(["docker", "compose", "ps", "--all", "-q"], cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(p.stdout.strip(), "")


PROGRAM = '''// Package main is a tiny program: POST /add keeps a line in -data, GET /count says how many there are.
package main

import (
	"context"
	"flag"
	"fmt"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
)

func main() {
	addr := flag.String("addr", ":8080", "address")
	data := flag.String("data", "data", "folder")
	flag.Parse()
	file := filepath.Join(*data, "items")
	mux := http.NewServeMux()
	mux.HandleFunc("POST /add", func(w http.ResponseWriter, _ *http.Request) {
		f, err := os.OpenFile(file, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
		if err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		defer f.Close()
		fmt.Fprintln(f, "x")
	})
	mux.HandleFunc("GET /count", func(w http.ResponseWriter, _ *http.Request) {
		b, _ := os.ReadFile(file)
		fmt.Fprint(w, len(b)/2)
	})
	srv := &http.Server{Addr: *addr, Handler: mux}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, os.Interrupt)
	defer stop()
	go func() { <-ctx.Done(); _ = srv.Shutdown(context.Background()) }()
	_ = srv.ListenAndServe()
}
'''
# Two scenarios of one Go behavior test file: the first adds an item, the second wants the program empty again.
GO_BEHAVIOR = '''//go:build behavior

package behavior_test

import (
	"io"
	"net/http"
	"os/exec"
	"strings"
	"testing"
)

const program = "http://127.0.0.1:4398"

func reset(t *testing.T) {
	t.Helper()
	RESET
}

func count(t *testing.T) string {
	t.Helper()
	res, err := http.Get(program + "/count")
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	b, _ := io.ReadAll(res.Body)
	return string(b)
}

func TestFirstScenarioAdds(t *testing.T) {
	reset(t)
	res, err := http.Post(program+"/add", "text/plain", strings.NewReader(""))
	if err != nil {
		t.Fatal(err)
	}
	res.Body.Close()
	if got := count(t); got != "1" {
		t.Fatalf("count %s, want 1", got)
	}
}

func TestSecondScenarioStartsEmpty(t *testing.T) {
	reset(t)
	if got := count(t); got != "0" {
		t.Fatalf("count %s, want 0", got)
	}
}
'''
RESET = ('for _, args := range [][]string{{"restart", "--timeout", "1", "program"}, '
         '{"up", "--wait", "--no-build", "--no-recreate", "program"}} {\n'
         '\t\tif out, err := exec.Command("docker", append([]string{"compose"}, args...)...).CombinedOutput(); '
         'err != nil {\n\t\t\tt.Fatal(string(out))\n\t\t}\n\t}')


@unittest.skipUnless(shutil.which("docker") and subprocess.run(["docker", "compose", "version"],
                                                              capture_output=True).returncode == 0,
                     "Docker with Compose v2 is needed")
class ComposeProgram(unittest.TestCase):
    """A Go program under Compose (the owner, December 10th, 2026: "I'm more accustom to running the services via a
    Docker compose and then running the test against the real web server"): install.sh --compose adds its Dockerfile
    and compose.yaml, the behavior step brings it up, each scenario restarts it on empty data, and nothing in the
    program is there for tests."""

    @classmethod
    def setUpClass(cls):
        # Compose names the project, and so its images, after the folder: a random temp name can hold "_" next to
        # the "-" Compose adds, which Docker refuses as an image name; so the app sits in a folder of plain letters.
        cls.root = tempfile.mkdtemp(prefix="write-code-compose-")
        cls.dir = os.path.join(cls.root, "exp" + format(int.from_bytes(os.urandom(4), "big"), "x"))
        os.makedirs(cls.dir)
        for rel, text in {"go.mod": "module example.com/exp\n\ngo 1.26\n", "cmd/app/main.go": PROGRAM,
                          "README.md": "# exp\n\nStart it with `task run`.\n"}.items():
            os.makedirs(os.path.dirname(os.path.join(cls.dir, rel)), exist_ok=True)
            with open(os.path.join(cls.dir, rel), "w", encoding="utf-8") as f:
                f.write(text)
        subprocess.run(["git", "init", "-q"], cwd=cls.dir, check=True)
        cls.install = subprocess.run(["bash", os.path.join(STANDARD, "install.sh"), cls.dir, "--compose"],
                                     capture_output=True, text=True)
        # the foundation's fill: the program service as the standard writes it, the site service left out
        path = os.path.join(cls.dir, "compose.yaml")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        cls.compose = text[:text.index("  site:")]
        with open(path, "w", encoding="utf-8") as f:
            f.write(cls.compose)
        cls.write("behavior/behavior_test.go", GO_BEHAVIOR.replace("RESET", RESET))

    @classmethod
    def write(cls, rel, text):
        os.makedirs(os.path.dirname(os.path.join(cls.dir, rel)), exist_ok=True)
        with open(os.path.join(cls.dir, rel), "w", encoding="utf-8") as f:
            f.write(text)
        subprocess.run(["git", "add", "-A"], cwd=cls.dir, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["docker", "compose", "down", "--volumes", "--remove-orphans"], cwd=cls.dir,
                       capture_output=True)
        shutil.rmtree(cls.root, ignore_errors=True)

    def behavior(self):
        env = {**os.environ, "GOFLAGS": "-mod=mod", "GOPROXY": "off"}
        p = subprocess.run(["bash", "scripts/checks.sh", "behavior"], cwd=self.dir, capture_output=True, text=True,
                           env=env)
        return p.returncode, p.stdout

    def test_install_adds_the_dockerfile_and_compose_yaml_for_a_go_program(self):
        for added in ("added  Dockerfile", "added  .dockerignore", "added  compose.yaml", "added  scripts/programs.sh"):
            self.assertIn(added, self.install.stdout)
        self.assertRegex(self.install.stdout, r"compose\.yaml:\d+:.*FILL-ME")
        self.assertNotIn("web/Dockerfile", self.install.stdout)

    def test_each_scenario_starts_on_empty_data_and_the_programs_come_down(self):
        code, out = self.behavior()
        self.assertEqual(code, 0, out)
        self.assertIn("✅ compose: programs up", out)
        self.assertIn("✅ go: behavior tests (godog)", out)
        ps = subprocess.run(["docker", "compose", "ps", "--all", "-q"], cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(ps.stdout.strip(), "")

    def test_programs_sh_runs_one_test_against_the_programs_and_takes_them_down(self):
        env = {**os.environ, "GOFLAGS": "-mod=mod", "GOPROXY": "off"}
        run = ["bash", "scripts/programs.sh", "go", "test", "-tags", "behavior", "-count=1", "-run",
               "TestSecondScenarioStartsEmpty", "-v", "./behavior"]
        p = subprocess.run(run, cwd=self.dir, capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("--- PASS: TestSecondScenarioStartsEmpty", p.stdout)
        ps = subprocess.run(["docker", "compose", "ps", "--all", "-q"], cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(ps.stdout.strip(), "")
        os.remove(os.path.join(self.dir, "compose.yaml"))
        try:
            p = subprocess.run(run, cwd=self.dir, capture_output=True, text=True, env=env)
        finally:
            self.write("compose.yaml", self.compose)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no configuration file provided", p.stdout + p.stderr)

    def test_without_the_restart_the_second_scenario_sees_the_first_ones_data(self):
        path = os.path.join(self.dir, "behavior", "behavior_test.go")
        with open(path, encoding="utf-8") as f:
            original = f.read()
        try:
            self.write("behavior/behavior_test.go", GO_BEHAVIOR.replace("RESET", "_ = exec.Command"))
            code, out = self.behavior()
        finally:
            self.write("behavior/behavior_test.go", original)
        self.assertEqual(code, 1, out)
        self.assertIn("count 1, want 0", out)


if __name__ == "__main__":
    unittest.main()
