# plan-tasks contract

What plan-tasks reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. plan-tasks runs once per milestone, after write-stories and before write-code (design-system's contract, settled: "mapping each story scenario to its test and cutting a milestone into build tasks is a separate small step, once per milestone"). It reads what plan-milestones, write-stories, design-system and design-api write under their contracts of December 8th, 2026, and is built the same way: only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`.

The owner's standing rulings this step keeps (December 5th to 8th, 2026): tests are code, never an AI walking the app; one pull request per task, about 300 changed source lines each, 400 at most, tests never counted (the owner, December 12th, 2026: "we should not be altering tests just to fit a made up size limit", and "Yes, we want to limit PR size based on source code"; the source half of December 10th, 2026's about 600 and 750, tests included, which this replaces); each test level runs at a package's exported surface (black box per package); everything traces: no task without a scenario, no test without one; nothing uses a Ruled out term; what is settled upstream drops downstream (no fixed lists).

The cut of December 8th, 2026 replaces the frame, part and attach tasks of December 5th. The owner's words: "I assumed that behavioral/integrations tests are what map to the scenarios and regardless of that, a testing level down, that unit tests are being written for all pieces of code. Sounds like maybe we need to rethink how to cut tasks"; chosen: "Option A sounds right":
- the first task is the foundation: the app installs and starts, the behavior-test setup is ready, one behavior test passes (the app opens at its address); its code written test-first, with unit tests too;
- then the tasks, in story order: one scenario each, or neighbouring scenarios of one story together (owner, December 10th, 2026, "yes, allow neighboring scenarios to share a task": consecutive in the story's order, about 300 source lines together, never past 400), each scenario's own behavior test written first and seen failing; then only the code it needs, in the components the tech design names, each bit written test-first with unit tests (red, then green); the task is done when the behavior test passes; no stand-ins, no attach tasks, no part tasks;
- behavior tests prove scenarios, at least one per scenario, running the real app or real components together (the tech design's How it's tested says the tools); chaos or performance only as a variant a requirement's number asks for;
- unit tests are not planned one by one: write-code requires them for all code it adds and checks them;
- about 300 changed source lines per task (400 hard per pull request), source lines as SKILL.md's `Lines:` defines them, never a test's, test data's or mock's, estimated from measured parts: the code, and module and lock files the first time a library arrives (50 to 100 lines); the measured sizes the caller gives win; tests are never sized, and never fewer to fit; a scenario whose source needs more than 400 is split by the components it touches, each part with its unit tests and a behavior test of its own at the level it builds, the scenario's whole behavior test in the last part (no part leaves a test red, and none goes without a behavior test: December 9th, 2026);
- a goal in `whole.md` has no task; every scenario of the milestone is in exactly one task; no task without tests;
- branches: main, then `milestone/m<N>`, then `task/m<N>-t<n>`; one task, one pull request into the milestone branch (build-app and write-pr push and open it later; write-code never pushes).

## Reads

- `<plan folder>/data/milestones.md`, approved: plan-milestones' `check-milestones.py --approved <plan folder>` prints `Approved: yes`. The milestone to plan: its number `N`, a `## Milestone <N>:` of the file, its name.
- `<stories folder>/`, the milestone's stories, from write-stories, ready: write-stories' `check-story.py` prints `FAILS: 0` and `trace.py scenarios` `GAPS: 0` on the milestone, and its `decisions.md` has nothing open (what write-stories' `finish.py` prints `Ready: yes` for). A story is the milestone's when check-story.py's `milestone_stories` says so. Scenario `<n>` of story `<NN>` is `<NN>-<n>`. A requirement listed in `whole.md` has no scenario, so no task.
- `<system folder>/data/system.md` and each `api-<service>.md`, from design-system and design-api, ready: `check-system.py` prints `FAILS: 0` and its `decisions.md` has nothing open (what design-system's `finish.py` prints `Ready: yes` for). Read from it: each component of each `## Level 2: <service>`, the rules it owns and its interface; each arrow and what crosses it; `## How it's tested` (how its unit, behavior and e2e tests are run, each with its tool: behavior tests run each scenario's Given/When/Then word for word, godog for Go and playwright-bdd for the site; design-system's `tested:` check holds that wording) and `## How it runs`.
- `<requirements folder>/data/requirements.md` and `<design folder>/round-<k>/`, the approved round (`stands.md`'s `## Ruled out` terms), which the checks above read too.
- The app's code, when there is any.
- A folder to write in.
- Only for the publish after the owner's approval: the app's GitHub repository `<owner>/<name>`, and `gh` with a token that has the repo and project scopes.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, the date, and what came back: `comments.md`, the owner's comments on the tasks page, `### T<n>` (a task) or `### <NN>-<n>` (a scenario) then the words as given; when `decisions.md` has questions, `calls.md` / `notes.md` from its decision page; or the owner's approval of the tasks, in their own words as given (December 8th, 2026: "milestone 1 lgtm"), with where and when.

## Writes, in `<folder>/data/`

- `tasks.md`, in this form and no other:
  ```
  # Tasks: <app>, Milestone <N>: <the milestone's name>

  ## Tasks

  ### T1: foundation
  Builds: <what: the app installing and starting as the tech design says, the behavior-test setup ready, one behavior test passing>
  Behavior tests:
  - `<what it proves>` in `<path>.feature`: foundation
  Components: `<component>` in `<service>`, `<component>` in `<service>`
  Lines: about <n>
  Waits on: nothing

  ### T2: <NN>-<n>: <short name>
  Builds: <what>
  Behavior tests:
  - `<what it proves>` in `<path>.feature`: <NN>-<n>
  Components: `<component>` in `<service>`
  Lines: about <n>
  Waits on: T1

  ### T3: <NN>-<n>, <NN>-<n>: <short name>
  Builds: <what>
  Behavior tests:
  - `<what it proves>` in `<path>.feature`: <NN>-<n>
  - `<what it proves>` in `<path>.feature`: <NN>-<n>
  Components: `<component>` in `<service>`
  Lines: about <n>
  Waits on: T1, T2

  ### T4: <NN>-<n>: <short name>, part 1 of 2
  Builds: <what this part builds>
  Behavior tests:
  - `<what this part proves>` in `<path>.feature`: <NN>-<n>
  Components: `<component>` in `<service>`
  Lines: about <n>
  Waits on: T1, T3

  ### T5: <NN>-<n>: <short name>, part 2 of 2
  Builds: <what this part builds>
  Behavior tests:
  - `<what it proves>` in `<path>.feature`: <NN>-<n>
  Components: `<component>` in `<service>`
  Lines: about <n>
  Waits on: T1, T4

  ### T6: e2e: <short name>
  Builds: <the journeys it writes, last>
  E2E tests:
  - `<test>` in `<file>`: `<flow-name>` through <NN>-<n>, <NN>-<n>; point <NN>-<n>
  - `<test>` in `<file>`: `<flow-name>` through <NN>-<n>, <NN>-<n>; point <NN>-<n>; recovers <failure>, <failure>
  Chaos tests:
  - `<test>` in `<file>`: <NN>-<n>
  Components: `<component>` in `<service>`
  Lines: about <n>
  Waits on: T1, T2, T3, T4, T5

  ## Failures
  - <failure>: recovered by `<e2e test>`
  - <failure>: no way on, asked in Q<n>

  ## Defaults taken
  - <what was picked>: <why>
  ```
  `T1` is the foundation, and no other task is; its test is for `foundation`, never a scenario. Every other task is one scenario, or neighbouring scenarios of one story, in story order; its heading names its ids and a short name. Neighbours are consecutive in their story's order (02-1 and 02-2, never 02-1 and 02-3, never scenarios of two stories); a task groups them to approach about 300 source lines together, rather than leaving small tasks, never past 400 (unless a `Limit:`), and never reorders scenarios (owner, December 10th, 2026, "yes, allow neighboring scenarios to share a task"). Each grouped scenario keeps its own behavior test in the task, and the heading's ids are exactly the scenarios its tests prove. A split scenario's parts are never grouped with another scenario. There is no `Shares:` line. Each `Behavior tests:` line is one Gherkin scenario for the story scenario it proves (from the owner's review of a foundation task, December 9th, 2026, as write-code's commit 1a7389f has it: behavior tests run each scenario's Given/When/Then word for word, godog and playwright-bdd), named in plain words for what it proves, never by a story or scenario id, a `part <k> of <m>`, a task or milestone id or `foundation` (the owner, reviewing a pull request, "I thought we weren't naming scenarios with numbers and parts which are point in time references."): ``- `<what it proves>` in `<path>.feature`: <NN>-<n>``, the id only after the colon; the foundation's is ``- `<what it proves>` in `<path>.feature`: foundation``; no two tests in tasks.md share a name. A task has one feature file, and no file is named by two tasks (a task never edits another task's file): the site's scenarios are under `web/features/` (the site's folder), a Go program's in the folder that holds its godog runner. A Go or Playwright test's name in a code file is not a behavior test's name and fails. A scenario has at least one behavior test, and every task and every part has at least one. A scenario is in exactly one task, or one split task's parts: the one that lists its behavior test. The heading's ids are exactly the scenarios its behavior tests prove (a part before the last proves some of them). Unit tests are never listed: write-code writes them for all code it adds. A task is `Lines:` about 300 source lines aimed at and 400 at most (0 allowed: an e2e task's most often is), no test, test data or mock counted, unless the owner's own words lift it (December 12th, 2026): then the task has, after `Lines:`, `Limit: <n> lines (<where>, <date>, owner) "<their words>"`, <n> above 400 and at least the estimate, and write-code holds the task to <n> instead of 400; plan-tasks never writes a `Limit:` without the owner's words. A scenario whose source needs more than 400 is split by the components it touches into parts, `, part <k> of <m>` ending each heading, the parts one after another with the same ids and short name; each part lists at least one behavior test of its own, at the level it builds (for a program part a test of its API or the component's behavior through its interface, for a site part the page behavior it adds; its unit tests are write-code's), red before the part's code and green by its end, and the last part lists the scenario's whole behavior test (owner, December 9th, 2026, "go ahead": every part proves its own behavior, so no task in a row proves none). No test is ever left red outside its own task (owner, December 9th, 2026: "I don't agree with ever having a test stay red outside of its own task"): each scenario task's test is red before its code and green by the end of the task.
  Words (owner, December 9th, 2026: "A behavior test is not an e2e test in my opinion. An e2e test is something that tests multiple behaviors together by traveling the application like the user would."): a behavior test proves one scenario; an e2e test travels a milestone flow (a `Flows:` line of the plan): several behaviors, scenarios here, in the order a person does them. An `E2E tests:` line is one test as it will be in the repo, code and never a `.feature` file (a Go test with `//go:build e2e`, or a Playwright spec under `<web>/e2e/`; its name and its file), the flow it is for, the scenarios it travels in order (`through`, at least two) and which of them are its point (`point`; the others are setup the journey passes through). Owner, December 9th, 2026: "Saying we do strictly 1 e2e test is not appropriate. We want very focused and non-overlapping ones and we want to make sure that we aren't introducing journeys where if there's a problems that a user is stuck". So a flow has as many e2e tests as it needs, at least one, each a focused journey; no scenario is the point of two; never one walk of the whole flow. Where e2e tests go (owner, December 9th, 2026: "That feels really complicated to get right with all the possible dependencies. I'd rather keep it simple, granted this violates the 'write tests first' principle, and have e2e and chaos tests written as the last step before considering a milestone complete."): in the milestone's last stage, one or more tasks headed `### T<n>: e2e: <short name>`, after every scenario task and waiting on all of them, with `E2E tests:` and, only for a failure `## Failures` lists (a requirement or accepted proposal names it), `Chaos tests:` (``- `<test>` in `<file>`: <NN>-<n>``, the failure's scenario). Scenario tasks list no e2e or chaos test; an e2e task lists no behavior test. Every failure the inputs name is in `## Failures` (owner, December 9th, 2026, "go ahead": not just scenarios): those a scenario shows, those the requirements name, each `Fails:` of the milestone's arrows in the tech design, each failure code of its APIs. Its key is the scenario's `<NN>-<n>`, the arrow's mark in parentheses (`(1)`, `(a)`), or another failure's name in backticks. Each has the journey that `recovers` it (the person hits the failure and still gets on: back, retry, another choice; one journey may recover several, `; recovers <failure>, <failure>`), or `no way on, asked in Q<n>`, a question to the owner in `decisions.md`. `Components:` the components of the tech design the task touches, each in its service, at least one. `Waits on:` the tasks before it whose code it builds on, `T1` among them directly or through another (T1 waits on nothing); a part waits on the part before it. Build ahead on a mock (owner, December 12th, 2026: "we want to do T6 ahead of T5 and knowingly do a mock during T6 until the underlying functionality is in place", "I don't want you to design so that we are doing this all the time or using it when we don't need to though", "keeping behavior tests as defined"): dependencies first is the default; only when a piece's behavior test can reach it through nothing but what another task builds does that task go first, mocking the piece with the mock server `## How it's tested` names (mmock when it names none; the owner, the same day: mmock is the tool for mocking "any sort of service for behavior testing both internal and external"), its `Builds:` ending ``; mocks `<component>` in `<service>` with <the mock server> until T<k>``; T<k>, a later scenario task, builds the real piece, its `Builds:` ending ``; removes the mock of `<component>` in `<service>` from T<j>``, and waits on T<j>; both name the component in `Components:`; the behavior tests stay as planned. `## Defaults taken` is there only when something was picked that nobody stated, each with its reason.
  No fixed list: a behavior test exists only for a scenario or the foundation; an e2e test only for a flow's journey; a chaos test only for a failure a requirement or accepted proposal names; performance only as a variant of a scenario's test that a requirement asks for, quoting it. Nothing uses a `## Ruled out` term of `stands.md`.
