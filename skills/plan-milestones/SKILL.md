---
name: plan-milestones
description: Cut an app's requirements into milestones, once per app after its design is approved and its requirements' decision page has nothing open - each milestone leaving the app whole and usable, doing more than before, around one picture of the whole app - built only from what still stands of what people said and the requirements, with no fixed checklist; written as a milestones file and a plan page the owner reviews and comments on, with only the questions nothing settles put on a decision page; revise it from the page's calls and notes and the owner's comments. Use whenever an app's build is cut and ordered, or that plan revised, whether the ask says milestones, phases, releases or a build order.
---

# Plan milestones

## In
- `<requirements folder>/data/requirements.md` and `<requirements folder>/data/decisions.md`, from `write-requirements`: each requirement `**A<n>. <sentence>.**` with its `Said:` and `From: screens/<stem>.html (<n>. <row name>)` lines, then `## Not requirements yet`; `decisions.md` with no `Status: open`.
- `<design folder>/said.md` and `<design folder>/round-<N>/`, the highest round, from `design-app`, approved: `said.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and after it only decision-page calls whose revisions changed nothing drawn, as `design-app`'s `check-design.py --approved` judges. In the round:
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, `Phone: screens/<stem>.html`);
  - `stands.md`: what stands, in its form: `## Wants` (each want with its quote and where, as `said.md` gives it), `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them).
- Optional: `<system folder>/data/system.md`, from `design-system`, when the caller gives it: its `## Parts` and `## Arrows`, how the app is built.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, written word for word in every `Decided:` (`December 7th, 2026`), and at least one of:
  - `calls.md`: the decision page's saved `lines` (`Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `Q1: <note>`, one per line;
  - `comments.md`: the owner's comments on the plan page, `### M<n>` or `### <part>` then the words as given;
  - `Approved: all`, with where the owner said it, when the owner approves the plan as it stands.

## Out
Written in `<folder>/data/`:
- `milestones.md`, in this form and no other:
  ```
  # Milestones: <app>

  ## The whole app
  Parts:
  - `<part>`: <what it does>
  Arrows:
  - `<part>` -> `<part or outside edge>`: <what crosses it>
  Outside edges:
  - `<name>`: <what the app calls it for>

  ## Milestone 1: <name in people's words>
  After it, <who> can: <what they can do now, in the screens' words>
  Requirements: A1, A2, …
  Flows:
  - `<flow-name>`: <one sentence>
  Parts:
  - adds `<part>`: <what>
  Arrows:
  - adds `<part>` -> `<part>`: <what crosses it>
  Frame:
  - <how people get, open, close or update the app>: <how, in the terms what stands gives> (A<n>, A<n>)

  ## Milestone 2: <name>
  (the same lines, `changes` beside `adds`, and no Frame block)

  ## Not in any milestone yet
  - A<n>: Said: "<quote>" (<where>)

  ## Defaults taken
  - <what was picked>: <why>
  ```
  Every requirement id sits in exactly one milestone's `Requirements:` or under `Not in any milestone yet`; every board row with a `Phone:` line is reached by a requirement placed in a milestone; each milestone leaves the app installable, startable and usable; flow names are unique; part names are the whole app's. `## The whole app` has all three blocks, `Outside edges:` even with no line; a milestone's `Arrows:` may be left out; Milestone 1 has a `Frame:` of at least one line, no other milestone has one. No fixed list: a Frame line exists only for a way people get, open, close or update the app that a requirement needs, and ends with the ids it serves, each placed in a milestone. No `## Cross-cutting` section: what a requirement needs sits in the milestone that places it. Nothing in the file uses a `## Ruled out` term, and no quote in it rests on a line `stands.md` doesn't list under `## Wants` or holds words `## Replaced` lists.
- `plan.html`: the plan for the owner to review, built from `milestones.md` by `scripts/plan_page.py`; self-contained, no network.
- `decisions.md`: only the questions `skillz:settle-question` can't settle (`### Q<n>`, no proposals), in the form `decisions.py check` passes; written even when it holds none.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`.
- When revising: `changes.md`, one line per call, note and comment, `- "<the comment's or note's words, or the call's line, as given>": <what changed>`, then `- forced by <change>: <what changed>` for each change they force elsewhere. Nothing is logged in the design's `said.md`: this skill doesn't own it.
- When revising with `Approved: all`: `approved.md`, holding `- (<where>, <date>, owner) "Approved: all"`, and nothing else changed. It is written only then.

Returned when an input is missing, the design isn't approved, or the requirements have anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it:
- `Missing: <the input as ## In names it>: <what it must contain>`; for what stands, `Missing: <design folder>/round-<N>/stands.md: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <requirements folder>/data/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/data/`; `Publish: plan.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: plan.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each milestone `M<n>: <name> — <flow-name>, <flow-name>, …`; the last line of each check, `trace.py milestones: <its last line>`, `decisions.py check: <its last line>`, `check-milestones.py: <its last line>`; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

## Think
- Is this quote a `## Wants` line of `stands.md`, with none of the words its `## Replaced` lists?
- Does any word here name something `## Ruled out` names?
- What is the whole app at the end: its parts, the arrows between them and what crosses each, and what it calls but doesn't own?
- After this milestone, what can people do that they couldn't before, and can the app be installed, started and used with only the milestones up to it?
- What must already be there for this milestone to work?
- Did people say this comes later, or is only a thought?
- Which requirement needs this Frame line, or is it here from habit?
- Did an order or a cut come from no one? Then it is a default, not a question.
- Is this answer, note or comment a choice, or a question back?

