# design-api test results

## December 8th, 2026: the suite, unit only

design-api writes the API of one service other parts call, out of design-system (owner, on the system page's Routes: "that API doesn't look restful at all. I think we are starting to get into the need for a separate sub-skill specifically for api design"). The suite grades it against `contract.md`: `check-api.py`'s kinds one check each, `decide.html`, `decisions.md`'s earlier and new questions, finish.py run last, the reply's fixed lines, `changes.md`, and each case's facts. Three cases, all built from design-system's Found It case: a draft of `Items program`'s API, a revise from two comments (a sort, other offices' apps one day), and a chaos case (`Board`, which takes no calls, with no requirements). The baseline arm is design-system of 599d383, which wrote endpoint blocks into `system.md`.

Unit only: `test_check_api.py` (77 rows and 2 tests, about 2 s), `test_finish.py` (9 rows and 3 tests, under 1 s), `test_grade.py` (46 rows and 1 test, about 4 s); all four files about 7 s. No trials run yet.

One try per case, new arm, is estimated at about $0.35: plan-milestones' four cases cost $0.56 at one try (about $0.14 a case, its revise alone $0.13), and design-system's three are estimated at about $0.40; design-api's two writing cases write one file and a question where design-system writes `system.md`, a drawing per level and two pages, so about $0.15 each, plus settle-question's subagent, and its chaos case writes nothing, about $0.05. `both` arms, about $0.75, the baseline writing a whole system each time.

## 2026-12-08: first trial run

`2026-12-08-v1`, new arm, 1 try per case: 2 of 3 ($0.50). revise-items-program failed `decisions.py check`: its pick "No version number: the addresses stay /items" was read as two answers because of the `/` in the path. decisions.py now reads a path or an address as one thing (write-requirements' test rows added). Regraded on the saved trial: FAILS: 0.

`2026-12-08-v2`, after snake_case for every JSON name, new arm, 1 try per case: 1 of 3 ($0.47). Both misses were the grader's: integration ran finish.py from inside `case/` and copied its `File: system/data/…` line as printed, which the grader didn't match; revise added prose under its fixed lines ("`Ready: no` is only because Q3 is still open."), which the grader took for a fixed line once it stripped the backticks. The grader now matches the path from wherever finish.py ran, and counts a line as fixed only when it is written as one (two test rows, each failing on the old grader). Regraded on the saved trials: 3 of 3.
