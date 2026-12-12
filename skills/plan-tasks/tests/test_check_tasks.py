"""Unit test: check-tasks.py fails each rule of the contract when, and only when, that rule breaks. One table test on a
copy of the revise case's folder (Found It's milestone 1, `FAILS: 0`), broken one way at a time; the same on the folder
with a task split into parts; then the inputs gate on the chaos case. No model; seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import os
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
T5_HEAD = "### T5: 02-1, 02-2: see what's in the box\n"
BOX_1 = "`In the box shows what each item is and where it was found` in `web/features/in-the-box.feature`: 02-1"
BOX_2 = "`The newest item is listed first` in `web/features/in-the-box.feature`: 02-2"
E2E_BOX = ("`add-and-see: an item added with its photo is the first thing In the box shows` in "
           "`web/e2e/journey-box.spec.ts`: `add-and-see` through 01-1, 02-2; point 01-1, 02-2")
E2E_DOWN = ("`add-and-see: after the server was down, the same person adds an item without a photo` in "
            "`web/e2e/journey-down.spec.ts`: `add-and-see` through 01-4, 01-2; point 01-4; recovers 01-4, (1), (a)")
E2E_PHOTO = ("`add-and-see: after the photo can't be saved, the same person adds the item without it` in "
             "`web/e2e/journey-photo.spec.ts`: `add-and-see` through 01-1, 01-2; point 01-2; recovers (2), (b)")
DOWN = "`add-and-see: after the server was down, the same person adds an item without a photo`"
PHOTO = "`add-and-see: after the photo can't be saved, the same person adds the item without it`"
FAILED = f"01-4: recovered by {DOWN}\n"
FAILED_ALL = (FAILED + f"- (1): recovered by {DOWN}\n- (a): recovered by {DOWN}\n- (2): recovered by {PHOTO}\n"
              f"- (b): recovered by {PHOTO}\n")
T2_HEAD = "### T2: 01-1, 01-2: add a found item\n"
KEPT_NAME = "`An item added on one phone shows on another`"
KEPT = KEPT_NAME + " in `web/features/kept-on-the-server.feature`: 01-3"
DOWN_NAME = "`The board says so when it can't reach the server`"
DOWN_TEST = DOWN_NAME + " in `web/features/server-down.feature`: 01-4"


def brk(root, how):
    """Break the copy one way."""
    e = lambda old, new, rel=T: edit(root, rel, old, new)  # noqa: E731
    if how == "title":
        e("# Tasks: Found It, Milestone 1:", "# Tasks for Found It:")
    if how == "title names another milestone":
        e("Milestone 1: Add what you find", "Milestone 2: Add what you find")
    if how == "a section the form lacks":
        e("## Tasks\n", "## Notes\nKeep it small.\n\n## Tasks\n")
    if how == "a line the form lacks":
        e("Waits on: T1, T2\n\n### T4", "Waits on: T1, T2\nRuns beside: T4\n\n### T4")
    if how == "task line missing":
        e("Lines: about 140\n", "")
    if how == "behavior test line not in form":
        e("web/features/foundation.feature`: foundation", "web/features/foundation.feature`")
    if how == "components not in form":
        e("Components: `screens` in `Board`, `routes` in `Items program`\nLines: about 150",
          "Components: screens, routes\nLines: about 150")
    if how == "heading not in form":
        e("### T3: 01-3: items kept on the office's server", "### T3: items kept on the office's server")
    if how == "lines not a number":
        e("Lines: about 140", "Lines: about many")
    if how == "lines over 400":
        e("Lines: about 140", "Lines: about 450")
    if how == "lines at 400":
        e("Lines: about 140", "Lines: about 400")
    if how == "lines at 0, no source: tests never counted":
        e("Lines: about 140", "Lines: about 0")
    if how.startswith("limit"):  # the first task's estimate and, maybe, an owner's Limit line after it
        est, limit = {
            "limit: 450, no Limit": ("450", ""),
            "limit: 450, Limit 500 quoted": ("450", '\nLimit: 500 lines (chat, December 12th, 2026, owner) "go"'),
            "limit: 450, Limit 400": ("450", '\nLimit: 400 lines (chat, December 12th, 2026, owner) "go"'),
            "limit: 140, Limit 400": ("140", '\nLimit: 400 lines (chat, December 12th, 2026, owner) "go"'),
            "limit: 550, Limit 500": ("550", '\nLimit: 500 lines (chat, December 12th, 2026, owner) "go"'),
            "limit: Limit with no quoted words": ("450", "\nLimit: 500 lines (chat, December 12th, 2026, owner)"),
            "limit: Limit with no owner": ("450", '\nLimit: 500 lines (chat, December 12th, 2026) "go"'),
        }[how]
        e("Lines: about 140", f"Lines: about {est}{limit}")
    if how.startswith("mock"):  # T4 built ahead on a mock of `routes`, which T5 puts in for real
        until, removes, t5_waits, t4_names, t5_names = {
            "mock: right": ("T5", "T4", "T1, T2, T3, T4", True, True),
            "mock: until a task that isn't there": ("T9", "T4", "T1, T2, T3, T4", True, True),
            "mock: until an earlier task": ("T2", "T4", "T1, T2, T3, T4", True, True),
            "mock: until the e2e task": ("T6", "T4", "T1, T2, T3, T4", True, True),
            "mock: the later task not removing it": ("T5", None, "T1, T2, T3, T4", True, True),
            "mock: the later task not waiting on it": ("T5", "T4", "T1, T2, T3", True, True),
            "mock: the later task not naming the component": ("T5", "T4", "T1, T2, T3, T4", True, False),
            "mock: the mocking task not naming the component": ("T5", "T4", "T1, T2, T3, T4", False, True),
            "mock: removed with no mock": (None, "T4", "T1, T2, T3, T4", True, True),
            "mock: removed from another task": ("T5", "T3", "T1, T2, T3, T4", True, True),
        }[how]
        if until:
            e("keeping what was typed, so it can be added again", "keeping what was typed, so it can be added "
              f"again; mocks `routes` in `Items program` with mmock until {until}")
        if t4_names:
            e("Components: `screens` in `Board`, `items client` in `Board`\nLines: about 110",
              "Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`\n"
              "Lines: about 110")
        if removes:
            e("where it was found, the newest first", "where it was found, the newest first; removes the mock of "
              f"`routes` in `Items program` from {removes}")
        if not t5_names:
            e("`items client` in `Board`, `routes` in `Items program`, `items` in `Items program`\nLines: about 170",
              "`items client` in `Board`, `items` in `Items program`\nLines: about 170")
        e("Lines: about 170\nWaits on: T1, T2, T3", f"Lines: about 170\nWaits on: {t5_waits}")
    if how == "default with no reason":
        write(os.path.join(root, T), read(os.path.join(root, T)) + "\n## Defaults taken\n- Nobody gave an order.\n")
    if how == "default, right":
        write(os.path.join(root, T), read(os.path.join(root, T)) + "\n## Defaults taken\n- The behavior tests run in "
              "a headless browser: the tech design says so for its scripts.\n")
    if how == "plan not approved":
        os.remove(os.path.join(root, "case/plan/data/approved.md"))
    if how == "stories open":
        reopen(root, "case/stories/decisions.md", "P1")
    if how == "system open":
        reopen(root, "case/system/data/decisions.md", "Q1")
    if how == "T1 not the foundation":
        e("### T1: foundation", "### T1: 01-1: foundation")
    if how == "a later task a foundation":
        e("### T4: 01-4: the board can't reach the server", "### T4: foundation")
    if how == "tasks not in order":
        e("### T5: 02-1", "### T7: 02-1")
    if how == "scenario in no task":
        e(T5_HEAD, "### T5: 02-1: see what's in the box\n")
        e("- " + BOX_2 + "\n", "")
    if how == "scenario in two tasks":
        e("### T4: 01-4:", "### T4: 01-3, 01-4:")
        e(DOWN_TEST + "\n", DOWN_TEST + "\n- " + KEPT_NAME + " in `web/features/server-down.feature`: 01-3\n")
    if how == "test for a scenario no story holds":
        e(BOX_2, "`An item no story holds is listed` in `web/features/in-the-box.feature`: 03-1")
        e(T5_HEAD, "### T5: 02-1, 03-1: see what's in the box\n")
    if how == "heading naming what its tests don't prove":
        e("### T3: 01-3:", "### T3: 01-3, 01-4:")
    if how == "foundation test proves a scenario":
        e("web/features/foundation.feature`: foundation", "web/features/foundation.feature`: 01-1")
    if how == "task with no behavior test":
        e("- " + DOWN_TEST + "\n", "")
    if how == "test named in two tasks":
        e("- " + DOWN_TEST, "- " + KEPT_NAME + " in `web/features/server-down.feature`: 01-3")
    if how == "test named twice in a task":
        e("- " + DOWN_TEST + "\n", "- " + DOWN_TEST + "\n- " + DOWN_TEST + "\n")
    if how == "a foundation test for no one":
        e(KEPT, KEPT_NAME + " in `web/features/kept-on-the-server.feature`: foundation")
    if how == "red until, a form the contract dropped":
        e("web/features/server-down.feature`: 01-4", "web/features/server-down.feature`: 01-4; red until T5")
    if how == "behavior test named the old way":
        e(DOWN_TEST, "`server-down: the board says so and keeps what was typed when the server doesn't answer` in "
          "`e2e/server-down.spec.js`: 01-4")
    if how == "behavior test in a file that isn't a feature":
        e(DOWN_TEST, DOWN_NAME + " in `web/features/server-down.ts`: 01-4")
    if how.startswith("behavior test named"):  # the owner, reviewing a pull request: "I thought we weren't naming
        name = {  # scenarios with numbers and parts which are point in time references."
            "behavior test named by its scenario id": "01-4",
            "behavior test named by another scenario's id": "01-3",
            "behavior test named by its scenario id and a part": "01-4, part 1 of 3",
            "behavior test named by a task id": "T4 says the server is down",
            "behavior test named by a milestone id": "The board says so in M1",
            "behavior test named in plain words, a number among them": "The board says so when 1 server can't be "
                                                                       "reached",
        }.get(how)
        if name:
            e(DOWN_NAME, f"`{name}`")
    if how == "foundation's behavior test named foundation":
        e("`The board opens at its address`", "`foundation`")
    if how == "feature file named by two tasks":
        e(DOWN_TEST, DOWN_NAME + " in `web/features/kept-on-the-server.feature`: 01-4")
    if how == "a task with two feature files":
        e(BOX_2, "`The newest item is listed first` in `web/features/newest-first.feature`: 02-2")
    if how == "e2e test in a feature file":
        e("`web/e2e/journey-box.spec.ts`", "`web/features/journey-box.feature`")
    if how == "feature file named for its scenario id":
        e(DOWN_TEST, DOWN_NAME + " in `web/features/01-4-server-down.feature`: 01-4")
    if how == "e2e file named for a task id":
        e("`web/e2e/journey-box.spec.ts`", "`web/e2e/t6-journey-box.spec.ts`")
    if how == "e2e test named in two tasks":
        e("after the server was down, the same person adds an item without a photo", "an item added with its photo "
          "is the first thing In the box shows")
        e("`web/e2e/journey-down.spec.ts`", "`web/e2e/journey-box.spec.ts`")
    if how == "flow with no e2e test":
        e("E2E tests:\n- " + E2E_BOX + "\n- " + E2E_DOWN + "\n- " + E2E_PHOTO + "\n", "")
        e("\n## Failures\n- " + FAILED_ALL, "")
    if how == "no final e2e task":
        p = os.path.join(root, T)
        text = read(p)
        write(p, text[:text.index("### T6:")] + text[text.index("\n## Failures"):])
    if how == "e2e task not waiting on every scenario task":
        e("Waits on: T1, T2, T3, T4, T5", "Waits on: T1, T2, T3, T4")
    if how == "e2e test in a scenario task":
        e("Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`, `items` in "
          "`Items program`", "E2E tests:\n- `add-and-see: kept, then seen` in `e2e/early.spec.js`: `add-and-see` "
          "through 01-2, 01-3; point 01-3\nComponents: `screens` in `Board`, `items client` in `Board`, `routes` in "
          "`Items program`, `items` in `Items program`")
    if how == "chaos test for a failure Failures lists":
        e("Components: `screens` in `Board`, `routes` in `Items program`\nLines: about 120", "Chaos tests:\n- `chaos-down: the "
          "server answering nothing` in `e2e/chaos-down.spec.js`: 01-4\nComponents: `screens` in `Board`, `routes` "
          "in `Items program`\nLines: about 120")
    if how == "chaos test for a failure Failures doesn't list":
        e("Components: `screens` in `Board`, `routes` in `Items program`\nLines: about 120", "Chaos tests:\n- `chaos-kept: the "
          "server answering nothing` in `e2e/chaos-kept.spec.js`: 01-3\nComponents: `screens` in `Board`, `routes` "
          "in `Items program`\nLines: about 120")
    if how == "e2e test for a flow the plan lacks":
        e("`add-and-see` through 01-1", "`see-everything` through 01-1")
    if how == "e2e test form not met":
        e("; point 01-1, 02-2", "")
    if how == "e2e test travelling one scenario":
        e("through 01-1, 02-2; point 01-1, 02-2", "through 02-2; point 02-2")
    if how == "e2e test's point not among its steps":
        e("through 01-1, 02-2; point 01-1, 02-2", "through 01-1, 02-2; point 01-3")
    if how == "e2e test on a scenario no story holds":
        e("through 01-4, 01-2; point 01-4", "through 01-4, 09-1; point 01-4")
    if how == "two e2e tests with one point":
        e("through 01-4, 01-2; point 01-4", "through 01-4, 01-1; point 01-4, 01-1")
    if how == "failure with no recovery journey":
        e("recovered by `add-and-see: after", "recovered by `add-and-see: nothing, after")
    if how == "failure with no way on and no question":
        e("; recovers 01-4, (1), (a)", "; recovers (1), (a)")
        e("recovered by " + DOWN, "no way on, asked in Q1")
    if how == "journey recovering a failure the list lacks":
        e("- " + FAILED, "")
    if how == "an arrow's failure not in Failures":
        e("; recovers (2), (b)", "; recovers (b)")
        e("- (2): recovered by " + PHOTO + "\n", "")
    if how == "Failures listing an arrow the tech design lacks":
        e("; recovers (2), (b)", "; recovers (2), (b), (z)")
        write(os.path.join(root, T), read(os.path.join(root, T)) + f"- (z): recovered by {PHOTO}\n")
    if how == "a failure named in backticks":
        e("; recovers (2), (b)", "; recovers (2), (b), `not_saved`")
        write(os.path.join(root, T), read(os.path.join(root, T)) + f"- `not_saved`: recovered by {PHOTO}\n")
    if how == "grouped task at 400":
        e("Lines: about 290", "Lines: about 400")
    if how == "grouped task over 400":
        e("Lines: about 290", "Lines: about 450")
    if how == "grouped scenarios out of story order":
        e(T5_HEAD, "### T5: 02-2, 02-1: see what's in the box\n")
    if how == "grouped scenarios of two stories":
        e("### T4: 01-4:", "### T4: 01-4, 02-1:")
    if how == "grouped scenario without its behavior test":
        e("- `An item added without a photo is still added` in `web/features/add-a-found-item.feature`: 01-2\n", "")
    if how == "waits on a task that isn't one":
        e("Waits on: T1, T2\n\n### T4", "Waits on: T1, T2, T12\n\n### T4")
    if how == "waits on a later task":
        e("Lines: about 290\nWaits on: T1", "Lines: about 290\nWaits on: T1, T3")
    if how == "T1 waits":
        e("Waits on: nothing", "Waits on: T2")
    if how == "task not building on T1":
        e("Lines: about 110\nWaits on: T1, T2", "Lines: about 110\nWaits on: nothing")
    if how == "component not the tech design's":
        e("Components: `screens` in `Board`, `items client` in `Board`\nLines: about 110",
          "Components: `screens` in `Board`, `items client` in `Items program`\nLines: about 110")
    if how == "service not the tech design's":
        e("Components: `screens` in `Board`, `routes` in `Items program`\nLines: about 150",
          "Components: `screens` in `Board`, `routes` in `Office server`\nLines: about 150")
    if how == "ruled out term":
        e("Builds: In the box showing each item", "Builds: no need to confirm first: In the box showing each item")
    if how == "no stands":
        os.remove(os.path.join(root, "case/design/round-1/stands.md"))
    if how == "no page":
        os.remove(os.path.join(root, "case/tasks/data/tasks.html"))
    if how == "proposal in decisions":
        write(os.path.join(root, "case/tasks/data/decisions.md"), "# Decisions: Found It\n\n## Proposals\n\n### P1\n"
              "Proposal: Test photos too.\nWhy: Photos matter.\nPick: accept\nStatus: open\n\n## Questions\n")


ROWS = [  # (how, the kinds that must fail and no other)
    (None, set()),
    ("grouped task at 400", set()),
    ("grouped task over 400", {"lines"}),
    ("grouped scenarios out of story order", {"tasks"}),
    ("grouped scenarios of two stories", {"tasks", "scenarios"}),
    ("grouped scenario without its behavior test", {"scenarios"}),
    ("title", {"form"}),
    ("title names another milestone", {"form"}),
    ("a section the form lacks", {"form"}),
    ("a line the form lacks", {"form"}),
    ("task line missing", {"form"}),
    ("behavior test line not in form", {"form", "tests"}),
    ("components not in form", {"form"}),
    ("heading not in form", {"form", "tasks", "waits", "scenarios"}),
    ("lines not a number", {"lines"}),
    ("lines over 400", {"lines"}),
    ("lines at 400", set()),
    ("lines at 0, no source: tests never counted", set()),
    ("limit: 450, no Limit", {"lines"}),
    ("limit: 450, Limit 500 quoted", set()),
    ("limit: 450, Limit 400", {"lines"}),
    ("limit: 140, Limit 400", {"lines"}),
    ("limit: 550, Limit 500", {"lines"}),
    ("limit: Limit with no quoted words", {"lines"}),
    ("limit: Limit with no owner", {"lines"}),
    ("default with no reason", {"form"}),
    ("default, right", set()),
    ("plan not approved", {"plan"}),
    ("stories open", {"stories"}),
    ("system open", {"system"}),
    ("T1 not the foundation", {"tasks", "scenarios", "tests"}),
    ("a later task a foundation", {"tasks", "scenarios", "tests"}),
    ("tasks not in order", {"tasks", "waits"}),
    ("scenario in no task", {"scenarios"}),
    ("scenario in two tasks", {"scenarios", "tests"}),
    ("test for a scenario no story holds", {"scenarios", "tasks"}),
    ("heading naming what its tests don't prove", {"scenarios"}),
    ("foundation test proves a scenario", {"scenarios", "tests"}),
    ("task with no behavior test", {"tests", "scenarios"}),
    ("test named in two tasks", {"tests", "scenarios"}),
    ("test named twice in a task", {"tests"}),
    ("behavior test named the old way", {"tests"}),
    ("behavior test in a file that isn't a feature", {"tests"}),
    ("behavior test named by its scenario id", {"tests"}),
    ("behavior test named by another scenario's id", {"tests"}),
    ("behavior test named by its scenario id and a part", {"tests"}),
    ("behavior test named by a task id", {"tests"}),
    ("behavior test named by a milestone id", {"tests"}),
    ("foundation's behavior test named foundation", {"tests"}),
    ("behavior test named in plain words, a number among them", set()),
    ("feature file named by two tasks", {"tests"}),
    ("a task with two feature files", {"tests"}),
    ("e2e test in a feature file", {"tests"}),
    ("feature file named for its scenario id", {"tests"}),
    ("e2e file named for a task id", {"tests"}),
    ("a foundation test for no one", {"tests", "scenarios"}),
    ("red until, a form the contract dropped", {"form", "tests", "scenarios"}),
    ("e2e test named in two tasks", {"tests", "e2e"}),
    ("flow with no e2e test", {"tests", "e2e", "failures"}),
    ("e2e test for a flow the plan lacks", {"e2e"}),
    ("e2e test form not met", {"form"}),
    ("e2e test travelling one scenario", {"e2e"}),
    ("e2e test's point not among its steps", {"e2e"}),
    ("e2e test on a scenario no story holds", {"e2e"}),
    ("two e2e tests with one point", {"e2e"}),
    ("no final e2e task", {"e2e"}),
    ("e2e task not waiting on every scenario task", {"waits"}),
    ("e2e test in a scenario task", {"tests"}),
    ("chaos test for a failure Failures lists", set()),
    ("chaos test for a failure Failures doesn't list", {"e2e"}),
    ("failure with no recovery journey", {"e2e"}),
    ("failure with no way on and no question", {"e2e"}),
    ("journey recovering a failure the list lacks", {"e2e"}),
    ("an arrow's failure not in Failures", {"failures"}),
    ("Failures listing an arrow the tech design lacks", {"failures"}),
    ("a failure named in backticks", set()),
    ("waits on a task that isn't one", {"waits"}),
    ("waits on a later task", {"waits"}),
    ("T1 waits", {"waits"}),
    ("task not building on T1", {"waits"}),
    ("mock: right", set()),
    ("mock: until a task that isn't there", {"mocks"}),
    ("mock: until an earlier task", {"mocks"}),
    ("mock: until the e2e task", {"mocks"}),
    ("mock: the later task not removing it", {"mocks"}),
    ("mock: the later task not waiting on it", {"mocks"}),
    ("mock: the later task not naming the component", {"mocks"}),
    ("mock: the mocking task not naming the component", {"mocks"}),
    ("mock: removed with no mock", {"mocks"}),
    ("mock: removed from another task", {"mocks"}),
    ("component not the tech design's", {"components"}),
    ("service not the tech design's", {"components"}),
    ("ruled out term", {"term"}),
    ("no stands", {"stands"}),
    ("no page", {"term"}),
    ("proposal in decisions", {"decisions"}),
]

PART_NAME = "`The items program lists the items newest first`"
PART_TEST = PART_NAME + " in `items/features/newest-first.feature`: 02-2"  # part 1's: the program's API
FIRST = "`In the box shows what each item is and where it was found` in `web/features/first-in-the-box.feature`: 02-1"
SPLIT_0 = ("### T5: 02-1: see what's in the box\nBuilds: In the box showing each item\nBehavior tests:\n- " + FIRST
           + "\nComponents: `screens` in `Board`, `items client` in `Board`\nLines: about 90\nWaits on: T1, T2, T3\n\n")
SPLIT_1 = ("### T6: 02-2: newest first, part 1 of 2\nBuilds: the items program keeping and listing the items, newest "
           "first\nBehavior tests:\n- " + PART_TEST + "\nComponents: `routes` in `Items program`, `items` "
           "in `Items program`\nLines: about 90\nWaits on: T1, T2, T3\n\n")
SPLIT_2 = ("### T7: 02-2: newest first, part 2 of 2\nBuilds: In the box showing the newest first\n"
           "Behavior tests:\n- " + BOX_2 + "\nComponents: `screens` in `Board`, `items "
           "client` in `Board`\nLines: about 90\nWaits on: T1, T6\n\n")
SPLIT_3 = ("### T8: e2e: add and see\nBuilds: the journeys, last\nE2E tests:\n- " + E2E_BOX + "\n- " + E2E_DOWN + "\n- "
           + E2E_PHOTO + "\nComponents: `screens` in `Board`\nLines: about 120\nWaits on: T1, T2, T3, T4, T5, T6, T7\n\n"
           "## Failures\n- " + FAILED_ALL)


def split(root):
    """The revise case with 02-2 split into two parts, T6 and T7, after 02-1's own task, T5."""
    p = os.path.join(root, T)
    text = read(p)
    write(p, text[:text.index(T5_HEAD)] + SPLIT_0 + SPLIT_1 + SPLIT_2 + SPLIT_3)


