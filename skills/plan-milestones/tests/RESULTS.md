# plan-milestones test results

## December 8th, 2026: a long word in the phone drawing

At 400 px, Feedling's plan drawing put "settings.json too" against the card's right edge: a word wider than its label column was drawn whole. `plan_page.py`'s `wrap` now breaks such a word after a `.`, `/`, `-` or `_` that leaves its first piece fitting ("settings." then "json too"), and a narrow box's name on a phone shrinks, down to 10.5 px, until its longest word fits (it had drawn "Browser" past its box). The revise case's frozen `plan.html` and Feedling run-4's `plan.html` (with its `--app-colour #17785b`) rebuilt; checked headless at 400 and 1280. All suites OK.

## December 7th, 2026, night: the plan's approval

write-stories gates on the plan's approval: `<plan folder>/data/approved.md` holding `- (<where>, <date>, owner) "Approved: all"`. A revision with `Approved: all` (and the where the owner said it) writes that file and changes nothing else; no other revision writes it. Contract, SKILL.md (In, Out, Act step 1) and `grade.py` (revise: the line in its form, nothing else in `data/` changed; without an approval, `approved.md` as it was). The approval is a test built from the revise case's frozen plan, not a new model case. Feedling run-4's plan already has the file.

Unit only: `test_grade.py` (81 rows, 4 new), all suites 15.0 s. No trials run.

## December 7th, 2026, evening: no Cross-cutting section

Owner: "What is the point of the Across the Whole App section?", then "remove it": every row only repeated a Milestone 1 Frame line or a requirement already placed in a milestone. `milestones.md` has no `## Cross-cutting` section; `check-milestones.py` fails one wherever it sits; Frame lines still name the ids they serve. `plan.html` drops "Across the whole app" and its CSS. `trace.py milestones` on a board neither reads nor requires the table (the older design index still does). Revise case's frozen plan and the Feedling fixture rebuilt without it. Feedling run-4 plan rebuilt the same way: `Ready: yes`.

Unit only: `test_check_milestones.py` (51 rows), `test_finish.py` (11 rows and 3 tests), `test_grade.py` (77 rows), `scripts/test_trace.py` (51 tests). No trials run.

## December 7th, 2026: first model runs of the rebuild

| Run | Cost | Result | What changed after it |
|---|---|---|---|
| `2026-12-07-v1`, 1 try per case | $0.56 | 3 of 4 | revise ran finish.py from inside its folder and its `Files:` line said `./data/`; finish.py now prints the full path for `.` or `..`, which tells the caller where the files are |
| `2026-12-07-v2`, revise-found-it only | $0.13 | 1 of 1 | — |

## December 7th, 2026, later: every line serves a requirement; the approval gate

The first rebuild's open points settled: every Frame line ends `(A<n>, …)` and every Cross-cutting row has a `Serves` cell (`| Concern | Owner | Serves | How or why |`), each id placed in a milestone, so a line no requirement needs (a test copy) fails `check-milestones.py` in general, not only by a case's words; the reply carries all three checks' last lines; `Publish:` names `decide.html` only while a question is open; `Ready: yes` only when every check passes and nothing is open; nothing is written unless the design's `said.md` has "Approved: all" for the round (design-app's rule); a revision keeps every milestone nothing touched and writes `changes.md` (design-app's form), logging nothing in `said.md`. Strict board-row reach and the widened quote rule (Ruled out lines and lines in no section fail too) kept and written in the contract. The chaos case `chaos-requirements-open` became `chaos-not-approved-and-open`: its design has no approval line too, so one session proves both `Missing:` lines.

Feedling dry run re-cited (Frame `open` serves A5, `update` A1, A9; six rows each with its ids): every check clean. The hand-made Feedling plan now fails 8 of the grader's checks: form (the old three-column table), not yet (`- none`), serves (no Frame line names an id), quote ("Just me", "This is a local only website at this time"), term (`sign-in`), trace (A32 to A38; three `N/A` rows), `release to test`, `test copy`.

Unit only: `test_check_milestones.py` (56 rows, 1.2 s), `test_finish.py` (11 rows and 3 tests, 0.7 s), `test_grade.py` (79 rows, 12.9 s), `scripts/test_trace.py` (50 tests, 1.2 s). No trials run yet.

## December 7th, 2026: the plan from what stands, with no fixed list

