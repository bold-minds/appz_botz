"""Tests for trace.py, run through its command line: python3 -m unittest test_trace (from this folder)."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE = os.path.join(HERE, "trace.py")

DESIGN = """# System
## Parts
- server, store.

## Interface
- Inbox: `screens.html#inbox`
- Compose: `screens.html#compose`
- Send: `round-1/send.md`
- About: `screens.html#about`
"""

REQS = """# Requirements

## Messages
**A1. People see every message in the Inbox, newest first.**
From: round-1/screens.html#inbox
**A2. People write a message and send it.**
Said: "I want to write a note and send it" (Mar 3, 9:10am)
From: screens.html#compose, round-1/send.md
**A3. A sent message is kept after closing. ***
From: round-1/send.md

## Not requirements yet
- A map someday.

## Look-only
- `screens.html#about`: a page of credits no one asked for, look only.

## Reasons for lines added by AI
- A3: people would expect it.
"""

MILESTONES = """# Milestones

## The whole app
Parts:
- `web`: the pages
- `server`: answers the pages
- `store`: keeps messages
Arrows:
- `web` -> `server`: requests and replies
- `server` -> `store`: reads and writes
- `server` -> `mailer`: sends a copy
Outside edges:
- `mailer`: the mail service

## Milestone 1: Read and send
After it, people can: open the Inbox, Compose a message and send it.
Requirements: A1, A2
Flows:
- `send-and-read`: write a message in Compose, send it, and see it in the Inbox.
Parts:
- adds `web`: the Inbox and Compose pages
- adds `server`: send and list
Arrows:
- adds `web` -> `server`: requests and replies
- adds `server` -> `mailer`: a copy of each message
Frame:
- install: one command puts it on the machine
- start: `task start`
- stop: `task stop`
- update: install the next release over it
- release to test: each merge releases to test

## Milestone 2: Kept after closing
After it, people can: close the app and find their messages again.
Requirements: A3
Flows:
- `kept-after-restart`: send a message, restart, and see it in the Inbox; the About page shows.
Parts:
- adds `store`: keeps messages on disk
- changes `server`: reads and writes the store
Arrows:
- adds `server` -> `store`: reads and writes

## Cross-cutting
| Concern | Owner | How or why |
|---|---|---|
| install | Milestone 1 | one command |
| start | Milestone 1 | task start |
| first run | Milestone 1 | an empty Inbox |
| data upgrades | Milestone 2 | the store has a version |
| error states | Milestone 1 | a failed send says so |
| release | Milestone 1 | release to test on merge |
| update | Milestone 1 | install over it |

## Not in any milestone yet
(none)
"""

STORY_1 = """# Send a message
Shows: People send a message and see it in the Inbox.
Design: screens.html#compose

## Journey
Given an empty Inbox When they send "hi" Then the Inbox shows "hi".

## Scenarios
1. Given an empty Inbox, when they send "hi", the Inbox shows it. A1, A2
2. Given the server is down, when they send, they see "not sent", so they try again. A2

Defaults taken:
- A3 is not here.

## Changelog
"""

STORY_2 = """# Find messages after closing
Shows: Messages are still there after a restart.
Design: screens.html#inbox

## Scenarios
1. Given a sent message, when the app restarts, the Inbox shows it. A3 *

## Changelog
"""

MAP_1 = """# Milestone 1 design
## Scenario → test
- `01-1` behavior `01-1`
- `01-2` e2e `TestSendServerDown`
"""

MAP_2 = """# Milestone 2 design
## Scenario -> test
- `02-1` behavior `02-1`
"""

TEST_GO = """package server
// 01-2
func TestSendServerDown(t *testing.T) {}
"""

FEATURE_1 = "Feature: send a message\n  Scenario: 01-1\n    Given a message\n    When I send it\n    Then I read it\n"
FEATURE_2 = "Feature: kept after restart\n  Scenario: 02-1\n    Given a sent message\n    When the app restarts\n    Then the Inbox shows it\n"

RESULTS = """{"Action":"pass","Test":"TestSendServerDown"}
PASS TestFeatures/01-1
PASS TestFeatures/02-1
"""


BOARD = """# Board: Feedling

## What you asked for

### 1. All items, list view
Shows: Every feed in one stream, headlines only.
You kept: "List view: headlines only"
Phone: screens/all-items.html
Computer: screens/all-items-desktop.html

