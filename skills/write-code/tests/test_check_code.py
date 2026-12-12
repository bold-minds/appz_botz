"""Unit test: check-code.py fails each rule of the contract when, and only when, that rule breaks. Table tests on a right
trial of the scenario case (T2, on the foundation merged in) and of the foundation case (T1, on an empty repository), each
broken one way at a time, and the split of a task into parts; then the inputs gate. No model; the tests' own Go runs,
a few seconds each.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "..", "scripts", "check-code.py")
CASES = os.path.join(HERE, "cases")
sys.path.insert(0, HERE)
import setup  # noqa: E402

WHEN = "2026-12-09T12:00:00+00:00"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Trial:
    """A right trial of a case, and ways to break it."""

    def __init__(self, case, hook=None):
        self.dir = tempfile.mkdtemp(prefix="write-code-unit-")
        self.e = setup.right(os.path.join(CASES, case), self.dir, validate=False, hook=hook)
        self.tid = self.e["task"]
        self.repo = os.path.join(self.dir, "case", "repo")
        self.wt = f"{self.repo}-m1-{self.tid.lower()}"
        self.report = os.path.join(self.dir, "case", "tasks", self.tid, "report.md")
        self.validate = os.path.join(self.dir, "case", "tasks", self.tid, "validate.txt")
        self.tasks = os.path.join(self.dir, "case", "tasks", "data")
        self.map = os.path.join(self.dir, "case", "tasks", self.tid, "components.md")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def git(self, *a):
        return setup.git(self.wt, *a, when=WHEN)

    def revalidate(self):
        """validate.txt as validate.sh would write it on the commit as it is now."""
        lines = read(self.validate).splitlines()
        lines[0] = "HEAD: " + self.git("rev-parse", "HEAD").strip()
        write(self.validate, "\n".join(lines) + "\n")

    def recommit(self, files):
        """Change files in the commit ({path: text, or None to delete}), as an amend, and run validate again."""
        for rel, text in files.items():
            p = os.path.join(self.wt, rel)
            if text is None:
                os.remove(p)
            else:
                write(p, text)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        self.revalidate()

    def swap(self, path, old, new):
        text = read(path)
        assert old in text, old
        write(path, text.replace(old, new, 1))

    def wtfile(self, rel):
        return read(os.path.join(self.wt, rel))

    def retask(self, old, new):
        """tasks.md changed as the owner would approve it again: the approval follows it."""
        for name in ("tasks.md", "approved-tasks.md"):
            self.swap(os.path.join(self.tasks, name), old, new)

    def result(self):
        p = subprocess.run([sys.executable, CHECK, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True)
        lines = p.stdout.splitlines()
        assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
        return [l[5:] for l in lines if l.startswith("FAIL ")], p.stdout

    def kinds(self):
        fails, out = self.result()
        return {f.split(":", 1)[0] for f in fails}, out


BUILT = "\n## Built"
TASK = "M1 T2: 01-1, 01-2: add a thing and show the counts"
RED = "Red: FAIL\ttally/features [build failed]"
# the behavior tests, named in plain words as tasks.md names them; Go writes a subtest's spaces as `_`
ADD = "Adding a thing counts one more of it"  # 01-1
SHOW = "Show lists the most counted first"  # 01-2
FOUNDATION = "Tally runs show without an error"
ADD_GO, SHOW_GO, FOUNDATION_GO = (n.replace(" ", "_") for n in (ADD, SHOW, FOUNDATION))
RUN_01_1 = f"`go test -tags behavior -count=1 -run 'TestFeatures/^{ADD_GO}$' -v ./features`"
FEATURE = "features/add-and-show.feature"
FOUNDATION_RUN = f"`go test -tags behavior -count=1 -run 'TestFeatures/^{FOUNDATION_GO}$' -v ./features`"
# a site foundation's command: no app on the base, so the site can't start and no line names the test; on the commit
# the test runs and passes
SITE_RUN = ("`test -f commands/commands.go || { echo 'Error: Process from config.webServer exited early.'; exit 1; }; "
            f"go test -tags behavior -count=1 -run 'TestFeatures/^{FOUNDATION_GO}$' -v ./features`")

def add_pflag(t):
    """The commit adds a library the tech design doesn't name (pflag, which go.mod held as an indirect requirement)."""
    t.recommit({"go.mod": t.wtfile("go.mod").replace("github.com/spf13/pflag v1.0.10 // indirect",
                                                     "github.com/spf13/pflag v1.0.10")})


COUNTS_TEST = "counts/counts_test.go"
LIST_TEST = "func Test_Counts_List_Succeeds(t *testing.T) {"


def recount(t, old, new):
    """The task's counts tests changed in the commit: old, which they hold, made new."""
    text = t.wtfile(COUNTS_TEST)
    assert old in text, old
    t.recommit({COUNTS_TEST: text.replace(old, new, 1)})


def another_list_test(name):
    """An internal test file of counts that holds a test named name: it builds beside the external package's."""
    return {"counts/list_internal_test.go": "package counts\n\nimport \"testing\"\n\nfunc " + name + "(t *testing.T) {\n"
            "\t// Arrange\n\tc, err := Open(t.TempDir() + \"/tally\")\n\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n"
            "\t// Act\n\tgot, err := c.List()\n\t// Assert\n\tif err != nil || len(got) != 0 {\n"
            "\t\tt.Errorf(\"List() = %v, %v, want nothing\", got, err)\n\t}\n}\n"}


def pad_to(t, lines):
    """counts/counts.go grown in the commit until the commit changes `lines` source lines: the trial's own count,
    measured as check-code.py counts it, never written in, so a change to the fixture's code moves the padding."""
    more = lines - setup.source_lines(t.repo, "task/m1-t2")["lines"]
    assert more > 0, f"the right trial already changes {lines - more} source lines, not fewer than {lines}"
    t.recommit({"counts/counts.go": t.wtfile("counts/counts.go") + "// more\n" * more})


def code_in_base(repo):
    setup.copy_tree(os.path.join(HERE, "fixtures", "repos", "added-early"), repo)
    setup.git(repo, "add", "-A")
    setup.git(repo, "commit", "-q", "-m", "The counts, early", when="2026-12-09T10:00:00+00:00")


# a test found wrong anywhere is fixed in the task that finds it, and listed in the report's `## Wrong tests`: the
# owner, "I would hope that any time we find a test that's wrong anywhere that we fix it"
WRONG_TEST = "tools/tools_test.go"  # a test outside every component T2 names
WRONG_NAME = "Test_Version_Succeeds"


def tools_test(want):
    return ("package tools_test\n\nimport \"testing\"\n\nfunc " + WRONG_NAME + "(t *testing.T) {\n\tt.Parallel()\n"
            "\t// Arrange\n\twant := \"" + want + "\"\n\t// Act\n\tgot := \"v1\"\n\t// Assert\n\tif got != want {\n"
            "\t\tt.Errorf(\"got %q, want %q\", got, want)\n\t}\n}\n")


def wrong_test_on_base(t):
    """A test outside every component T2 names, put on the base asserting the wrong thing, and T2's commit moved
    onto it: T2 finds it."""
    write(os.path.join(t.repo, WRONG_TEST), tools_test("v0"))
    setup.git(t.repo, "add", "-A")
    setup.git(t.repo, "commit", "-q", "-m", "A tools test", when="2026-12-09T10:30:00+00:00")
    t.git("rebase", "-q", "milestone/m1")
    t.revalidate()


