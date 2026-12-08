# plan-tasks contract

What plan-tasks reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. plan-tasks runs once per milestone, after write-stories and before write-code (design-system's contract, settled: "mapping each story scenario to its test and cutting a milestone into build tasks is a separate small step, once per milestone"). It reads what plan-milestones, write-stories, design-system and design-api write under their contracts of December 8th, 2026, and is rebuilt the same way: built only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`.

The owner's standing rulings this step keeps (December 5th to 7th, 2026): tests are code, never an AI walking the app; three levels: part (one component at its own interface, a black box), attach (two real components across one arrow: the main case and how its failure crosses), flow (the app as people use it, start to end; chaos or performance only as a flow variant a requirement asks for, quoting it); one test per scenario, at the lowest level that proves it; tasks are frame, part and attach, about 300 changed lines at most each, tests included, one PR each (December 5th, 2026; a PR never past 400 lines, November 19th, 2026): frame tasks first (a stand-in behind each new interface, wired so the app installs and starts, and the flow scripts written red), each listing its parts with an estimate for each, its lines their sum (the first real frame came out 913 lines against an estimate of 290 because it was guessed as one number), a big frame split into several frame tasks; then one task per component (its part tests, replacing its stand-in) and one per arrow (its attach tests); parts and attaches wait only on every frame task and the parts they attach, and run side by side. Each test level runs at a package's exported surface (black box per package). Everything traces: no task without a component or an arrow of the milestone, no test without a scenario or an arrow; nothing uses a Ruled out term; what is settled upstream drops downstream (no fixed lists).

## Reads

- `<plan folder>/data/milestones.md`, approved: plan-milestones' `check-milestones.py --approved <plan folder>` prints `Approved: yes`. The milestone to plan: its number `N`, a `## Milestone <N>:` of the file, with its `Flows:`, `Parts:` and `Arrows:` (the components and arrows it adds or changes, named as the tech design names them).
- `<stories folder>/`, the milestone's stories, from write-stories, ready: write-stories' `check-story.py` prints `FAILS: 0` and `trace.py scenarios` `GAPS: 0` on the milestone, and its `decisions.md` has nothing open (what write-stories' `finish.py` prints `Ready: yes` for). A story is the milestone's when check-story.py's `milestone_stories` says so. Scenario `<n>` of story `<NN>` is `<NN>-<n>`.
- `<system folder>/data/system.md` and each `api-<service>.md`, from design-system and design-api, ready: `check-system.py` prints `FAILS: 0` and its `decisions.md` has nothing open (what design-system's `finish.py` prints `Ready: yes` for). Read from it: each component of each `## Level 2: <service>`, the rules it owns and its interface; each arrow, numbered between Level 1 boxes or lettered between components, what crosses it and its `Fails:`; each numbered arrow's ends inside a service (its `- (<n>) ...` line in that Level 2); and `## How it's tested`.
- `<requirements folder>/data/requirements.md` and `<design folder>/round-<k>/`, the approved round (`stands.md`'s `## Ruled out` terms), which the checks above read too.
- The app's code, when there is any.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, the date, and what came back: `comments.md`, the owner's comments on the tasks page, `### T<n>` (a task) or `### <NN>-<n>` (a scenario's test) then the words as given; when `decisions.md` has questions, `calls.md` / `notes.md` from its decision page; or the owner's approval of the tasks, in her own words as given (December 8th, 2026: "milestone 1 lgtm"), with where and when.

## Writes, in `<folder>/data/`

- `tasks.md`, in this form and no other:
  ```
  # Tasks: <app>, Milestone <N>: <the milestone's name>

  ## Scenario → test
  - `<NN>-<n>` part `<test>`: `<component>` in `<service>`
  - `<NN>-<n>` attach `<test>`: (<n or letter>) `<from>` -> `<to>`
  - `<NN>-<n>` flow `<test>`: `<flow-name>`

  ## Tests
  Part:
  - `<test>` in `<file>`: `<component>` in `<service>`; <NN>-<n>, <NN>-<n>
  Attach:
  - `<test>` in `<file>`: (<n or letter>) `<from>` -> `<to>`; what crosses
  - `<test>` in `<file>`: (<n or letter>) `<from>` -> `<to>`; how it fails, <NN>-<n>
  Flow:
  - `<test>` in `<file>`: `<flow-name>`; <NN>-<n>

  ## Tasks

  ### T1: frame
  Builds: <what this frame task builds: a stand-in behind each new interface, naming each component the milestone adds, how the app installs and starts, the flow tests written red>
  Tests: `<test>`, `<test>` | none
  Parts:
  - <what it builds>: about <n>
  - <what it builds>: about <n>
  Lines: about <n, the sum of its parts>
  Waits on: nothing
  Runs beside: nothing

  ### T2: frame
  (the same lines; waits on the frame tasks before it, if it needs any)

  ### T3: part `<component>` in `<service>`
  Builds: <what>
  Tests: `<test>` | none
  Lines: about <n>
  Waits on: T1, T2
  Runs beside: T4, T5, …

  ### T<k>: attach (<n or letter>) `<from>` -> `<to>`
  (the same lines)

  ## Defaults taken
  - <what was picked>: <why>
  ```
  The scenario → test map: every scenario of the milestone's stories exactly once, with its level, the test's name as it will be in the repo, and the component, arrow or flow it runs at. It is the map `trace.py tests` reads (`- `<NN>-<n>` <level> `<test>``). The tests' list, per level, `Part:`, `Attach:` and `Flow:` in that order, each block there only when it has a test: each test once, its file in the repo, where it runs, and what it is for: the scenarios it proves, and, for an attach test, `what crosses` (the arrow's main case) or `how it fails` (its `Fails:`), from the tech design's line for that arrow. A part test runs at one component the milestone adds or changes; an attach test at one arrow it adds or changes; a flow test at one of its flows. A test proves each scenario the map gives it and no other. A test may be for no scenario only as an attach test for its arrow's main case or failure.
  The tasks: the frame tasks (`T1`, and `T2`, … while a frame would pass 300 lines), then one `part` task for each component the milestone adds or changes and one `attach` task for each arrow it adds or changes, and no other; numbered T1, T2, … in order, every frame task before any part or attach task. The frame tasks' `Builds:` together name, in backticks, each component the milestone adds (its stand-in); their `Tests:` together are every flow test, written red, each by one frame task. A frame task's `Parts:` list what it builds, each ``- <what it builds>: about <n>``, and its `Lines:` is their sum; no other task has `Parts:`. A part task writes its component's part tests; an attach task its arrow's attach tests, among them one for `what crosses` and one for `how it fails`; each test is written by exactly one task. `Lines:` is about how many lines it changes, tests included, at most 300. `Waits on:` a frame task on nothing, or on frame tasks before it; a part task on every frame task; an attach task on every frame task and the part tasks of the components at its ends (for a numbered arrow, the components its Level 2 lines carry it from and to), each that has a task here. `Runs beside:` every other task neither it nor one it waits on, nor one waiting on it, waits on: those it can be built beside. `## Defaults taken` is there only when something was picked that nobody stated, each with its reason.
  No fixed list: a test exists only for a scenario or an arrow; chaos or performance only as a flow test a requirement asks for, quoting it. Nothing uses a `## Ruled out` term of `stands.md`.
- `tasks.svg`: the task graph, drawn by hand as SVG, never Mermaid: each task a box, its id as `<text class="box">T<n></text>` (its name beside it in other text); each wait an arrow from the task waited on to the task that waits, one element carrying `data-wait="T<a> T<b>"`. Every wait not implied through another is drawn; no arrow that isn't a wait; no box that isn't a task.
- `tasks.html`: the page the owner reads and comments on, built from `tasks.md`, `tasks.svg` and the stories by `scripts/tasks_page.py`, in the plan and system pages' look: the graph as an `<img>` data URL (nothing in it runs), then each task's card (what it builds, its tests with what each is for, its lines, what it waits on and runs beside), then the scenario → test map with each scenario's words, then the defaults taken. Self-contained, no network. Comments come back as `comments.md`.
- `decisions.md` and `decide.html` (write-requirements' `decisions.py`): only when there is a hard-to-undo choice nothing settles (a test tool none of the tech design's lines names, a stand-in at an outside edge that people would have to keep), a `### Q<n>` with a pick; no proposal. Most milestones have none, and then neither file is written.
- When revising: the comments and calls written in; every task, test and map line no comment or call touches kept as it was, each task its id; and `changes.md`, one line per comment, call and note, `- "<the words, or the call's line, as given>": <what changed>`.
- When revising with the owner's approval: `approved.md`, holding `- (<where>, <date>, owner) "<her words, as given>"`, and `approved-tasks.md`, `tasks.md` as it stands, byte for byte; nothing else changed. write-code reads the approval only through `check-tasks.py --approved`.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-tasks.py --inputs` prints, each path as the caller gave it:
- the plan not approved: `Missing: <plan folder>/data/approved.md: Approved: yes from check-milestones.py --approved; it prints <its line>; the owner approves the plan first`; no such milestone: `Missing: <plan folder>/data/milestones.md: a ## Milestone <N>: section`;
- the stories not ready: `Missing: <stories folder>/: milestone <N>'s stories, passing check-story.py and trace.py scenarios; <the script> prints <its last line>` (or `; none is milestone <N>'s`), and `Missing: <stories folder>/decisions.md: nothing open; open: <P<n>, Q<n>, …>`;
- the tech design not ready: `Missing: <system folder>/data/system.md: check-system.py passing; it prints <its last line>`, and `Missing: <system folder>/data/decisions.md: nothing open; open: <Q<n>, …>`;
- an input not there: `Missing: <the path>: <what it must hold, and its maker>`.

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `Files: <folder>/data/`; `Publish: tasks.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: tasks.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each task `T<n>: <frame | part `<component>` in `<service>` | attach (<mark>) `<from>` -> `<to>`> — about <n> lines, <k> tests, waits on <T<n>, … | nothing>`; `Scenarios: <n>: part <n>, attach <n>, flow <n>`; `check-tasks.py: <its last line>`; when `approved.md` is there, `Approved: yes: …` or `Approved: no: …`, what `check-tasks.py --approved` prints; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

## Checks

- `scripts/check-tasks.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>`, one check per rule, each FAIL starting with its kind:
  - `form:` tasks.md in the form above;
  - `plan:` the plan approved for the plan as it is now, and milestone N in it;
  - `stories:` the milestone's stories ready, as above;
  - `system:` the tech design ready, as above;
  - `map:` every scenario of the milestone's stories mapped exactly once, no scenario no story holds (`trace.py tests`, the chain's own), and each map line the Tests list's: the same test, level and place, the test proving that scenario;
  - `level:` each test at a level that fits: a part test at one component, an attach test at one arrow, a flow test at one flow, each the milestone's; `what crosses` and `how it fails` on attach tests only; a test for nothing;
  - `names:` each component and arrow named as the tech design names it (a component in its service; an arrow by its number or letter with its own ends);
  - `tasks:` T1 a frame task, every frame task before any part or attach task, each frame task with `Parts:`, then one task per component and per arrow the milestone adds or changes and no other, numbered in order; the frame tasks' `Builds:` naming each component the milestone adds;
  - `tests:` each test written by exactly one task, the one its level and place give (a flow test by a frame task); a task naming a test the list lacks; an attach task without a `what crosses` and a `how it fails` test;
  - `waits:` each task waiting on exactly what the form says (a frame task on no task but frame tasks before it, so never on a later frame task), no task named that isn't one, no cycle;
  - `beside:` each `Runs beside:` exactly the tasks it can be built beside;
  - `lines:` each estimate a number from 1 to 300, and each frame task's the sum of its parts;
  - `graph:` `tasks.svg` there, SVG and not Mermaid, a box for each task and no other, an arrow for each wait not implied through another, and none that isn't a wait;
  - `stands:` `stands.md` there in its form; `term:` no `## Ruled out` term, as a whole word or phrase whatever its case, in tasks.md, tasks.svg's text or tasks.html's text (its fixed lede and notes are the skill's and are left out); no tasks.html;
  - `decisions:` decisions.md, when there, holding no proposal.
- `check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `check-tasks.py --approved <folder>`: one line, `Approved: yes: the owner's "<her words>" in approved.md; tasks.md is as approved` when `approved.md` holds an owner line (`- (<where>, <date>, owner) "<her words>"`, whatever her words) and `approved-tasks.md` is `tasks.md` byte for byte, else `Approved: no: <why>`; exits 0 only on yes.
- `decisions.py check`, when decisions.md is there.
- `scripts/finish.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>` builds `tasks.html` (and `decide.html` when decisions.md is there), runs the checks, and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.
