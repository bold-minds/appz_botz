# write-stories test results

## December 8th, 2026: behaviour, not requirement restatements (unit only, no trial run yet)

The owner read a milestone's stories and found scenarios restating a goal, Whens that only look, screen layout as scenarios of their own, a scenario in the wrong story, two scenarios for one moment, no concrete names or numbers, and real behaviour missing. The checks rewarded coverage, and nothing checked that a scenario has an action, a result and data. Changed: a scenario is one moment (a concrete Given, an action as the When, a checkable Then); layout goes inside a behaviour scenario's Then; a requirement no action shows is listed in `whole.md` under `## Shown by the whole milestone`, counted as covered by `trace.py scenarios` and shown on `stories.html`; the obvious behaviour no requirement covers is a proposal. New checks in `check-story.py`: `action:` (a When that only looks), `concrete:` (a Given with no digit, quote or design name), `duplicate:` (one Given and When twice), `whole:` (`whole.md`'s form); each has failing rows in `test_check_story.py`, and `grade.py` reports each, plus `whole` and `somewhere` facts. Frozen stories rewritten with the screens' own data; the cases gain a goal requirement (A6) listed in `whole.md`. Trial cases changed: `integration-found-it` (A6 goal, `expect.json` `whole` and `somewhere`), `revise-found-it` (A6 goal, stories and `whole.md`, `expect.json`); `chaos-not-approved-not-ready` unchanged. plan-tasks' three cases and write-code's chain fixture hold write-stories' stories, so their stories were rewritten to pass the new checks.

## December 7th, 2026: stories from what stands, scripted tests

write-stories rebuilt to `contract.md`, as design-app, write-requirements and plan-milestones were the same day. It reads plan-milestones' `data/milestones.md`, gated on `data/approved.md` holding the owner's "Approved: all"; write-requirements' `data/requirements.md`, gated on nothing open in its `decisions.md`; and design-app's approved round (`board.md`, `screens/`, `stands.md`). One story per action in the milestone's flows, in one fixed form: each scenario ends with the milestone's ids it shows, or `(accepted P<n>, <date>)` for a proposal the owner accepted. No ` *` marks, no `Defaults taken`: a way a story could fail that no requirement covers is a `### P<n>` proposal on the decision page (owner, Q1: only the accepted ones become scenarios), and what nothing settles a `### Q<n>`. `scripts/check-story.py` rewritten to the contract's checks (form, ids, Design row, numbers, marks, what stands with design-app's own helpers); `scripts/finish.py` runs it, `trace.py scenarios` and `decisions.py`, builds `decide.html`, and prints the reply's lines. The old model-judged `evals/` are gone; `tests/` replaces them. `trace.py`'s stories note names the new form; `test_trace.py` has a test for it.

Feedling dry run (`fixtures/feedling/case/`, the run-4 chain's approved plan, requirements and round-3 design, Milestone 1's stories written by hand): 5 stories, 17 scenarios, all 17 of the milestone's ids named, one proposal (a feed that can't be fetched while subscribing). `finish.py`: `trace.py scenarios: GAPS: 0`, `check-story.py: FAILS: 0`, `Ready: no` (P1 open).

Unit only: `test_check_story.py` (45 rows, 1.1 s), `test_finish.py` (9 rows and 3 tests, 0.4 s), `test_grade.py` (70 rows, 9.3 s), `scripts/test_trace.py` (52 tests, 1.4 s). No trials run yet.

## Before this contract: model-judged evals (`evals/`, removed December 7th, 2026)

Latest full round: round 10 of 10. It is the last round run; it had two with-skill misses, listed under "Misses left".

**Model:** claude-sonnet-5-5, high effort, 3 runs per case (set for each run when it was started).

| Case | Assertions | With skill (runs x score) | Baseline: previous version of the skill (1 run) |
|---|---|---|---|
| go-function-interface-stories | 9 | 3 x 9/9 | 8/9 |
| revises-approved-story-keeps-numbers | 8 | 3 x 8/8 | 8/8 |
| signed-out-failure-stories | 9 | 8/9, 8/9, 9/9 | 9/9 |

**Total:** with skill 76/78 (97%); previous version 25/26 (96%).

**Rounds:** 10 iteration folders. Rounds 1 to 4 and 10 ran in full; rounds 5 to 9 were stopped partway, each once a with-skill run missed (round 8 to move the rest of the story form into the script first), so the fix went into the next round.

