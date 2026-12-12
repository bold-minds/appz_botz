---
name: plan-milestones
description: Cut an app's requirements into milestones, once per app after its design is approved, its requirements' decision page has nothing open and its tech design is ready - each milestone leaving the app whole and usable, doing more than before, and naming the tech design's own components and arrows it builds - built only from what still stands of what people said, the requirements and the tech design, with no fixed checklist; written as a milestones file and a plan page the owner reviews and comments on, with only the questions nothing settles put on a decision page; revise it from the page's calls and notes, the owner's comments, or a new or changed tech design. Use whenever an app's build is cut and ordered, or that plan revised, whether the ask says milestones, phases, releases or a build order.
---

# Plan milestones

## In
- `<requirements folder>/data/requirements.md` and `<requirements folder>/data/decisions.md`, from `write-requirements`: each requirement `**A<n>. <sentence>.**` with its `Said:` and `From: screens/<stem>.html (<n>. <row name>)` lines, then `## Not requirements yet`; `decisions.md` with no `Status: open`.
- `<design folder>/said.md` and `<design folder>/round-<N>/`, the highest round, from `design-app`, approved: `said.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and after it only decision-page calls whose revisions changed nothing drawn, as `design-app`'s `check-design.py --approved` judges. In the round:
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, `Phone: screens/<stem>.html`);
  - `stands.md`: what stands, in its form: `## Wants` (each want with its quote and where, as `said.md` gives it), `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them).
- `<system folder>/data/system.md` and `<system folder>/data/decisions.md`, from `design-system`, ready: `## Level 1: services and infrastructure` (its boxes, and its arrows numbered `(<n>)`), one `## Level 2: <service>` per service (its components, each with the rules it owns ending with their ids, and its arrows lettered `(<letter>)`), and `## How it runs`; ready when `check-system.py` prints `FAILS: 0` on it and its `decisions.md` has no `Status: open`, as `design-system`'s `finish.py` prints `Ready: yes`.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, written word for word in every `Decided:` (`December 7th, 2026`), and at least one of:
  - `calls.md`: the decision page's saved `lines` (`Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `Q1: <note>`, one per line;
  - `comments.md`: the owner's comments on the plan page, `### M<n>` or `### <component>` then the words as given;
  - the tech design written or changed since the plan was, when the caller says so;
  - `Approved: all`, with where the owner said it, when the owner approves the plan as it stands.

## Out
Written in `<folder>/data/`:
- `milestones.md`, in this form and no other:
  ```
  # Milestones: <app>

  ## Milestone 1: <name in people's words>
  After it, <who> can: <what they can do now, in the screens' words>
  Requirements: A1, A2, …
  Flows:
  - `<flow-name>`: <one sentence>
  Parts:
  - adds `<component>` in `<service>`: <what>
  Arrows:
  - adds (<n>) `<Level 1 box>` -> `<Level 1 box>`: <what crosses it>
  - adds (<letter>) `<component>` -> `<component>`: <what crosses it>
  Frame:
  - <how people get, open, close or update the app>: <how, in the terms what stands gives> (A<n>, A<n>)

  ## Milestone 2: <name>
  (the same lines, `changes` beside `adds`, and no Frame block)

  ## Not in any milestone yet
  - A<n>: Said: "<quote>" (<where>)
  - A<n>: Said: "<quote>" (<where>); settled by the tech design's Q<n> (<its answer>)
  - `<component>` in `<service>`: <why it waits>
  - (<n or letter>) `<from>` -> `<to>`: <why it waits>

  ## Defaults taken
  - <what was picked>: <why>
  ```
  Every requirement id sits in exactly one milestone's `Requirements:` or under `Not in any milestone yet`; every board row with a `Phone:` line is reached by a requirement placed in a milestone; each milestone leaves the app installable, startable and usable; flow names are unique. The whole app is the tech design's: no `## The whole app` section. A part is a component, named as its `## Level 2: <service>` names it, in that service; an arrow is the tech design's, by its Level 1 number or its Level 2 letter, with that arrow's own ends. Every component and every arrow of the tech design is added by exactly one milestone, or waits under `Not in any milestone yet`; `changes` only after `adds`; a component comes no later than the first milestone placing a requirement it owns. A milestone's `Arrows:` may be left out; Milestone 1 has a `Frame:` of at least one line, no other milestone has one. No fixed list: a Frame line exists only for a way people get, open, close or update the app that a requirement needs, and ends with the ids it serves, each placed in a milestone. No `## Cross-cutting` section: what a requirement needs sits in the milestone that places it. Nothing in the file uses a `## Ruled out` term, and no quote in it rests on a line `stands.md` doesn't list under `## Wants` or holds words `## Replaced` lists.