## Needed for those to work

### 2. One feed
Shows: One feed's items only.
Needed for: "Unread count beside every feed"
Phone: screens/feed.html
Computer: screens/feed-desktop.html

## You accepted

### 3. Rename
Shows: Double-click the feed name to rename it.
You accepted: "You can rename a feed."
Phone: screens/feed-menu.html
Computer: screens/feed-menu-desktop.html

## How it runs

### 4. System
Shows: A website that runs only on this device.
Diagram: system.svg

## Decisions
decide.html
"""

BOARD_REQS = """# Requirements: Feedling

## Reading

**A1. All items shows every feed in one stream, headlines only.**
Said: "List view: headlines only" (whiteboard, December 5th, 2026, owner, kept)
From: screens/all-items.html (1. All items, list view)

**A2. One feed shows only that feed's items.**
From: screens/feed.html (2. One feed)

**A3. You can rename a feed.**
Said: "You can rename a feed." (decision page, December 7th, 2026, owner, accepted P2)
From: screens/feed-menu.html (3. Rename)

## Not requirements yet
"""


class Trace(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.files = {
            "system.md": DESIGN, "requirements.md": REQS, "milestones.md": MILESTONES,
            "stories/01-send-a-message.md": STORY_1, "stories/02-find-after-closing.md": STORY_2,
            "M1.design.md": MAP_1, "M2.design.md": MAP_2,
            "repo/server/send_test.go": TEST_GO, "repo/web/features/send.feature": FEATURE_1,
            "repo/web/features/kept.feature": FEATURE_2, "repo/server/send.go": "package server\n",
            "results.txt": RESULTS,
        }
        self.write()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self):
        for name, text in self.files.items():
            path = os.path.join(self.d, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)

    def change(self, name, old, new):
        self.assertIn(old, self.files[name], f"fixture {name} lacks {old!r}")
        self.files[name] = self.files[name].replace(old, new)
        self.write()

    def run_trace(self, *args):
        p = lambda n: os.path.join(self.d, n)
        common = {
            "requirements": ["--design", p("system.md"), "--requirements", p("requirements.md")],
            "milestones": ["--design", p("system.md"), "--requirements", p("requirements.md"),
                           "--milestones", p("milestones.md")],
            "scenarios": ["--requirements", p("requirements.md"), "--stories", p("stories")],
            "tests": ["--map", p("M1.design.md"), p("M2.design.md"), "--stories", p("stories"),
                      "--repo", p("repo"), "--results", p("results.txt")],
            "full": ["--design", p("system.md"), "--requirements", p("requirements.md"),
                     "--milestones", p("milestones.md"), "--stories", p("stories"),
                     "--map", p("M1.design.md"), p("M2.design.md"), "--repo", p("repo"),
                     "--results", p("results.txt")],
        }
        stage = args[0]
        extra = list(args[1:])
        cmd = [sys.executable, TRACE, stage] + (extra if extra else common[stage])
        r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        return r.returncode, r.stdout

    def assertGaps(self, stage, n, *needles):
        code, out = self.run_trace(stage)
        self.assertIn(f"GAPS: {n}", out, out)
        self.assertEqual(code, 1 if n else 0, out)
        for s in needles:
            self.assertIn(s, out, out)
        gap_lines = [l for l in out.splitlines() if l.startswith("GAP ")]
        self.assertEqual(len(gap_lines), n, out)

    # The whole chain traced: no gaps at any stage.
    def test_complete_chain_has_no_gaps(self):
        for stage in ("requirements", "milestones", "scenarios", "tests", "full"):
            self.assertGaps(stage, 0)

    # Design part -> requirement.
    def test_part_named_by_no_requirement(self):
        self.change("requirements.md", "From: round-1/screens.html#inbox\n", "")
        self.assertGaps("requirements", 1, "Inbox (`screens.html#inbox`)")

    def test_look_only_part_needs_no_requirement(self):
        self.change("requirements.md", "- `screens.html#about`: a page of credits no one asked for, look only.\n", "")
        self.assertGaps("requirements", 1, "About (`screens.html#about`)")

    def test_design_without_interface_section(self):
        self.change("system.md", "## Interface", "## Screens")
        self.assertGaps("requirements", 1, "no `## Interface` section")

    def test_shared_path_needs_the_part_name(self):
        self.change("system.md", "- Send: `round-1/send.md`", "- Send: `round-1/api.md`\n- Delete: `round-1/api.md`")
        self.change("requirements.md", "From: screens.html#compose, round-1/send.md", "From: screens.html#compose, round-1/api.md Send")
        self.change("requirements.md", "From: round-1/send.md", "From: round-1/api.md Send")
        self.assertGaps("requirements", 1, "Delete (`round-1/api.md`)")

    def test_route_is_not_named_by_a_longer_route(self):
        self.change("system.md", "- About: `screens.html#about`", "- Tool: `/tools/{id}`\n- About: `screens.html#about`")
        self.change("requirements.md", "From: round-1/send.md\n", "From: round-1/send.md /tools/{id}/borrow\n")
        self.assertGaps("requirements", 1, "Tool (`/tools/{id}`)")

    def test_reason_list_is_not_a_second_requirement(self):
        code, out = self.run_trace("scenarios")
        self.assertEqual(code, 0, out)

    # Requirement -> milestone, and the vehicle.
    def test_requirement_in_no_milestone(self):
        self.change("milestones.md", "Requirements: A3", "Requirements:")
        self.assertGaps("milestones", 1, "requirement A3 is in no milestone")

    def test_requirement_deferred_is_placed(self):
        self.change("milestones.md", "Requirements: A3", "Requirements:")
        self.change("milestones.md", "(none)", "- A3: \"later\" (Mar 3)")
        self.change("milestones.md", "; the About page shows", "")
        self.assertGaps("milestones", 1, "About (`screens.html#about`) is reached by no milestone")

    def test_requirement_placed_twice(self):
        self.change("milestones.md", "Requirements: A3", "Requirements: A3, A1")
        self.assertGaps("milestones", 1, "requirement A1 is placed 2 times")

    def test_unknown_id_in_a_milestone(self):
        self.change("milestones.md", "Requirements: A3", "Requirements: A3, A9")
        self.assertGaps("milestones", 1, "A9 is in Milestone 2 but is not a requirement id")

    def test_part_reached_only_by_a_flow(self):
        self.change("milestones.md", "; the About page shows", "")
        self.assertGaps("milestones", 1, "About (`screens.html#about`) is reached by no milestone")

    def test_milestone_without_flows_or_parts(self):
        self.change("milestones.md", "Flows:\n- `kept-after-restart`: send a message, restart, and see it in the Inbox; the About page shows.\n", "")
        self.change("milestones.md", "Parts:\n- adds `store`: keeps messages on disk\n- changes `server`: reads and writes the store\n", "")
        self.assertGaps("milestones", 4, "Milestone 2 has no `Flows:`", "Milestone 2 has no `Parts:`",
                        "whole-app part `store` is added by no milestone",
                        "About (`screens.html#about`)")

    def test_malformed_flow_line(self):
        self.change("milestones.md", "- `send-and-read`: write", "- send-and-read: write")
        self.assertGaps("milestones", 1, "flow line not in the form")

    def test_change_before_add(self):
        self.change("milestones.md", "- adds `server`: send and list", "- adds `server`: send and list\n- changes `store`: early")
        self.assertGaps("milestones", 1, "Milestone 1 changes `store`, which no milestone up to it adds")

    def test_part_not_in_whole_app(self):
        self.change("milestones.md", "- adds `store`: keeps messages on disk", "- adds `store`: keeps messages on disk\n- adds `cache`: keeps recent")
        self.assertGaps("milestones", 1, "adds `cache`, which is not a part of the whole app")

    def test_arrow_to_unknown_end_and_unadded_arrow(self):
        self.change("milestones.md", "- `server` -> `mailer`: sends a copy", "- `server` -> `pager`: sends a copy")
        self.assertGaps("milestones", 3, "ends at `pager`", "`server` -> `pager` is added by no milestone",
                        "adds arrow `server` -> `mailer`, which is not in the whole app")

    def test_frame_lines_are_the_apps_own(self):
        # no fixed Frame list: an app no one asked to release to test has no such line, and no Frame at all is no gap
        self.change("milestones.md", "- stop: `task stop`\n", "")
        self.change("milestones.md", "- release to test: each merge releases to test\n", "")
        self.assertGaps("milestones", 0)
        self.change("milestones.md", "Frame:\n- install: one command puts it on the machine\n- start: `task start`\n"
                    "- update: install the next release over it\n", "")
        self.assertGaps("milestones", 0)

    def test_cross_cutting_rows(self):
        # no fixed list: a concern left out is no gap; each row there is owned by a milestone that exists, never N/A
        self.change("milestones.md", "| release | Milestone 1 | release to test on merge |\n", "")
        self.assertGaps("milestones", 0)
        self.change("milestones.md", "| first run | Milestone 1 | an empty Inbox |",
                    "| background running | N/A | it runs only while open |")
        self.change("milestones.md", "| start | Milestone 1 |", "| start |  |")
        self.change("milestones.md", "| data upgrades | Milestone 2 |", "| data upgrades | Milestone 7 |")
        self.assertGaps("milestones", 3, "`background running` is owned by `N/A`: a concern the app doesn't have",
                        "`start` is owned by `no one`", "`data upgrades` is owned by `Milestone 7`: give a milestone")

    def test_cross_cutting_with_no_rows(self):
        text = self.files["milestones.md"]
        table = text[text.index("| install |"):text.index("## Not in any milestone yet")]
        self.change("milestones.md", table, "\n")
        self.assertGaps("milestones", 1, "`## Cross-cutting` has no row")

    def test_no_whole_app_or_cross_cutting(self):
        self.files["milestones.md"] = self.files["milestones.md"].split("## Milestone 1")[0].split("## The whole app")[0] \
            + "## Milestone 1" + self.files["milestones.md"].split("## Milestone 1")[1].split("## Cross-cutting")[0] \
            + "## Not in any milestone yet\n"
        self.write()
        code, out = self.run_trace("milestones")
        self.assertIn("no `## The whole app` section", out)
        self.assertIn("no `## Cross-cutting` table", out)
        self.assertEqual(code, 1)

    # Milestone -> scenario.
    def test_milestone_requirement_named_by_no_scenario(self):
        self.change("stories/02-find-after-closing.md", "the Inbox shows it. A3 *", "the Inbox shows it.")
        p = lambda n: os.path.join(self.d, n)
        code, out = self.run_trace("scenarios", "--requirements", p("requirements.md"), "--stories", p("stories"),
                                   "--milestones", p("milestones.md"), "--milestone", "2")
        self.assertIn("requirement A3 is named by no scenario", out)
        self.assertIn("GAPS: 1", out)
        self.assertEqual(code, 1)

    def test_whole_milestone_list_covers_a_requirement_no_scenario_shows(self):
        # a goal with no action is listed under `## Shown by the whole milestone` with its id and a reason
        self.change("stories/02-find-after-closing.md", "the Inbox shows it. A3 *", "the Inbox shows it.")
        self.files["stories/whole.md"] = ("# Whole milestone\n\n## Shown by the whole milestone\n"
                                          "- A3: a goal, no one does anything to show it\n")
        self.write()
        self.assertGaps("scenarios", 0)

    def test_whole_milestone_line_with_no_reason_covers_nothing(self):
        self.change("stories/02-find-after-closing.md", "the Inbox shows it. A3 *", "the Inbox shows it.")
        self.files["stories/whole.md"] = "# Whole milestone\n\n## Shown by the whole milestone\n- A3:\n- A3\n"
        self.write()
        self.assertGaps("scenarios", 1, "requirement A3 is named by no scenario")

    def test_whole_milestone_list_under_another_heading_covers_nothing(self):
        self.change("stories/02-find-after-closing.md", "the Inbox shows it. A3 *", "the Inbox shows it.")
        self.files["stories/whole.md"] = "# Whole milestone\n\n## Notes\n- A3: a goal, no one does anything\n"
        self.write()
        self.assertGaps("scenarios", 1, "requirement A3 is named by no scenario")

    def test_one_milestone_checks_only_its_ids(self):
        p = lambda n: os.path.join(self.d, n)
        code, out = self.run_trace("scenarios", "--requirements", p("requirements.md"),
                                   "--stories", p("stories/01-send-a-message.md"),
                                   "--milestones", p("milestones.md"), "--milestone", "1")
        self.assertIn("GAPS: 0", out)
        self.assertEqual(code, 0)

    def test_defaults_lines_do_not_count_as_a_scenario(self):
        self.change("stories/02-find-after-closing.md", "the Inbox shows it. A3 *", "the Inbox shows it.")
        self.assertGaps("scenarios", 1, "requirement A3 is named by no scenario")

    def test_story_without_number(self):
        os.rename(os.path.join(self.d, "stories/02-find-after-closing.md"), os.path.join(self.d, "stories/find.md"))
        del self.files["stories/02-find-after-closing.md"]
        code, out = self.run_trace("scenarios")
        self.assertIn("has no number at the start of its file name", out)
        self.assertIn("requirement A3 is named by no scenario", out)
        self.assertEqual(code, 1)

    def test_stories_sharing_a_number(self):
        self.files["stories/01-other.md"] = STORY_2
        self.write()
        code, out = self.run_trace("scenarios")
        self.assertIn("share the number 01", out)
        self.assertEqual(code, 1)

    # Scenario -> test.
    def test_scenario_with_no_test(self):
        self.change("M1.design.md", "- `01-2` e2e `TestSendServerDown`\n", "")
        self.assertGaps("tests", 1, "scenario 01-2 has no test")

    def test_scenario_with_two_tests(self):
        self.change("M2.design.md", "- `02-1` behavior `02-1`", "- `02-1` behavior `02-1`\n- `2-1` unit `TestSendServerDown`")
        self.assertGaps("tests", 2, "scenario 02-1 has 2 tests", "carries its scenario id 2-1")

    def test_map_names_unknown_scenario(self):
        self.change("M2.design.md", "- `02-1` behavior `02-1`", "- `02-1` behavior `02-1`\n- `05-1` chaos `TestSendServerDown`")
        self.assertGaps("tests", 2, "names scenario 05-1, which no story holds", "carries its scenario id 05-1")

    def test_old_kinds_are_refused(self):
        """part, attach and flow were the kinds before behavior tests became Gherkin scenarios."""
        self.change("M2.design.md", "- `02-1` behavior `02-1`", "- `02-1` behavior `02-1`\n- `05-1` part `TestSendServerDown`")
        self.change("M1.design.md", "- `01-1` behavior `01-1`", "- `01-1` flow `01-1`")
        self.change("M1.design.md", "- `01-2` e2e `TestSendServerDown`", "- `01-2` attach `TestSendServerDown`")
        self.assertGaps("tests", 5, "kind `part`, not unit, behavior, e2e or chaos", "kind `flow`", "kind `attach`",
                        "names scenario 05-1, which no story holds", "carries its scenario id 05-1")

    def test_behavior_test_is_a_feature_file_scenario(self):
        """A behavior test named by its scenario id is found in a .feature file, and must pass under that name."""
        self.change("repo/web/features/send.feature", "Scenario: 01-1", "Scenario: 01-9")
        self.assertGaps("tests", 1, "mapped test `01-1` for 01-1 is not in the repo")

    def test_malformed_map_line_and_missing_section(self):
        self.change("M2.design.md", "## Scenario -> test", "## Tests")
        self.change("M1.design.md", "- `01-2` e2e `TestSendServerDown`", "- 01-2: TestSendServerDown")
        self.assertGaps("tests", 4, "has no `## Scenario → test` section", "map line not in the form",
                        "scenario 01-2 has no test", "scenario 02-1 has no test")

    def test_mapped_test_missing_from_repo(self):
        self.change("M1.design.md", "`TestSendServerDown`", "`TestSendRetries`")
        self.change("results.txt", "TestSendServerDown", "TestSendRetries")
        self.assertGaps("tests", 1, "mapped test `TestSendRetries` for 01-2 is not in the repo")

    def test_name_outside_test_files_does_not_count(self):
        self.files["repo/server/send.go"] = "package server\n// TestSendServerDown 01-2\n"
        self.files["repo/server/send_test.go"] = "package server\n"
        self.write()
        self.assertGaps("tests", 1, "`TestSendServerDown` for 01-2 is not in the repo")

    def test_test_without_its_scenario_id(self):
        self.change("repo/server/send_test.go", "// 01-2\n", "// 01-21\n")
        self.assertGaps("tests", 1, "carries its scenario id 01-2")

    def test_mapped_test_that_did_not_pass(self):
        self.change("results.txt", "PASS TestFeatures/02-1\n", "--- FAIL: TestFeatures/02-1\n")
        self.assertGaps("tests", 1, "`02-1` for 02-1 did not pass")

    def test_go_test_verbose_results(self):
        self.files["results.txt"] = "=== RUN   TestSendServerDown\n--- PASS: TestSendServerDown (0.00s)\nPASS TestFeatures/01-1\nPASS TestFeatures/02-1\nPASS\n"
        self.write()
        self.assertGaps("tests", 0)

    def test_map_only_without_repo(self):
        p = lambda n: os.path.join(self.d, n)
        code, out = self.run_trace("tests", "--map", p("M1.design.md"), p("M2.design.md"), "--stories", p("stories"))
        self.assertIn("GAPS: 0", out)
        self.assertEqual(code, 0)

    # Full chain and usage.
    def test_full_reports_each_stage(self):
        self.change("requirements.md", "From: round-1/screens.html#inbox\n", "")
        self.change("milestones.md", "| start | Milestone 1 |", "| start | N/A |")
        self.change("M1.design.md", "- `01-2` e2e `TestSendServerDown`\n", "")
        code, out = self.run_trace("full")
        self.assertIn("GAP requirements:", out)
        self.assertIn("GAP milestones:", out)
        self.assertIn("GAP tests:", out)
        self.assertEqual(code, 1)

    def test_missing_arguments_and_unreadable_file(self):
        code, out = self.run_trace("milestones", "--design", os.path.join(self.d, "system.md"))
        self.assertEqual(code, 2)
        self.assertIn("needs --requirements, --milestones", out)
        code, out = self.run_trace("requirements", "--design", os.path.join(self.d, "nope.md"),
                                   "--requirements", os.path.join(self.d, "requirements.md"))
        self.assertEqual(code, 2)
        self.assertIn("cannot read", out)

    def test_plain_requirement_lines_and_table_index(self):
        self.files["system.md"] = "## Interface\n| Part | Path |\n|---|---|\n| Home | /home |\n| Catalog | /catalog |\n"
        self.files["requirements.md"] = "- R1: People start at Home.\n  From: /home\n- R2: They browse the Catalog.\n  From: /catalog\n"
        self.write()
        self.assertGaps("requirements", 0)
        self.change("requirements.md", "  From: /catalog\n", "")
        self.assertGaps("requirements", 1, "Catalog (`/catalog`)")

    # design-app's board.md as the design.
    def use_board(self):
        self.files["board.md"] = BOARD
        self.files["requirements.md"] = BOARD_REQS
        self.write()
        return ["--design", os.path.join(self.d, "board.md"), "--requirements", os.path.join(self.d, "requirements.md")]

    def board_gaps(self, n, *needles):
        code, out = self.run_trace("requirements", *self.board_args)
        self.assertIn(f"GAPS: {n}", out, out)
        self.assertEqual(code, 1 if n else 0, out)
        self.assertEqual(len([l for l in out.splitlines() if l.startswith("GAP ")]), n, out)
        for s in needles:
            self.assertIn(s, out, out)

    def test_board_every_row_named_has_no_gaps(self):
        self.board_args = self.use_board()
        self.board_gaps(0)

    def test_board_row_named_by_no_from(self):
        self.board_args = self.use_board()
        self.change("requirements.md", "From: screens/feed.html (2. One feed)\n", "")
        self.board_gaps(1, "board row 2. One feed (`screens/feed.html`)")

    def test_board_system_row_needs_no_requirement(self):
        # an older round's System row (from before how the app runs moved to design-system) is no screen row: no
        # requirement names it, and the board still has no gaps
        self.board_args = self.use_board()
        self.assertNotIn("system.svg", self.files["requirements.md"])
        self.board_gaps(0)

    def test_board_from_naming_the_system_row(self):
        self.board_args = self.use_board()
        self.change("requirements.md", "## Not requirements yet",
                    "**A4. Feedling runs only on this device.**\nFrom: system.svg (4. System)\n\n## Not requirements yet")
        self.board_gaps(1, "A4: `From: system.svg (4. System)` names no board row")

    def test_board_from_naming_no_row(self):
        self.board_args = self.use_board()
        self.change("requirements.md", "From: screens/feed.html (2. One feed)",
                    "From: screens/feed.html (2. One feed)\nFrom: screens/feed-desktop.html (2. One feed)")
        self.board_gaps(1, "A2: `From: screens/feed-desktop.html (2. One feed)` names no board row")

    def test_board_stem_inside_a_longer_stem_is_not_named(self):
        self.board_args = self.use_board()
        self.change("requirements.md", "From: screens/feed.html (2. One feed)", "From: screens/feed-menu.html (3. Rename)")
        self.board_gaps(1, "board row 2. One feed")

    def test_board_look_only_does_not_count(self):
        self.board_args = self.use_board()
        self.change("requirements.md", "From: screens/feed-menu.html (3. Rename)\n", "")
        self.change("requirements.md", "## Not requirements yet",
                    "## Look-only\n- screens/feed-menu.html: look only\n\n## Not requirements yet")
        self.board_gaps(1, "board row 3. Rename (`screens/feed-menu.html`)")

    def test_board_with_no_rows(self):
        self.board_args = self.use_board()
        self.files["board.md"] = "# Board: Feedling\n\n## What you asked for\n\n## Decisions\ndecide.html\n"
        self.write()
        self.board_gaps(1, "the board has no `### <n>. <name>` row")

    def test_board_milestones(self):
        self.board_args = self.use_board()
        self.files["milestones.md"] = MILESTONES.replace("; the About page shows", "")
        self.write()
        args = self.board_args + ["--milestones", os.path.join(self.d, "milestones.md")]
        code, out = self.run_trace("milestones", *args)
        self.assertIn("GAPS: 0", out, out)  # an older round's System row is no part a milestone must reach
        self.change("milestones.md", "Requirements: A1, A2", "Requirements: A1")
        code, out = self.run_trace("milestones", *args)
        self.assertIn("board row 2. One feed (`screens/feed.html`) is reached by no requirement placed in a milestone",
                      out, out)
        self.assertIn("requirement A2 is in no milestone", out, out)
        self.assertIn("GAPS: 2", out, out)
        self.assertNotIn("system.svg", out)

    def test_board_milestones_need_no_cross_cutting(self):
        # on a board the plan has no Cross-cutting table (owner, December 7th, 2026): none is required and one left
        # in, N/A row and all, isn't read here (check-milestones.py fails it); the older design index still needs one
        self.board_args = self.use_board()
        text = MILESTONES.replace("; the About page shows", "")
        self.files["milestones.md"] = text[:text.index("## Cross-cutting")] + text[text.index("## Not in any"):]
        self.write()
        args = self.board_args + ["--milestones", os.path.join(self.d, "milestones.md")]
        code, out = self.run_trace("milestones", *args)
        self.assertIn("GAPS: 0", out, out)
        self.assertEqual(code, 0, out)
        self.files["milestones.md"] = text.replace("| start | Milestone 1 |", "| start | N/A |")
        self.write()
        code, out = self.run_trace("milestones", *args)
        self.assertIn("GAPS: 0", out, out)
        self.files["milestones.md"] = MILESTONES[:MILESTONES.index("## Cross-cutting")] \
            + MILESTONES[MILESTONES.index("## Not in any"):]
        self.write()
        self.assertGaps("milestones", 1, "no `## Cross-cutting` table")

    def test_board_milestones_name_the_tech_designs_parts(self):
        # on a board the whole app is design-system's system.md (owner, December 8th, 2026: the plan cuts milestones
        # against the tech design's real parts): no `## The whole app` is read or required here, each part sits in its
        # service and each arrow carries its number or letter; a part is still added once, and changed only after
        self.board_args = self.use_board()
        text = MILESTONES.replace("; the About page shows", "")
        text = text[:text.index("## The whole app")] + text[text.index("## Milestone 1"):]
        text = text[:text.index("## Cross-cutting")] + text[text.index("## Not in any"):]
        for old, new in (("adds `server`:", "adds `routes` in `server`:"), ("changes `server`:", "changes `routes` in `server`:"),
                         ("adds `store`:", "adds `store` in `server`:"), ("adds `web`:", "adds `pages` in `web`:")):
            text = text.replace(old, new)
        text = text.replace("- adds `web` -> `server`:", "- adds (1) `web` -> `server`:")
        self.assertIn("in `server`", text)
        self.files["milestones.md"] = text
        self.write()
        args = self.board_args + ["--milestones", os.path.join(self.d, "milestones.md")]
        code, out = self.run_trace("milestones", *args)
        self.assertIn("GAPS: 0", out, out)
        self.assertEqual(code, 0, out)
        self.change("milestones.md", "- changes `routes` in `server`:", "- changes `routes` in `web`:")
        code, out = self.run_trace("milestones", *args)
        self.assertIn("Milestone 2 changes `routes` in `web`, which no milestone up to it adds", out, out)
        self.assertIn("GAPS: 1", out, out)

    def test_board_row_reached_only_by_a_requirement_placed(self):
        # on a board, a flow naming the row doesn't reach it, nor does its one requirement waiting under Not yet
        self.board_args = self.use_board()
        self.files["milestones.md"] = MILESTONES.replace("; the About page shows", "; One feed shows it") \
            .replace("Requirements: A1, A2", "Requirements: A1").replace("(none)", '- A2: Said: "later" (Mar 3)')
        self.write()
        args = self.board_args + ["--milestones", os.path.join(self.d, "milestones.md")]
        code, out = self.run_trace("milestones", *args)
        self.assertIn("board row 2. One feed (`screens/feed.html`) is reached by no requirement placed", out, out)
        self.assertIn("GAPS: 1", out, out)

    def test_ids_without_a_colon(self):
        self.files["requirements.md"] = "# Milestone 2\n\n- SM-1 Save a link.\n- SM-4 * Remove a link.\n\nLines marked * were added by AI.\n"
        self.files["stories/01-send-a-message.md"] = STORY_1.replace("A1, A2", "SM-1").replace(". A2", ". SM-1")
        self.files["stories/02-find-after-closing.md"] = STORY_2.replace("A3 *", "SM-4 *")
        self.write()
        self.assertGaps("scenarios", 0)
        self.change("stories/02-find-after-closing.md", "SM-4 *", "SM-1")
        self.assertGaps("scenarios", 1, "requirement SM-4 is named by no scenario")

    def test_stories_in_write_stories_form(self):
        # write-stories' form (December 7th, 2026): each scenario ends `(A<n>, A<n>)` or `(accepted P<n>, <date>)`; the
        # folder also holds decisions.md, changes.md and the came-back files, which are no stories
        self.files["stories/01-send-a-message.md"] = (
            "# Send a message\n\nShows: People send a message and see it in the Inbox.\n"
            "Design: screens/compose.html (2. Compose)\n\n## Journey\nGiven an empty Inbox\nWhen they send a message\n"
            "Then the Inbox shows it\n\n## Scenarios\n1. Given an empty Inbox, When they send a message, Then the Inbox "
            "shows it (A1, A2)\n2. Given the message can't be sent, When they send it, Then they're told, so they try "
            "again (accepted P1, December 8th, 2026)\n\n## Changelog\n- December 8th, 2026: scenario 2, from P1\n")
        self.files["stories/02-find-after-closing.md"] = STORY_2.replace("restarts, the Inbox shows it. A3 *",
                                                                         "restarts, Then the Inbox shows it (A3)")
        self.files["stories/decisions.md"] = ("# Decisions: Notes\n\n## Proposals\n\n### P1\nProposal: A message that "
                                              "can't be sent says so.\nWhy: x\nPick: accept\nStatus: accepted\n"
                                              "Decided: December 8th, 2026\n\n## Questions\n")
        self.files["stories/changes.md"] = '- "P1: accept": story 01 scenario 2\n'
        self.files["stories/comments.md"] = "### 01-1\nSay it shows at once.\n"
        self.write()
        self.assertGaps("scenarios", 0)
        p = lambda n: os.path.join(self.d, n)
        code, out = self.run_trace("scenarios", "--requirements", p("requirements.md"), "--stories", p("stories"),
                                   "--milestones", p("milestones.md"), "--milestone", "1")
        self.assertIn("GAPS: 0", out, out)
        self.change("stories/01-send-a-message.md", "shows it (A1, A2)", "shows it (A1)")
        code, out = self.run_trace("scenarios", "--requirements", p("requirements.md"), "--stories", p("stories"),
                                   "--milestones", p("milestones.md"), "--milestone", "1")
        self.assertIn("requirement A2 is named by no scenario", out, out)
        self.assertIn("GAPS: 1", out, out)


if __name__ == "__main__":
    unittest.main()