**Misses found and fixed**
- `Defaults taken` placed under the Changelog (previous version, round 2): fixed by the step order; `scripts/check-story.py` now checks it.
- Unstated behaviour written as fact, such as "keeps nothing between calls" (previous version, round 2): fixed by adding "or behaviour" to the rule.
- Control and gesture words (swipe, circle, chip) in Journeys and Shows (previous version, round 3): the skill names the action, not the control.
- The one broad sign-in scenario worded with the design's three causes instead of the people's words (rounds 4 and 5): the scenario's Given now opens with the people's words in quotes, and the script checks the quote is word for word in what people said.
- A saved link put "at the top" of the list, a screen position (rounds 5 and 6): Act 5 gives screen position to the design; the script fails screen-position, look, motion and control words, reading screen words only so endpoint, command and function stories pass.
- A figure the inputs don't give, such as "2 tags" or "21 characters" beside limits of 3 and 20 (rounds 6 and 7): the script fails a number no input gives, and one counting a thing the inputs count that isn't one of their figures.
- An AI-added requirement id without ` *` in a scenario (round 6): Act 9 says ` *` after each id whose requirement AI added; the script checks it.
- A broad error scenario with no "what the caller should do" (rounds 2 and 9): Act 9 asks each scenario for a thing that goes wrong to end with `so they <do this>`; the script checks the scenarios given to `--wrong` and `--broad`.
- The rest of the story form (title, one-sentence Shows, a Design path that exists, Journey with Given, When and Then, numbered Scenarios, empty Changelog unless approved) moved into the script in round 8, so one round no longer fixes one mechanical item.
- Wrong assertions, reworded: a title taken from the requirement's wording now counts as the people's words (the skill's input defines requirements as in the people's terms); naming a part of the interface by its design name (the save sheet) is not a look or a control.

**Misses left**
- signed-out-failure-stories, with skill run-1, assertion "The returned message gives the Think answers, one line per question, apart from the stories, each saying what it led the skill to do." Evidence: several lines state a finding with no consequence, such as "Over about ten scenarios? No; the longest has 9 and is one action."
- signed-out-failure-stories, with skill run-2, the same assertion. Evidence: the settle-question Think answers are one run-on paragraph, not one line per question, and "Over about ten scenarios? No story has more than 7." states no consequence.

**Script change, Nov 26, 2026:** `check-story.py` now reads ids like `A1` (the format write-requirements writes), and `--named` is split from `--broad`: a broad scenario opens with people's words only when people named the trouble (Act 9), so the script no longer pushes a quote onto a trouble nobody named. Check run on claude-sonnet-5-5, 1 run per case: go-function-interface-stories 9/9; signed-out-failure-stories 8/9 (the Think-answers assertion, the same open miss as above; the broad sign-in scenario passed); revises-approved-story-keeps-numbers 7/8 (the Changelog assertion), then 8/8 and 8/8 on two re-runs.

**Grader notes left open:** the revise case does not separate the two versions; the Think-answers assertion is loose on what "what it led the skill to do" means and on whether settle-question's answers are in scope; no assertion checks that each returned question carries a pick.

## 2026-12-08: re-run after the plan's approval gate

`2026-12-08-v1`, new arm, 1 try per case: 3 of 3 ($0.58).

## 2026-12-08: scenarios as moments of behavior

`2026-12-08-v2`, new arm, 1 try per case: 2 of 3 ($0.85). revise-found-it missed one fact that was the grader's: the comment asked 02-1 to say where each item was found; the trial wrote "Kitchen, by the fridge" into it, but the grader looked for the word "found". The fact now looks for the place the screen shows. Regraded on the saved trial: FAILS: 0.

`2026-12-08-v3`, after the layout-only and observable-constraint fixes, new arm, 1 try per case: 2 of 3 ($0.79). integration-found-it missed one fact, the grader's: it added prose under its fixed lines ("`Ready: yes` only after the proposals are decided"), which the grader took for a fixed line once it stripped the backticks. Every skill's grader now counts `Ready:` as fixed only when written `Ready: yes` or `Ready: no` alone (design-api's already did). Regraded on the saved trial: FAILS: 0.

`2026-12-08-v4`, after "a scenario shows only what its milestone builds", new arm, 1 try per case: 3 of 3 ($0.79).