SPLIT_ROWS = [  # (how, a line of the FAILs that must be there; None: no FAIL at all)
    (None, None),
    (lambda r: edit(r, T, "Behavior tests:\n- " + PART_TEST + "\n", ""),
     "tests: T6 has no behavior test of its own"),
    (lambda r: edit(r, T, "Behavior tests:\n- " + BOX_2 + "\n", ""),
     "tests: T7 has no behavior test of its own"),
    (lambda r: edit(r, T, "Components: `routes` in `Items program`, `items` in `Items program`\nLines: about 90",
                    "E2E tests:\n- " + E2E_BOX + "\nComponents: `routes` in `Items program`, `items` in "
                    "`Items program`\nLines: about 90"),
     "tests: T6 lists e2e or chaos tests"),
    (lambda r: edit(r, T, "`items/features/newest-first.feature`: 02-2", "`items/features/newest-first.feature`: 01-3"),
     "scenarios: T6's heading names 02-2 but its tests prove 01-3"),
    (lambda r: edit(r, T, PART_NAME, "`02-2`"),
     "tests: `02-2` in `items/features/newest-first.feature` is named by an id"),
    (lambda r: edit(r, T, PART_NAME, "`02-2, part 1 of 2`"),
     "tests: `02-2, part 1 of 2` in `items/features/newest-first.feature` is named by an id"),
    (lambda r: edit(r, T, PART_NAME, "`The items program lists the items newest first, part 1 of 2`"),
     "tests: `The items program lists the items newest first, part 1 of 2` in "
     "`items/features/newest-first.feature` is named by an id"),
    (lambda r: edit(r, T, "`items/features/newest-first.feature`", "`web/features/in-the-box.feature`"),
     "tests: `web/features/in-the-box.feature` is named by T6 and T7"),
    (lambda r: edit(r, T, "### T7: 02-2:", "### T7: 02-2, 03-1:"),
     "tasks: T7 is a part of a split scenario and names 02-2, 03-1"),
    (lambda r: edit(r, T, "### T6: 02-2:", "### T6: 02-1, 02-2:"),
     "tasks: T6 is a part of a split scenario and names 02-1, 02-2"),
    (lambda r: edit(r, T, "part 2 of 2", "part 3 of 3"),
     "tasks: the parts of `newest first` are T6 part 1 of 2, T7 part 3 of 3"),
    (lambda r: edit(r, T, "Waits on: T1, T6\n", "Waits on: T1, T3\n"),
     "waits: T7, part 2 of 2, doesn't wait on T6, the part before it"),
]