- `plan.html`: the plan for the owner to review, built from `milestones.md` by `scripts/plan_page.py`; self-contained, no network.
- `decisions.md`: only the questions `skillz:settle-question` can't settle (`### Q<n>`, no proposals), in the form `decisions.py check` passes; written even when it holds none.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`.
- When revising: `changes.md`, one line per call, note and comment, `- "<the comment's or note's words, or the call's line, as given>": <what changed>`; for a new or changed tech design, one line per milestone it changed, `- tech design, M<n>: <what changed>`, one per section an answered tech-design question changed, `- settled by the tech design's Q<n> (<its answer>), <M<n>|Not in any milestone yet|Defaults taken>: <what changed>`, and one per question it raised, `- tech design, Q<n>: <what it would move, and why>`; then `- forced by <change>: <what changed>` for each change they force elsewhere. `settled by` lines from earlier revisions since the owner's `Approved: all` are kept. Nothing is logged in the design's `said.md`: this skill doesn't own it.
- When revising with `Approved: all`: `approved.md`, holding `- (<where>, <date>, owner) "Approved: all"`, and `approved-milestones.md`, `milestones.md` as it stands, byte for byte; nothing else changed. They are written only then. The approval carries over a revision that only names parts and arrows as the tech design does, or only applies its answered questions, each section that changed cited by a `settled by` line in `changes.md`; anything else needs the owner's approval again.

Returned when an input is missing, the design isn't approved, or the requirements or the tech design have anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it:
- `Missing: <the input as ## In names it>: <what it must contain>`; for what stands, `Missing: <design folder>/round-<N>/stands.md: <what it must contain>`; for the tech design, `Missing: <system folder>/data/system.md: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <requirements folder>/data/decisions.md: nothing open; open: <P<n>, Q<n>, …>`, and for the tech design `Missing: <system folder>/data/decisions.md: nothing open; open: <Q<n>, …>`;
- the tech design failing its check: `Missing: <system folder>/data/system.md: check-system.py passing; it prints <its last line>`.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/data/`; `Publish: plan.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: plan.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each milestone `M<n>: <name> — <flow-name>, <flow-name>, …`; the last line of each check, `trace.py milestones: <its last line>`, `decisions.py check: <its last line>`, `check-milestones.py: <its last line>`; when `approved.md` is there, `Approved: yes: …` or `Approved: no: …`, whether the owner's approval stands for the plan as it is now; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

## Think
- Is this quote a `## Wants` line of `stands.md`, with none of the words its `## Replaced` lists?
- Does any word here name something `## Ruled out` names?
- Which of the tech design's components does this milestone need, and which arrows carry what it does? Is each named exactly as the tech design names it?
- Which component owns the rule this requirement is, and has it come by the milestone that places the requirement?
- After this milestone, what can people do that they couldn't before, and can the app be installed, started and used with only the milestones up to it?
- What must already be there for this milestone to work?
- Does something in this milestone's running app call each part it adds, by its end?
- Did people say this comes later, or is only a thought?
- Which requirement needs this Frame line, or is it here from habit? Does it say what the tech design's `## How it runs` says?
- Does the tech design build this requirement where the plan puts it, or does it say "not at this time"?
- Did the owner already answer this on the tech design? Then it is settled, not asked again.
- Did an order or a cut come from no one? Then it is a default, not a question.
- Is this answer, note or comment a choice, or a question back?

