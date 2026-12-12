---
name: plan-tasks
description: Plan one milestone's build, once per milestone after its plan is approved, its stories are ready and the tech design is ready - the foundation first (the app installs and starts, the behavior-test setup is ready, one behavior test passes: the app opens at its address), then the tasks in story order, each one scenario or neighbouring scenarios of one story grouped (consecutive in the story's order, small neighbours grouped to approach about 300 source lines together, never past 400, tests never counted, no scenario reordered), each scenario with its own behavior test in its task (the real app, or real components together, with the tools the tech design names), naming the tech design's components it touches, and waiting on the tasks before it that its code builds on; when a piece's behavior test can reach it only through what another task builds, that task goes first, on a mock of the piece, and the piece's task follows it and removes the mock (build ahead on a mock, only when no plain order works); a scenario that needs more than 400 source lines is split by the components it touches, each part with a behavior test of its own at the level it builds (red, then green in that part) and the scenario's whole in the last part; then, last, e2e task(s) waiting on every scenario task, with each milestone flow's focused, non-overlapping e2e journeys (and a recovery journey, or a question, for every failure the requirements, the stories and the tech design name, chaos tests only for failures a requirement or accepted proposal names); every scenario in exactly one task, no task or part without a test, no unit test planned one by one (write-code writes them for all code it adds); built only from the plan, the stories and the tech design, with no fixed list; written as a tasks file and a page the owner reads and comments on, with only a hard-to-undo choice nothing settles put to the owner; revise it from the owner's comments; once the owner approves, publish the tasks to the app's GitHub repository (a Milestone, an Issue per task, a Project) so no pull request lists them. Use whenever a milestone is cut into build tasks.
---

# Plan tasks