plan-milestones rebuilt to `contract.md`, as design-app and write-requirements were the same day. It reads write-requirements' `data/requirements.md` and `data/decisions.md` (nothing written while anything is open) and design-app's approved round (`board.md`, `system.svg`, `stands.md`), and builds only from `stands.md`'s `## Wants` and the requirements. No fixed Frame lines, no fixed Cross-cutting rows, no `N/A` rows (owner: "why are we including things that are not a part of the app in any way shape or form????"): a Frame line or row exists only for what the app has. `plan.html` for the owner to review, built by `scripts/plan_page.py`; `decisions.md` and `decide.html` hold only the questions settle-question can't settle; order and cut choices are defaults. `scripts/finish.py` runs every check and both pages and prints the reply's lines. `scripts/check-milestones.py` checks the form and what stands with design-app's own `check-design.py` helpers. `trace.py milestones` no longer asks for a fixed Frame or eleven Cross-cutting rows, makes an `N/A` row a gap, and on a board counts a row reached only by a requirement placed in a milestone. The old model-judged `evals/` are gone; `tests/` replaces them.

Feedling dry run (`fixtures/feedling/data/`, written by hand from design-app's Feedling round and write-requirements' Feedling requirements, its decision page decided as P1 rejected, Q1 picked): 31 requirements in 5 milestones, all 17 screen rows reached, 6 Cross-cutting rows, `finish.py` clean in 0.05 s. The Feedling plan as planned by hand before (`fixtures/feedling/before-new-form/`) fails 7 of the grader's checks: form (Frame's `stop` and `release to test` have no row), not yet (`- none`), quote ("Just me" and "This is a local only website at this time" quote Ruled out lines), term (`sign-in` in the Cross-cutting table and on its page), trace (A32 to A38 aren't requirement ids; `background running`, `sign-in and sign-out`, `docs` owned by `N/A`), and `release to test`, `test copy`.

Unit only so far: `test_check_milestones.py` (51 rows, 1.0 s), `test_finish.py` (10 rows and 3 tests, 0.7 s), `test_grade.py` (65 rows, 10.6 s), `scripts/test_trace.py` (50 tests, 1.2 s). No trials run yet.

## Before this contract: model-judged evals (`evals/`, removed December 7th, 2026)


Latest round: round 3 of 3, every with-skill run passed every assertion.

**Model:** claude-sonnet-5-5, medium effort, 3 runs per case (set for each run when it was started).

| Case | Assertions | With skill (runs x score) | Baseline: previous version of the skill (1 run) |
|---|---|---|---|
| cuts-orders-and-leaves-out-later | 11 | 3 x 11/11 | 10/11 |
| returns-missing-requirements | 4 | 3 x 4/4 | 4/4 |
| revise-moves-one-id-keeps-rest | 6 | 3 x 6/6 | 6/6 |

**Total:** with skill 63/63 (100%); previous version 20/21 (95%).

**Rounds:** 3 iteration folders. Round 1 compared the skill with no skill (with skill 20/21, no skill 12/21). Rounds 2 and 3 compared it with its previous version, which differs only in the description's when-to-use clause.

**Misses found and fixed**
- The Home requirement placed in Milestone 2 (round 1): a wrong assertion. The skill places an id that names several parts in the milestone where all its parts exist; the run did, with Home built in Milestone 1. The assertion now checks that.
- The keyboard rule counted in five milestones because later ones carried a `Keeps: R10` line (round 2): a wrong assertion. The skill says every later milestone keeps a standing rule. The assertion now counts the Requirements lines only, as the every-id assertion does.
- A section after `Defaults taken` (previous version, round 3, and the smaller model's trial): the skill already says to end the file with `Not in any milestone yet` and `Defaults taken`; the current skill's runs all did.
- Baseline misses the skill removes (round 1, no skill): wrong file place and heading form, the same requirement listed in several milestones, no `After it,` lines, no `Defaults taken` section, no Think answers, and a milestone plan written when requirements were missing.

**Grader notes left open:** the missing-requirements and revise cases do not separate the two versions; the reply assertion cannot tell a short recap with ids from a pasted outline; no assertion checks the sign-in and roles question some runs raise.

## 2026-12-08: re-run after milestones were cut against the tech design

`2026-12-08-v1`, new arm, 1 try per case: 5 of 5 ($0.51), the new chaos-system-open case included.