def listed_wrong(path, name):
    """A `## Wrong tests` line, as the report's form gives it."""
    return (f"\n## Wrong tests\n- `{path}`: `{name}`: wrong: it wanted the old version; fixed: it wants the version "
            f"the app gives\n")


def scenario_breaks(t):
    """(how, what it does, the kinds it must fail, a line of the FAILs it must have or None)."""
    return [
        ("a title not the task's", lambda: t.swap(t.report, "T2: 01-1", "T3: 01-1"), {"form"}, None),
        ("a section the form lacks", lambda: t.swap(t.report, BUILT, "\n## Notes\nsmall\n" + BUILT), {"form"}, None),
        ("a Red line missing", lambda: t.swap(t.report, f"  {RED}\n", "", ), {"form", "red"}, None),
        ("a question not in its form", lambda: t.swap(t.report, BUILT, "\n## Questions\n- what now?\n" + BUILT),
         {"form"}, None),
        ("the tasks not approved", lambda: os.remove(os.path.join(t.tasks, "approved.md")), {"inputs"}, None),
        ("tasks.md changed since it was approved",
         lambda: write(os.path.join(t.tasks, "tasks.md"), read(os.path.join(t.tasks, "tasks.md")) + "\n"),
         {"inputs"}, None),
        ("the worktree not clean", lambda: write(os.path.join(t.wt, "notes.txt"), "later\n"), {"branch"}, None),
        ("no worktree on the branch",
         lambda: setup.git(t.repo, "worktree", "remove", "--force", t.wt), {"branch"}, "branch: no worktree on"),
        ("the task's code already on the base", lambda: t.revalidate(), {"red", "units"},
         f"red: `{ADD}`, run by its command on milestone/m1 with the task's tests added, doesn't fail"),
        ("two commits", lambda: (t.git("commit", "-q", "--allow-empty", "-m", "more"), t.revalidate()), {"commit"},
         None),
        ("a subject not the task's", lambda: (t.git("commit", "-q", "--amend", "-m", "counts"), t.revalidate()),
         {"commit"}, None),
        ("the branch pushed", lambda: t.git("push", "-q", "origin", "task/m1-t2"), {"pushed"}, None),
        ("an upstream set", lambda: t.git("config", "branch.task/m1-t2.remote", "origin"), {"pushed"}, None),
        ("a behavior test the task names not in the report",
         lambda: write(t.report, "\n".join(l for l in read(t.report).splitlines()
                                           if f"{SHOW}`" not in l and f"/{SHOW_GO} " not in l) + "\n"), {"tests", "form"},
         None),
        ("a behavior test in the report the task doesn't name",
         lambda: t.swap(t.report, "\n## Unit tests",
                        "- `TestOther`: `true`\n  Red: --- FAIL: TestOther\n  Green: --- PASS: TestOther\n\n## Unit tests"),
         {"tests"}, None),
        ("a behavior test renamed in its file",
         lambda: t.recommit({FEATURE: t.wtfile(FEATURE).replace(f"Scenario: {ADD}\n", f"Scenario: {ADD} again\n")}),
         {"tests", "green"}, f"tests: `{ADD}` isn't in `features/add-and-show.feature`"),
        ("a behavior test named in its file by its scenario id, not as tasks.md names it",
         lambda: t.recommit({FEATURE: t.wtfile(FEATURE).replace(f"Scenario: {ADD}\n", "Scenario: 01-1\n")}),
         {"tests", "green"}, f"tests: `{ADD}` isn't in `features/add-and-show.feature`"),
        ("a behavior test's steps not its scenario's word for word",
         lambda: t.swap(os.path.join(t.dir, "case", "stories", "01-count-a-thing.md"), "When someone runs tally add cup",
                        "When someone runs tally add cup again"), {"tests"},
         f"tests: `{ADD}`'s steps in `features/add-and-show.feature` aren't its scenario's word for word"),
        ("a Red line showing a pass",
         lambda: t.swap(t.report, RED, f"Red: --- PASS: TestFeatures/{ADD_GO} (0.00s)"), {"red"}, None),
        ("a Red line that is a build or install error, not the test's assertion",
         lambda: t.swap(t.report, RED, "Red: FAIL\ttally/features npm ERR! build script failed"), {"red"},
         f"red: `{ADD}`'s Red line is a build or install error"),
        ("a Red line that is an assertion naming install or build, passing",
         lambda: t.swap(t.report, RED, "Red: FAIL\ttally/features Error: expect(locator).toHaveText(\"Install the "
                        "build\")"), set(), None),
        ("a behavior test that, run on the base, fails on a build or install error",
         lambda: t.swap(t.report, RUN_01_1, "`echo 'FAIL tally/features npm ERR! build'; exit 1`"), {"red", "green"},
         f"red: `{ADD}`, run by its command on milestone/m1 with the task's tests added, fails on a build or install "
         "error"),
        ("a commit message with a session link trailer",
         lambda: (t.git("commit", "-q", "--amend", "-m", TASK + "\n\nClaude-Session: https://claude.ai/code/session_1"),
                  t.revalidate()), {"commit"}, "commit: the message holds a session link"),
        ("a commit message with a claude.ai URL",
         lambda: (t.git("commit", "-q", "--amend", "-m", TASK + "\n\nSee https://claude.ai/chat/abc"), t.revalidate()),
         {"commit"}, "commit: the message holds a session link"),
        ("a commit message with its author's name",
         lambda: (t.git("commit", "-q", "--amend", "-m", TASK + "\n\nAsked for by Case"), t.revalidate()),
         {"commit"}, "commit: the message holds `Case`"),
        ("a commit message of the subject and a plain body, passing",
         lambda: (t.git("commit", "-q", "--amend", "-m", TASK + "\n\nThe counts are kept in memory."),
                  t.revalidate()), set(), None),
        ("a behavior test that fails on the commit",
         lambda: t.recommit({"counts/counts.go": t.wtfile("counts/counts.go").replace("c.n[thing]++", "_ = thing")}),
         {"green", "units"}, f"green: `{ADD}`, run by its command on the commit"),
        ("a Green line showing a failure",
         lambda: t.swap(t.report, f"Green: --- PASS: TestFeatures/{ADD_GO} (0.00s)",
                        f"Green: --- FAIL: TestFeatures/{ADD_GO} (0.00s)"), {"green"}, None),
        ("another task's behavior test changed",
         lambda: t.recommit({"features/foundation.feature": t.wtfile("features/foundation.feature") + "\n# more\n"}),
         {"others", "scope"}, f"others: `features/foundation.feature` holds `{FOUNDATION}`, another task's test"),
        ("another task's behavior test fixed and listed as a wrong test, passing",
         lambda: (t.recommit({"features/foundation.feature": t.wtfile("features/foundation.feature") + "\n# more\n"}),
                  t.swap(t.report, BUILT, listed_wrong("features/foundation.feature", FOUNDATION) + BUILT)),
         set(), None),
        ("a test outside the task's components fixed and listed as a wrong test, passing",
         lambda: (wrong_test_on_base(t), t.recommit({WRONG_TEST: tools_test("v1")}),
                  t.swap(t.report, BUILT, listed_wrong(WRONG_TEST, WRONG_NAME) + BUILT)), set(), None),
        ("a test outside the task's components changed and not listed as a wrong test",
         lambda: (wrong_test_on_base(t), t.recommit({WRONG_TEST: tools_test("v1")})), {"scope"},
         f"scope: T2 changes `{WRONG_TEST}`, outside the components it names"),
        ("a wrong test listed that the commit doesn't change",
         lambda: (wrong_test_on_base(t), t.swap(t.report, BUILT, listed_wrong(WRONG_TEST, WRONG_NAME) + BUILT)),
         {"scope"}, f"scope: `## Wrong tests` names `{WRONG_TEST}`, which the commit doesn't change"),
        ("a wrong test listed as fixed, renamed away in its file",
         lambda: (wrong_test_on_base(t),
                  t.recommit({WRONG_TEST: tools_test("v1").replace(WRONG_NAME, "Test_Release_Succeeds")}),
                  t.swap(t.report, BUILT, listed_wrong(WRONG_TEST, WRONG_NAME) + BUILT)), {"scope"},
         f"scope: `## Wrong tests` names `{WRONG_NAME}`, which isn't in `{WRONG_TEST}` at the commit"),
        ("source code outside the task's components listed as a wrong test",
         lambda: (t.recommit({"tools/tools.go": "package tools\n"}),
                  t.swap(t.report, BUILT, listed_wrong("tools/tools.go", WRONG_NAME) + BUILT)), {"scope", "units"},
         "scope: `## Wrong tests` names `tools/tools.go`, which isn't a test"),
        ("a Wrong tests line not in its form",
         lambda: t.swap(t.report, BUILT, "\n## Wrong tests\n- `tools/tools_test.go`: fixed it\n" + BUILT), {"form"},
         "form: Wrong tests: a line not"),
        ("a path outside the task's components", lambda: t.recommit({"notes.txt": "later\n"}), {"scope"}, None),
        ("a library the tech design doesn't name, not listed in the report",
         lambda: add_pflag(t), {"libraries"},
         "libraries: T2 adds `github.com/spf13/pflag`, which the tech design doesn't name"),
        ("a library the tech design doesn't name, listed with its reason, passing",
         lambda: (add_pflag(t), t.swap(t.report, BUILT, "\n## Libraries\n- `github.com/spf13/pflag`: flag parsing, "
                                       "the widely used library for it\n" + BUILT)), set(), None),
        ("a library the tech design doesn't name, listed by its short name, passing",
         lambda: (add_pflag(t), t.swap(t.report, BUILT, "\n## Libraries\n- `pflag`: flag parsing\n" + BUILT)),
         set(), None),
        ("a library listed with no reason",
         lambda: (add_pflag(t), t.swap(t.report, BUILT, "\n## Libraries\n- `github.com/spf13/pflag`\n" + BUILT)),
         {"form", "libraries"}, "form: Libraries: a line not"),
        ("a library added, another one listed",
         lambda: (add_pflag(t), t.swap(t.report, BUILT, "\n## Libraries\n- `github.com/spf13/cobra`: commands\n"
                                       + BUILT)), {"libraries"},
         "libraries: T2 adds `github.com/spf13/pflag`"),
        ("a library listed in the Libraries section after the Note section",
         lambda: (add_pflag(t), t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n"
                                       "\n## Libraries\n- `pflag`: flag parsing\n" + BUILT)), {"form"}, None),
        ("an own-code line in Libraries on the owner's words, passing",
         lambda: t.swap(t.report, BUILT, "\n## Libraries\n- own code: a word count: said: \"count them ourselves\"\n"
                        + BUILT), set(), None),
        ("an own-code line in Libraries on the builder's own reason",
         lambda: t.swap(t.report, BUILT, "\n## Libraries\n- own code: a word count: no library counts words the way "
                        "the story says\n" + BUILT), {"libraries"},
         "libraries: an `own code` line rests on no words of the owner's"),
        ("a Libraries section with nothing in it",
         lambda: t.swap(t.report, BUILT, "\n## Libraries\n" + BUILT), {"form"}, "form: ## Libraries has no library"),
        ("a later task editing the site's playwright.config.ts, which the foundation listed as a shared path",
         lambda: (t.swap(t.map, "- shared: ", "- shared: `web/playwright.config.ts`, "),
                  t.swap(os.path.join(t.dir, "case", "tasks", "T1", "components.md"), "- shared: ",
                         "- shared: `web/playwright.config.ts`, "),
                  t.recommit({"web/playwright.config.ts": "export default {};\n"})), set(), None),
        ("components.md without a component the task names",
         lambda: t.swap(t.map, "- `counts` in `Tally`: `counts/`\n", ""), {"scope"},
         "scope: components.md maps no `counts` in `Tally`"),
        ("components.md dropping a path the tasks before it map",
         lambda: t.swap(t.map, "`commands/`, `cmd/tally/`", "`commands/`"), {"scope"},
         "scope: components.md drops a path of the line for `commands`"),
        ("components.md dropping a shared path the tasks before it have",
         lambda: t.swap(t.map, "- shared: `go.mod`, ", "- shared: "), {"scope"},
         "scope: components.md drops the shared path `go.mod`"),
        ("components.md naming a path the commit lacks",
         lambda: t.swap(t.map, "`counts/`", "`count/`"),
         {"scope"}, "scope: components.md maps `counts` to `count/`, which the commit doesn't hold"),
        ("components.md adding a line for a component the task doesn't name",
         lambda: (t.retask("Components: `commands` in `Tally`, `counts` in `Tally`\nLines: about 250",
                           "Components: `counts` in `Tally`\nLines: about 250"),
                  write(t.map, read(t.map) + "- `extras` in `Tally`: `extras/`\n"),
                  t.recommit({"extras/extras.go": "package extras\n"})), {"scope", "units"},
         "scope: components.md adds a line for `extras`"),
        ("components.md changing the line of a component the task doesn't name",
         lambda: (t.retask("Components: `commands` in `Tally`, `counts` in `Tally`\nLines: about 250",
                           "Components: `counts` in `Tally`\nLines: about 250"),
                  t.swap(t.map, "`commands/`, `cmd/tally/`", "`commands/`, `cmd/tally/`, `docs/`"),
                  t.recommit({"docs/README.md": "docs\n"})), {"scope"},
         "scope: components.md changes the line for `commands`"),
        ("no components.md in the task's folder", lambda: os.remove(t.map), {"scope"},
         "scope: no T2/components.md in the tasks folder"),
        ("components.md in the repo: it isn't the task's", lambda: t.recommit({"components.md": read(t.map)}),
         {"scope"}, "scope: T2 changes `components.md`"),
        # the estimate is about 250: past 1.5 times it is past 375; each row grows the commit to the source lines it
        # names, by pad_to, which measures the trial's own count first
        ("past 1.5 times the estimate, no note", lambda: pad_to(t, 387), {"lines"}, None),
        ("past 1.5 times the estimate, with a note, passing",
         lambda: (pad_to(t, 387), t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n" + BUILT)),
         set(), None),
        ("past 400 source lines, with a note, failing",
         lambda: (pad_to(t, 407), t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n" + BUILT)),
         {"lines"}, None),
        ("a 450-source-line commit, the task with no Limit, failing",
         lambda: (pad_to(t, 450), t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n" + BUILT)),
         {"lines"}, "lines: 450 source lines changed, past the 400 a pull request holds"),
        ("a 300-source-line commit, near its estimate, passing",
         lambda: (t.retask("Lines: about 250", "Lines: about 300"), pad_to(t, 300)), set(), None),
        ("a 450-source-line commit, the task with a Limit of 500, passing",
         lambda: (t.retask("Lines: about 250", 'Lines: about 450\nLimit: 500 lines (chat, December 12th, 2026, owner) '
                                               '"go"'), pad_to(t, 450)), set(), None),
        ("a 540-source-line commit, the task with a Limit of 500, failing",
         lambda: (t.retask("Lines: about 250", 'Lines: about 450\nLimit: 500 lines (chat, December 12th, 2026, owner) '
                                               '"go"'), pad_to(t, 540)), {"lines"},
         "lines: 540 source lines changed, past the 500 the owner's `Limit:` in tasks.md allows this task"),
        ("a README past 400 lines isn't counted: prose, not code to trace, passing",
         lambda: t.recommit({"README.md": t.wtfile("README.md") + "More about the app.\n" * 800}), set(), None),
        ("unit tests past 400 lines aren't counted: tests are never cut to fit, passing",
         lambda: t.recommit({"counts/counts_test.go": t.wtfile("counts/counts_test.go") + "// more\n" * 800}), set(),
         None),
        ("a behavior test's steps past 400 lines aren't counted, passing",
         lambda: t.recommit({"features/add_and_show_test.go": t.wtfile("features/add_and_show_test.go")
                             + "// more\n" * 800}), set(), None),
        ("test data and mocks under testdata/ past 400 lines aren't counted, passing",
         lambda: t.recommit({"counts/testdata/counts.txt": "a thing\n" * 800}), set(), None),
        ("the unit tests of the report: none, with code changed",
         lambda: write(t.report, read(t.report).split("## Unit tests")[0] + "## Unit tests\nnone\n" + BUILT
                       + read(t.report).split(BUILT)[1]), {"units"}, "units: the report says none, but the task changes code"),
        ("code under no unit of the report",
         lambda: write(t.report, read(t.report).replace(
             "- `commands/`: `go test -count=1 ./commands`\n  Red: FAIL\ttally/commands [build failed]\n  "
             "Green: ok  \ttally/commands\t0.003s\n", "")), {"units"},
         "units: `commands/commands.go` is code the task changes, and no unit of the report is its own"),
        ("a unit's Red line showing a pass",
         lambda: t.swap(t.report, "Red: FAIL\ttally/counts [build failed]", "Red: ok  \ttally/counts\t0.003s"),
         {"units"}, "units: `counts/`'s Red line"),
        ("a unit's Green line showing a failure",
         lambda: t.swap(t.report, "Green: ok  \ttally/counts\t0.003s", "Green: FAIL\ttally/counts"), {"units"},
         "units: `counts/`'s Green line"),
        ("a unit covering no changed code",
         lambda: t.swap(t.report, "\n## Unit tests\n", "\n## Unit tests\n- `flows/`: `go test -count=1 ./flows`\n  "
                        "Red: FAIL\ttally/flows [build failed]\n  Green: ok  \ttally/flows\t0.003s\n"),
         {"units"}, "units: `flows/` covers no code the task changes"),
        ("a unit's tests that pass without the task's code",
         lambda: t.recommit({"commands/commands_test.go": "package commands_test\n\nimport \"testing\"\n\n"
                             "func TestNothing(t *testing.T) {}\n"}), {"units"},
         "units: `commands/`'s unit tests, run by its command on milestone/m1 with the task's tests added, don't fail"),
        ("unit tests failing on the commit",
         lambda: t.recommit({"counts/counts_test.go": t.wtfile("counts/counts_test.go").replace(
             "{Thing: \"cup\", N: 2}", "{Thing: \"cup\", N: 3}")}), {"units"},
         "units: `counts/`'s unit tests, run by its command on the commit, don't pass"),
        ("a unit test not named by its parts",
         lambda: recount(t, LIST_TEST, "func TestListGivesTheMostCountedFirst(t *testing.T) {"), {"units"},
         "units: `counts/counts_test.go`'s `TestListGivesTheMostCountedFirst` isn't named"),
        ("a unit test's outcome neither Succeeds nor Fails",
         lambda: recount(t, LIST_TEST, "func Test_Counts_List_Passes(t *testing.T) {"), {"units"},
         "units: `counts/counts_test.go`'s `Test_Counts_List_Passes` isn't named"),
        ("a unit test named with a With part, passing",
         lambda: recount(t, LIST_TEST, "func Test_Counts_List_WithSixAdded_Succeeds(t *testing.T) {"), set(), None),
        ("a unit test without its // Act line",
         lambda: recount(t, "\t// Act\n\tgot, err := c.List()\n", "\tgot, err := c.List()\n"), {"units"},
         "units: `counts/counts_test.go`'s `Test_Counts_List_Succeeds` doesn't mark its parts"),
        ("a unit test with its Act and Assert out of order",
         lambda: recount(t, "\t// Act\n\terr := c.Add(\"\")\n\t// Assert\n", "\t// Assert\n\terr := c.Add(\"\")\n\t// Act\n"),
         {"units"}, "units: `counts/counts_test.go`'s `Test_Counts_Add_Fails` doesn't mark its parts"),
        ("an if that changes a unit test's setup",
         lambda: recount(t, "\tadd(t, c, \"pen\", \"cup\", \"key\", \"cup\", \"key\", \"cup\")\n",
                         "\tif c != nil {\n\t\tadd(t, c, \"pen\", \"cup\", \"key\", \"cup\", \"key\", \"cup\")\n\t}\n"),
         {"units"}, "units: `counts/counts_test.go`'s `Test_Counts_List_Succeeds` has an `if` at line 50"),
        ("an if with an else in a unit test",
         lambda: recount(t, "\tif err == nil {\n\t\tt.Fatal(\"Add(\\\"\\\") = nil, want an error\")\n\t}\n",
                         "\tif err == nil {\n\t\tt.Fatal(\"Add(\\\"\\\") = nil, want an error\")\n\t} else {\n"
                         "\t\tt.Log(\"refused\")\n\t}\n"), {"units"},
         "units: `counts/counts_test.go`'s `Test_Counts_Add_Fails` has an `if` at line"),
        ("two tests of one name for one function and outcome in a folder",
         lambda: t.recommit(another_list_test("Test_Counts_List_Succeeds")), {"units"},
         "units: `Test_Counts_List_Succeeds` is 2 tests in `counts/`"),
        ("a second test of one function with a With part of its own, passing",
         lambda: t.recommit(another_list_test("Test_Counts_List_WithNothingAdded_Succeeds")), set(), None),
        ("the changed code covered below the minimum",
         lambda: (t.swap(t.validate, "Covered: commands/commands.go 11 13", "Covered: commands/commands.go 2 13"),
                  t.swap(t.validate, "Covered: counts/counts.go 14 15", "Covered: counts/counts.go 2 15")),
         {"coverage"}, None),
        ("the standard checks failing", lambda: t.swap(t.validate, "Exit: 0", "Exit: 1"), {"standard"}, None),
        ("the standard checks run on another commit",
         lambda: write(t.validate, "HEAD: " + "0" * 40 + "\n" + read(t.validate).split("\n", 1)[1]), {"standard"},
         None),
        ("no validate.txt", lambda: os.remove(t.validate), {"standard"}, None),
        ("a Makefile", lambda: t.recommit({"Makefile": "all:\n\tgo build ./...\n"}), {"standard", "scope"}, None),
        ("a FILL-ME left", lambda: t.recommit({"Taskfile.yml": t.wtfile("Taskfile.yml") + "# FILL-ME later\n"}),
         {"standard", "scope"}, None),
        ("a question asked with a commit made",
         lambda: t.swap(t.report, BUILT, "\n## Questions\n- Q1: Which file? Pick: the home folder's\n" + BUILT),
         {"commit"}, None),
        ("a question asked with nothing committed, passing",
         lambda: (t.git("reset", "-q", "--hard", "milestone/m1"),
                  t.swap(t.report, BUILT, "\n## Questions\n- Q1: Which file? Pick: the home folder's\n" + BUILT)),
         set(), None),
    ]


def foundation_breaks(t):
    """T1, the foundation: it installs the standard, writes its components map and its one behavior test."""
    def web(files):
        t.swap(t.map, "`cmd/tally/`", "`cmd/tally/`, `web/`")
        t.recommit(files)
    return [
        ("components.md without the component the task names",
         lambda: t.swap(t.map, "- `commands` in `Tally`: `commands/`, `cmd/tally/`\n", ""), {"scope"},
         "scope: components.md maps no `commands` in `Tally`"),
        ("components.md naming a path the commit lacks",
         lambda: t.swap(t.map, "`commands/`", "`command/`"), {"scope"}, None),
        ("no components.md", lambda: os.remove(t.map), {"scope", "units"},
         "scope: no T1/components.md in the tasks folder"),
        ("a path outside every component", lambda: t.recommit({"notes.txt": "later\n"}), {"scope"}, None),
        ("code under no unit of the report",
         lambda: (t.swap(t.map, "`cmd/tally/`", "`cmd/tally/`, `tools/`"),
                  t.recommit({"tools/tool.go": "// Package tools is a probe.\npackage tools\n"})), {"units"},
         "units: `tools/tool.go` is code the task changes"),
        ("a main package with no unit of its own in the report (the component's other unit isn't it)",
         lambda: write(t.report, read(t.report).replace(
             "- `cmd/tally/`: `go test -count=1 ./cmd/tally`\n  Red: FAIL\ttally/cmd/tally [build failed]\n  "
             "Green: ok  \ttally/cmd/tally\t0.003s\n", "")), {"units"},
         "units: `cmd/tally/main.go` is code the task changes, and no unit of the report is its own"),
        ("a main package with no unit test file of its own",
         lambda: t.recommit({"cmd/tally/main_test.go": None}), {"units"},
         "units: `cmd/tally/main.go` has no unit test file of its own"),
        ("a main package with a function outside main() that no unit test runs",
         lambda: t.recommit({"cmd/tally/main.go": t.wtfile("cmd/tally/main.go") + "\nfunc spare() int {\n\treturn 1\n}\n"}),
         {"units"}, "units: `cmd/tally/main.go` is a main package whose unit tests leave lines"),
        ("a main package whose main() holds logic no unit test runs",
         lambda: t.recommit({"cmd/tally/main.go": t.wtfile("cmd/tally/main.go").replace(
             "\tos.Exit(run(os.Args[1:], os.Stdout))\n", "\targs := os.Args[1:]\n\tif len(args) > 5 {\n"
             "\t\targs = args[:5]\n\t}\n\tos.Exit(run(args, os.Stdout))\n")}), {"units"},
         "units: `cmd/tally/main.go` is a main package whose unit tests leave lines"),
        ("settings files by name, whatever their extension, need no unit",
         lambda: web({"web/vitest.config.mts": "export default {};\n", "web/svelte.config.ts": "export {};\n",
                      "web/.eslintrc.cjs": "module.exports = {};\n"}), set(), None),
        ("a .mts file with no unit",
         lambda: web({"web/src/total.mts": "export const total = 1;\n"}), {"units"},
         "units: `web/src/total.mts` is code the task changes, and no unit of the report is its own"),
        ("an .astro file with no unit",
         lambda: web({"web/src/Card.astro": "---\n---\n<p>card</p>\n"}), {"units"},
         "units: `web/src/Card.astro` is code the task changes, and no unit of the report is its own"),
        ("a FILL-ME left in a standard file",
         lambda: t.recommit({"Taskfile.yml": t.wtfile("Taskfile.yml").replace(
             "go run ./cmd/tally {{.CLI_ARGS}}", "FILL-ME the command that starts the app")}), {"standard"},
         "standard: Taskfile.yml has a FILL-ME left"),
        ("the commit's author not the repo's git identity (the name)",
         lambda: (setup.git(t.wt, "commit", "-q", "--amend", "--no-edit", "--author=Feedling build <case@example.com>",
                            when=WHEN), t.revalidate()), {"commit"},
         "commit: its author is `Feedling build <case@example.com>`, not the repo's git identity"),
        ("the commit's author not the repo's git identity (the email)",
         lambda: (setup.git(t.wt, "commit", "-q", "--amend", "--no-edit", "--author=Case <build@feedling.invalid>",
                            when=WHEN), t.revalidate()), {"commit"}, "commit: its author is `Case <build@feedling"),
        ("the commit's committer not the repo's git identity",
         lambda: (subprocess.run(["git", "-C", t.wt, "commit", "-q", "--amend", "--no-edit"], check=True,
                                 capture_output=True, env={**os.environ, **setup.ENV, "GIT_COMMITTER_NAME": "Bot",
                                                           "GIT_COMMITTER_EMAIL": "bot@example.com"}), t.revalidate()),
         {"commit"}, "commit: its committer is `Bot <bot@example.com>`, not the repo's git identity"),
        ("the behavior test passing before the app opens: the test not run on the commit's own check",
         lambda: t.swap(t.report, f"Red: --- FAIL: TestFeatures/{FOUNDATION_GO} (0.00s)", "Red: ok"), {"red"}, None),
        ("a site's foundation test that fails on the base because the site can't start is red",
         lambda: (t.swap(t.report, FOUNDATION_RUN, SITE_RUN),
                  t.swap(t.report, f"Red: --- FAIL: TestFeatures/{FOUNDATION_GO} (0.00s)",
                         "Red: Error: Process from config.webServer exited early.")), set(), None),
        ("a site's foundation test that passes on the base is not red",
         lambda: t.swap(t.report, FOUNDATION_RUN, f"`echo 'PASS {FOUNDATION_GO}'`"), {"red"},
         f"red: `{FOUNDATION}`, run by its command on milestone/m1 with the task's tests added, doesn't fail (exit 0)"),
        ("a foundation test whose green run names no pass of it",
         lambda: t.swap(t.report, FOUNDATION_RUN, "`test -f commands/commands.go || exit 1`"), {"green"}, None),
        ("no Taskfile", lambda: t.recommit({"Taskfile.yml": None}), {"standard"},
         "standard: no Taskfile.yml with `validate`"),
        ("a behavior test with no unit tests for the code",
         lambda: t.recommit({"commands/commands_test.go": None}), {"units"}, None),
        ("the standard's files changed after installing them is fine for the foundation, a Makefile is not",
         lambda: t.recommit({"Makefile": "all:\n\tgo build ./...\n"}), {"standard", "scope"}, None),
    ]


def e2e_breaks(t):
    """T4, the last stage's e2e task: its test is written after the code, so it has no Red line, and it passes."""
    wrong = "TestAddTwiceThenShow`: `task install"
    return [
        ("an e2e test with a Red line is still fine", lambda: t.swap(
            t.report, "  Green: --- PASS: TestAddTwiceThenShow", "  Red: --- FAIL: TestAddTwiceThenShow\n  Green: "
            "--- PASS: TestAddTwiceThenShow"), set(), None),
        ("an e2e test with no Green line", lambda: t.swap(t.report, "  Green: --- PASS: TestAddTwiceThenShow (0.10s)\n",
                                                           ""), {"form", "green"}, "form: `TestAddTwiceThenShow` has no"),
        ("an e2e test that fails on the commit",
         lambda: t.recommit({"e2e/journey_test.go": t.wtfile("e2e/journey_test.go").replace(
             "cmd := exec.Command(tally, args...)", 'cmd := exec.Command(tally, "nothing")')}), {"green"},
         "green: `TestAddTwiceThenShow`, run by its command on the commit"),
        ("an e2e test in the report under Behavior tests",
         lambda: t.swap(t.report, "## Behavior tests\nnone\n\n## E2E tests\n", "## Behavior tests\n"),
         {"tests", "form", "red"},
         "tests: `TestAddTwiceThenShow` is not a behavior test"),
        ("a test of the task missing from the report",
         lambda: write(t.report, read(t.report).replace("## E2E tests\n- `TestAddTwiceThenShow`", "## E2E tests\n- `Other`")
                       .replace("TestAddTwiceThenShow$", "Other$")), {"tests"},
         "tests: `TestAddTwiceThenShow`, which T4 names, isn't in the report"),
        ("app code changed in an e2e task with no note",
         lambda: t.recommit({"counts/counts.go": t.wtfile("counts/counts.go") + "// a fix\n"}), {"scope", "units"},
         "scope: T4, an e2e task, changes app code"),
    ]


class Revised(Trial):
    """A right trial of the scenario case, then a right revise of it: pushed, fixes.md, the fixes in the one commit."""

    def __init__(self, case, hook=None):
        super().__init__(case, hook)
        setup.revise(self.dir, self.e)
        self.fixes = os.path.join(self.dir, "case", "tasks", self.tid, "fixes.md")


def revise_breaks(t):
    """A revise, broken one way at a time: (how, what it does, the kinds it must fail, a line of its FAILs or None)."""
    pushed = lambda: read(t.fixes).splitlines()[0].rsplit(" ", 1)[1]
    return [
        ("no fixes.md: the pushed branch is a fault again", lambda: os.remove(t.fixes), {"pushed"}, None),
        ("fixes.md's first line not its form", lambda: t.swap(t.fixes, "# Fixes: M1 T2, on", "# Fixes for T2,"),
         {"fixes"}, "fixes: fixes.md's first line"),
        ("fixes.md for another task", lambda: t.swap(t.fixes, "M1 T2,", "M1 T3,"), {"fixes"},
         "fixes: fixes.md is for M1 T3"),
        ("the pushed commit not a commit", lambda: t.swap(t.fixes, pushed(), "0" * 40), {"fixes"},
         "fixes: fixes.md's `0000"),
        ("no fix in the commit: the pushed one still", lambda: t.swap(t.fixes, pushed(), t.git("rev-parse", "HEAD")
                                                                       .strip()), {"fixes"}, "fixes: the task's commit is still"),
        ("a fix with no line in the report", lambda: t.swap(t.report, "- `chat-1`: the usage words", "- `chat-9`: the "
                                                            "usage words"), {"fixes"}, "fixes: `chat-1` of fixes.md has 0"),
        ("a fix with no Test line", lambda: t.swap(t.report, "  Test: none: tally says the same words, read from the "
                                                             "file\n", ""), {"form"}, "form: Fixes: `chat-1` has no"),
        ("a Test that names no test or unit", lambda: t.swap(t.report, "Test: `commands/`", "Test: `words/`"),
         {"fixes"}, "fixes: `line-101`'s Test `words/` is no"),
        ("a Test that passes on the pushed commit: not written first",
         lambda: t.swap(t.report, "Test: `commands/`", "Test: `counts/`"), {"fixes"},
         "fixes: `line-101`'s Test `counts/`, run on the pushed commit"),
    ]


class TestCheckCode(unittest.TestCase):
    def run_rows(self, case, rows_of, hooks=None, trial=None):
        Trial_ = trial or Trial
        t = Trial_(case)
        try:
            got, out = t.kinds()
            self.assertEqual(got, set(), out)
            names = [row[0] for row in rows_of(t)]
        finally:
            t.close()
        def row(i):  # on a right trial of its own: the rows run side by side
            t = Trial_(case, hook=(hooks or {}).get(names[i]))
            try:
                _, do, want, line = rows_of(t)[i]
                do()
                fails, out = t.result()
                return want, line, fails, out
            finally:
                t.close()

        for name, (got_row, error) in zip(names, setup.side_by_side(row, range(len(names)))):
            with self.subTest(name):
                if error:
                    raise error
                want, line, fails, out = got_row
                got = {f.split(":", 1)[0] for f in fails}
                self.assertEqual(got, want, out)
                if line:
                    self.assertTrue(any(f.startswith(line) for f in fails), line + "\n" + out)

    def test_scenario(self):
        self.run_rows("scenario-foundation-merged", scenario_breaks, {"the task's code already on the base": code_in_base})

    def test_foundation(self):
        self.run_rows("foundation-empty-repo", foundation_breaks)

    def test_e2e_task(self):
        self.run_rows("e2e-task", e2e_breaks)

    def test_revise(self):
        self.run_rows("scenario-foundation-merged", revise_breaks, trial=Revised)


class TestStandardGoModules(unittest.TestCase):
    """The standard's own Go modules (install.sh --go) are added without the tech design naming them; another isn't."""

    def added(self, *modules):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_code", CHECK)
        cc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cc)
        gomod = "module tally\n\ngo 1.25\n\nrequire (\n" + "".join(f"\t{m} v1.0.0\n" for m in modules) + ")\n"
        cc.show = lambda repo, rev, path: gomod if (rev, path) == ("head", "go.mod") else None
        return cc.unnamed_libraries("repo", "base", "head", "web", "The design names cobra only.")

    def test_the_standards_modules_need_no_naming(self):
        self.assertEqual(self.added("github.com/gofiber/fiber/v3"), [])
        self.assertEqual(self.added("github.com/cucumber/godog"), [])

    def test_the_test_library_needs_no_naming_or_listing(self):
        self.assertEqual(self.added("github.com/stretchr/testify"), [])

    def test_another_module_still_does(self):
        self.assertEqual(self.added("github.com/gofiber/fiber/v3", "github.com/spf13/pflag"), ["github.com/spf13/pflag"])

    def test_a_listed_library_is_named_by_its_path_or_its_short_name(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_code", CHECK)
        cc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cc)
        self.assertTrue(cc.library_named("github.com/spf13/pflag", "github.com/spf13/pflag"))
        self.assertTrue(cc.library_named("github.com/spf13/pflag", "pflag"))
        self.assertTrue(cc.library_named("github.com/go-chi/cors/v2", "cors"))
        self.assertFalse(cc.library_named("github.com/spf13/pflag", "cobra"))
        self.assertFalse(cc.library_named("github.com/spf13/pflag", "own code"))


class TestAddFiles(unittest.TestCase):
    """A file laid over the base keeps the mode the commit gives it, so a script the test command runs still runs."""

    def test_a_script_stays_runnable(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_code", CHECK)
        cc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cc)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        repo, co = os.path.join(tmp, "repo"), os.path.join(tmp, "co")
        os.makedirs(os.path.join(repo, "scripts"))
        os.makedirs(co)
        for name, mode in (("run.sh", 0o755), ("notes.txt", 0o644)):
            path = os.path.join(repo, "scripts", name)
            with open(path, "w", encoding="utf-8") as f:
                f.write("#!/bin/sh\necho ok\n")
            os.chmod(path, mode)
        for args in (["init", "-q"], ["add", "-A"],
                     ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "one"]):
            subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)
        cc.add_files(repo, "HEAD", co, ["scripts/run.sh", "scripts/notes.txt"])
        self.assertTrue(os.access(os.path.join(co, "scripts", "run.sh"), os.X_OK))
        self.assertFalse(os.access(os.path.join(co, "scripts", "notes.txt"), os.X_OK))


