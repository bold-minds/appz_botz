---
name: write-stories
description: Write a milestone's stories, once per milestone after its plan is approved and the requirements are ready - one story per action someone takes in the milestone's flows, each scenario one moment of behaviour (a concrete situation, an action, a result anyone can check) built only from the milestone's requirements and the screens they are built in and naming the ids it shows, a requirement no action someone takes can show listed apart - with only what is unclear, and each way a story could fail that no requirement covers, put to the owner on a decision page (the stories themselves are not); revise them from the page's calls and notes and the owner's comments. Use whenever a milestone's stories, user stories, scenarios or acceptance criteria are written or revised.
---

# Write stories

## In
- `<plan folder>/data/milestones.md`, from `plan-milestones`, approved: `<plan folder>/data/approved.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and the approval stands for the plan as it is now, as `plan-milestones`' `check-milestones.py --approved <plan folder>` prints `Approved: yes`. Each milestone is `## Milestone <N>: <name>` with its `Requirements: A<n>, …` line and its `Flows:`.
- The milestone to write: its number.
- `<requirements folder>/data/requirements.md`, from `write-requirements`, ready (`Ready: yes`): nothing in `<requirements folder>/data/decisions.md` has `Status: open`. Each requirement `**A<n>. <sentence>.**` with its `Said:` and `From: screens/<stem>.html (<n>. <row name>)` lines.
- `<design folder>/said.md` and its approved round, `<design folder>/round-<k>/`, from `design-app`:
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, `Phone: screens/<stem>.html`);
  - `screens/`: the files the rows point to;
  - `stands.md`: what stands: `## Wants`, `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them).
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, written word for word in every `Decided:` and `(accepted P<n>, <date>)` (`December 7th, 2026`), and at least one of, in the folder:
  - `calls.md`: the decision page's saved `lines` (`P1: accept` · `P2: change: <sentence>` · `P3: reject` · `Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `P1: <note>`, one per line;
  - `comments.md`: the owner's comments on the stories, `### <NN>` (a story) or `### <NN>-<n>` (a scenario) then the words as given.

