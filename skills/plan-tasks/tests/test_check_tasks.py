"""Unit test: check-tasks.py fails each rule of the contract when, and only when, that rule breaks. One table test on a
copy of the revise case's folder (Found It's milestone 1, `FAILS: 0`), broken one way at a time; then the inputs gate
on the chaos case. No model; seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
CHECK = os.path.join(HERE, "..", "scripts", "check-tasks.py")
REVISE = os.path.join(HERE, "cases", "revise-found-it")
CHAOS = os.path.join(HERE, "cases", "chaos-not-approved-not-ready")
ARGS = ["case/plan", "1", "case/stories", "case/system", "case/requirements", "case/design/round-1"]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ct = load("check_tasks", CHECK)
dec = load("decisions", os.path.join(SKILLS, "write-requirements", "scripts", "decisions.py"))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


def edit(root, rel, old, new):
    p = os.path.join(root, rel)
    write(p, swap(read(p), old, new))


def reopen(root, rel, item):
    p = os.path.join(root, rel)
    d = dec.parse(read(p))
    for i in d["proposals"] + d["questions"]:
        if i["id"] == item:
            i["Status"] = "open"
            i.pop("Decided", None)
    write(p, dec.render(d))


T = "case/tasks/data/tasks.md"
SVG = "case/tasks/data/tasks.svg"
FRAME_TEST = "`add-and-see: an item added with its photo is on the board with what it is, where it was found and its photo`"
T2_TEST = "`screens: In the box shows the newest item first`"
FRAME_PARTS = ("- stand-ins for `screens` and `items client` in the board: about 40\n"
               "- stand-ins for `routes` and `items` in the items program: about 40\n"
               "- the items program installing as one Go program and starting on a temporary folder: about 40\n"
               "- the flow test written with Playwright, red: about 30\n")


def brk(root, how):
    """Break the copy one way."""
    e = lambda old, new, rel=T: edit(root, rel, old, new)  # noqa: E731
    if how == "title":
        e("# Tasks: Found It, Milestone 1:", "# Tasks for Found It:")
    if how == "title names another milestone":
        e("Milestone 1: Add what you find", "Milestone 2: Add what you find")
    if how == "a section the form lacks":
        e("## Tasks\n", "## Notes\nKeep it small.\n\n## Tasks\n")
    if how == "tests blocks out of order":
        e("Part:\n", "Flow:\n- " + FRAME_TEST + " in `e2e/add-and-see.spec.js`: `add-and-see`; 01-1\nPart:\n")
        e("Flow:\n- " + FRAME_TEST + " in `e2e/add-and-see.spec.js`: `add-and-see`; 01-1\n\n## Tasks", "\n## Tasks")
    if how == "map line not in form":
        e("- `02-1` part `", "- 02-1 part `")
    if how == "task line missing":
        e("Tests: `TestRoutesHandListAddAndPhotoToItems`, `TestRoutesAnswerAnItemsErrorAsTheirErrorAnswer`\nLines: "
          "about 60\nWaits on: T1, T4, T5\nRuns beside: T2, T3, T6, T7, T8",
          "Tests: `TestRoutesHandListAddAndPhotoToItems`, `TestRoutesAnswerAnItemsErrorAsTheirErrorAnswer`\nWaits on: "
          "T1, T4, T5\nRuns beside: T2, T3, T6, T7, T8")
    if how == "lines not a number":
        e("Lines: about 50", "Lines: about fifty")
    if how == "lines over 300":
        e("Lines: about 160", "Lines: about 420")
    if how == "frame without parts":
        e("Parts:\n" + FRAME_PARTS, "")
    if how == "frame lines not the sum of its parts":
        e("red: about 30\nLines: about 150", "red: about 30\nLines: about 140")
    if how == "frame part not in form":
        e("red: about 30\n", "red, thirty\n")
    if how == "part task with parts":
        e("Tests: none\nLines: about 50", "Tests: none\nParts:\n- list() and add(item, photo): about 50\nLines: about 50")
    if how == "default with no reason":
        write(os.path.join(root, T), read(os.path.join(root, T)) + "\n## Defaults taken\n- Nobody gave an order.\n")
    if how == "default, right":
        write(os.path.join(root, T), read(os.path.join(root, T)) + "\n## Defaults taken\n- The board's part tests run "
              "in a headless browser: the tech design says so for its scripts.\n")
    if how == "plan not approved":
        os.remove(os.path.join(root, "case/plan/data/approved.md"))
    if how == "stories open":
        reopen(root, "case/stories/decisions.md", "P1")
    if how == "system open":
        reopen(root, "case/system/data/decisions.md", "Q1")
    if how == "scenario unmapped":
        e("- `02-2` part `screens: In the box shows the newest item first`: `screens` in `Board`\n", "")
    if how == "scenario twice":
        e("- `02-2` part", "- `02-1` part `TestItemsListsEachItemForEveryLaterList`: `items` in `Items program`\n"
          "- `02-2` part")
    if how == "scenario no story holds":
        e("- `02-2` part", "- `03-1` part `TestItemsListsEachItemForEveryLaterList`: `items` in `Items program`\n"
          "- `02-2` part")
    if how == "map place not the list's":
        e("- `01-3` part `TestItemsListsEachItemForEveryLaterList`: `items` in `Items program`",
          "- `01-3` part `TestItemsListsEachItemForEveryLaterList`: `routes` in `Items program`")
    if how == "flow not the milestone's":
        e(": `add-and-see`\n", ": `claim-an-item`\n")
        e(" in `e2e/add-and-see.spec.js`: `add-and-see`;", " in `e2e/add-and-see.spec.js`: `claim-an-item`;")
    if how == "arrow crossing on a part test":
        e("`screens` in `Board`; 02-2", "`screens` in `Board`; 02-2, what crosses")
    if how == "test for something else":
        e("(2) `Items program` -> `Item files`; how it fails", "(2) `Items program` -> `Item files`; the old file")
    if how == "component not the tech design's":
        e("### T3: part `items client` in `Board`", "### T3: part `items client` in `Items program`")
    if how == "frame names no stand-in":
        e("`routes` and `items` in the items program", "`routes` in the items program")
    if how == "test written by two tasks":
        e("Builds: list() and add(item, photo), each answer or the API's error\nTests: none",
          f"Builds: list() and add(item, photo), each answer or the API's error\nTests: {T2_TEST}")
    if how == "test written by another task":
        e(f", {T2_TEST}\n", "\n")
        e("Builds: list() and add(item, photo), each answer or the API's error\nTests: none",
          f"Builds: list() and add(item, photo), each answer or the API's error\nTests: {T2_TEST}")
    if how == "task names a test the list lacks":
        e("Tests: `TestItemsListsEachItemForEveryLaterList`",
          "Tests: `TestItemsListsEachItemForEveryLaterList`, `TestItemsKeepsPhotos`")
    if how == "attach task with no failure test":
        e("(b) `routes` -> `items`; how it fails", "(b) `routes` -> `items`; what crosses")
    if how == "part waits on a part":
        e("Lines: about 50\nWaits on: T1\n", "Lines: about 50\nWaits on: T1, T2\n")
    if how == "attach doesn't wait on a part it joins":
        e("Waits on: T1, T4, T5\n", "Waits on: T1, T4\n")
    if how == "waits on a task that isn't one":
        e("Waits on: T1, T4, T5\n", "Waits on: T1, T4, T5, T12\n")
    if how == "cycle":
        e("Waits on: nothing\n", "Waits on: T2\n")
    if how == "beside short":
        e("Runs beside: T3, T4, T5, T6, T7, T9", "Runs beside: T3, T4, T5, T6, T7")
    if how == "beside a task it waits on":
        e("Runs beside: T2, T5, T7, T8, T9", "Runs beside: T2, T3, T5, T7, T8, T9")
    if how == "no graph":
        os.remove(os.path.join(root, SVG))
    if how == "graph in mermaid":
        e("<title>", "<title>mermaid ", SVG)
    if how == "graph missing a box":
        e('<text class="box" x="531" y="336.5"', '<text x="531" y="336.5"', SVG)
    if how == "graph box that is no task":
        e("</svg>", '<text class="box" x="1" y="1">T12</text></svg>', SVG)
    if how == "graph missing a wait":
        e('data-wait="T5 T7"', 'data-x="T5 T7"', SVG)
    if how == "graph drawing a wait that isn't one":
        e("</svg>", '<path data-wait="T2 T9" d="M0 0 L1 1"/></svg>', SVG)
    if how == "graph drawing a frame wait the parts imply":
        e("</svg>", '<path data-wait="T1 T9" d="M0 0 L1 1"/></svg>', SVG)
    if how == "ruled out term":
        e("Builds: List(), Add(item, photo)", "Builds: no need to confirm first: List(), Add(item, photo)")
    if how == "ruled out term in the graph":
        e("</svg>", '<text x="1" y="1">confirm first</text></svg>', SVG)
    if how == "no stands":
        os.remove(os.path.join(root, "case/design/round-1/stands.md"))
    if how == "no page":
        os.remove(os.path.join(root, "case/tasks/data/tasks.html"))
    if how == "proposal in decisions":
        write(os.path.join(root, "case/tasks/data/decisions.md"), "# Decisions: Found It\n\n## Proposals\n\n### P1\n"
              "Proposal: Test photos too.\nWhy: Photos matter.\nPick: accept\nStatus: open\n\n## Questions\n")


ROWS = [  # (how, the kinds that must fail and no other)
    (None, set()),
    ("title", {"form"}),
    ("title names another milestone", {"form"}),
    ("a section the form lacks", {"form"}),
    ("tests blocks out of order", {"form"}),
    ("map line not in form", {"form", "map"}),
    ("task line missing", {"form"}),
    ("lines not a number", {"lines"}),
    ("lines over 300", {"lines"}),
    ("frame without parts", {"tasks"}),
    ("frame lines not the sum of its parts", {"lines"}),
    ("frame part not in form", {"form", "lines"}),
    ("part task with parts", {"form"}),
    ("default with no reason", {"form"}),
    ("default, right", set()),
    ("plan not approved", {"plan"}),
    ("stories open", {"stories"}),
    ("system open", {"system"}),
    ("scenario unmapped", {"map"}),
    ("scenario twice", {"map"}),
    ("scenario no story holds", {"map"}),
    ("map place not the list's", {"map"}),
    ("flow not the milestone's", {"level"}),
    ("arrow crossing on a part test", {"level"}),
    ("test for something else", {"level", "tests"}),
    ("component not the tech design's", {"names", "tasks", "waits"}),
    ("frame names no stand-in", {"tasks"}),
    ("test written by two tasks", {"tests"}),
    ("test written by another task", {"tests"}),
    ("task names a test the list lacks", {"tests"}),
    ("attach task with no failure test", {"tests"}),
    ("part waits on a part", {"waits", "beside", "graph"}),
    ("attach doesn't wait on a part it joins", {"waits", "beside", "graph"}),
    ("waits on a task that isn't one", {"waits"}),
    ("cycle", {"waits", "graph"}),
    ("beside short", {"beside"}),
    ("beside a task it waits on", {"beside"}),
    ("no graph", {"graph"}),
    ("graph in mermaid", {"graph"}),
    ("graph missing a box", {"graph"}),
    ("graph box that is no task", {"graph"}),
    ("graph missing a wait", {"graph"}),
    ("graph drawing a wait that isn't one", {"graph"}),
    ("graph drawing a frame wait the parts imply", set()),
    ("ruled out term", {"term"}),
    ("ruled out term in the graph", {"term"}),
    ("no stands", {"stands"}),
    ("no page", {"term"}),
    ("proposal in decisions", {"decisions"}),
]


class CheckTasks(unittest.TestCase):
    def kinds(self, how):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
            brk(tmp, how)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                fails = ct.check("case/tasks", ARGS[0], 1, *ARGS[2:5], ARGS[5])
            finally:
                os.chdir(cwd)
        return {f.split(":", 1)[0] for f in fails}, fails

    def test_rows(self):
        for how, want in ROWS:
            with self.subTest(how=how):
                got, fails = self.kinds(how)
                self.assertEqual(got, want, "\n".join(fails))

    def split(self, tmp, how=None):
        """The revise case with its frame in two frame tasks: T1 (stand-ins, install and start) and T2 (the flow test,
        waiting on T1), every other task one number later and waiting on both; then broken one way. Returns the FAILs."""
        root = os.path.join(tmp, "case", "tasks", "data")
        text = read(os.path.join(root, "tasks.md"))
        text = re.sub(r"\bT(\d+)\b", lambda m: f"T{int(m.group(1)) + 1}" if int(m.group(1)) > 1 else m.group(0), text)
        text = re.sub(r"^(Waits on: )T1(,|$)", r"\1T1, T2\2", text, flags=re.M)
        text = swap(text, "Tests: " + FRAME_TEST + "\nParts:\n" + FRAME_PARTS + "Lines: about 150",
                    "Tests: none\nParts:\n" + "".join(FRAME_PARTS.splitlines(True)[:3]) + "Lines: about 120")
        text = swap(text, "### T3: part", "### T2: frame\nBuilds: the flow test written with Playwright, red\nTests: "
                    + FRAME_TEST + "\nParts:\n- the flow test written with Playwright, red: about 30\nLines: about 30\n"
                    "Waits on: T1\nRuns beside: nothing\n\n### T3: part")
        write(os.path.join(root, "tasks.md"), text)
        svg = re.sub(r"\bT(\d+)\b", lambda m: f"T{int(m.group(1)) + 1}" if int(m.group(1)) > 1 else m.group(0),
                     read(os.path.join(root, "tasks.svg")))
        waits = "".join(f'<path data-wait="T2 T{k}" d="M0 0 L1 1"/>' for k in range(3, 11))
        write(os.path.join(root, "tasks.svg"), swap(svg, "</svg>", '<text class="box" x="1" y="1">T2</text>'
                                                    '<path data-wait="T1 T2" d="M0 0 L1 1"/>' + waits + "</svg>"))
        how and how(root)
        cwd = os.getcwd()
        os.chdir(tmp)
        try:
            return ct.check("case/tasks", ARGS[0], 1, *ARGS[2:5], ARGS[5])
        finally:
            os.chdir(cwd)

    def test_frame_tasks(self):
        """A big frame split into frame tasks passes; each way it can break fails with its own line."""
        t = lambda root: os.path.join(root, "tasks.md")  # noqa: E731
        rows = [  # (the break, a line of the FAILs that must be there; None: no FAIL at all)
            (None, None),
            (lambda r: write(t(r), swap(read(t(r)), "Lines: about 120\nWaits on: nothing", "Lines: about 120\nWaits on: T2")),
             "waits: T1 waits on T2: a frame task waits only on the frame tasks before it"),
            (lambda r: write(t(r), swap(read(t(r)), "Lines: about 160\nWaits on: T1, T2\n",
                                        "Lines: about 160\nWaits on: T1\n")),
             "waits: T3 waits on T1, not T1, T2 (every frame task)"),
            (lambda r: write(t(r), swap(read(t(r)), "Lines: about 30\nWaits on: T1", "Lines: about 40\nWaits on: T1")),
             "lines: T2 is about 40 lines but its parts add up to 30"),
        ]
        for how, want in rows:
            with self.subTest(want=want), tempfile.TemporaryDirectory() as tmp:
                shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
                fails = self.split(tmp, how)
                if want is None:
                    self.assertEqual(fails, [])
                else:
                    self.assertTrue(any(f.startswith(want) for f in fails), want + "\n" + "\n".join(fails))
        with tempfile.TemporaryDirectory() as tmp:  # a frame task after a part task
            shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
            root = os.path.join(tmp, "case", "tasks", "data")
            write(t(root), read(t(root)) + "\n### T10: frame\nBuilds: more wiring\nTests: none\nParts:\n- wiring: about 20\n"
                  "Lines: about 20\nWaits on: nothing\nRuns beside: nothing\n")
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                fails = ct.check("case/tasks", ARGS[0], 1, *ARGS[2:5], ARGS[5])
            finally:
                os.chdir(cwd)
            self.assertIn("tasks: T10 is a frame task after a part or attach task: every frame task comes first", fails)

    def test_inputs_gate(self):
        p = subprocess.run([sys.executable, CHECK, "--inputs", *ARGS], cwd=CHAOS, capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stdout.splitlines(), [
            "Missing: case/plan/data/approved.md: Approved: yes from check-milestones.py --approved; it prints "
            "Approved: no: no data/approved.md; the owner approves the plan first",
            "Missing: case/stories/: milestone 1's stories, passing check-story.py and trace.py scenarios; "
            "check-story.py prints FAILS: 1",
            "Missing: case/stories/decisions.md: nothing open; open: P1",
            "Missing: case/system/data/decisions.md: nothing open; open: Q2"])
        p = subprocess.run([sys.executable, CHECK, "--inputs", *ARGS], cwd=REVISE, capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (0, "Inputs: ready\n"))

    def test_inputs_missing_milestone_and_folders(self):
        args = ["case/plan/", "4", "case/none", "case/nosystem", "case/requirements", "case/design/round-1/"]
        p = subprocess.run([sys.executable, CHECK, "--inputs", *args], cwd=REVISE, capture_output=True, text=True)
        self.assertEqual(p.stdout.splitlines(), [
            "Missing: case/plan/data/milestones.md: a ## Milestone 4: section",
            "Missing: case/none/: milestone 4's stories, from write-stories",
            "Missing: case/nosystem/data/system.md: the tech design, from design-system"])

    def test_approved(self):
        """--approved: the owner's approval, in her own words, stands for tasks.md as it is now."""
        own = '- (chat, December 8th, 2026, owner) "milestone 1 lgtm"\n'
        rows = [  # (what is done to the copy's data/, the line printed)
            (lambda d: None, "Approved: no: no data/approved.md"),
            (lambda d: (write(os.path.join(d, "approved.md"), own),
                        shutil.copy(os.path.join(d, "tasks.md"), os.path.join(d, "approved-tasks.md"))),
             'Approved: yes: the owner\'s "milestone 1 lgtm" in approved.md; tasks.md is as approved'),
            (lambda d: (write(os.path.join(d, "approved.md"), "# Approved\n" + own.replace("owner", "front desk")),
                        shutil.copy(os.path.join(d, "tasks.md"), os.path.join(d, "approved-tasks.md"))),
             'Approved: no: no `- (<where>, <date>, owner) "<her words>"` line in data/approved.md'),
            (lambda d: write(os.path.join(d, "approved.md"), own),
             "Approved: no: no data/approved-tasks.md, tasks.md as the owner approved it"),
            (lambda d: (write(os.path.join(d, "approved.md"), own),
                        write(os.path.join(d, "approved-tasks.md"), read(os.path.join(d, "tasks.md")) + "\n")),
             "Approved: no: tasks.md isn't approved-tasks.md, as the owner approved it; the owner approves the tasks "
             "again"),
        ]
        for change, line in rows:
            with self.subTest(line=line), tempfile.TemporaryDirectory() as tmp:
                shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
                change(os.path.join(tmp, "case", "tasks", "data"))
                p = subprocess.run([sys.executable, CHECK, "--approved", "case/tasks"], cwd=tmp, capture_output=True,
                                   text=True)
                self.assertEqual((p.returncode, p.stdout), (0 if line.startswith("Approved: yes") else 1, line + "\n"))

    def test_usage(self):
        p = subprocess.run([sys.executable, CHECK, "x"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