## In
- `<plan folder>/data/milestones.md`, from `plan-milestones`, approved: `plan-milestones`' `check-milestones.py --approved <plan folder>` prints `Approved: yes`. The milestone to plan: its number, a `## Milestone <N>:` with its `Flows:`, `Parts:` and `Arrows:`.
- `<stories folder>/`, from `write-stories`, ready: its `finish.py` prints `Ready: yes` for the milestone (its stories pass `check-story.py` and `trace.py scenarios`, and nothing in its `decisions.md` is open). Scenario `<n>` of story `<NN>` is `<NN>-<n>`; each ends with the requirement ids it shows. A requirement in `whole.md` has no scenario, so no task.
- `<system folder>/data/system.md` and its `api-<service>.md` files, from `design-system` and `design-api`, ready: its `finish.py` prints `Ready: yes`. Each `## Level 2: <service>` names its components (each with its job, `Owns:` rules ending with their ids, and `Interface:`) and its lettered arrows; `## How it's tested` names how its unit, behavior and e2e tests are run, each with its tool (behavior tests run each scenario's Given/When/Then word for word: godog for Go, playwright-bdd for the site); `## How it runs` says how the app installs and starts.
- `<requirements folder>/` and `<design folder>/round-<k>/`, the approved round: the checks read them, and `stands.md`'s `## Ruled out` terms.
- The app's code, when there is any.
- Optional: measured sizes of finished tasks (source lines changed, as `Lines:` counts them, and what each held), when the caller has them.
- A folder to write in.
- The app's GitHub repository, `<owner>/<name>`, and `gh` with a token that has the repo and project scopes: only for the publish after the owner's approval (step 10).
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, and what came back: `comments.md`, the owner's comments on the tasks page, `### T<n>` (a task) or `### <NN>-<n>` (a scenario) then the words as given; when `data/decisions.md` has questions, `calls.md` (`Q1: pick` · `Q2: answer: <text>`) and `notes.md` (`Q1: <note>`); or the owner's approval of the tasks: their words as given, with where and when they said them.

## Out
Written in `<folder>/data/`:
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
  Waits on: T1, T2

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
  T1 is the foundation; its one test proves the app opens at its address. Every other task is one scenario, or neighbouring scenarios of one story (consecutive in the story's order: 02-1 and 02-2, never 02-1 and 02-3, never two stories), in story order, its heading naming its ids and a short name; the grouped scenarios together are about 300 source lines and never past 400 (a `Limit:` aside), each keeps its own behavior test in the task, and a split scenario's parts are never grouped with another scenario. Small neighbours are grouped to approach about 300 rather than left as small tasks, and no scenario is moved out of its order to fill one (the owner, December 10th, 2026: "yes, allow neighboring scenarios to share a task"). A behavior test is a Gherkin scenario that proves one scenario of the stories, named in plain words for what it proves (`Subscribing through the API saves the feed with its items`), never by a story or scenario id, a `part <k> of <m>`, a task or milestone id or `foundation`; the id stays only as the link after the colon: `Behavior tests:` lists, per scenario of the heading, ``- `<what it proves>` in `<path>.feature`: <NN>-<n>`` (the foundation's ``- `<what it proves>` in `<path>.feature`: foundation``), and no two tests in tasks.md share a name (the owner, reviewing a pull request, "I thought we weren't naming scenarios with numbers and parts which are point in time references."); a scenario has at least one, and no task or part is without one. A task has one feature file and never edits another task's (no file is named by two tasks): the site's scenarios go under `web/features/` (the site's folder as the tech design names it), a Go program's in the folder that holds its godog runner. Every test file, a feature file or an e2e or chaos test's, is named for what it holds, never for a story, scenario, task or milestone id (`topic-feeds.feature`, never `01-3-topic-feeds.feature`): the owner, reviewing a pull request, "We should not be naming files that reference point in time documentation." A Go or Playwright test's name in a code file is no behavior test's name. A scenario is in exactly one task, or one split task's parts, the one that writes its behavior test. An e2e test travels one of the milestone's flows (its `Flows:` lines): a few scenarios in the order a person does them. The milestone ends with e2e task(s), `### T<n>: e2e: <short name>`, written last once the code exists, each waiting on every scenario task. An e2e or chaos test is code, never a `.feature` file (a Go test file with `//go:build e2e`, or a Playwright spec under `<web>/e2e/`): `E2E tests:` lists each test as its name (the Go function or the spec's title), its file, the flow, the scenarios it travels (`through`, at least two, in order) and the ones that are its point (`point`, which no other e2e test has as its point; steps it only passes through for setup don't count). A flow has as many e2e tests as it needs, each a focused journey, never one big walk, and at least one. Every failure the inputs name is in `## Failures`: those a scenario shows, those the requirements name, each `Fails:` of the milestone's arrows in `system.md`, and each failure code of the `api-*.md` files. Its key is the scenario's `<NN>-<n>`, the arrow's mark in parentheses (`(1)`, `(a)`), or, for any other, its name in backticks. A recovery journey (`; recovers <failure>, <failure>`, as many as one journey's path covers) has the person hit the failure and still get on (back, retry, another choice), proving they are not stuck; `## Failures` lists each failure with `recovered by` that e2e test, or, when no way on exists, `no way on, asked in Q<n>`, a question to the owner in `decisions.md`. `Chaos tests:` only for a failure `## Failures` lists (a requirement or accepted proposal names it): its name, its file and the scenario. A task of about 300 source lines, 400 at most, is a single task; a scenario whose source needs more than 400 is split by the components it touches into parts, each heading ending `, part <k> of <m>`; each part lists at least one behavior test of its own, at the level it builds (for a program part, a test of the API or of the component's behavior through its interface, as "asking for the list returns what was saved"; for a site part, the page behavior it adds), and the last part lists the scenario's whole behavior test. A scenario task's, and each part's, tests are red before its code and green by its end; the e2e tasks' tests pass by theirs; none is ever left red outside its task. `Components:` the components of the tech design the task touches, each as `<component>` in `<service>`. `Lines:` the task's source lines, about 300 aimed at and at most 400, an e2e task's most often `about 0` (it writes tests, and changes app code only for a bug a journey finds). Source lines are the changed lines, added and removed, of every file but these, which never count: tests (a file with `test`, `tests`, `spec`, `specs`, `e2e`, `flow`, `flows`, `feature` or `features` as a word of its path, words split by `/`, `_`, `.` and `-`: Go's `_test.go` files, the `.feature` files and their steps under `features/`, the site's `*.test.ts` and `*.spec.ts` files, and all under a `tests/` or `e2e/` folder), test data and mocks (all under a `testdata/` folder), write-code's standard files and what its `install.sh` writes, and `README.md`. The limit keeps a pull request to few features, never to few tests (the owner, December 12th, 2026: "Potential lines of code in a PR is only to help prevent us from coupling too many features into a single PR which keeps the number of expensive reviews lower and faster to move through", and "Yes, we want to limit PR size based on source code"; 300 and 400 are the source half of December 10th, 2026's about 600 and 750, tests included, which this replaces). Tests are never sized: a task has the tests its scenarios need, however many lines they take (the owner, December 12th, 2026: "How many tests we have are supposed to be graded in a very specific way that has nothingn to do with number of lines"). Unit tests are never listed, they are written with the code. `Limit:`, an optional line after `Lines:`, only when the owner's own words lift the pull request line limit for that task: `Limit: <n> lines (<where>, <date>, owner) "<their words>"`, <n> source lines above 400 and at least the `Lines:` estimate, the words quoted as given. Never write it on your own, from a guess or a default: no owner's words, no `Limit:`, and then a task past 400 is split. write-code reads it as that task's limit in place of 400. A task built ahead on a mock (step 5) ends its `Builds:` with ``; mocks `<component>` in `<service>` with <the mock server> until T<k>``, and T<k>, a scenario task after it that builds that component, ends its `Builds:` with ``; removes the mock of `<component>` in `<service>` from T<j>``, T<j> being the task that mocks it; both name the component in `Components:`, and T<k> waits on T<j>. `Waits on:` the tasks before it whose code it builds on, T1 among them directly or through another; a part waits on the part before it. `## Defaults taken` only when something was picked that nobody stated.
- `tasks.html`: the page the owner reads and comments on, built by `scripts/tasks_page.py` from `tasks.md` and the stories: a simple ordered list of the tasks (the setup, then each scenario's task), each a chip linking to its card; each card with its scenarios in their own words, its behavior tests, its e2e and chaos tests (steps, the point of each marked), the components it touches and its size; then the failures and how the person gets on. No drawing.
- `decisions.md` and `decide.html`: only when a choice that is hard to undo is left that nothing settles, a `### Q<n>` with a pick, in the form `decisions.py check` passes; otherwise neither is written.
- When revising: `changes.md`, one line per comment, call and note, `- "<the words, or the call's line, as given>": <what changed>`.
- When revising with the owner's approval: `approved.md`, holding `- (<where>, <date>, owner) "<their words, as given>"`, and `approved-tasks.md`, `tasks.md` as it stands, byte for byte; nothing else changed. `check-tasks.py --approved <folder>` says whether their approval stands for `tasks.md` as it is now.
- When approved (`check-tasks.py --approved <folder>` prints `Approved: yes`), and the caller gave the app's GitHub repository, `<owner>/<name>`: the milestone's tasks tracked on GitHub by `scripts/publish-issues.py` (the tasks live as a Milestone, an Issue per task and a Project, never as a list in each pull request): the Milestone `M<N>: <the milestone's name>` (its description the plan's goal for it); a label `story <NN>: <the story's name>` for each story the tasks touch; an Issue per task, titled `T<n>: <its heading>`, of issue type `Task` when the repository has issue types, with the milestone, its story labels and a body (what it builds, its scenarios in the stories' words, its tests, components and size, `Waits on: #<a>, #<b>` and the marker `<!-- appz: m<N> T<n> -->`), and GitHub's "blocked by" links for its `Waits on:`; one Project titled with the app's name, owned by the repository's owner, linked to the repository, holding each issue; and `data/issues.md`:
  ```
  # Issues: <app>, Milestone <N>

  Milestone: <the milestone's URL>
  Project: <the project's URL>

  - T1: #<number> <the issue's URL>
  - T2: #<number> <the issue's URL>
  ```
  one line per task, in tasks.md's order. A re-run (after a re-cut) finds each issue by its marker and updates it, never duplicates; an open issue whose task is gone is closed as not planned. `write-pr` reads `issues.md`.

Returned when an input is missing or isn't ready: nothing written, and the `Missing:` lines `check-tasks.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/data/`; `Publish: tasks.html; decide.html with the db capability` when a question is open, else `Publish: tasks.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each task `T<n>: <its heading> — about <n> lines, <k> tests, waits on <…>`; `Scenarios: <n> in <k> tasks`; `check-tasks.py: <its last line>`; when `approved.md` is there, `Approved: yes: …` or `Approved: no: …`, whether the owner's approval stands for `tasks.md` as it is now; `Ready: yes` only when every check passes and no question is open, else `Ready: no`. After the owner's approval and the publish: the lines `scripts/publish-issues.py` prints, as printed: `Milestone: <url>`; `Project: <url> (…)`, the link the owner opens to follow the work; `Issues: <n> created, <m> updated`; `Gone: #<n>` for each issue closed as not planned; `Blocked by: …` only when GitHub refused the links; `FAILS: <n>`. The Project's built-in workflows (closed, or pull request merged, moves the card to Done) can't be set by the API; its `Project:` line says to turn them on in the project's settings.

## Think
- Does the app open at its address with the least that installs and starts it, as `## How it runs` says? That is the foundation, and nothing else.
- Is this scenario small enough that its next neighbour in the story fits with it under about 300 source lines? Then they share a task, each with its own behavior test; otherwise it is its own.
- Is each scenario proved by a behavior test that runs the real app, or real components together, with the tool the tech design names, and never by one component alone?
- Does any scenario need a test the others don't: a failure, a limit, the same thing twice? Then the stories hold it as a scenario of its own, with its own id; a behavior test is one Gherkin scenario for its id, never a second one for the same id.
- Did a requirement or an accepted proposal name a failure or a performance limit, in words to quote? If not, there is no chaos or performance test; if so, a chaos test is in the e2e task, a limit a scenario of the stories.
- Which components does this task's code touch, in the tech design's names? Do they hold only what the scenarios of this task need?
- Is this estimate honest, source lines only, no test sized? Is it sized from measured parts (module and lock files only the first time a library arrives), or from the measured sizes the caller gave? Can the task fit about 300 source lines, 400 at most, or is it split by components, each part with a behavior test of its own and the whole in the last part?
- Does each e2e test travel several behaviors in the order a person does them, with its own point no other journey has, and none walk the whole flow? Where could the person be stuck, and which journey shows they are not? Which failures do the requirements, the stories, the tech design's arrows and the APIs' failure codes name, and is each in `## Failures`? (The e2e tests come last, after the code, so they are not written red first.)
- Does this task wait on every task whose code it builds on, and on nothing after it?
- Can this task's behavior test reach its code through the running program once the tasks before it are in? If only a later task's route or screen reaches it, flip the two: the reachable one first, on a mock of this piece. If a plain order works, no mock.
- Does a task ship content that depends on the owner's taste (topics, feeds)? Then it builds from a list the owner approved, never one the task makes up; with no list, that is a question with a sourced proposal.
- Does any word here name something `## Ruled out` names?
- Is this choice hard to undo, and does nothing upstream settle it? Otherwise it is no question.
- Is this comment a change, or a question back?

## Act
`scripts/` is this SKILL.md's folder's; `decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`.

1. Check each input against `## In`: run `python3 scripts/check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed. This holds when revising too. Revising with the owner's approval: write `data/approved.md` holding `- (<where>, <date>, owner) "<their words, as given>"` and copy `data/tasks.md` to `data/approved-tasks.md` byte for byte, change nothing else, and go to step 9.
2. Read the milestone's flows, parts and arrows; each component's job, rules and interface, and each arrow's crossing and `Fails:`, in `system.md` and its APIs; `## How it's tested`, `## How it runs` and `## Built with`; every scenario of the milestone's stories; `stands.md`'s `## Ruled out`; and the app's code when there is any. Build only from these. Never use a `## Ruled out` `Terms:` word anywhere you write, not even to say it is left out.
3. Revising: run `python3 decisions.py apply <folder>/data/decisions.md <folder>/calls.md "<date>"` when calls came back, and write each answer in where its question blocked. A `### <NN>-<n>` comment changes that scenario's test or task as its words say (its name, file or task); a `### T<n>` comment changes that task. A note is a comment on its card. One that asks rather than says changes nothing and is settled as a question (step 7). Keep every task's id and every task, test and line no comment or call touches as it was; change what they force elsewhere. Write `data/changes.md`, one line per comment, call and note, in `## Out`'s form.
4. The foundation, T1: what lets the app install and start as `## How it runs` says, the behavior-test setup the tech design's tools need, and one behavior test that opens the app at its address and passes. List the components it touches.
5. One task per scenario, in story order (a story's scenarios in their order, stories in theirs; only build ahead on a mock, below, flips two tasks or two parts), then group: size each scenario, and join it with the neighbours right after it in its story while the whole stays about 300 source lines (never past 400; never across stories, never reordered, never a split scenario's parts). For each task, in the tech design's words:
   - the behavior tests that prove it, at least one per scenario: a Gherkin scenario named in plain words for what it proves, never by an id or a part, its scenario's id after the colon, in the task's one `.feature` file, named for what it holds and never for an id (the site's under `web/features/`, a Go program's in the folder holding its godog runner), running the real app or the real components together; a failure or a limit a scenario shows is its own scenario of the stories, so its own id; chaos or performance only as an e2e-stage chaos test a requirement asks for, quoting its words in the test's name;
   - the components of the tech design it touches, each in its service;
   - the source lines it changes, as `Lines:` counts them, estimated from measured parts: the code, and the module and lock files (go.mod, go.sum, package.json), 50 to 100 lines, only the first time a library arrives; where the caller gave measured sizes of finished tasks, use them over these; never size its tests, and never plan fewer tests to fit; aim at about 300; past 400, split it into parts by the components it touches, each part about 300 source lines, 400 at most, each part listing a behavior test of its own at the level it builds and the last the scenario's whole;
   - what it waits on: the tasks before it whose code it builds on, and a part on the part before it. Every task builds on T1.
   Never plan a unit test; never a task for code with no scenario; never a task for a goal in `whole.md`.
   Any service a behavior test mocks, internal or external, is faked by the mock server `## How it's tested` names (mmock when it names none), run by Docker Compose: an outside web service the app calls (feed sites, say) always, a piece of ours only as build ahead on a mock says. A task's `Builds:` names the mocks it adds (files) and the setting that points the program at the mock server, never a server, stand-in or "local copy" to build (the owner, December 11th, 2026; December 12th, 2026: "The mmock ruling was strictly about what tool to use when we do need to mock any sort of service for behavior testing both internal and external").
   Build ahead on a mock: dependencies first is the default. When a piece's behavior test can reach it only through what a later task builds (a component nothing in the running program calls until that task's route or screen is in), flip the two: the task that builds the way in goes first and mocks the piece, its own behavior tests running through the real program; the piece's task follows, puts the real piece in, removes the mock and its setting, and waits on it; every behavior test stays as planned. Write it in `Builds:` and `Components:` as `## Out` says. Never plan a mock when a plain order works (the owner, December 12th, 2026: "we should always be designing milestones, stories, tasks in such a way that this is a well known common pattern. I don't want you to design so that we are doing this all the time or using it when we don't need to though").
   Content the app ships that depends on the owner's taste (topics and feeds, say) is never invented in a task: a task that ships it builds from a list the owner approved first, and its `Builds:` names that list; when there is none, ask a question (step 7) whose `Pick:` is a sourced proposal for the list, and the task waits on its answer (the owner, December 11th, 2026, "Q1 - yes" to: "add to plan-tasks that content the app ships and that depends on the owner's taste, such as topics and feeds, is never invented in a task but comes from a list the owner approved first, a question with a sourced proposal when there is none").
   5a. Last, the e2e task(s), waiting on every scenario task: for each flow, as many focused journeys as it needs, each a few scenarios in the order a person does them, no scenario the point of two. List in `## Failures` every failure the requirements, the stories, the tech design's arrows (each `Fails:`) and the APIs' failure codes name; for each, a recovery journey; where a failure has no way on, a question for the owner (step 7) and `no way on` in `## Failures`. Chaos tests only for a failure a requirement or an accepted proposal names. Its `Lines:` the source lines it changes, most often `about 0`; its tests are never sized.
6. Write each thing picked that nobody stated under `## Defaults taken`, with its reason (a tool the tech design doesn't name for a kind of test); never put one to the owner.
7. Questions: only a choice that is hard to undo and that the plan, the stories, the tech design and the code don't settle, and each comment or note that asks; merge those about one choice. Settle each with `skillz:settle-question`, in its own subagent (sonnet, low effort), given only the question, what it blocks, "the tasks of milestone <N> of <app>", `stands.md`, `system.md` and the milestone's stories. Write in one that comes back `settled` or `default` (a default under `## Defaults taken`). The rest are `### Q<n>` in `data/decisions.md` (`# Decisions: <app>`, `## Proposals`, `## Questions`): `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`. With none, write no `decisions.md`. Revising: keep every earlier question with its id and status; new ones take the next ids.
8. Write `data/tasks.md` in `## Out`'s form.
9. Run `python3 scripts/finish.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/`, adding `--app-colour <#hex>` only when the caller gives the app's brand colour (never one you take from the design or choose): it builds `data/tasks.html` (and `data/decide.html` when there is a `decisions.md`), runs `check-tasks.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `form:` put `tasks.md` in `## Out`'s form;
    - `plan:`, `stories:`, `system:` the inputs' own: return the `Missing:` lines step 1 gives;
    - `tasks:` T1 the foundation and no other, numbered in order, a split's parts `part 1 of <m>` to `part <m> of <m>`, scenarios grouped only as neighbours of one story, in its order, never a split scenario's part;
    - `scenarios:` put each scenario in exactly one task, the heading naming the scenarios its tests prove;
    - `tests:` give each task and each part of a split a behavior test of its own in the new form (``- `<what it proves>` in `<path>.feature`: <NN>-<n>``), named in plain words, never by an id, a part or `foundation`, one feature file a task, no file named by two tasks, each test file named for what it holds and never for a story, scenario, task or milestone id, never a test named twice, no e2e or chaos test in a `.feature` file;
    - `failures:` put each failure the tech design's arrows name in `## Failures`;
    - `e2e:` end the milestone with an e2e task, give each flow its journeys, none sharing a point, each failure a recovery journey or a question, chaos only for a listed failure;
    - `lines:` split a task over 400 source lines into parts by its components, or ask (step 7), never sizing its tests down; a task past 400 stays whole only with the owner's own words in a `Limit:` line (never one you write without them), its form `Limit: <n> lines (<where>, <date>, owner) "<their words>"`, <n> above 400 and at least the estimate;
    - `waits:` wait only on tasks before it, T1 among them, a part on the part before it, an e2e task on every scenario task;
    - `mocks:` give each `mocks … until T<k>` its T<k>: a later scenario task naming the component in `Components:`, its `Builds:` ending `removes the mock of … from T<j>`, waiting on T<j>; name the component in the mocking task's `Components:` too; or drop the mock and plan dependencies first;
    - `components:` name each component as the tech design does, in its service;
    - `term:` take out the `## Ruled out` word;
    - `decisions:` move a proposal out of `decisions.md`.
    It is the last thing run: after any change to `tasks.md` or `decisions.md`, run it again, every time.
10. Only when `python3 scripts/check-tasks.py --approved <folder>` prints `Approved: yes` (the owner's approval, recorded in step 1 or standing) and the caller gave the app's GitHub repository: run `python3 scripts/publish-issues.py <folder> <plan folder> <N> <stories folder> <owner>/<name>`. It makes or updates the Milestone, the labels, an issue per task and the Project, and writes `data/issues.md`. Run it again after any re-cut of an approved milestone (a new approval first). On a `FAIL`: `approved:` ask the owner to approve the tasks as they stand; `form:`, `plan:` run finish.py again and fix its FAILs; `github:` return the line (the token needs the repo and project scopes). Never run it before the approval.
11. Return what `## Out` says, not the tasks: its fixed lines copied from finish.py's last run as printed, and, when step 10 ran, publish-issues.py's, never written by hand. The owner sees the `Project:` link.