## Act
`scripts/` is this SKILL.md's folder's; `check-design.py` is `<this SKILL.md's folder>/../design-app/scripts/check-design.py`.

1. Check each input against `## In`, `stands.md` included; if one is missing, write nothing and return its `Missing:` line, naming `write-requirements` or `design-app` as its maker. Take the highest `round-<N>/`. It is approved only when `python3 check-design.py --approved <design folder>/round-<N>/` prints `Approved: yes`; else return the not-approved line. If the requirements' `decisions.md` has any `Status: open`, return the open line naming each. Write nothing while any of these holds, and return every line that applies. Revising with `Approved: all`: write `data/approved.md` holding `- (<where>, <date>, owner) "Approved: all"`, change nothing else, and go to step 11.
2. Build only from `stands.md`'s `## Wants` and the requirements. Never quote a `## Ruled out` or `## Replaced` line, or the words `## Replaced` lists; never use a `## Ruled out` `Terms:` word anywhere in the file, not even to say it is left out.
3. Revising, calls: run `python3 <this SKILL.md's folder>/../write-requirements/scripts/decisions.py apply data/decisions.md calls.md "<date>"`. Write each answer into the plan where its question blocked. An answer that is a question back (asking for options): set `Status:` back to `open`, delete `Decided:`, and rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer.
4. Revising, notes and comments: a note is the owner's words on that card; where it asks for what its call doesn't do, treat it as a comment. A `### M<n>` comment changes that milestone as its words say; a `### <part>` comment changes that part wherever it is. One that asks rather than says changes nothing and is settled as a question (step 9). Keep every milestone's number, name, requirement ids, flows and parts that no call, note or comment touches: later steps point to them. Write `data/changes.md`: one line per call, note and comment in `## Out`'s form, then a `- forced by` line for each change it forced elsewhere. Log nothing in the design's `said.md`.
5. The whole app: take the parts and arrows `system.md` names, by their names, when it is given; without it, one part per job the requirements need, named in plain words. A screen belongs to the part that serves it, not a part of its own. Name each arrow between parts with what crosses it, and each outside edge: a thing the app calls but doesn't own.
6. Cut the requirements into milestones. Each leaves the app installable, startable and usable, and people can do more than after the one before. Put the part everything else is made or reached through first, and a part after the parts it needs. Where nothing forces the order or the cut, pick one and write it under `## Defaults taken` with its reason; never put it to the owner.
7. Place each requirement id once: in the milestone that makes it true for every part it names, or, when what people said calls it later or only a thought, under `## Not in any milestone yet` as `- A<n>: Said: "<quote>" (<where>)`, quoting one of its own `Said:` lines. Every board row with a `Phone:` line is reached by a requirement placed in a milestone. A rule that holds everywhere sits where it first applies.
8. Milestone 1's `Frame:` holds one line for each way people get, open, close or update the app that a requirement needs, in the terms what stands gives, ending with the ids of the requirements it serves, `(A<n>, A<n>)`; none for a step no requirement needs. Nothing else gets a list of its own: first run, settings, saved data or error states sit in the milestone that places the requirement asking for them.
9. Questions: list each choice the plan can't be written without, other than order and cut, and each comment or note that asks; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "milestones for <app>", `stands.md`, `board.md` and `requirements.md`. Write in a choice that comes back `settled`; one that comes back `default` is written in and listed under `## Defaults taken`. The rest are `### Q<n>` in `data/decisions.md`: `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`. Revising: keep every earlier question with its id and status; new ones take the next ids. Write `data/decisions.md` even when it holds none: `# Decisions: <app>`, `## Proposals`, `## Questions`.
10. Write `data/milestones.md` in `## Out`'s form.
11. Run `python3 scripts/finish.py <folder> <round> <requirements folder>`, adding `--app-colour <#hex>` when the caller gives the app's brand colour: it runs `trace.py milestones`, `decisions.py check`, builds `data/decide.html` and `data/plan.html`, runs `check-milestones.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `trace.py milestones`: place each id once, reach each board row with a placed requirement.
    - `decisions.py check`: put `data/decisions.md` in its form.
    - `check-milestones.py`: put `milestones.md` in `## Out`'s form; give a Frame line the placed ids it serves, or remove it when it serves none; take out a `## Cross-cutting` section; rewrite or remove a quote that isn't on a `## Wants` line; take out a `## Ruled out` term; move a proposal out of `decisions.md`.
    It is the last thing run: after any change to `data/milestones.md` or `data/decisions.md`, run it again, every time.
12. Return what `## Out` says, not the milestones file: its fixed lines copied from finish.py's last run as printed, never written by hand.