## Act
`scripts/` is this SKILL.md's folder's; `check-design.py` is `<this SKILL.md's folder>/../design-app/scripts/check-design.py`; `check-system.py` is `<this SKILL.md's folder>/../design-system/scripts/check-system.py`.

1. Check each input against `## In`, `stands.md` and the tech design included; if one is missing, write nothing and return its `Missing:` line, naming `write-requirements`, `design-app` or `design-system` as its maker. Take the highest `round-<N>/`. It is approved only when `python3 check-design.py --approved <design folder>/round-<N>/` prints `Approved: yes`; else return the not-approved line. If the requirements' `decisions.md` has any `Status: open`, return the open line naming each. The tech design is ready only when `python3 check-system.py <system folder> <design folder>/round-<N>/ <requirements folder>` prints `FAILS: 0` and its `decisions.md` has no `Status: open`; else return its open line or its check line. Write nothing while any of these holds, and return every line that applies. They hold when revising too. Revising with `Approved: all`: write `data/approved.md` holding `- (<where>, <date>, owner) "Approved: all"` and copy `data/milestones.md` to `data/approved-milestones.md` byte for byte, change nothing else, and go to step 11.
2. Build only from `stands.md`'s `## Wants`, the requirements and the tech design. Never quote a `## Ruled out` or `## Replaced` line, or the words `## Replaced` lists; never use a `## Ruled out` `Terms:` word anywhere in the file, not even to say it is left out.
3. Revising, calls: run `python3 <this SKILL.md's folder>/../write-requirements/scripts/decisions.py apply data/decisions.md calls.md "<date>"`. Write each answer into the plan where its question blocked. An answer that is a question back (asking for options): set `Status:` back to `open`, delete `Decided:`, and rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer.
4. Revising, notes and comments: a note is the owner's words on that card; where it asks for what its call doesn't do, treat it as a comment. A `### M<n>` comment changes that milestone as its words say; a `### <component>` comment changes that component wherever it is. One that asks rather than says changes nothing and is settled as a question (step 9). Keep every milestone's number, name, requirement ids, flows and parts that no call, note or comment touches: later steps point to them. Write `data/changes.md`: one line per call, note and comment in `## Out`'s form, then a `- forced by` line for each change it forced elsewhere. Log nothing in the design's `said.md`.
5. Revising for a new or changed tech design: name each milestone's parts and arrows as steps 6 and 7 say, and keep every milestone's number, name, `After it`, requirement ids, flows, Frame and order, and every default, as they were. Where the tech design can't build a requirement in the milestone that holds it (it says "not at this time", or a Frame line or flow says what its `## How it runs` rules out):
   - when one of the tech design's answered questions settles it (its `decisions.md`, `Status: answered:`), apply it as settled: move the requirement or reword the line as that answer says, and nothing more. A requirement it moves out waits as `- A<n>: Said: "<quote>" (<where>); settled by the tech design's Q<n> (<its answer>)`. A plan question that asked it becomes `Status: answered: settled by the tech design's Q<n> (<its answer>)`, with `Decided:` the date; none is put to the owner. Write one `changes.md` line per section it changed, `- settled by the tech design's Q<n> (<its answer>), <M<n>|Not in any milestone yet|Defaults taken>: <what changed>`, the answer word for word as its `Status:` gives it;
   - otherwise, don't move it or reword the line: put it to the owner as a question (step 9) whose pick says exactly what moves and what each line it touches would say, and whose `Why:` names the tech design's line that forces it.
   Write one `changes.md` line per milestone changed and per question raised, in `## Out`'s form.
