# plan-milestones contract

What plan-milestones reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. It reads what design-app and write-requirements write under their contracts of December 7th, 2026. The open points of the first rebuild were settled the same day (every Frame line names the requirement ids it serves; all three check lines in the reply; the approval gate; revisions keep what nothing touched and write `changes.md`). The `## Cross-cutting` section is gone (owner, December 7th, 2026: "What is the point of the Across the Whole App section?", then "remove it"): every row only repeated a Frame line or a requirement already placed in a milestone.

## Reads

- `<requirements folder>/data/requirements.md` and `data/decisions.md`, from write-requirements. Nothing is written while `decisions.md` has anything open.
- `<design folder>/said.md` and `<design folder>/round-<N>/`, the highest round, approved by the owner: `<design folder>/said.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and after it no board comment and no decision-page line but calls whose design revisions changed nothing drawn (design-app's rule: `check-design.py --approved <round>` prints `Approved: yes`). Without it nothing is written. In the round: `board.md` (its rows) and `stands.md`, what stands now. How the app is built is design-system's (owner, December 8th, 2026: design, business requirements and tech design each keep to their own role): the design no longer draws a System row or `system.svg`, and the whole app's parts and arrows are taken from design-system's `system.md` when the caller gives it. The plan is built only from `stands.md`'s `## Wants` and the requirements: nothing in it uses a `## Ruled out` term, and no quote in it rests on a said.md line that isn't under `## Wants` (a `## Replaced` or `## Ruled out` line, or one in no section) or holds the words a `## Replaced` entry lists.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, with the date, and what came back, at least one of: `calls.md` / `notes.md` from its decision page (`Q1: pick` · `Q2: answer: <text>`; `Q1: <note>`), and `comments.md`, the owner's comments on the plan page (`### M<n>` or `### <part>` then the words as given); or `Approved: all`, with where the owner said it, when the owner approves the plan as it stands (write-stories gates on it).

## Writes, in `<folder>/data/`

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

  ## Milestone 2: …   (no Frame block)

  ## Not in any milestone yet
  - A<n>: Said: "<quote>" (<where>)

  ## Defaults taken
  - <what was picked>: <why>
  ```
  Every requirement id sits in exactly one milestone's `Requirements:` or under `Not in any milestone yet`; every board row is reached by a requirement placed in a milestone (a flow naming it, or its requirement waiting under Not in any milestone yet, doesn't reach it); each milestone leaves the app installable, startable and usable; flow names are unique; part names are the whole app's. `## The whole app` has all three blocks, `Outside edges:` even when it holds no line; a milestone's `Arrows:` block may be left out. Milestone 1 has a `Frame:` block of at least one line, and no other milestone has one.
  No fixed list (owner, December 7th, 2026: "why are we including things that are not a part of the app in any way shape or form????"): a Frame line exists only for a way people get, open, close or update the app that a requirement needs, e.g. no "release to test" for an app no one ever asked to have a test copy of. Every Frame line ends with the ids of the requirements it serves, each placed in a milestone. No `## Cross-cutting` section: first run, settings, saved data carried across updates or error states sit in the milestone that places the requirement asking for them; check-milestones.py fails a file that still has one.
- `plan.html`, the plan for the owner to review (owner, December 7th, 2026: "i want to review the plan", "as a beautiful artifact"), built from `milestones.md` by `scripts/plan_page.py`, in the decision page's look: one hand-drawn picture of the whole app with each part and arrow marked by the milestone that adds it; one card per milestone (its name, "After it, … can", its flows, the parts it adds, and in Milestone 1 its Frame); what is not in any milestone yet; the defaults taken. Self-contained, no network. The owner comments on it; comments come back as `comments.md` for a revision.
- `decisions.md` and `decide.html` (write-requirements' `decisions.py`): only the questions `skillz:settle-question` can't settle, each with a pick; no proposal. `decisions.md` is written even when it holds none (`# Decisions: <app>`, `## Proposals`, `## Questions`). Order and cut choices nobody stated are taken as defaults, never put to the owner.
- When revising: `decisions.md` with the calls written in by `decisions.py apply`, dated as given; every milestone no call, note or comment touches kept (its number, name, requirement ids, flows and parts); and `changes.md`, one line per call, note and comment, `- "<the comment's or note's words, or the call's line, as given>": <what changed>`, then `- forced by <change>: <what changed>` for each change they force elsewhere. plan-milestones doesn't own `said.md` and logs nothing there.
- When revising with `Approved: all`: `approved.md`, holding the line `- (<where>, <date>, owner) "Approved: all"`, the where as the caller gave it and the date as given; nothing else in `data/` changes (the pages `finish.py` rebuilds come out byte for byte as they were). `approved.md` is written only then.

## Returns

When an input is missing, the design isn't approved, or the requirements have anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it:
- `Missing: <the input>: <what it must contain>`; for what stands, `Missing: <design folder>/round-<N>/stands.md: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <requirements folder>/data/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `Files: <folder>/data/`; `Publish: plan.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: plan.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each milestone `M<n>: <name> — <flow-name>, <flow-name>, …`; the last line of each check, `trace.py milestones: <its last line>`, `decisions.py check: <its last line>`, `check-milestones.py: <its last line>`; `Ready: yes` only when every check passes and no question is open, else `Ready: no`.

## Checks

- `trace.py milestones --design <round>/board.md --requirements <requirements.md> --milestones data/milestones.md`: every id placed once or left out, every board row reached by a placed requirement (no fixed Frame lines required; on a board no `## Cross-cutting` table is read or required).
- `decisions.py check data/decisions.md`.
- `check-milestones.py <folder> <round> <requirements folder>`: `milestones.md` in the form above, with no `## Cross-cutting` section; each `Not in any milestone yet` line quoting one of its requirement's own `Said:` lines; each Frame line serving placed requirements by id; what stands (design-app's shared helpers): no `## Ruled out` term anywhere in `milestones.md` or `plan.html`'s text; no quote resting on a line that isn't under `## Wants` or holding `## Replaced` words; no proposal in `decisions.md`.
- `scripts/finish.py <folder> <design round> <requirements folder>` runs the three checks and `plan_page.py`, and prints the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.