- `tasks.html`: the page the owner reads and comments on, built from `tasks.md` and the stories by `scripts/tasks_page.py`, in the plan and system pages' look, light and dark, one column on a phone: a simple ordered list of the tasks (the setup first, then each scenario's task, then the e2e task(s) as the last stage), each a chip linking to its card; then one card per task with its scenarios in their own words (the stories'), its behavior tests (name, file, the scenario each proves), its e2e tests (name, file, the flow, the steps with the point marked, `recovers` when a recovery journey), the components it touches and its size, what it waits on; then the failures with their way on, and the defaults taken. Built by script; no drawing, no SVG. Self-contained, no network. Comments come back as `comments.md`.
- `decisions.md` and `decide.html` (write-requirements' `decisions.py`): only when there is a hard-to-undo choice nothing settles (a test tool none of the tech design's lines names), a `### Q<n>` with a pick; no proposal. Most milestones have none, and then neither file is written.
- When revising: the comments and calls written in; every task, test and line no comment or call touches kept as it was, each task its id; and `changes.md`, one line per comment, call and note, `- "<the words, or the call's line, as given>": <what changed>`.
- When revising with the owner's approval: `approved.md`, holding `- (<where>, <date>, owner) "<their words, as given>"`, and `approved-tasks.md`, `tasks.md` as it stands, byte for byte; nothing else changed. write-code reads the approval only through `check-tasks.py --approved`.
- When approved, `scripts/publish-issues.py`'s work on the app's GitHub repository, and `data/issues.md` (owner, December 9th, 2026: "use GitHub Projects, Milestones, Issues, etc to track all this instead of putting the entire list in every PR description"). Run only when `check-tasks.py --approved <folder>` prints `Approved: yes`; never by write-code or write-pr. Idempotent: everything is found again, by marker or title, and updated; a re-cut (a new approval, then a re-run) never duplicates.
  - the Milestone `M<N>: <the milestone's name in the plan>`, its description the plan's goal for it (`After it, <who> can: <what>`); one number per milestone, found by its `M<N>:` title, reopened if closed;
  - a label `story <NN>: <the story's name>` (the story file's first heading; 50 characters at most) for each story the tasks touch (a scenario task's, an e2e task's through its journeys' scenarios; the foundation touches none), one colour;
  - an Issue per task: title `T<n>: <its heading>` (`T2: 01-1, 01-2: add a found item`); issue type `Task` when the repository's `issueTypes` (GraphQL) has one named `Task`, else none; the milestone; its story labels; and a body, in this order, blank-line separated: its `Builds:`; `Shares all their new code: <why>` for a two-scenario task; `Scenarios:` then `- <NN>-<n>: <the scenario in the stories' words>` each; `Behavior tests:` then ``- `<test>` in `<file>`: <NN>-<n>`` each; `E2E tests:` and `Chaos tests:` for an e2e task, in tasks.md's lines; ``Components: `<component>` in `<service>`, …``; `Size: about <n> source lines, tests not counted`; `Waits on: #<a>, #<b>` (or `Waits on: nothing`); and the marker `<!-- appz: m<N> T<n> -->` that finds it again. Its "blocked by" dependency (REST `POST /repos/{owner}/{repo}/issues/{number}/dependencies/blocked_by`, body `{"issue_id": <the blocking issue's id>}`) for each task in `Waits on:`, added when missing and, among this milestone's issues, removed when the task no longer waits on it. When GitHub refuses, the `Waits on:` line stays and `Blocked by: …` is printed;
  - one Project (v2) titled with the app's name, owned by the repository's owner (a user or an organization), linked to the repository, holding each issue. The Project's built-in workflows (closed, or pull request merged, moves the card to Done) can't be set by the API; the `Project:` line says to turn them on in its settings;
  - an open issue of the milestone carrying a marker whose task is no longer in tasks.md is closed as not planned (`Gone: #<n>`);
  - `data/issues.md`, in this form and no other:
    ```
    # Issues: <app>, Milestone <N>

    Milestone: <the milestone's URL>
    Project: <the project's URL>

    - T1: #<number> <the issue's URL>
    - T2: #<number> <the issue's URL>
    ```
    one line per task, in tasks.md's order. write-pr reads it for the issue each pull request closes.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-tasks.py --inputs` prints, each path as the caller gave it:
- the plan not approved: `Missing: <plan folder>/data/approved.md: Approved: yes from check-milestones.py --approved; it prints <its line>; the owner approves the plan first`; no such milestone: `Missing: <plan folder>/data/milestones.md: a ## Milestone <N>: section`;
- the stories not ready: `Missing: <stories folder>/: milestone <N>'s stories, passing check-story.py and trace.py scenarios; <the script> prints <its last line>` (or `; none is milestone <N>'s`), and `Missing: <stories folder>/decisions.md: nothing open; open: <P<n>, Q<n>, …>`;
- the tech design not ready: `Missing: <system folder>/data/system.md: check-system.py passing; it prints <its last line>`, and `Missing: <system folder>/data/decisions.md: nothing open; open: <Q<n>, …>`;
- an input not there: `Missing: <the path>: <what it must hold, and its maker>`.

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `Files: <folder>/data/`; `Publish: tasks.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: tasks.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each task `T<n>: <its heading as tasks.md gives it> — about <n> lines, <k> tests, waits on <T<n>, … | nothing>`; `Scenarios: <n> in <k> tasks` (the scenarios whose tests pass, and the tasks they pass in); `check-tasks.py: <its last line>`; when `approved.md` is there, `Approved: yes: …` or `Approved: no: …`, what `check-tasks.py --approved` prints; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

After the approval and the publish, each on its own line, what `scripts/publish-issues.py` prints, copied as printed: `Milestone: <url>`; `Project: <url> (turn on its built-in workflows, closed -> Done and pull request merged -> Done, in its settings: the API can't)`, the link the owner opens; `Issues: <n> created, <m> updated`; `Gone: #<number>` for each issue closed as not planned; `Blocked by: GitHub refused the links (<why>); each Waits on line stays` only when it did; `File: <folder>/data/issues.md`; `FAILS: <n>` last. It refuses, printing `FAIL approved: <what check-tasks.py --approved prints>` and `FAILS: 1`, and calls GitHub not at all, when the approval doesn't stand for `tasks.md` as it is now; other FAIL kinds: `form:` (tasks.md not in form, or for another milestone), `plan:` (no such milestone in the plan), `github:` (`gh` refused: the first line of its error).

## Checks

- `scripts/check-tasks.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>`, one check per rule, each FAIL starting with its kind:
  - `form:` tasks.md in the form above;
  - `plan:` the plan approved for the plan as it is now, and milestone N in it;
  - `stories:` the milestone's stories ready, as above;
  - `system:` the tech design ready, as above;
  - `tasks:` T1 the foundation and no later task one, numbered T1, T2, … in order, a split task's parts `part 1 of <m>` … `part <m> of <m>`, one after another; no task grouping scenarios that aren't consecutive in one story (two stories, a gap, out of story order); no part of a split scenario grouped with another scenario;
  - `scenarios:` every scenario of the milestone's stories passing in exactly one task or one split task's parts, no test for a scenario no story holds, each heading naming exactly the scenarios its tests prove (a part before the last proving some of them), the foundation's test proving none;
  - `failures:` each arrow of the milestone whose `Fails:` the tech design gives listed in Failures; no arrow listed that the milestone lacks or that has no failure;
  - `tests:` each scenario task, and each part of a split one, with a behavior test of its own, in the new form above (a Gherkin scenario in a `.feature` file, named in plain words, never by a scenario id, a `part <k> of <m>`, a `T<n>` or `M<n>` or `foundation`); a task with one feature file; no feature file named by two tasks; no e2e or chaos test in a `.feature` file; each e2e task with an e2e test and no behavior test; no e2e or chaos test in a scenario task; no test named twice (in a task or two); the foundation's test for `foundation` and no other task's;
  - `e2e:` a final e2e task; every flow of the milestone with an e2e test; no e2e test for a flow the milestone lacks, with fewer than two scenarios, with a scenario no story holds, or with a point not among its steps; no scenario the point of two e2e tests; each failure listed with the e2e test that `recovers` it, or the question in decisions.md; each `recovers` listed in Failures; each chaos test for a failure Failures lists;
  - `lines:` each estimate of source lines a number from 0 to 400, or past it only with a `Limit:` line above 400 and at least the estimate;
  - `waits:` each task waiting only on tasks that exist and come before it, T1 on none, every other task building on T1 (waiting on it, or on a task that does), each part waiting on the part before it, each e2e task waiting on every scenario task;
  - `mocks:` each `mocks … until T<k>` with its T<k>: a scenario task after it naming the component in `Components:`, its `Builds:` saying `removes the mock of … from T<j>` for that task, and waiting on it (directly or through another); the mocking task naming the component in `Components:`; no `removes the mock of` without its `mocks … until`;
  - `components:` each component named in its service as the tech design names it;
  - `stands:` `stands.md` there in its form; `term:` no `## Ruled out` term, as a whole word or phrase whatever its case, in tasks.md or tasks.html's text (its fixed lede and notes are the skill's and are left out); no tasks.html;
  - `decisions:` decisions.md, when there, holding no proposal.
- `check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `check-tasks.py --approved <folder>`: one line, `Approved: yes: the owner's "<their words>" in approved.md; tasks.md is as approved` when `approved.md` holds an owner line (`- (<where>, <date>, owner) "<their words>"`, whatever their words) and `approved-tasks.md` is `tasks.md` byte for byte, else `Approved: no: <why>`; exits 0 only on yes.
- `scripts/publish-issues.py <folder> <plan folder> <N> <stories folder> <owner>/<name>`: as above; exits 1 when it prints a FAIL. GitHub API shapes it relies on, read from GitHub's published REST description and with read-only calls on December 9th, 2026: `GET|POST /repos/{owner}/{repo}/issues/{issue_number}/dependencies/blocked_by` (POST body `{"issue_id": <integer id, not the number>}`, answers 201) and `DELETE …/blocked_by/{issue_id}`; `type` (the issue type's name) and `milestone` (its number) in the create and update bodies of `POST|PATCH /repos/{owner}/{repo}/issues`, `state_reason: "not_planned"` on close; `GET|POST /repos/{owner}/{repo}/milestones`, `PATCH …/milestones/{number}`; `GET|POST /repos/{owner}/{repo}/labels`, `PATCH …/labels/{name}`; GraphQL `repository.issueTypes`, `repository.projectsV2`, `node(id)`'s `projectsV2(query:)` on an `Organization` or a `User`, `createProjectV2(input: {ownerId, title, repositoryId})`, `linkProjectV2ToRepository`, `ProjectV2.items`, `addProjectV2ItemById`.
- `decisions.py check`, when decisions.md is there.
- `scripts/finish.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design round>` builds `tasks.html` (and `decide.html` when decisions.md is there), runs the checks, and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.