6. Parts: the tech design's components, each named as its `## Level 2: <service>` names it and written `` `<component>` in `<service>` ``; a screen belongs to the component that serves it, never a part of its own. Each milestone `adds` the components it first needs and `changes` those it adds to. A component comes in the first milestone that places a requirement one of its rules names, or earlier when a later one needs it to work. One no placed requirement and no milestone needs waits under `Not in any milestone yet`, with why. A part comes in a milestone whose running app calls it by the milestone's end, never one where nothing reaches it. Which part of a milestone is built first is `plan-tasks`' (a part reached only through another part's route or screen is built ahead on a mock, the owner, December 12th, 2026): never move a part to a milestone of its own only so it can be tested first, and no milestone ends on a mock.
7. Arrows: the tech design's, each by its Level 1 number between its Level 1 boxes, or by its Level 2 letter between its components, with that arrow's own ends; say what crosses it in this milestone. Each is added by the first milestone that needs it, and changed by those that send more across it. One no milestone needs waits under `Not in any milestone yet`, with why.
8. Cut the requirements into milestones. Each leaves the app installable, startable and usable, and people can do more than after the one before. Put first what everything else is made or reached through, and a component after the components it needs. Where nothing forces the order or the cut, pick one and write it under `## Defaults taken` with its reason; never put it to the owner. Place each requirement id once: in the milestone that makes it true for every part it names, or, when what people said calls it later or only a thought, or the tech design builds it later, under `## Not in any milestone yet` as `- A<n>: Said: "<quote>" (<where>)`, quoting one of its own `Said:` lines. Every board row with a `Phone:` line is reached by a requirement placed in a milestone. A rule that holds everywhere sits where it first applies. Milestone 1's `Frame:` holds one line for each way people get, open, close or update the app that a requirement needs, as the tech design's `## How it runs` says it, ending with the ids of the requirements it serves, `(A<n>, A<n>)`; none for a step no requirement needs. Nothing else gets a list of its own: first run, settings, saved data or error states sit in the milestone that places the requirement asking for them.
9. Questions: list each choice the plan can't be written without, other than order and cut, each move the tech design forces on an earlier plan (step 5), and each comment or note that asks; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "milestones for <app>", `stands.md`, `board.md`, `requirements.md` and `system.md`. Write in a choice that comes back `settled`; one that comes back `default` is written in and listed under `## Defaults taken`; a move the tech design forces on a plan the owner approved goes to the owner, unless one of its answered questions settles it (step 5). The rest are `### Q<n>` in `data/decisions.md`: `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`. Revising: keep every earlier question with its id and status; new ones take the next ids. Write `data/decisions.md` even when it holds none: `# Decisions: <app>`, `## Proposals`, `## Questions`.
10. Write `data/milestones.md` in `## Out`'s form.
11. Run `python3 scripts/finish.py <folder> <round> <requirements folder> <system folder>`, adding `--app-colour <#hex>` when the caller gives the app's brand colour: it runs `trace.py milestones`, `decisions.py check`, builds `data/decide.html` and `data/plan.html`, runs `check-milestones.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `trace.py milestones`: place each id once, reach each board row with a placed requirement; add a part once, and change it only after.
    - `decisions.py check`: put `data/decisions.md` in its form.
    - `check-milestones.py`: put `milestones.md` in `## Out`'s form, with no `## The whole app` or `## Cross-cutting` section; name each part and arrow as the tech design does (`parts:`, `arrows:`); add each component and arrow in a milestone or list it under `Not in any milestone yet`, and bring a component no later than the first requirement it owns (`built:`); give a Frame line the placed ids it serves, or remove it when it serves none; rewrite or remove a quote that isn't on a `## Wants` line; take out a `## Ruled out` term; move a proposal out of `decisions.md`; apply a question the tech design's answered question settles, and cite each by its id and its answer word for word (`settled:`). A `system:` FAIL is the tech design's: return its `Missing:` line, as step 1 says.
    It is the last thing run: after any change to `data/milestones.md` or `data/decisions.md`, run it again, every time. When it prints `Approved: no`, the plan changed beyond its parts and arrows and the tech design's answered questions since the owner approved it: say so in the reply's fixed lines as printed; the owner approves it again.
12. Return what `## Out` says, not the milestones file: its fixed lines copied from finish.py's last run as printed, never written by hand.
