---
name: plan-tasks
description: Plan one milestone's build, once per milestone after its plan is approved, its stories are ready and the tech design is ready - every scenario of the milestone's stories mapped to the one test that proves it at the lowest level that can (part, one component at its own interface; attach, two real components across one arrow; flow, the app as people use it), named as it will be in the repo; then the tasks that build it, frame tasks first (a stand-in behind each new interface, the app installing and starting, the flow tests written red; each listing its parts with an estimate for each, its lines their sum, a big frame split into several frame tasks), then one task per component and one per arrow the milestone adds or changes, each about 300 lines at most with its tests, waiting only on the frame tasks and the parts it joins - built only from the plan, the stories and the tech design, with no fixed list; written as a tasks file, a hand-drawn task graph and a page the owner reads and comments on, with only a hard-to-undo choice nothing settles put to the owner; revise it from the owner's comments. Use whenever a milestone is cut into build tasks, or its scenarios are mapped to tests.
---

# Plan tasks

## In
- `<plan folder>/data/milestones.md`, from `plan-milestones`, approved: `plan-milestones`' `check-milestones.py --approved <plan folder>` prints `Approved: yes`. The milestone to plan: its number, a `## Milestone <N>:` with its `Flows:`, `Parts:` (``- adds|changes `<component>` in `<service>`: <what>``) and `Arrows:` (``- adds|changes (<n or letter>) `<from>` -> `<to>`: <what crosses>``).
- `<stories folder>/`, from `write-stories`, ready: its `finish.py` prints `Ready: yes` for the milestone (its stories pass `check-story.py` and `trace.py scenarios`, and nothing in its `decisions.md` is open). Scenario `<n>` of story `<NN>` is `<NN>-<n>`; each ends with the requirement ids it shows.
- `<system folder>/data/system.md` and its `api-<service>.md` files, from `design-system` and `design-api`, ready: its `finish.py` prints `Ready: yes`. Each `## Level 2: <service>` names its components (each with its job, `Owns:` rules ending with their ids, and `Interface:`) and its lettered arrows; each arrow says what crosses it and `Fails:`; a numbered arrow's ends inside a service are its `- (<n>) ...` line there; `## How it's tested` says how part, attach and flow tests run; `## How it runs` how the app installs and starts.
- `<requirements folder>/` and `<design folder>/round-<k>/`, the approved round: the checks read them, and `stands.md`'s `## Ruled out` terms.
- The app's code, when there is any.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, and what came back: `comments.md`, the owner's comments on the tasks page, `### T<n>` (a task) or `### <NN>-<n>` (a scenario's test) then the words as given; when `data/decisions.md` has questions, `calls.md` (`Q1: pick` · `Q2: answer: <text>`) and `notes.md` (`Q1: <note>`); or the owner's approval of the tasks: her words as given, with where and when she said them.

## Out
Written in `<folder>/data/`:
- `tasks.md`, in this form and no other:
  ```
  # Tasks: <app>, Milestone <N>: <the milestone's name>

  ## Scenario → test
  - `<NN>-<n>` part `<test>`: `<component>` in `<service>`
  - `<NN>-<n>` attach `<test>`: (<n or letter>) `<from>` -> `<to>`
  - `<NN>-<n>` flow `<test>`: `<flow-name>`

  ## Tests
  Part:
  - `<test>` in `<file>`: `<component>` in `<service>`; <NN>-<n>
  Attach:
  - `<test>` in `<file>`: (<n or letter>) `<from>` -> `<to>`; what crosses
  - `<test>` in `<file>`: (<n or letter>) `<from>` -> `<to>`; how it fails, <NN>-<n>
  Flow:
  - `<test>` in `<file>`: `<flow-name>`; <NN>-<n>

  ## Tasks

  ### T1: frame
  Builds: <what this frame task builds: a stand-in for each component the milestone adds, by its name in backticks, how the app installs and starts, the flow tests written red>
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
  Runs beside: T4, T5

  ### T<k>: attach (<n or letter>) `<from>` -> `<to>`
  (the same lines)

  ## Defaults taken
  - <what was picked>: <why>
  ```
  The map holds every scenario of the milestone's stories once: its level, its test's name as it will be in the repo, and where it runs. `## Tests` lists each test once under its level (a block only when it has a test): its file, where it runs, and what it is for: the scenarios it proves, and for an attach test `what crosses` (the arrow's main case) or `how it fails` (its `Fails:`). The tasks: the frame tasks first (T1, then more only when one would pass 300 lines), the flow tests among their `Tests:`, each frame task's `Parts:` what it builds with an estimate for each, and its `Lines:` their sum; then one part task per component and one attach task per arrow the milestone adds or changes, and no other, each writing the tests at its component or arrow, an attach task among them one `what crosses` and one `how it fails`. `Lines:` the changed lines, tests included, at most 300. `Waits on:` for a frame task only frame tasks before it, if any; every frame task for a part task; every frame task and the part tasks of the components at its ends for an attach task. `Runs beside:` every task it is ordered neither before nor after. `## Defaults taken` only when something was picked that nobody stated.
- `tasks.svg`: the task graph, drawn by hand as SVG, never Mermaid: each task a box with its id as `<text class="box">T<n></text>` and its name beside it; each wait an arrow from the task waited on to the one that waits, carrying `data-wait="T<a> T<b>"`, every wait not implied through another drawn.
- `tasks.html`: the page the owner reads and comments on, built by `scripts/tasks_page.py` from `tasks.md`, `tasks.svg` and the stories.
- `decisions.md` and `decide.html`: only when a choice that is hard to undo is left that nothing settles, a `### Q<n>` with a pick, in the form `decisions.py check` passes; otherwise neither is written.
- When revising: `changes.md`, one line per comment, call and note, `- "<the words, or the call's line, as given>": <what changed>`.
- When revising with the owner's approval: `approved.md`, holding `- (<where>, <date>, owner) "<her words, as given>"`, and `approved-tasks.md`, `tasks.md` as it stands, byte for byte; nothing else changed. `check-tasks.py --approved <folder>` says whether her approval stands for `tasks.md` as it is now.

Returned when an input is missing or isn't ready: nothing written, and the `Missing:` lines `check-tasks.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/data/`; `Publish: tasks.html; decide.html with the db capability` when a question is open, else `Publish: tasks.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each task `T<n>: <what it builds> — about <n> lines, <k> tests, waits on <…>`; `Scenarios: <n>: part <n>, attach <n>, flow <n>`; `check-tasks.py: <its last line>`; when `approved.md` is there, `Approved: yes: …` or `Approved: no: …`, whether the owner's approval stands for `tasks.md` as it is now; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

## Think
- Which component owns the rule this scenario rests on? Then can that component, alone at its own interface, prove all of it?
- Is this scenario what crosses one arrow, or how that arrow's failure crosses, as its `Fails:` says?
- Does this scenario need more of the app than one component or one arrow, or something only the running app as people use it shows? Then it is a flow test, in the flow it is part of.
- Does a lower level prove all of the scenario, or only part of it?
- Which tool does the tech design name for this level, and where does that package keep its tests at its exported surface?
- Does this test trace to a scenario or to its arrow's line, or is it here from habit?
- Did a requirement ask for chaos or performance, in words to quote? If not, there is none.
- Is each stand-in only what lets the app install and start?
- Is this estimate honest, tests included? Is it a sum of parts each estimated on its own, not one guess? Can the task fit about 300 lines, or is it split?
- Does this task wait on anything but the frame tasks and the parts it joins?
- Does any word here name something `## Ruled out` names?
- Is this choice hard to undo, and does nothing upstream settle it? Otherwise it is no question.
- Is this comment a change, or a question back?

## Act
`scripts/` is this SKILL.md's folder's; `decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`.

1. Check each input against `## In`: run `python3 scripts/check-tasks.py --inputs <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed. This holds when revising too. Revising with the owner's approval: write `data/approved.md` holding `- (<where>, <date>, owner) "<her words, as given>"` and copy `data/tasks.md` to `data/approved-tasks.md` byte for byte, change nothing else, and go to step 10.
2. Read the milestone's flows, parts and arrows; each of those components' job, rules and interface, and each of those arrows' crossing and `Fails:`, in `system.md` and its APIs; `## How it's tested`, `## How it runs` and `## Built with`; every scenario of the milestone's stories; `stands.md`'s `## Ruled out`; and the app's code when there is any. Build only from these. Never use a `## Ruled out` `Terms:` word anywhere you write, not even to say it is left out.
3. Revising: run `python3 decisions.py apply <folder>/data/decisions.md <folder>/calls.md "<date>"` when calls came back, and write each answer in where its question blocked. A `### <NN>-<n>` comment changes that scenario's test as its words say (its level, place, name or file); a `### T<n>` comment changes that task. A note is a comment on its card. One that asks rather than says changes nothing and is settled as a question (step 8). Keep every task's id, and every task, test and map line no comment or call touches, as it was; change what they force elsewhere. Write `data/changes.md`, one line per comment, call and note, in `## Out`'s form.
4. Map each scenario to one test, at the lowest level that proves all of it:
   - part, at one component: the scenario rests on a rule that component owns (its `Owns:` names the scenario's ids), or on what it alone does at its interface, and that component, a black box behind its interface, shows all of it;
   - attach, at one arrow: the scenario is what crosses that arrow, or how its failure crosses (what its `Fails:` says), between the two real components at its ends;
   - flow, at one of the milestone's flows: the scenario needs more of the app than one component or one arrow, or what only the app as people use it shows; at the flow whose sentence holds it.
   A scenario's words that another component only carries (a message a screen shows) don't lift it a level: the owner's test proves the rule, and a flow shows it arrives. A test proves two scenarios only when they are one check. Chaos or performance only as a flow test a requirement asks for, quoting its words in the test's name or line.
5. Name each test as it will be in the repo, with the tool `## How it's tested` names for its level and service, in the file where that package keeps its tests, testing only what the package offers others. Each arrow's attach tests: one for what crosses it (`what crosses`) and one for its failure (`how it fails`), each a scenario's test too when the map puts the scenario there. No other test: every test is for a scenario or its arrow.
6. Tasks: first the frame, then one part task per component in the milestone's `Parts:` order, writing its part tests and replacing its stand-in (changing it, for a component the milestone changes); then one attach task per arrow in its `Arrows:` order, writing its attach tests. Each `Builds:` in the tech design's words.
   - The frame is a stand-in behind each new interface, naming each component the milestone adds in backticks, the simplest answer its interface allows; the app wired to install and start as `## How it runs` says; every flow test written, red, with the setup they share. List its parts, each what it builds with its own estimate (one stand-in, or the stand-ins of one service; the install and start wiring; the flow tests' shared setup; each flow test), and make its `Lines:` their sum, never one guess for the whole.
   - Estimate every task's changed lines, tests included, honestly. A frame whose parts sum past 300 is split into several frame tasks, each a few of the parts, all before any part task; a part or attach task that can't fit about 300 lines is a question (step 8) whose pick splits the component in the tech design.
7. Waits: a frame task on the frame tasks before it that it needs (a flow test on the setup it uses), else on nothing; a part task on every frame task; an attach task on every frame task and the part task of each component at its ends that has one here (a numbered arrow's ends are the components its Level 2 lines carry it from and to). `Runs beside:` every task neither ordered before it nor after it. Write under `## Defaults taken` each thing picked that nobody stated, with its reason (a test level for a component `## How it's tested` doesn't name); never put one to the owner.
8. Questions: only a choice that is hard to undo and that the plan, the stories, the tech design and the code don't settle, and each comment or note that asks; merge those about one choice. Settle each with `skillz:settle-question`, in its own subagent (sonnet, low effort), given only the question, what it blocks, "the tasks of milestone <N> of <app>", `stands.md`, `system.md` and the milestone's stories. Write in one that comes back `settled` or `default` (a default under `## Defaults taken`). The rest are `### Q<n>` in `data/decisions.md` (`# Decisions: <app>`, `## Proposals`, `## Questions`): `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`. With none, write no `decisions.md`. Revising: keep every earlier question with its id and status; new ones take the next ids.
9. Write `data/tasks.md` in `## Out`'s form. Draw `data/tasks.svg` by hand: the frame tasks at the top, the part tasks below it, each attach task beside or below the parts it joins, each box with room around its words and its id as `<text class="box">T<n></text>`, each wait a clear line with an arrowhead carrying `data-wait="T<a> T<b>"`; a wait the frame's other waits imply needn't be drawn; nothing cut off.
10. Run `python3 scripts/finish.py <folder> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/`, adding `--app-colour <#hex>` when the caller gives the app's brand colour: it builds `data/tasks.html` (and `data/decide.html` when there is a `decisions.md`), runs `check-tasks.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `form:` put `tasks.md` in `## Out`'s form;
    - `plan:`, `stories:`, `system:` the inputs' own: return the `Missing:` lines step 1 gives;
    - `map:` map each scenario once, its line agreeing with the test's line in `## Tests`;
    - `level:` move the test to a level and place that fit, the milestone's own; give it what it is for;
    - `names:` name each component and arrow as the tech design does;
    - `tasks:` one task per component and arrow of the milestone, the frame tasks first, each with its parts, together naming each added component;
    - `tests:` give each test to the one task its level and place give it; add the arrow's missing `what crosses` or `how it fails` test;
    - `waits:`, `beside:` set them as step 7 says; the FAIL names the right ones;
    - `lines:` make a frame task's `Lines:` the sum of its parts; split a task over 300 (a frame into frame tasks), or ask (step 8);
    - `graph:` draw each task and each wait it names;
    - `term:` take out the `## Ruled out` word;
    - `decisions:` move a proposal out of `decisions.md`.
    It is the last thing run: after any change to `tasks.md`, `tasks.svg` or `decisions.md`, run it again, every time.
11. Return what `## Out` says, not the tasks: its fixed lines copied from finish.py's last run as printed, never written by hand.
