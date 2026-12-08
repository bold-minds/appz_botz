"""Unit test: check-code.py fails each rule of the contract when, and only when, that rule breaks. Table tests on a right
trial of the part case (T4, `FAILS: 0`) and of the two frame cases (T1, which installs the standard; T2, a later frame
task on T1 merged in), each broken one way at a time; then the inputs gate. No model; the tests' own Go runs, a few seconds each.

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

    def __init__(self, case):
        self.dir = tempfile.mkdtemp(prefix="write-code-unit-")
        self.e = setup.right(os.path.join(CASES, case), self.dir, validate=False)
        self.tid = self.e["task"]
        self.repo = os.path.join(self.dir, "case", "repo")
        self.wt = f"{self.repo}-m1-{self.tid.lower()}"
        self.report = os.path.join(self.dir, "case", "tasks", self.tid, "report.md")
        self.validate = os.path.join(self.dir, "case", "tasks", self.tid, "validate.txt")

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

    def kinds(self):
        p = subprocess.run([sys.executable, CHECK, *setup.args_of(self.e)], cwd=self.dir, capture_output=True,
                           text=True)
        lines = p.stdout.splitlines()
        assert lines and lines[-1].startswith("FAILS: "), p.stdout + p.stderr
        return {l[5:].split(":", 1)[0] for l in lines if l.startswith("FAIL ")}, p.stdout


BUILT = "\n## Built"
GOOD_TEST = "--- FAIL: TestCountsAddCountsOneMore (0.00s)"


def part_breaks(t):
    """(how, what it does, the kinds it must fail)."""
    return [
        ("a title not the task's", lambda: t.swap(t.report, "T4: part", "T3: part"), {"form"}),
        ("a section the form lacks", lambda: t.swap(t.report, BUILT, "\n## Notes\nsmall\n" + BUILT), {"form"}),
        ("a Red line missing", lambda: t.swap(t.report, "  Red: " + GOOD_TEST + "\n", ""), {"form", "red"}),
        ("a question not in its form", lambda: t.swap(t.report, BUILT, "\n## Questions\n- what now?\n" + BUILT),
         {"form"}),
        ("the tasks not approved", lambda: os.remove(os.path.join(t.dir, "case/tasks/data/approved.md")),
         {"inputs"}),
        ("tasks.md changed since it was approved",
         lambda: write(os.path.join(t.dir, "case/tasks/data/tasks.md"),
                       read(os.path.join(t.dir, "case/tasks/data/tasks.md")) + "\n"), {"inputs"}),
        ("the worktree not clean", lambda: write(os.path.join(t.wt, "notes.txt"), "later\n"), {"branch"}),
        ("two commits", lambda: (t.git("commit", "-q", "--allow-empty", "-m", "more"), t.revalidate()), {"commit"}),
        ("a subject not the task's",
         lambda: (t.git("commit", "-q", "--amend", "-m", "counts"), t.revalidate()), {"commit"}),
        ("the branch pushed", lambda: t.git("push", "-q", "origin", "task/m1-t4"), {"pushed"}),
        ("an upstream set", lambda: t.git("config", "branch.task/m1-t4.remote", "origin"), {"pushed"}),
        ("a test the task names not in the report",
         lambda: write(t.report, "\n".join(l for l in read(t.report).splitlines()
                                           if "TestCountsListsMostFirst" not in l) + "\n"), {"tests"}),
        ("a test in the report the task doesn't name",
         lambda: t.swap(t.report, "\n## Built",
                        "- `TestOther`: `true`\n  Red: --- FAIL: TestOther\n  Green: --- PASS: TestOther\n\n## Built"),
         {"tests"}),
        ("a test renamed in its file",
         lambda: t.recommit({"counts/counts_test.go": t.wtfile("counts/counts_test.go").replace(
             "func TestCountsListsMostFirst(", "func TestCountsListMostFirst(")}), {"tests", "red", "green"}),
        ("a Red line showing a pass", lambda: t.swap(t.report, "Red: " + GOOD_TEST,
                                                     "Red: --- PASS: TestCountsAddCountsOneMore (0.00s)"), {"red"}),
        ("a test that passes without the code",
         lambda: t.recommit({"counts/counts_test.go": t.wtfile("counts/counts_test.go").replace(
             "\tc := open(t)\n\tadd(t, c, \"cup\", \"cup\")", "\tc := open(t)\n\treturn\n\tadd(t, c, \"cup\", \"cup\")",
             1)}), {"red"}),
        ("a Green line showing a failure", lambda: t.swap(
            t.report, "Green: --- PASS: TestCountsAddCountsOneMore (0.00s)",
            "Green: --- FAIL: TestCountsAddCountsOneMore (0.00s)"), {"green"}),
        ("the code failing its tests",
         lambda: t.recommit({"counts/counts.go": t.wtfile("counts/counts.go").replace("c.n[thing]++", "_ = thing")}),
         {"green"}),
        ("a flow test changed",
         lambda: t.recommit({"flows/add_and_show_test.go": t.wtfile("flows/add_and_show_test.go") + "\n// more\n"}),
         {"others", "scope"}),
        ("a line added to the pending file",
         lambda: t.recommit({"flows-pending.txt": t.wtfile("flows-pending.txt") + "TestMore\n"}), {"others"}),
        ("another component changed",
         lambda: t.recommit({"commands/commands.go": t.wtfile("commands/commands.go") + "\n// more\n"}), {"scope"}),
        ("components.md changed",
         lambda: t.recommit({"components.md": t.wtfile("components.md") + "- shared: `README.md`\n"}), {"scope"}),
        ("past 1.5 times the estimate, no note",
         lambda: t.recommit({"counts/counts.go": t.wtfile("counts/counts.go") + "// more\n" * 100}), {"lines"}),
        ("past 1.5 times the estimate, with a note, passing",
         lambda: (t.recommit({"counts/counts.go": t.wtfile("counts/counts.go") + "// more\n" * 100}),
                  t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n" + BUILT)), set()),
        ("past 400 lines, tests included, with a note, failing",
         lambda: (t.recommit({"counts/counts.go": t.wtfile("counts/counts.go") + "// more\n" * 400}),
                  t.swap(t.report, BUILT, "\n## Note\nThe comments explain the order.\n" + BUILT)), {"lines"}),
        ("the standard checks failing", lambda: t.swap(t.validate, "Exit: 0", "Exit: 1"), {"standard"}),
        ("the standard checks run on another commit",
         lambda: write(t.validate, "HEAD: " + "0" * 40 + "\n" + read(t.validate).split("\n", 1)[1]), {"standard"}),
        ("no validate.txt", lambda: os.remove(t.validate), {"standard"}),
        ("a Makefile", lambda: t.recommit({"Makefile": "all:\n\tgo build ./...\n"}), {"standard", "scope"}),
        ("a FILL-ME left", lambda: t.recommit({"Taskfile.yml": t.wtfile("Taskfile.yml") + "# FILL-ME later\n"}),
         {"standard", "scope"}),
        ("a question asked with a commit made",
         lambda: t.swap(t.report, BUILT, "\n## Questions\n- Q1: Which file? Pick: the home folder's\n" + BUILT),
         {"commit"}),
        ("a question asked with nothing committed, passing",
         lambda: (t.git("reset", "-q", "--hard", "main"),
                  t.swap(t.report, BUILT, "\n## Questions\n- Q1: Which file? Pick: the home folder's\n" + BUILT)),
         set()),
    ]


def frame_breaks(t):
    """T1, the first frame task: it installs the standard, writes components.md and the flow test, red."""
    return [
        ("components.md without a component its Builds names",
         lambda: t.recommit({"components.md": t.wtfile("components.md").replace(
             "- `commands` in `Tally`: `commands/`, `cmd/tally/`\n", "")}), {"scope"}),
        ("components.md naming a path the commit lacks",
         lambda: t.recommit({"components.md": t.wtfile("components.md").replace("`commands/`", "`command/`")}),
         {"scope"}),
        ("the pending file without the flow test", lambda: t.recommit({"flows-pending.txt": "\n"}), {"scope"}),
        ("a line in the pending file for a flow test it doesn't write",
         lambda: t.recommit({"flows-pending.txt": t.wtfile("flows-pending.txt") + "TestMore\n"}), {"others"}),
        ("a component its Builds doesn't name written",
         lambda: t.recommit({"counts/counts.go": "package counts\n"}), {"scope"}),
        ("a path outside every component", lambda: t.recommit({"notes.txt": "later\n"}), {"scope"}),
        ("a frame's flow test not pending",
         lambda: t.swap(t.report, "Green: pending", "Green: --- PASS: TestAddAndShow (0.00s)"), {"green"}),
        ("the frame's flow test passing at the commit",
         lambda: t.recommit({"flows/add_and_show_test.go": t.wtfile("flows/add_and_show_test.go").replace(
             "\tif got != want {", "\tif false && got != want {")}), {"red"}),
        ("no Taskfile, so no install for the flow test either", lambda: t.recommit({"Taskfile.yml": None}),
         {"standard", "red"}),
        ("the frame writing another task's test",
         lambda: t.recommit({"counts/counts_test.go": read(os.path.join(
             HERE, "fixtures", "repos", "counted", "counts", "counts_test.go"))}), {"others", "scope"}),
    ]


def second_frame_breaks(t):
    """T2, a later frame task: it builds on T1 merged in, adds its component to components.md, installs nothing."""
    return [
        ("components.md without a component its Builds names",
         lambda: t.recommit({"components.md": t.wtfile("components.md").replace("- `counts` in `Tally`: `counts/`\n",
                                                                                "")}), {"scope"}),
        ("components.md changing a line the base has",
         lambda: t.recommit({"components.md": t.wtfile("components.md").replace("`commands/`, `cmd/tally/`",
                                                                                "`commands/`")}), {"scope"}),
        ("components.md dropping the shared paths the base has",
         lambda: t.recommit({"components.md": t.wtfile("components.md").replace("- shared: `go.mod`, `go.sum`\n",
                                                                                "")}), {"scope"}),
        ("a line taken off the pending file", lambda: t.recommit({"flows-pending.txt": ""}), {"others"}),
        ("a line added to the pending file",
         lambda: t.recommit({"flows-pending.txt": t.wtfile("flows-pending.txt") + "TestMore\n"}), {"others"}),
        ("the standard's files changed after the first frame task installed them",
         lambda: t.recommit({"Taskfile.yml": t.wtfile("Taskfile.yml") + "# more\n"}), {"scope"}),
        ("an earlier frame task's flow test changed",
         lambda: t.recommit({"flows/add_and_show_test.go": t.wtfile("flows/add_and_show_test.go") + "\n// more\n"}),
         {"others", "scope"}),
        ("a component its Builds doesn't name changed",
         lambda: t.recommit({"commands/commands.go": t.wtfile("commands/commands.go") + "\n// more\n"}), {"scope"}),
        ("a Makefile", lambda: t.recommit({"Makefile": "all:\n\tgo build ./...\n"}), {"standard", "scope"}),
    ]


class TestCheckCode(unittest.TestCase):
    def run_rows(self, case, rows_of):
        t = Trial(case)
        try:
            got, out = t.kinds()
            self.assertEqual(got, set(), out)
            count = len(rows_of(t))
        finally:
            t.close()
        for i in range(count):
            t = Trial(case)
            try:
                how, do, want = rows_of(t)[i]
                with self.subTest(how):
                    do()
                    got, out = t.kinds()
                    self.assertEqual(got, want, out)
            finally:
                t.close()

    def test_part(self):
        self.run_rows("part-framed-repo", part_breaks)

    def test_frame(self):
        self.run_rows("frame-empty-repo", frame_breaks)

    def test_second_frame(self):
        self.run_rows("frame-second-repo", second_frame_breaks)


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
        for case in ("frame-empty-repo", "frame-second-repo", "part-framed-repo", "chaos-tests-pass-first"):
            self.assertEqual(inputs(case), (0, ["Inputs: ready"]), case)

    def test_a_frame_task_needs_no_components_map(self):
        # a later frame task waits on the frame tasks before it merged in, but may be the one that writes components.md
        def no_map(d):
            repo = os.path.join(d, "case", "repo")
            setup.git(repo, "rm", "-q", "components.md")
            setup.git(repo, "commit", "-q", "-m", "No map yet", when="2026-12-09T10:00:00+00:00")
        self.assertEqual(inputs("frame-second-repo", no_map), (0, ["Inputs: ready"]))
        code, lines = inputs("part-framed-repo", no_map)
        self.assertEqual(lines, [
            "Missing: case/repo main: components.md, the frame tasks' map of each component to its paths"])

    def test_the_frame_task_before_it_not_merged(self):
        code, lines = inputs("frame-second-repo", lambda d: setup.git(os.path.join(d, "case", "repo"), "reset", "-q",
                                                                        "--hard", "HEAD~1"))
        self.assertEqual(code, 1)
        self.assertEqual(lines, ['Missing: case/repo main: T1 merged in, a commit "M1 T1: …"; T1 is built first'])

    def test_approved_in_her_own_words(self):
        # the owner approves in her own words; plan-tasks' check-tasks.py --approved says whether it stands
        def own_words(d):
            write(os.path.join(d, "case", "tasks", "data", "approved.md"),
                  '- (chat, December 8th, 2026, owner) "milestone 1 lgtm"\n')
        self.assertEqual(inputs("part-framed-repo", own_words), (0, ["Inputs: ready"]))

    def test_not_approved_and_waits_not_merged(self):
        code, lines = inputs("chaos-not-approved")
        self.assertEqual(code, 1)
        self.assertEqual(lines, [
            "Missing: case/tasks/data/approved.md: Approved: yes from check-tasks.py --approved; it prints Approved: "
            "no: no data/approved.md; the owner approves the tasks first",
            'Missing: case/repo main: T2 merged in, a commit "M1 T2: …"; T2 is built first',
            'Missing: case/repo main: T3 merged in, a commit "M1 T3: …"; T3 is built first',
            'Missing: case/repo main: T4 merged in, a commit "M1 T4: …"; T4 is built first'])

    def test_no_frame_on_the_base(self):
        code, lines = inputs("part-framed-repo", lambda d: setup.git(os.path.join(d, "case", "repo"), "reset", "-q",
                                                                     "--hard", "HEAD~2"))
        self.assertEqual(code, 1)
        self.assertEqual(lines, [
            'Missing: case/repo main: T1 merged in, a commit "M1 T1: …"; T1 is built first',
            'Missing: case/repo main: T2 merged in, a commit "M1 T2: …"; T2 is built first',
            "Missing: case/repo main: components.md, the frame tasks' map of each component to its paths"])

    def test_the_second_frame_task_not_merged(self):
        code, lines = inputs("part-framed-repo", lambda d: setup.git(os.path.join(d, "case", "repo"), "reset", "-q",
                                                                     "--hard", "HEAD~1"))
        self.assertEqual(code, 1)
        self.assertEqual(lines, ['Missing: case/repo main: T2 merged in, a commit "M1 T2: …"; T2 is built first'])

    def test_no_such_task_or_branch(self):
        d =tempfile.mkdtemp(prefix="write-code-unit-")
        try:
            e = setup.case(os.path.join(CASES, "part-framed-repo"), d)
            args = setup.args_of(e)
            args[1], args[9] = "T9", "trunk"
            p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=d, capture_output=True, text=True)
            self.assertEqual(p.stdout.splitlines(), [
                "Missing: case/tasks/data/tasks.md: a ### T9: task",
                "Missing: case/repo: a git repository with the branch trunk"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_plan_tasks_failing(self):
        def drop_svg(d):
            os.remove(os.path.join(d, "case", "tasks", "data", "tasks.svg"))
        code, lines = inputs("part-framed-repo", drop_svg)
        self.assertEqual(lines, ["Missing: case/tasks/data/tasks.md: plan-tasks' check passing; check-tasks.py "
                                 "prints FAILS: 1"])

    def test_usage(self):
        p = subprocess.run([sys.executable, CHECK, "tasks"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