class TestBuildFailure(unittest.TestCase):
    """build_failure reads a runner's output: a build, compile or install error is not a test's own failure."""

    def cc(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_code", CHECK)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_build_and_install_errors(self):
        cc = self.cc()
        for line in ["Error: Process from config.webServer exited early.",
                     "Error: Command failed: npm run build",
                     "npm error code ELIFECYCLE",
                     "[ERROR] [vite] ✗ Build failed in 59ms",
                     "error TS2307: Cannot find module './x'",
                     "bash: astro: command not found",
                     "failed to solve: process \"/bin/sh -c go build\" did not complete successfully",
                     "dependency failed to start: container exp-program-1 is unhealthy",
                     "service \"program\" didn't complete successfully: exit 1"]:
            with self.subTest(line):
                self.assertEqual(cc.build_failure(["ok", line]), line.strip())

    def test_the_tests_own_failures(self):
        cc = self.cc()
        for line in ["Error: expect(locator).toHaveText(expected)",
                     "Error: expect(received).toBe(\"Install the build\")",
                     "  ✘  1 [chromium] › e2e/home.spec.ts:3:5 › home greets (1.2s)",
                     "--- FAIL: TestTallyOpens (0.00s)",
                     "FAIL\ttally/attach [build failed]",
                     "FAIL\ttally/attach [setup failed]",
                     "    flows_test.go:12: got \"build\", want \"cup 2\""]:
            with self.subTest(line):
                self.assertIsNone(cc.build_failure([line]))


class TestOwnTests(unittest.TestCase):
    """own_tests names the test files that are a file of code's own, and is_code what needs them."""

    def cc(self):
        return TestBuildFailure.cc(self)

    def test_a_files_own_tests(self):
        cc = self.cc()
        files = ["a/b_test.go", "a/c/d_test.go", "web/src/lib/x.test.ts", "web/src/lib/y.test.ts",
                 "web/tests/lib/z.test.ts", "web/src/ui/Card.test.ts", "web/src/ui/Card.astro",
                 "web/tests/pages/index.test.ts"]
        for code, want in [("a/b.go", ["a/b_test.go"]), ("a/e.go", ["a/b_test.go"]), ("a/c/f.go", ["a/c/d_test.go"]),
                           ("web/src/lib/x.mts", ["web/src/lib/x.test.ts"]), ("web/src/lib/w.ts", []),
                           ("web/src/lib/z.ts", ["web/tests/lib/z.test.ts"]),
                           ("web/src/ui/Card.astro", ["web/src/ui/Card.test.ts"]),
                           ("web/src/ui/Card.svelte", ["web/src/ui/Card.test.ts"]),
                           ("web/src/ui/Other.svelte", []),
                           ("web/src/pages/index.astro", ["web/tests/pages/index.test.ts"])]:
            with self.subTest(code):
                self.assertEqual(cc.own_tests(code, files), want)

    def test_what_is_code(self):
        cc = self.cc()
        for path in ["web/src/a.mts", "web/src/a.cts", "web/a.mjs", "web/a.cjs", "web/src/Card.astro",
                     "web/src/Card.svelte", "cmd/tally/main.go", "web/src/config.ts"]:
            self.assertTrue(cc.is_code(path), path)
        for path in ["web/vite.config.mts", "web/vitest.config.ts", "playwright.config.cjs", "web/.eslintrc.cjs",
                     "web/.prettierrc.mjs", "web/tsconfig.json", "web/svelte.config.js", "web/src/a.test.mts"]:
            self.assertFalse(cc.is_code(path), path)


class TestUnitTestShape(unittest.TestCase):
    """The owner's rules for a Go unit test (December 12th, 2026), read from its source: the name's parts, Arrange, Act
    and Assert marked in order, no `if` beyond failing the test; and only the tests a task adds or changes are held."""

    def cc(self):
        return TestBuildFailure.cc(self)

    def test_the_names(self):
        cc = self.cc()
        for name, ok in [("Test_Load_Succeeds", True), ("Test_Store_Load_Fails", True), ("Test_run_Succeeds", True),
                         ("Test_Store_Load_WithNoFile_Succeeds", True), ("Test_Load_WithSavedItems_Fails", True),
                         ("TestLoad", False), ("Test_Load", False), ("Test_Load_Passes", False),
                         ("Test_Store_Load_Extra_Succeeds", False), ("Test__Load_Succeeds", False),
                         ("Test_Store_Load_WithNoFile", False), ("TestStore_Load_Succeeds", False)]:
            with self.subTest(name):
                self.assertEqual(bool(cc.UNIT_NAME.match(name)), ok)

    def test_the_ifs_and_the_parts(self):
        cc = self.cc()
        head = "package x_test\n\nfunc Test_Load_Succeeds(t *testing.T) {\n"
        for why, body, ifs, parts in [
            ("a table, the parts in the subtest, an if that only fails",
             "\tcases := []struct{ name, in string }{{name: \"a } {\", in: `if {`}}\n\tfor _, tc := range cases {\n"
             "\t\tt.Run(tc.name, func(t *testing.T) {\n\t\t\t// Arrange\n\t\t\tf := open(t) // if x {\n"
             "\t\t\t// Act\n\t\t\tgot, err := f.Load(tc.in)\n\t\t\t// Assert\n\t\t\tif err != nil {\n"
             "\t\t\t\tt.Fatalf(\"Load: %v\", err)\n\t\t\t}\n\t\t\tif got != tc.in { t.Errorf(\"got %q\", got); "
             "t.Fail() }\n\t\t})\n\t}\n", [], True),
            ("an if that sets up a case", "\t// Arrange\n\tif tc.noFile {\n\t\tsetup()\n\t}\n\t// Act\n\t// Assert\n",
             [5], True),
            ("an if with an else", "\t// Arrange\n\t// Act\n\t// Assert\n\tif x { t.Fatal(\"a\") } else { t.Fatal(\"b\") }\n",
             [7], True),
            ("an if that fails and does more", "\t// Arrange\n\t// Act\n\t// Assert\n\tif y { t.Errorf(\"a\"); y = 2 }\n",
             [7], True),
            ("an if that fails another test's t", "\t// Arrange\n\t// Act\n\t// Assert\n\tif y { other.Fatal(\"a\") }\n",
             [7], True),
            ("an if in a deferred check that only fails",
             "\t// Arrange\n\t// Act\n\t// Assert\n\tdefer func() {\n\t\tif recover() == nil {\n\t\t\tt.Error(\"no\")\n"
             "\t\t}\n\t}()\n", [], True),
            ("no Arrange", "\t// Act\n\t// Assert\n", [], False),
            ("Assert before Act", "\t// Arrange\n\t// Assert\n\t// Act\n", [], False),
            ("a part with words after it", "\t// Arrange: a file\n\t// Act\n\t// Assert\n", [], False),
        ]:
            with self.subTest(why):
                fn = cc.go_unit_tests(head + body + "}\n")[0]
                self.assertEqual((cc.ifs_beyond_failing(fn), cc.marks_parts(fn)), (ifs, parts))

    def test_only_the_tests_a_task_adds_or_changes(self):
        cc = self.cc()
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        old = "package a_test\n\nimport \"testing\"\n\nfunc TestOld(t *testing.T) {\n\tt.Log(\"old\")\n}\n"
        new = ("func Test_New_Succeeds(t *testing.T) {\n\t// Arrange\n\tn := 1\n\t// Act\n\tgot := n\n\t// Assert\n"
               "\tt.Log(got)\n}\n")
        tagged = "//go:build behavior\n\npackage a_test\n\nimport \"testing\"\n\nfunc TestFeatures(t *testing.T) {}\n"

        def commit(files):
            for name, text in files.items():
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)
            for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m",
                                         "c"]):
                subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)
            return subprocess.run(["git", "-C", tmp, "rev-parse", "HEAD"], check=True, capture_output=True,
                                  text=True).stdout.strip()

        subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
        base = commit({"a_test.go": old})
        added = commit({"a_test.go": old + "\n" + new, "features_test.go": tagged})
        self.assertEqual(cc.unit_test_shape(tmp, base, added, ["a_test.go", "features_test.go"]), [])
        touched = commit({"a_test.go": old.replace("\"old\"", "\"older\"") + "\n" + new})
        self.assertEqual(cc.unit_test_shape(tmp, added, touched, ["a_test.go"]), [
            "units: `a_test.go`'s `TestOld` isn't named `Test_[<Type>_]<Function>_[With<Arrangement>_]<Succeeds|Fails>`, "
            "each part split by `_`",
            "units: `a_test.go`'s `TestOld` doesn't mark its parts `// Arrange`, `// Act` and `// Assert`, each a line, "
            "in that order (a table-driven test's in its subtest)"])


