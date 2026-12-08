# write-stories contract

What write-stories reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. It reads what design-app, write-requirements and plan-milestones write under their contracts of December 7th, 2026, and is rebuilt the same way: built only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`.

## Reads

- `<plan folder>/data/milestones.md`, approved: `<plan folder>/data/approved.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and the approval stands for the plan as it is now: plan-milestones' `check-milestones.py --approved <plan folder>` prints `Approved: yes` (it carries over only renamed parts and arrows and the tech design's answered questions applied). Without it nothing is written; `finish.py` fails while it doesn't.
- The milestone to write: its number.
- `<requirements folder>/data/requirements.md` (Ready: yes from write-requirements).
- `<design folder>/said.md` and its approved round: `stands.md`, `board.md` and `screens/`.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, and what came back, with the date: `calls.md` / `notes.md` from its decision page, and `comments.md` (`### <story number>` or `### <story number>-<scenario number>` then the words as given).

## Writes, in `<folder>/`

- One file per story, `<NN>-<action>.md` (two digits, numbered on from the highest already there; a revised story keeps its name), in this form and no other:
  ```
  # <the action, in the words people used>

  Shows: <the happy path, one line>
  Design: screens/<stem>.html (<n>. <row name>)

  ## Journey
  Given … When … Then …   (the happy path, behaviour only)

  ## Scenarios
  1. <Given/When/Then, behaviour only> (A<n>, A<n>)
  2. …

  ## Changelog
  ```
  One story per action someone takes in the milestone's flows. A scenario is one moment of behaviour: a Given that is a concrete situation (named things, numbers or quoted text, as the design's screens show them), a When that is an action someone or something takes (never only looking), a Then that is what they can see or what the app does, checkable. A scenario may show several requirements and a requirement may be shown by several scenarios; each scenario sits in the story whose action it exercises; two scenarios never test the same moment. Where a thing sits on the screen, how text wraps or looks, is the design's: it is shown inside the Then of a behaviour scenario where the screen is used, never as a scenario of its own (a scenario whose Then says only that is folded into one that taps, types or changes something on that screen). Every scenario names the requirement ids it shows, and comes only from those requirements and the screens they are built in: no scenario, number, limit or behaviour no requirement or screen gives, no ` *` lines, no `Defaults taken`. Nothing uses a `## Ruled out` term of stands.md or rests on a `## Replaced` line. A scenario shows only what its milestone builds: what its plan lines (`After it`, `Flows`, `Parts`) name; a thing only a later milestone's lines name never appears in it, even when a requirement's sentence mentions it, and a requirement the milestone carries in part is shown only in that part. Every requirement id of the milestone is named by at least one scenario, or listed in `whole.md`. Scenario 2 of story 03 is `03-2`; a revised story keeps its scenario numbers and gets one Changelog line per change.
- `whole.md`, for a requirement no action someone takes can show (a goal, who it is for); a constraint an action can show (data still there after closing and reopening, nothing sent elsewhere when you act) is a scenario, never a line here: `# <a title>`, `## Shown by the whole milestone`, then one line `- A<n>: <why, a few words>` per such requirement; absent when there is none. A requirement with an action is a scenario, never a line here. `trace.py scenarios` counts a listed id as covered, as if a scenario named it; `stories.html` shows the list.
- `decisions.md` and `decide.html` (write-requirements' `decisions.py`): only what is unclear or in question — a question the requirements and screens don't settle, with a pick; and, as a `### P<n>` proposal, each behaviour a person would obviously hit doing a story's action that no requirement covers (a failure, doing the action twice, an empty case; owner, December 7th, 2026, Q1: each becomes a proposal; only the ones the owner accepts become scenarios, traced `(accepted P<n>, <date>)`). Nothing else is put to the owner; the stories themselves are not.
- `stories.html`: the page the owner reads and comments on, built by `scripts/stories_page.py` from the stories, `requirements.md` (each id's sentence) and the board (each story's screen name), in the plan, system and tasks pages' look: a header (app, milestone, counts of stories and scenarios), one card per story in order (title, `Shows:`, the Journey as Given / When / Then, each scenario as Given / When / Then with its id such as `01-3` and its requirement-id chips, a chip's title the requirement's sentence, and the screen it is built in), then a Requirement → scenarios table of every requirement the milestone carries. Self-contained, no network, one column on a phone. Built by every `finish.py` run; comments come back as `comments.md`.
- When revising: `changes.md`, `- "<the call's line, the note or the comment's words, as given>": <what changed>`.

## Returns

When an input is missing, the plan isn't approved, or the requirements aren't ready: nothing written, one `Missing: <input>: <what it must contain>` line each.

Otherwise, the lines `scripts/finish.py` prints, each on its own line: `Files: <folder>/`; `Publish: stories.html; decide.html with the db capability` when `decisions.md` holds an open proposal or question, else `Publish: stories.html; nothing to decide`; each story `<NN>: <title> — <scenario count> scenarios`; each open proposal or question `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`; `decisions.py check: <its last line>`; `trace.py scenarios: <its last line>`; `check-story.py: <its last line>`; `Ready: yes|no` (yes only when every check passes and nothing is open).

## Checks

- `scripts/check-story.py` on every story: the form; every scenario names ids that are the milestone's; every `Design:` names a screen row of the board; no Ruled out term, no quote on a Replaced line; no ` *`, no `Defaults taken`; no Shows, Journey or scenario naming a thing (a part's name, or a run of capitalised words such as a control or screen) that a later milestone's `After it`, `Flows` or `Parts` lines name and none of this milestone's or an earlier one's does; every When (a scenario's and the Journey's) an action, not only a verb of looking; no Then (a scenario's or the Journey's) that says only where things sit or how they look; every Given concrete (a digit, a quoted text, or a name the design's screens show that isn't the app's); no two scenarios with one Given and one When; `whole.md` in its form, each line an id of the milestone (or an earlier one) and a reason.
- `trace.py scenarios --requirements <requirements.md> --stories <folder> --milestones <milestones.md> --milestone <N>`: every id of the milestone named by a scenario, or listed in `whole.md`.
- `decisions.py check`.
- plan-milestones' `check-milestones.py --approved <plan folder>`: `Approved: yes`, else a FAIL.
- `scripts/finish.py <folder> <plan folder> <N> <requirements folder> <design round>` runs them all, builds `decide.html` and `stories.html`, and prints the reply's fixed lines.