## Out
Written in `<folder>/`:
- One file per story, `<NN>-<action>.md`: two digits, then the action in lower-case words joined by `-`, numbered on from the highest number already in the folder; a revised story keeps its name. In this form and no other:
  ```
  # <the action, in the words people used>

  Shows: <the happy path, one line>
  Design: screens/<stem>.html (<n>. <row name>)

  ## Journey
  Given … When … Then …

  ## Scenarios
  1. Given … When … Then … (A<n>, A<n>)
  2. Given … When … Then … (accepted P<n>, <date>)

  ## Changelog
  - <date>: <what changed>
  ```
  `Design:` is the board row where the action is taken: its `Phone:` file, number and name. The Journey is the happy path. Journey and scenarios say behaviour only: what people do and what they get.

  A scenario is one moment of behaviour:
  - `Given` a concrete situation: named things, numbers, quoted text, as the design's screens show them;
  - `When` an action someone or something takes: never looking, reading or seeing alone;
  - `Then` what they can see or what the app does, in words a test could check; never a goal.

  A scenario shows only what this milestone builds: the controls, screens and behaviour its plan lines (`After it`, `Flows`, `Parts`) and its requirements, as this milestone carries them, name. A thing a later milestone adds (named in a later milestone's lines) never appears in this milestone's scenarios, even when a requirement's sentence mentions it; a requirement this milestone carries in part is shown only in that part.

  A scenario may show several requirements and a requirement may be shown by several scenarios. Each scenario ends with the ids of the milestone's requirements it shows, or, when it comes from a proposal the owner accepted, `(accepted P<n>, <its Decided date>)`. Each scenario sits in the story whose action it exercises, and two scenarios never test the same moment. Where something sits on the screen, how text wraps or looks, is the design's: it is shown inside the Then of a scenario where the screen is used, never as a scenario of its own. A scenario whose Then says only where things sit or how they look (its When just opening the screen) is no scenario: its words go into the Then of a behaviour scenario on that same screen, one where someone taps, types or changes something there, and its requirement ids go with them. Every requirement id of the milestone is named by at least one scenario or listed in `whole.md`. Scenario `<n>` of story `<NN>` is `<NN>-<n>`. The Changelog is empty until a revision; a revised story keeps its scenario numbers, a new scenario takes the next number in its story, and the story gets one Changelog line per change.
- `whole.md`, written when a requirement of the milestone is one no action someone takes can show (a goal, who it is for), in this form and no other:
  ```
  # <a title>

  ## Shown by the whole milestone
  - A<n>: <why no action shows it, in a line>
  ```
  A requirement an action can show is a scenario, never a line here, a constraint too: what is kept (data still there after closing and reopening the app) and what is not done (nothing sent elsewhere when you act) are seen through an action. A requirement that is listed needs no scenario. With none to list, there is no `whole.md`.
- `decisions.md`, in the form `decisions.py check` passes, written even when it holds nothing (`# Decisions: <app>`, `## Proposals`, `## Questions`): each behaviour a person would obviously hit doing a story's action that no requirement covers (a failure, doing the action twice, an empty case), as a `### P<n>` proposal; each question the requirements and screens don't settle, as a `### Q<n>` with a pick. Nothing else: the stories themselves are not put to the owner.
- `stories.html`: the page the owner reads and comments on, built by `scripts/stories_page.py` from the stories, the requirements and the board: a header (app, milestone, counts), one card per story (its title, `Shows:`, the Journey and each scenario as Given / When / Then with its id and its requirement chips, and the screen it is built in), the `whole.md` list with each reason, then a Requirement → scenarios table. Comments come back as `comments.md`.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`; published with the `db` capability, it saves the calls and notes to its store.
- When revising: `changes.md`, one line per call, note and comment, `- "<the call's line, the note or the comment's words, as given>": <what changed>`.

Returned when an input is missing, the plan isn't approved, or the requirements aren't ready: nothing written, and one line each, each path written exactly as the caller gave it:
- `Missing: <the input as ## In names it>: <what it must contain>`;
- the plan not approved: `Missing: <plan folder>/data/approved.md: a line - (<where>, <date>, owner) "Approved: all"; the owner approves the plan first`; approved, but not for the plan as it is now: `Missing: <plan folder>/data/approved.md: Approved: yes from check-milestones.py --approved; it prints <its line>; the owner approves the plan again`;
- the requirements not ready: `Missing: <requirements folder>/data/requirements.md: Ready: yes from write-requirements; open in its decisions.md: <P<n>, Q<n>, …>`.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/`; `Publish: stories.html; decide.html with the db capability` when `decisions.md` holds anything open, else `Publish: stories.html; nothing to decide`; each story of the milestone, `<NN>: <title> — <n> scenarios`; each open proposal and question, `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`; `trace.py scenarios: <its last line>`; `check-story.py: <its last line>`; `Ready: yes` only when every check passes and nothing is open, else `Ready: no`.

## Think
- What single action does someone take here, and what do people call it?
- Which requirement of this milestone, and which screen row it is built in, gives this scenario?
- Is this a number, limit or behaviour that no requirement or screen gives? Then it is a proposal or a question, not a scenario.
- What does someone or something do in this When? If the answer is "look" or "read", there is no moment yet.
- What can they see, or what does the app do, in this Then? Could a test check it? If it restates a goal (who it is for, what it rebuilds, where it keeps things), it is no Then.
- Does this scenario name a control, screen or behaviour that only a later milestone's plan lines name, taken from a requirement's words? Then leave it out: this milestone shows only what it builds, and a requirement it carries in part is shown only in that part.
- What is the concrete situation in this Given: which named things, which numbers, as the design's screens show them?
- Is this where something sits, or how text wraps or looks? Then the design settles it: put it in the Then of the scenario where that screen is used.
- Is this scenario's Then only placement or appearance, with a When that just opens the screen? Then it is no scenario: fold its words and ids into a behaviour scenario on that screen.
- Is this the same moment as a scenario already written, only worded again or split in two (a result and then its effect)? Then it is one scenario.
- Does this scenario sit in the story whose action it exercises?
- What would a person obviously hit doing this story's action that no requirement covers: it failing, doing it twice, nothing there to act on? Each is a proposal.
- Does any word here name something `## Ruled out` names, or rest on words `## Replaced` lists?
- Is this answer, note or comment a choice, or a question back?
- Does this requirement have an action? Then a scenario shows it. If no action can show it, it goes in `whole.md` with the reason.
- Is this requirement a constraint (kept, stored, never sent)? Could someone do something and then see it hold: close and reopen and find it still there, act and find nothing went elsewhere? Then it is a scenario, not a `whole.md` line. `whole.md` is for a goal or who it is for.
- Does each of the milestone's requirement ids sit in a scenario or in `whole.md`?

## Act
`scripts/` is this SKILL.md's folder's; `decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`; `check-milestones.py` is `<this SKILL.md's folder>/../plan-milestones/scripts/check-milestones.py`.

1. Check each input against `## In`; if one is missing, write nothing and return its `Missing:` line, naming `plan-milestones`, `write-requirements` or `design-app` as its maker. The plan is approved only when `python3 check-milestones.py --approved <plan folder>` prints `Approved: yes`; else return the not-approved line that fits: no approval line, or the line it prints. The requirements are ready only when their `decisions.md` has no `Status: open`; else return the not-ready line naming each open id. The milestone's number must be a `## Milestone <N>:` of `milestones.md`. Write nothing while any of these holds, and return every line that applies. They hold when revising too.
2. Read the milestone: its `Requirements:` ids and its `Flows:`; each of those requirements' sentence and `From:` rows; those rows' `Shows:` and screens; `stands.md`.
3. Revising, calls: run `python3 decisions.py apply <folder>/decisions.md <folder>/calls.md "<date>"`. Then:
   - Each accepted or changed proposal: a scenario in the story it fails, saying what the proposal says (as changed), ending `(accepted P<n>, <its Decided date>)`. A rejected one changes nothing.
   - Each answered question: write what it settles into the stories it blocks.
   - An answer that is a question back (asking for options): set `Status:` back to `open`, delete `Decided:`, and rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer.
4. Revising, notes and comments: a note is the owner's words on that card; where it asks for what its call doesn't do, treat it as a comment on the stories the card names. A `### <NN>` comment changes that story as its words say; a `### <NN>-<n>` comment changes that scenario. One that asks rather than says changes nothing and is settled as a question (step 7). Keep every story's file name and every scenario's number; a new scenario takes the next number in its story, and a removed one's number is never used again. Give each story that changed one Changelog line per change, `- <date>: <what changed>`; a story nothing changed gets none. Write `changes.md`: one line per call, note and comment, in `## Out`'s form.
5. Stories: one per action someone takes in the milestone's flows, titled with the action in the words people used. `Shows:` is the happy path in one line; `Design:` the board row where the action is taken, by its `Phone:` file, number and name; `## Journey` the happy path in Given/When/Then.
6. Scenarios: each one moment of behaviour, in `## Out`'s Given/When/Then, each ending with the ids of the milestone's requirements it shows.
   - Take each requirement of the milestone: if someone or something can do something that shows it, write the scenario. Take the Given's names and numbers, and the Then's words, from the screen row it is built in and the requirement: the real name, title or figure the screen shows, not "a thing" or "some items". A screen has the data in it; use it.
   - A requirement may share a scenario with others when one moment shows them all; a requirement shown in more than one place has a scenario in each story where its action is taken.
   - A requirement about where something sits, how text wraps or how it looks is not a scenario. Put it in the Then of the scenario where that screen is used, as what shows on it. Never write a scenario whose When only opens the screen and whose Then only says where things sit: add those words to the Then of a scenario on that screen where something is tapped, typed or changed.
   - A requirement that is a goal (what it rebuilds) or says who it is for, with no action someone takes that could show it: a line in `whole.md`, its id and why. If an action could show it, it is a scenario, not a line: a constraint on what is kept or sent is shown by acting, then closing and reopening or checking what happened.
   - Check each scenario against the next: the same Given and When, or a result and then its effect, is one moment: merge them, the Then holding both.
   - Show only what this milestone builds: read its plan lines (`After it`, `Flows`, `Parts`) and the later milestones' lines; a control, screen or behaviour only a later milestone's lines name stays out of every scenario, even where a requirement or a screen mentions it, and a requirement carried in part is shown in that part only.
   - Write only what a requirement of the milestone, or a screen row it is built in, gives: its behaviours, words, numbers and limits. No default, no ` *`, no `Defaults taken`. Never use a `## Ruled out` term or quote words `## Replaced` lists, not even to say they are left out. Name every id of the milestone in a scenario or in `whole.md`.
7. Put to the owner only what is unclear or in question:
   - Each behaviour a person would obviously hit doing the story's action that no requirement covers (it failing, doing it twice, nothing there to act on): a `### P<n>` in `decisions.md`, `Proposal:` the scenario as one plain sentence, `Why:` one line, `Pick: accept` or `reject`, `Status: open`. It becomes a scenario only once the owner accepts it (step 3).
   - Questions: each choice a story can't be written without that the requirements and screens don't settle, and each comment or note that asks; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "stories for milestone <N> of <app>", `stands.md`, `board.md` and `requirements.md`. Write in a choice that comes back `settled`. One that comes back `default` becomes a `### P<n>`, its answer as the sentence, `Pick: accept`. The rest are `### Q<n>`: `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`.
   - Revising: keep every earlier P and Q with its id and status; new ones take the next ids.
8. Write each story in `## Out`'s form, named `<NN>-<action>.md`, and `whole.md` when step 6 listed anything.
9. Run `python3 scripts/finish.py <folder> <plan folder> <N> <requirements folder> <design folder>/round-<k>/`: it runs `check-milestones.py --approved`, `check-story.py`, `trace.py scenarios` and `decisions.py check`, builds `decide.html` and `stories.html`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
   - `check-milestones.py --approved`: the plan's, not this skill's: return the not-approved line, as step 1 says.
   - `check-story.py`: put the story in `## Out`'s form; trace a scenario only with the milestone's ids, or with a proposal the owner accepted and its `Decided:` date; point `Design:` at a board row by its `Phone:` file, number and name; take out a number no requirement or screen gives, a thing only a later milestone's plan lines name, a `## Ruled out` term, a quote resting on `## Replaced` words, a ` *` or `Defaults taken`; give a When an action in place of a look; give a Given a number, a quoted text or a name from the design; fold a Then that is only where things sit or how they look into a behaviour scenario on that screen; merge two scenarios with one Given and When; put `whole.md` in its form (an id and a reason on every line, ids of this milestone's requirements).
   - `trace.py scenarios`: name each id in the scenario that shows it, write the scenario it needs, or list it in `whole.md` when no action can show it.
   - `decisions.py check`: put `decisions.md` in its form.
   It is the last thing run: after any change to a story or `decisions.md`, run it again, every time.
10. Return what `## Out` says, not the stories: its fixed lines copied from finish.py's last run as printed, never written by hand.