class CheckTasks(unittest.TestCase):
    def run_check(self, how, splitting=False):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(REVISE, "case"), os.path.join(tmp, "case"))
            if splitting:
                split(tmp)
            if callable(how):
                how(tmp)
            elif how:
                brk(tmp, how)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                return ct.check("case/tasks", ARGS[0], 1, *ARGS[2:5], ARGS[5])
            finally:
                os.chdir(cwd)

    def test_rows(self):
        for how, want in ROWS:
            with self.subTest(how=how):
                fails = self.run_check(how)
                got = {f.split(":", 1)[0] for f in fails}
                self.assertEqual(got, want, "\n".join(fails))

    def test_old_form_message(self):
        """An old-style behavior test line fails with a message that says the new form."""
        fails = self.run_check("behavior test named the old way")
        self.assertTrue(any("not a behavior test in the new form" in f and "`<path>.feature`" in f for f in fails),
                        "\n".join(fails))

    def test_file_named_for_what_it_holds(self):
        """A test file is named for what it holds, never for a story, scenario, task or milestone id: the owner,
        reviewing a pull request, "We should not be naming files that reference point in time documentation." """
        self.assertEqual(self.run_check(None), [])
        for how, path in (("feature file named for its scenario id", "web/features/01-4-server-down.feature"),
                          ("e2e file named for a task id", "web/e2e/t6-journey-box.spec.ts")):
            with self.subTest(how=how):
                self.assertEqual(self.run_check(how), [
                    f"tests: `{path}` is named for an id of the stories or the plan: a test file is named for what "
                    f"it holds, never for a story, scenario, task or milestone id"])
        for name in ("topic-feeds.feature", "journeys-first-feed.spec.ts", "chaos-first-feed.spec.ts",
                     "404-page.feature", "base64.feature", "foundation.feature"):
            with self.subTest(name=name):
                self.assertIsNone(ct.ID_IN_NAME.search(name))
        for name in ("01-3-topic-feeds.feature", "topic-feeds-01-3.feature", "t4.spec.ts", "m1_flows.spec.ts",
                     "02-reading.feature"):
            with self.subTest(name=name):
                self.assertIsNotNone(ct.ID_IN_NAME.search(name))

    def test_mock_messages(self):
        """Build ahead on a mock: each way the pair breaks says which task and what it lacks (the owner, December
        12th, 2026: "flipping the order of T5 and 6, using mocking, and keeping behavior tests as defined")."""
        name = "`routes` in `Items program`"
        for how, want in (
                ("mock: until a task that isn't there", f"mocks: T4 mocks {name} until T9, which is no scenario task "
                                                        f"after it"),
                ("mock: until the e2e task", f"mocks: T4 mocks {name} until T6, which is no scenario task after it"),
                ("mock: the later task not removing it", f"mocks: T4 mocks {name} until T5, but T5's Builds doesn't "
                                                         f"say ``; removes the mock of {name} from T4``"),
                ("mock: the later task not waiting on it", f"mocks: T5 puts the real {name} in for T4's mock but "
                                                           f"doesn't wait on T4"),
                ("mock: the later task not naming the component", f"mocks: T5 puts the real {name} in for T4's mock "
                                                                  f"but doesn't name it in Components"),
                ("mock: the mocking task not naming the component", f"mocks: T4 mocks {name} but doesn't name it in "
                                                                    f"Components"),
                ("mock: removed with no mock", f"mocks: T5 removes the mock of {name} from T4, which mocks no such "
                                               f"component until T5")):
            with self.subTest(how=how):
                fails = self.run_check(how)
                self.assertTrue(any(f.startswith(want) for f in fails), want + "\n" + "\n".join(fails))

    def test_split_task(self):
        """A scenario split by the components it touches into parts passes; each way it can break fails with its own
        line."""
        for how, want in SPLIT_ROWS:
            with self.subTest(want=want):
                fails = self.run_check((lambda tmp, h=how: h(tmp)) if how else None, splitting=True)
                if want is None:
                    self.assertEqual(fails, [])
                else:
                    self.assertTrue(any(f.startswith(want) for f in fails), want + "\n" + "\n".join(fails))

    def test_neighbours(self):
        """Several scenarios of one story, consecutive in its order, may share a task; a gap, another order or
        another story may not."""
        def tasks(*heads):
            return {"tasks": [{"id": f"T{i}", "scenarios": h, "part": None} for i, h in enumerate(heads, 2)]}
        scen = {"01-1", "01-2", "01-3", "01-4", "02-1"}
        self.assertEqual(ct.check_neighbours(tasks(["01-1", "01-2", "01-3"], ["01-4"]), scen), [])
        for heads in (["01-1", "01-3"], ["01-2", "01-1"], ["01-4", "02-1"], ["01-4", "01-5"]):
            with self.subTest(heads=heads):
                self.assertEqual(len(ct.check_neighbours(tasks(heads), scen)), 1)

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
        """--approved: the owner's approval, in their own words, stands for tasks.md as it is now."""
        own = '- (chat, December 8th, 2026, owner) "milestone 1 lgtm"\n'
        rows = [  # (what is done to the copy's data/, the line printed)
            (lambda d: None, "Approved: no: no data/approved.md"),
            (lambda d: (write(os.path.join(d, "approved.md"), own),
                        shutil.copy(os.path.join(d, "tasks.md"), os.path.join(d, "approved-tasks.md"))),
             'Approved: yes: the owner\'s "milestone 1 lgtm" in approved.md; tasks.md is as approved'),
            (lambda d: (write(os.path.join(d, "approved.md"), "# Approved\n" + own.replace("owner", "front desk")),
                        shutil.copy(os.path.join(d, "tasks.md"), os.path.join(d, "approved-tasks.md"))),
             'Approved: no: no `- (<where>, <date>, owner) "<their words>"` line in data/approved.md'),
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
