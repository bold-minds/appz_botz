"""Unit test: scripts/check-system.py catches each of the contract's checks, one row per rule, each broken one way;
the right folder passes. The folder is the revise case's frozen system, with the case's design and requirements
beside it, its pages built. No model; about three seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check-system.py")
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
CASE = os.path.join(HERE, "cases", "revise-found-it", "case")
MD, DEC, HTML = "system/data/system.md", "system/data/decisions.md", "system/data/system.html"
API = "system/data/api-items-program.md"
L1, BOARD, ITEMS = "system/data/level-1.svg", "system/data/level-2-board.svg", "system/data/level-2-items-program.svg"
STANDS = "design/round-1/stands.md"
SERVER = "On a small server the office already has"
SERVER_WANT = f'- Kept on a small server the office already has: "{SERVER}" (decision page, December 7th, 2026, owner, Q1 picked)\n'
# the case's stands.md with the owner's words on where the app runs kept for the tech design, as design-app now sorts
# them: this design honours them with a `said: "<words>"` rest or a question's pick
with open(os.path.join(CASE, STANDS), encoding="utf-8") as _f:
    STANDS_TEXT = _f.read()
STANDS_TECHED = STANDS_TEXT.replace(SERVER_WANT, "") + \
    f'\n## For the tech design\n- "{SERVER}" (decision page, December 7th, 2026, owner, Q1 picked)\n'
with open(os.path.join(CASE, MD), encoding="utf-8") as _f:
    MD_TEXT = _f.read()
# Level 1 as written, to move it out of its place
LEVEL1 = MD_TEXT[MD_TEXT.index("## Level 1:"):MD_TEXT.index("## Level 2: Board")]
SERVER_BUILT = "on the small server the office already has, in one SQLite file with the photos as files beside it (A5, Q2 picked)"
TESTED = ("- unit, behavior and e2e tests: unit tests run items on its own with go test on a temporary folder, and the "
          "board's scripts in a headless browser; behavior and e2e tests run against the app's programs started by "
          "Docker Compose, restarted on empty data before each scenario; "
          "behavior tests run each scenario's Given/When/Then word for word (playwright-bdd on the board against "
          "items, godog for scenarios items alone serves); e2e tests run the app as people use it (Playwright on a "
          "phone-sized browser)\n")
OLD_TESTED = ("- part, attach and flow tests: part tests run items on its own with go test on a temporary folder; attach "
              "tests run the board against items; flows run the app as people use it (Playwright on a phone-sized "
              "browser)\n")
ITEM_DATA = ("- `item`: what it is, where it was found, its photo, the day it was added, claimed or not, kept in `items`, "
             "for A1, A2, A3, A4, A5.\n")
RUNS = ("- get the board: open its web address on a phone (A1)\n- update: a new items program is put on the office "
        "server; the items and photos stay (A5)\n")

# (row, the change: (old, new) in system.md, (file, old, new), a list of those, or ("rm", a file); the FAIL it must
# print, its kind first; None means it passes)
ROWS = [
    ("right", None, None),
    # form
    ("a first line not `# System: <app>`", ("# System: Found It", "# Design: Found It"), "form: the first line"),
    ("a heading the form doesn't have", ("## Data", "### Notes\n\n## Data"), "form: a heading the form doesn't have"),
    ("text before Level 1", ("\n## Level 1:", "\nA small app.\n\n## Level 1:"), "form: text before"),
    ("a section the form doesn't have", ("## How it runs", "## Risks\n- none\n\n## How it runs"),
     "form: the sections are"),
    ("Level 1 after the Level 2s", [(MD, LEVEL1, ""), (MD, "## Built with", LEVEL1 + "## Built with")],
     "form: the sections are"),
    ("no Level 2", [(MD, "## Level 2: Board", "## Board"), (MD, "## Level 2: Items program", "## Items program")],
     "form: the sections are"),
    ("a Cross-cutting section", ("## How it's tested", "## Cross-cutting\n- install: copy it\n\n## How it's tested"),
     "form: the sections are"),
    ("a line in a section that isn't a list line", ("## Data\n", "## Data\nWhat is kept:\n"),
     "form: Data: a line the form doesn't have"),
    ("a Level 1 box of no kind", ("`Item files` (infrastructure)", "`Item files` (database)"),
     "form: Level 1: a line not"),
    ("a Level 1 arrow not saying how it crosses", (", HTTP on the office network:", ":"), "form: Level 1: a line not"),
    ("a Level 1 arrow with no Fails", (". Fails: when the server doesn't answer, the board says so and keeps what was "
                                       "typed.", "."), "form: Level 1: a line not"),
    ("Level 1 with no service", [(MD, "`Board` (service)", "`Board` (outside)"),
                                 (MD, "`Items program` (service)", "`Items program` (outside)")],
     "form: Level 1 has no service"),
    ("a component with no Interface", (". Interface: List(), Add(item, photo), Photo(id), Claim(id).", "."),
     "form: Level 2: Items program: a line not"),
    ("a lettered arrow neither calls nor events", ("`items client`, calls:", "`items client`, sends:"),
     "form: Level 2: Board: a line not"),
    ("a lettered arrow with no Fails", (". Fails: an error comes back as the route's error answer.", "."),
     "form: Level 2: Items program: a line not"),
    ("a Level 2 with no component", ("## Level 2: Board\n", "## Level 2: Board\n\n## Level 2: Boardz\n"),
     "form: Level 2: Board has no component"),
    ("a data line with no component", (", kept in `items`, for", ", for"), "form: Data: a line not"),
    ("no Built with line", ("## Built with\n", "## Built with\n\n## Built\n"), "form: Built with has no line"),
    ("empty Data and How it runs pass", [(MD, ITEM_DATA, ""), (MD, RUNS, "")], None),
    # levels
    ("Level 1 arrows numbered out of turn", ("- (2) `Items program` -> `Item files`,", "- (3) `Items program` -> "
                                            "`Item files`,"), "levels: the Level 1 arrows are numbered 1, 3"),
    ("a letter used twice in one Level 2", ("- (2) `items` -> `Item files`.", "- (2) `items` -> `Item files`.\n- (b) "
                                            "`routes` -> `items`, events: a claim. Fails: the claim is lost."),
     "levels: Level 2 Items program letters two arrows (b)"),
    ("a Level 2 naming no service", ("## Level 2: Board", "## Level 2: Phone page"),
     "levels: `Level 2: Phone page` names no Level 1 service"),
    ("a service with no Level 2", ("- `Item files`", "- `Printer app` (service): prints the list.\n- `Item files`"),
     "levels: the service `Printer app` has no Level 2"),
    ("a Level 2 there twice", ("## Level 2: Items program", "## Level 2: Board"),
     "levels: `Level 2: Board` is there twice"),
    ("a numbered arrow in a Level 2 that isn't its Level 1 arrow", ("- (1) `items client` -> `Items program`.",
                                                                    "- (1) `items client` -> `Item files`."),
     "levels: Level 2 Board's (1) `items client` -> `Item files` isn't its Level 1 arrow"),
    ("a Level 1 arrow its service's Level 2 doesn't carry", ("- (2) `items` -> `Item files`.\n", ""),
     "levels: Level 1's (2) `Items program` -> `Item files` leaves Items program"),
    # rests
    ("a Built with line resting on nothing", ("JavaScript (Q1 picked)", "JavaScript"),
     "rests: Built with `language` doesn't end"),
    ("a Built with line resting on prose", ("JavaScript (Q1 picked)", "JavaScript (it is fast)"),
     "rests: Built with `language` doesn't end"),
    ("a default with its reason passes", ("JavaScript (Q1 picked)", "JavaScript (default: the office knows it)"),
     "decisions: Q1 is a question no line"),
    ("a Built with choice of our own resting on a default",
     ("JavaScript (Q1 picked)", "a small script of our own (default: it is a few lines)"),
     "rests: Built with `language` is built by us on a `default:`"),
    ("a hand-written choice resting on a default",
     ("JavaScript (Q1 picked)", "a hand-written script (default: it is a few lines)"),
     "rests: Built with `language` is built by us on a `default:`"),
    ("a Built with choice of our own resting on a requirement and a pick, passing",
     ("JavaScript (Q1 picked)", "a hand-written script of our own, as no library reads the office's files (A1, Q1 picked)"),
     None),
    ("a widely used library named for the job, on a default reason",
     ("JavaScript (Q1 picked)", "JavaScript, with the widely used Preact library (default: it is the common choice)"),
     "decisions: Q1 is a question no line"),
    ("an answered question cited as answered passes", ("JavaScript (Q1 picked)", "JavaScript (Q1 answered)"), None),
    ("an Owns rule with no ids", ("In the box shows what's in the box (A1);", "In the box shows what's in the box;"),
     "rests: `screens` owns a rule with no requirement ids"),
    ("a How it runs line with no ids", ("open its web address on a phone (A1)", "open its web address on a phone"),
     "rests: How it runs `get the board` doesn't end"),
    ("a How it runs line resting on a default", ("on a phone (A1)", "on a phone (default: phones are handy)"),
     "rests: How it runs `get the board` doesn't end"),
    ("an id that is no requirement", ("shows what's in the box (A1)", "shows what's in the box (A9)"),
     "rests: `screens` names A9, which is no requirement"),
    ("a question decisions.md doesn't have", ("JavaScript (Q1 picked)", "JavaScript (Q7 picked)"),
     "rests: Built with `language` rests on Q7 picked"),
    # one part
    ("one rule in two components", ("kept on the office's small server (A5)",
                                     "kept on the office's small server (A5, A1)"),
     "one part: A1 is owned by `screens`, `items`"),
    # names
    ("a Level 1 arrow to no box", ("- (2) `Items program` -> `Item files`,", "- (2) `Items program` -> `Disk`,"),
     "names: Level 1's (2) `Items program` -> `Disk` names `Disk`"),
    ("a lettered arrow to no component of its service", ("- (a) `screens` -> `items client`", "- (a) `screens` -> "
                                                         "`items`"),
     "names: Level 2 Board's (a) `screens` -> `items` names `items`, which is no component of it"),
    ("data kept in no component", ("kept in `items`", "kept in `disk`"), "names: `item` is kept in `disk`"),
    ("two components of one name", ("- `items`: keeps the items", "- `routes`: keeps the items"),
     "names: two boxes named `routes`"),
    ("a component named as a Level 1 box", ("- `routes`: answers", "- `Item files`: answers"),
     "names: two boxes named `Item files`"),
    # diagram
    ("no Level 1 drawing", ("rm", L1), "diagram: Level 1 has no data/level-1.svg"),
    ("no drawing of a Level 2", ("rm", BOARD), "diagram: Level 2 Board has no data/level-2-board.svg"),
    ("a drawing not SVG", (L1, '<svg xmlns="http://www.w3.org/2000/svg"', "<svg"), "diagram: level-1.svg isn't SVG"),
    ("a drawing holding Mermaid", (L1, "<title>", "<desc>mermaid graph LR</desc><title>"),
     "diagram: level-1.svg holds Mermaid"),
    ("a component its drawing doesn't draw", ("- `items`: keeps", "- `keeper`: keeps"),
     "diagram: level-2-items-program.svg doesn't draw the box `keeper`"),
    ("a Level 2 drawing without the Level 1 box its numbered arrow reaches",
     (BOARD, '<text class="box" x="524" y="94" font-size="16" font-weight="650" fill="#4b5058">Items program</text>', ""),
     "diagram: level-2-board.svg doesn't draw the box `Items program`"),
    ("a box drawn that system.md doesn't name", (BOARD, ">items client</text>",
                                                  '>items client</text><text class="box">share sheet</text>'),
     "diagram: level-2-board.svg draws a box `share sheet` that Level 2 Board doesn't name"),
    ("an arrow its drawing doesn't mark", (L1, '<text class="arrow" x="512" y="190.5" fill="#ffffff">2</text>', ""),
     "diagram: level-1.svg doesn't mark the arrow (2)"),
    ("an arrow marked that its level doesn't have", (BOARD, ">a</text>", '>a</text><text class="arrow">c</text>'),
     "diagram: level-2-board.svg marks an arrow (c)"),
    # tested
    ("no How it's tested line", (TESTED, ""), "tested: How it's tested isn't one line"),
    ("test layers by their retired names", (TESTED, OLD_TESTED), "tested: How it's tested isn't one line"),
    ("two test lines", (TESTED, TESTED + "- chaos tests: kill the server\n"), "tested: How it's tested isn't one line"),
    ("behavior tests that run against a temporary folder, not the Compose programs",
     ("behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data "
      "before each scenario", "behavior tests run the board against items on a temporary folder"),
     "tested: How it's tested isn't one line"),
    ("programs not restarted on empty data before each scenario",
     (", restarted on empty data before each scenario", ""), "tested: How it's tested isn't one line"),
    ("a command-line app runs its built command instead of Compose",
     ("behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data "
      "before each scenario", "behavior and e2e tests run the built command, an app with no program that keeps "
      "running"), None),
    ("an outside web service faked by a mock server, right",
     [(MD, "- `Item files` (infrastructure)", "- `Weather site` (outside): the weather the items program reads.\n"
                                               "- `Item files` (infrastructure)"),
      (L1, ">Item files</text>", '>Item files</text><text class="box">Weather site</text>'),
      (MD, "before each scenario; ", "before each scenario; `Weather site` faked by mmock, its mocks as files; ")],
     None),
    ("a box faked that is no outside box",
     ("before each scenario; ", "before each scenario; `Item files` faked by mmock, its mocks as files; "),
     "tested: `Item files` is faked by a mock server, but it is no outside box"),
    ("a service we build faked on the line: only a task built ahead of it mocks it",
     ("before each scenario; ", "before each scenario; `Items program` faked by mmock, its mocks as files; "),
     "tested: `Items program` is faked by a mock server, but it is no outside box of Level 1: a piece we build runs "
     "real here, mocked only in a task built ahead of it (plan-tasks)"),
    ("chaos e2e tests no requirement asks for",
     ("(Playwright on a phone-sized browser)", "(Playwright on a phone-sized browser, with a chaos variant)"),
     "tested: `chaos` tests named with no requirement id"),
    ("a perf e2e variant a requirement asks for passes",
     ("(Playwright on a phone-sized browser)", "(Playwright on a phone-sized browser, a perf variant for A1)"),
     None),
    # stands
    ("no stands.md", ("rm", STANDS), "stands: no stands.md"),
    ("a quote resting on a Replaced line", ("on a phone (A1)", 'on a phone, to "take it off the board" (A1)'),
     "quote: system.md: \"take it off the board\" rests on words stands.md lists under ## Replaced"),
    ("a quote of a Ruled out line in decisions.md",
     (DEC, "Why: One file to back up", 'Why: "Taking an item off the board asks you to confirm first." One file'),
     "quote: decisions.md: \"Taking an item off the board"),
    ("a Ruled out term in system.md", ("and Mark claimed (A4)", "and Mark claimed, no need to confirm first (A4)"),
     "term: system.md line 11 uses a Ruled out term: confirm first"),
    ("a Ruled out term in a drawing", (L1, ">claims</text>", ">claims, confirm first</text>"),
     "term: level-1.svg's text uses a Ruled out term: confirm first"),
    ("a Ruled out term on the page", (HTML, "</main>", "<p>confirm first</p></main>"),
     "term: system.html's text uses a Ruled out term: confirm first"),
    ("a Ruled out term in a question", (DEC, "Blocks: Every part's code.", "Blocks: Every part's code; confirm first."),
     "term: decisions.md uses a Ruled out term: confirm first"),
    ("no system.html", ("rm", HTML), "term: no data/system.html"),
    # the owner's words kept for the tech design: each honoured by a said: rest or a question
    ("a line kept for the tech design that nothing quotes", [(STANDS, STANDS_TEXT, STANDS_TECHED)],
     f'tech: "{SERVER}"'),
    ("a line kept for the tech design, honoured by a said: rest, right",
     [(STANDS, STANDS_TEXT, STANDS_TECHED), (MD, SERVER_BUILT, SERVER_BUILT.replace("Q2 picked)", f'Q2 picked, said: "{SERVER}")'))],
     None),
    ("a line kept for the tech design, honoured by a question, right",
     [(STANDS, STANDS_TEXT, STANDS_TECHED), (DEC, "Why: One file to back up", f'Why: You said "{SERVER}". One file to back up')],
     None),
    ("a said: rest alone on a How it runs line, right",
     [(STANDS, STANDS_TEXT, STANDS_TECHED), (MD, "open its web address on a phone (A1)", f'open its web address on a phone (said: "{SERVER}")')],
     None),
    ("a said: rest on words no one said", (SERVER_BUILT, SERVER_BUILT.replace("Q2 picked)", 'Q2 picked, said: "Anything goes")')),
     'quote: system.md: said: "Anything goes"'),
    # endpoints: each service other parts call has its API, from design-api, passing design-api's own check
    ("an endpoint's block in system.md", ("as its API sets out.\n", "as its API sets out.\n  - `list()`: the box "
                                                                     "(A1).\n"),
     "form: Level 2: Items program: a line the form doesn't have:   - `list()`"),
    ("an HTTP route in system.md", ("as its API sets out.", "as its API sets out: GET /items."),
     "endpoints: system.md line 17 names GET /items"),
    ("a called service with no API", ("rm", API), "endpoints: `Items program` takes calls over a Level 1 arrow and "
                                                  "has no API"),
    ("an API of a service no Level 1 arrow calls", ("cp", API, "system/data/api-board.md"),
     "endpoints: data/api-board.md is the API of `Board`, which no Level 1 arrow brings calls into"),
    ("an API of no service", ("cp", API, "system/data/api-printer.md"),
     "endpoints: data/api-printer.md is the API of no Level 1 service"),
    ("an API failing design-api's check: a POST answering 200", (API, "    - Response (201):", "    - Response (200):"),
     "endpoints: api-items-program.md: statuses: `POST /items` answers 200"),
    ("an API naming a component that takes no calls", (API, "- `routes`: the items", "- `items`: the items"),
     "endpoints: api-items-program.md: service: `items` is no component"),
    ("an API endpoint resting on an id that is no requirement", (API, "photo if there is one (A3).",
                                                                 "photo if there is one (A9)."),
     "rests: api-items-program.md: `routes`'s `POST /items` names A9, which is no requirement"),
    ("a Ruled out term in an API", (API, '"what": "A blue umbrella", "where"', '"what": "confirm first", "where"'),
     "term: api-items-program.md: line"),
    ("an API example's JSON holding replaced words: data, not a quote, right",
     (API, '"what": "A blue umbrella", "where"', '"what": "take it off the board", "where"'), None),
    ("an API field holding a quote of replaced words", (API, "`what` (string, required): what it is.",
                                                        '`what` (string, required): what it is, to "take it off the '
                                                        'board".'),
     "quote: api-items-program.md: \"take it off the board\" rests on words stands.md lists under ## Replaced"),
    ("a question only an API rule rests on, right",
     [(DEC, "Status: open\n\n### Q2", "Status: open\n\n### Q3\nQuestion: Will the API ever change its paths?\n"
       "Blocks: Its paths.\nPick: No\nWhy: One caller.\nStatus: open\n\n### Q2"),
      (API, "\n\n## Errors", "\n- versions: none (Q3 picked)\n\n## Errors")], None),
    # decisions
    ("decisions.md not in its form", (DEC, "Blocks: Every part's code.\n", ""), "decisions: Q1 has no `Blocks:` line"),
    ("a proposal in decisions.md", (DEC, "## Proposals\n", "## Proposals\n\n### P1\nProposal: Items can be printed.\n"
                                    "Why: For the wall.\nPick: accept\nStatus: open\n"),
     "decisions: decisions.md holds proposal P1"),
    ("a question no line rests on", (DEC, "Status: open\n\n### Q2", "Status: open\n\n### Q3\nQuestion: Which colour?\n"
                                     "Blocks: The page.\nPick: Blue\nWhy: Calm.\nStatus: open\n\n### Q2"),
     "decisions: Q3 is a question no line of system.md or an API rests on"),
    ("no decisions.md", ("rm", DEC), "decisions: no data/decisions.md"),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def built(root):
    """A copy of the case with its pages built, as finish.py leaves it; the case folder inside it."""
    shutil.copytree(CASE, os.path.join(root, "case"))
    subprocess.run([sys.executable, FINISH, "case/system", "case/design/round-1", "case/requirements"],
                   cwd=root, capture_output=True, check=True)
    return os.path.join(root, "case")


class TestCheckSystem(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                c = built(root)
                if change and change[0] == "rm":
                    os.remove(os.path.join(c, change[1]))
                elif change and change[0] == "cp":
                    shutil.copy(os.path.join(c, change[1]), os.path.join(c, change[2]))
                elif change:
                    for one in change if isinstance(change, list) else [change]:
                        path, old, new = (MD, *one) if len(one) == 2 else one
                        text = read(os.path.join(c, path))
                        self.assertIn(old, text)
                        with open(os.path.join(c, path), "w", encoding="utf-8") as f:
                            f.write(text.replace(old, new, 1))
                p = subprocess.run([sys.executable, SCRIPT, os.path.join(c, "system"), os.path.join(c, "design",
                                                                                                    "round-1"),
                                    os.path.join(c, "requirements")], capture_output=True, text=True)
                lines = p.stdout.splitlines()
                fails = [l[5:] for l in lines if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual(lines[-1:], ["FAILS: 0"], p.stdout + p.stderr)
                    self.assertEqual(p.returncode, 0)
                else:
                    self.assertTrue(any(f.startswith(want) for f in fails), f"{want!r} not in {fails}")
                    self.assertEqual(lines[-1], f"FAILS: {len(fails)}")
                    self.assertEqual(p.returncode, 1)

    def test_drawing_names(self):
        """A level's drawing is named from its service: lower case, each run of other characters one hyphen."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("check_system", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for level, want in ((None, "level-1.svg"), ("Web app", "level-2-web-app.svg"),
                            ("Feedling program", "level-2-feedling-program.svg"),
                            ("API & sync (v2)", "level-2-api-sync-v2.svg")):
            self.assertEqual(mod.drawing_name(level), want)

    def test_ids(self):
        """--ids: each requirement added or changed since the system was written rests some line of system.md."""
        rows = [("a named id some line rests on, right", "A1", False, None),
                ("a named id only an API endpoint rests on, right", "A6", "api", None),
                ("a named id no line rests on", "A6", True, "rests: A6 is new in the requirements and no line"),
                ("a named id that is no requirement", "A9", False, "rests: A9, named as new, is no requirement")]
        for name, ids, add, want in rows:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                c = built(root)
                if add:
                    p = os.path.join(c, "requirements", "data", "requirements.md")
                    text = read(p)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(text.replace("## Not requirements yet", "**A6. Found items wait in the box.**\nFrom: "
                                             "screens/list.html (1. In the box)\n\n## Not requirements yet", 1))
                if add == "api":  # the new requirement rests only the API's endpoint
                    p = os.path.join(c, API)
                    text = read(p)
                    self.assertIn("for In the box (A1, A2).", text)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(text.replace("for In the box (A1, A2).", "for In the box (A1, A2, A6).", 1))
                p = subprocess.run([sys.executable, SCRIPT, os.path.join(c, "system"), os.path.join(c, "design", "round-1"),
                                    os.path.join(c, "requirements"), "--ids", ids], capture_output=True, text=True)
                fails = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual((fails, p.returncode), ([], 0), p.stdout)
                else:
                    self.assertEqual(len(fails), 1, p.stdout)
                    self.assertTrue(fails[0].startswith(want), p.stdout)

    def test_usage(self):
        for args in (["a"], ["a", "b", "c", "--ids"], ["a", "b", "c", "d"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