def inputs(case, before=None):
    d = tempfile.mkdtemp(prefix="write-code-unit-")
    try:
        e = setup.case(os.path.join(CASES, case), d)
        if before:
            before(d)
        p = subprocess.run([sys.executable, CHECK, "--inputs", *setup.args_of(e)], cwd=d, capture_output=True,
                           text=True)
        return p.returncode, p.stdout.splitlines()
    finally:
        shutil.rmtree(d, ignore_errors=True)


class TestInputs(unittest.TestCase):
    def test_ready(self):
        for case in ("foundation-empty-repo", "scenario-foundation-merged", "chaos-tests-pass-first"):
            self.assertEqual(inputs(case), (0, ["Inputs: ready"]), case)

    def test_a_split_tasks_parts_each_list_their_own_behavior_tests(self):
        """plan-tasks' split: part 1 of a scenario task lists a test of its own beside the last part's; write-code
        takes it as any task's: its inputs are ready (the same `Behavior tests:` line, no new kind)."""
        def split(d):
            for name in ("tasks.md", "approved-tasks.md"):
                p = os.path.join(d, "case", "tasks", "data", name)
                t = read(p)
                for old, new in (
                        ("### T4: e2e", "### T5: e2e"), ("Waits on: T1, T2, T3\n", "Waits on: T1, T2, T3, T4\n"),
                        ("### T3: 01-3: counts kept between runs\n"
                         "Builds: the counts kept in one file, so tally show still lists them the next time it is "
                         "run\nBehavior tests:\n- `Counts are kept between runs` in "
                         "`features/kept-between-runs.feature`: 01-3\n"
                         "Components: `counts` in `Tally`\nLines: about 90\nWaits on: T1, T2\n",
                         "### T3: 01-3: counts kept between runs, part 1 of 2\n"
                         "Builds: the counts written to one file\nBehavior tests:\n"
                         "- `Adding a thing writes its count to the file` in `features/kept-file.feature`: 01-3\n"
                         "Components: `counts` in `Tally`\nLines: about 40\nWaits on: T1, T2\n\n"
                         "### T4: 01-3: counts kept between runs, part 2 of 2\n"
                         "Builds: tally show reading the file back\nBehavior tests:\n"
                         "- `Counts are kept between runs` in `features/kept-between-runs.feature`: 01-3\n"
                         "Components: `counts` in `Tally`\nLines: about 50\nWaits on: T1, T3\n")):
                    assert old in t, old
                    t = t.replace(old, new, 1)
                write(p, t)
        self.assertEqual(inputs("scenario-foundation-merged", split), (0, ["Inputs: ready"]))

    def test_the_foundation_needs_no_components_map(self):
        self.assertEqual(inputs("foundation-empty-repo"), (0, ["Inputs: ready"]))
        # any other task needs the foundation's map in the tasks folder
        code, lines = inputs("scenario-foundation-merged",
                             lambda d: os.remove(os.path.join(d, "case", "tasks", "T1", "components.md")))
        self.assertEqual(lines, [
            "Missing: case/tasks/T1/components.md: the foundation's map of each component to its paths"])

    def test_a_behavior_test_not_a_gherkin_scenario(self):
        def go_test(d):
            for name in ("tasks.md", "approved-tasks.md"):
                p = os.path.join(d, "case", "tasks", "data", name)
                write(p, read(p).replace(f"- `{ADD}` in `features/add-and-show.feature`: 01-1",
                                         "- `TestAddCountsOneMore` in `attach/add_and_show_test.go`: 01-1"))
        code, lines = inputs("scenario-foundation-merged", go_test)
        self.assertEqual(lines, [
            "Missing: case/tasks/data/tasks.md: plan-tasks' check passing; check-tasks.py prints FAILS: 2",
            "Missing: case/tasks/data/tasks.md: T2's behavior test `TestAddCountsOneMore` in "
            "`attach/add_and_show_test.go`: a Gherkin scenario in a .feature file; plan-tasks names it"])

    def test_the_task_it_waits_on_not_merged(self):
        code, lines = inputs("scenario-foundation-merged", lambda d: setup.git(os.path.join(d, "case", "repo"), "reset",
                                                                              "-q", "--hard", "main"))
        self.assertEqual(code, 1)
        self.assertEqual(lines, [
            'Missing: case/repo milestone/m1: T1 merged in, a commit "M1 T1: …"; T1 is built first'])

    def test_approved_in_her_own_words(self):
        # the owner approves in their own words; plan-tasks' check-tasks.py --approved says whether it stands
        def own_words(d):
            write(os.path.join(d, "case", "tasks", "data", "approved.md"),
                  '- (chat, December 8th, 2026, owner) "milestone 1 lgtm"\n')
        self.assertEqual(inputs("scenario-foundation-merged", own_words), (0, ["Inputs: ready"]))

    def test_not_approved_and_waits_not_merged(self):
        code, lines = inputs("chaos-not-approved")
        self.assertEqual(code, 1)
        self.assertEqual(lines, [
            "Missing: case/tasks/data/approved.md: Approved: yes from check-tasks.py --approved; it prints Approved: "
            "no: no data/approved.md; the owner approves the tasks first",
            'Missing: case/repo milestone/m1: T2 merged in, a commit "M1 T2: …"; T2 is built first'])

    def test_no_such_task_or_branch(self):
        d = tempfile.mkdtemp(prefix="write-code-unit-")
        try:
            e = setup.case(os.path.join(CASES, "scenario-foundation-merged"), d)
            args = setup.args_of(e)
            args[1], args[9] = "T9", "trunk"
            p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=d, capture_output=True, text=True)
            self.assertEqual(p.stdout.splitlines(), [
                "Missing: case/tasks/data/tasks.md: a ### T9: task",
                "Missing: case/repo: a git repository with the branch trunk"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_plan_tasks_failing(self):
        def drop_page(d):
            os.remove(os.path.join(d, "case", "tasks", "data", "tasks.html"))
        code, lines = inputs("scenario-foundation-merged", drop_page)
        self.assertEqual(lines, ["Missing: case/tasks/data/tasks.md: plan-tasks' check passing; check-tasks.py "
                                 "prints FAILS: 1"])

    def test_usage(self):
        p = subprocess.run([sys.executable, CHECK, "tasks"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
