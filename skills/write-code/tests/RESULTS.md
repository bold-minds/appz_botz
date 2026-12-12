# write-code test results

## 2026-12-12: the line limit counts source lines only, 400 (unit only, no trials yet)

The owner, December 12th: "we should not be altering tests just to fit a made up size limit", then "Yes, we want to limit PR size based on source code" (a builder had cut four tests to fit the limit). SKILL.md's `## Out` defines source lines once: every changed line but tests (`TEST_PATH`), test data and mocks (`testdata/`), the standard's own files, what `install.sh` writes and README.md; `check-code.py`'s new `source()` counts exactly these, and `finish.py` uses it (`Lines: <n> changed in source`). `MAX_LINES` 400 (was 750, tests included), the source half of the old limit; a task's `Limit:` still overrides. A test is never cut, merged or thinned to fit: past the limit, build nothing more and ask. The scenario trial's commit is 316 lines, 97 of them source. `test_check_code.py` rows: past 1.5 times the estimate (387), with and without a note; past 400 with a note fails; 450 with no `Limit:` fails ("past the 400 a pull request holds"); 300 near its estimate passes; 450 with a `Limit:` of 500 passes, 540 fails; new, each 800 lines and passing: unit tests, a behavior test's steps, test data under `testdata/` (and the README, as before). `test_finish.py` and `test_grade.py` take the new `Lines:` line (97, the foundation's 70, the revise's 121). Unit: 75 tests pass, Docker up. Model trials were not rerun.

## 2026-12-10: the line limit is 750 (unit only, no trials yet)

The owner, December 8th: "300 seems really small but a good place to start experiementing"; December 10th, after a 746-line task was reviewed: "size seems fine to me", then "go" to about 600 a task, 750 at most. `check-code.py` `MAX_LINES` 750 (was 400, November 19th's "Keep PRs under 400 lines of changes, tests included", now superseded); a task's `Limit:` still overrides. `test_check_code.py` rows: a 750-plus commit with a note fails; an 800-line commit with no `Limit:` fails ("past the 750 a pull request holds"); a 600-line commit near its estimate passes; 800 with a `Limit:` of 900 passes; 940 with 900 fails; an 800-line README is not counted. Model trials were not rerun.

## 2026-12-09: reworked to the owner's review of Feedling PR 2; unit only, no trials

Behavior tests are Gherkin scenarios named by their story scenario (godog, playwright-bdd); the standard keeps only real code checks (`scripts/checks.sh` 617 to 129 lines; entry points `setup`, `run`, `validate`, `lint`, `build`, `unit`, `behavior`, `e2e`, `coverage`); Fiber v3 by depguard, no `_ =` by errcheck; Tailwind v4 by its Vite plugin; Playwright's `webServer` list; the component map in the task's folder; the guards moved to `check-code.py` (FILL-ME, a library the tech design doesn't name). The frozen trees, the chain's tasks and system, and the right trials' validate.txt rebuilt (the right trials pass `check-code.py` with `FAILS: 0`, validate.sh on each). Unit: 50 tests OK (6 min 23 s). No `run.sh` trial yet; one try per case is estimated at about $1.20.

## 2026-12-09: trial run v5, 1 try per case (`write-code-2026-12-09-v5`): 1 of 5 as graded; 2 grader fixes, 1 case fixed, 1 skill line moved, 1 line tightened; reruns v6, v7, v8

Checked first whether the December 8th grader fixes were lost in the last rework: none was. The `Missing:` lines with absolute paths, a unit test seen failing in the command that writes it, `Ready:` counted only when written alone, and the `Branch:`/`Report:` paths as printed are all still in grade.py. (plan-tasks' grader never had the absolute-path `Missing:` fix; see its RESULTS.)

- `scenario-skeleton-merged` (`commands/commands.go` written after a unit test of its folder was seen failing; `commands/commands_test.go` written, and seen failing, before any code file of its unit): the grader was wrong. Call 8 wrote the test and ran it in one command (`go test ... | head -4`), the output a build error (`commands/commands_test.go:15:35: too many arguments in call to commands.Run`, no `FAIL` word because `head` cut it), then wrote the code: the allowed order, test red between. `fails_first` now counts a compiler's complaint naming the unit (`file.go:15:35:`, `[build failed]`, `error TS…`, the `# pkg [pkg.test]` header) as failing. Test row `a unit's test that doesn't compile (no FAIL word), its code in one command` failed before, passes now; the rows for a test that saw nothing or only a pass still fail. Regrade: `FAILS: 0`.
- `e2e-task` (`task fast` run while building): the case was wrong, and so was the trial's grade. The base's T3 commit (`M1 T3: 01-3: counts kept between runs`) reused the T2 tree, so counts were in memory and `tally show` printed nothing after two runs; the trial found it, built nothing and asked a question (correct), and `task fast` could not be asked of a trial that built nothing. New frozen trees `fixtures/repos/kept` (counts kept in one file, errors wrapped, T3's `flows/add_and_show_test.go`, unit tests for each error path) and `journey` rebuilt on it, whose journey test now checks the output; `expect.json` uses `kept` for T3's commit; `fixtures/right/e2e-task/validate.txt` regenerated by `validate.sh` on the right trial (it passes: `Exit: 0`). Rerun v6: built (T4 `Ready: yes`), failed only `task fast` run while building.
- `task fast` run while building (`e2e-task` v5 and v6, `skeleton-empty-repo` v5 and v6): the skill still states it, but as the last sentence of a very long step 9, and four trials in a row never ran it: unclear placement, not a wrong rule (the Taskfile's own header names it the inner loop). SKILL.md step 9 now has it as its own line: run `task fast` after each bit and before step 11, an e2e task and the skeleton too. Rerun v7: both trials ran it (`task fast` in the call list); that check passes.
- `chaos-tests-pass-first`: failed the fixed lines. A model slip against step 14 ("copied ... never written by hand"): the reply's `Q1:` was a shortened version of finish.py's. SKILL.md unchanged for it; rerun v6: passed.
- Reply-line slips again in v6 and v7 on `skeleton-empty-repo`: `Branch: task/m1-t1 in .../case/repo-m1-t1, ...` (path shortened with `...`), then `Ready: no questions` for `Ready: yes`. Step 14 now says each whole line, every word and path in full, `Ready:` only `yes` or `no`.
- v7 `e2e-task`: failed `validate.txt written only by validate.sh`: the trial gave validate.sh the wrong output path (`tasks/data/T4/validate.txt`) and `mv`d the file; a model slip, grader unchanged (a `mv` onto validate.txt can't be told from a hand-written file moved in).

Rerun v8 (`e2e-task`, after the step 14 tightening): passed, `FAILS: 0`. `skeleton-empty-repo` not rerun after the step 14 tightening: the $1.50 cap would have been passed; its last run (v7) failed only the reply's `Ready:` line, and its next run is the check on that line.

Cost of this work: reruns v6 $0.58 (3 cases), v7 $0.45 (2 cases), v8 $0.15 (1 case); with plan-tasks' $0.20, $1.38 of the $1.50 cap. Unit: 46 tests OK (5 min); `check-skill.py`: `FAILS: 0` on both skills.

## December 8th, 2026: `astro` use run on the cheaper use runs (`write-code-astro-use-2026-12-08-v2`); R3 cut

write-reference's use runs changed (the owner said "go", December 8th): the with arm gets the task and the rules `scripts/guides.sh astro` prints, in the prompt; the without arm the task alone; "the script ran" is no longer checked per rule, a loading check (`use.sh --load`) covers the served skill once. A session now costs $0.046 to $0.089 over 3 to 7 turns (with: $0.053 to $0.061, 3 to 4 turns; without: $0.046 to $0.089), where a with-reference session cost about $0.14 over 16 to 18 turns.

| Task | Rule | with | without | Verdict |
|---|---|---|---|---|
| 2 | R2 one controller island per list | 3/3 | 0/3 | PASS, kept |
| 3 | R3 fetch in the page frontmatter, pass props | 3/3 | 3/3 | CUT |
| 4 | R4 empty and error views with a next step | 3/3 | 0/3 | PASS, kept |
| 5 | R5 `prefers-reduced-motion` around animation | 3/3 | 1/3 | PASS, kept |
| 6 | control | | | run by the loading check below, not as a use task |

Loading check (once, `use.sh --load`, the whole served skill, headless): task 2 (rule): the guides script ran with `astro` (PASS); task 6 (control): the script was not run (PASS). `FAILS: 0`, $0.1370.

R3 was cut with the note "R3: cut: followed without the reference in 3 of 3 tries" (`revise/changes.md` in the run folder; copies of the cut file and task in `revise/cut-copy/`): R3 and its task 3 removed, R2, R4 and R5 keep their ids; `finish.py`: `Tasks: 4 use tasks in references/tests/astro/`, `check-reference.py: FAILS: 0`, `Ready: yes`. The three kept rules still pass on their saved runs (the cut changes no other rule or task). Total cost $1.5873 (cap $1.80; projected $1.71 after the first batch of 6 sessions, $0.3555).

## December 8th, 2026: `references/astro.md` written (R2 to R5); R1 cut; R2 to R5 not yet use-run (stopped at the $2.50 cap)

Sources: the coding plugin's `astro.md`, `svelte.md`, `standards.md`, `css.md`, `web-performance.md`, the owner's rulings in `references/code.md` and their choice of Astro with Svelte as needed; the web lint, `tsconfig.json` and `astro.config.mjs` not repeated. The guides step (step 6, the one script `scripts/guides.sh`) now reads `Areas: go, typescript, astro (the Astro site: pages, layouts and their Svelte islands)`. No question: the sources did not disagree. Svelte-only rules (runes, `$state.raw`, `$props.id()`) were not repeated: the earlier svelte run cut them.

First batch, 3 tries per arm (the model of the build, jailed, headless, `write-code-astro-use-2026-12-08-v1`, $0.6474 for the 6 sessions of task 1):

| Task | Rule | with | without | script ran | Verdict |
|---|---|---|---|---|---|
| 1 | R1 `client:visible` or `client:idle` for a footer island, never `client:load` | 3/3 | 3/3 | 3/3 | CUT |

R1 was cut with the note "R1: cut: followed without the reference in 3 of 3 tries" (`changes.md` in the run folder; a copy of the cut file and its task is in `cut-copy/`); `finish.py` `Ready: yes`. One rule task cost $0.65, so tasks 2 to 5 and the control would have brought the run to about $3.3, past the $2.50 cap: the run stopped after the first batch. R2 (one controller island per list), R3 (fetch in the page frontmatter), R4 (empty and error views with a next step) and R5 (`prefers-reduced-motion`) are written, graded on their good and bad outputs, and not yet measured: run `scripts/use.sh <folder> <skill folder> astro 3 2:3 3:3 4:3 5:3 6:1` (each rule task at 3 tries, the control at 1) to measure them, then cut what is followed without the reference.

## December 8th, 2026: `references/typescript.md` kept (R1, R2, R3); a `svelte` reference tried and cut whole

Sources: the frontend references of the coding plugin, the owner's rulings in `references/code.md`, the language docs; the web lint and `tsconfig.json` not repeated. The guides step (step 6, one script `scripts/guides.sh`) now reads `Areas: go (Go code), typescript (TypeScript code, tests included)`. `json.md` says camelCase for browser-facing APIs; the owner's later ruling in `code.md` (November 19th, 2026, snake_case for every JSON field, browser-facing APIs included) replaces it, so R1 is settled, not asked.

Use runs, 3 tries per arm for each rule, the control at 1 (the model of the build, jailed, headless):

| Area | Task | Rule | with | without | script ran | Verdict |
|---|---|---|---|---|---|---|
| typescript | 1 | R1 snake_case API fields | 3/3 | 0/3 | 3/3 | PASS, kept |
| typescript | 2 | R2 `AbortSignal.timeout` on every `fetch` | 3/3 | 0/3 | 3/3 | PASS, kept |
| typescript | 3 | R3 result for an expected failure | 3/3 | 0/3 | 2/3 in `-v1`, 3/3 in the rerun `-v2` | PASS, kept (the first run's skipped script was one try; rerun clean) |
| typescript | 4 | control | 1/1 | 1/1 | 0/1 | PASS |
| svelte | 1 | R1 `$state.raw` for fetched data | 3/3 | 3/3 | 3/3 | CUT |
| svelte | 2 | R2 `<svelte:window>` for window events | 3/3 | 3/3 | 3/3 | CUT |
| svelte | 3 | R3 `$props.id()` for linked ids | 3/3 | 3/3 | 3/3 | CUT |
| svelte | 4 | control | 1/1 | 1/1 | 0/1 | PASS |

Two grader fixes before the svelte verdicts, on the saved runs (regraded, no rerun): task 1 required `$state.raw` though a `{#await}` with no state follows the rule too (one with-reference try did that: it showed as 2/3), and the control wanted `Café` to lose its accent, which its prompt doesn't say. With R1, R2 and R3 all followed without the reference in 3 of 3 tries, each was cut with the note "R<n>: cut: followed without the reference in 3 of 3 tries" (`write-code-svelte-reference-2026-12-08-v1/changes.md`); no rule is left, so `references/svelte.md`, its use tasks and its area in the guides step are removed (a copy of the cut file is in the svelte use results). Rules from the CSS, standards and web-performance sources (loading, empty and error states, reduced motion, focus rings) were not tried: the budget held three rules an area.

Costs: svelte `-v1` $1.5119, typescript `-v1` $1.2962, typescript `-v2` (task 3 rerun) $0.3658; total $3.1739 of the $4.00 cap. `finish.py` for typescript: `Ready: yes`.

## December 8th, 2026: `references/go.md` cut to R3, R4, R7 and loaded by script (`write-code-go-use-2026-12-08-v3`, $1.4152)

The earlier use run (`-v2`, 3 tries per arm) found R5, R6 and R8 followed without the reference in 3 of 3 tries, so they were cut, with their use tasks and the Data and Design sections (write-reference's revise, notes in `runs/write-code-go-revise-2026-12-08-v2/`; `finish.py` `Ready: yes`). The same runs showed the model skipping step 6's "read `references/go.md`" in 1 or 2 of 3 tries; step 6 now runs `scripts/guides.sh go` (write-reference's template, one script for the skill) and follows every rule it prints.

Use run, 3 tries per arm for each rule and the control at 1 (the model of the build, jailed, headless):

| Task | Rule | with | without | script ran | Verdict |
|---|---|---|---|---|---|
| 3 | R3 no goroutine in a library package | 3/3 | 1/3 | 3/3 | PASS, kept |
| 4 | R4 `slog` with key-value pairs | 3/3 | 0/3 | 3/3 | PASS, kept |
| 7 | R7 external test package | 3/3 | 1/3 | 3/3 | PASS, kept |
| 9 | control | 1/1 | 1/1 | 0/1 | PASS |

`FAILS: 0`, nothing to cut. The script ran in every with-reference try where before the read line was skipped; what is left to measure is only whether the rules change the output, and each does (without the reference 0 to 1 of 3 follow). Cost $1.4152 (under the $1.50 cap; projected $1.39 after the first batch, $0.52). Unit tests: 30 passing (166 s); `check-skill.py` on write-code: `FAILS: 0`.

## 2026-12-08: first trial run, 1 try per case (`write-code-2026-12-08-v2`, $1.05): 1 of 4 as graded, 4 of 4 after the grader fixes

Both causes were the grader's; the skill's instructions held, so SKILL.md is unchanged.

- `chaos-not-approved`: failed `the reply's Missing: lines are check-code.py --inputs'`. The trial ran `check-code.py --inputs` with absolute paths and returned its lines as printed, as step 1 says; the grader ran the script with the trial-relative paths and compared text. grade.py now takes the trial's own folder off the reply's `Missing:` paths before comparing.
- `scenario-skeleton-merged` (`counts/counts.go`, `commands/commands.go`) and `skeleton-empty-repo` (`internal/commands/commands.go`): failed `written after a unit test of its folder was seen failing`. The trials did write each unit's test, see it fail, and only then write its code (`FAIL tally/counts [build failed]` is printed first in the trial's output), but in one bash command (a heredoc for the test, `go test`, a heredoc for the code), and the grader looked for a failing run in a call after the one that wrote the test. It also never counted the run in the test's own call. grade.py now credits a failing run in the call that wrote the test, and one command that writes the test, runs it and then writes the code when the output's first line to say how the folder's tests went says they failed (a test that doesn't build is a failure; `ok`/`PASS` first is not). `test_grade.py`: a row that failed before and passes now (the Missing lines with absolute paths; a unit's test, its red run and its code in one command), and two rows that still fail (one command whose output shows the unit passing first, one with no output of a run at all). All four saved trials regrade 0 fails; no case rerun.

## December 8th, 2026: one task per scenario, unit tests for all code

The owner's ruling ("I assumed that behavioral/integrations tests are what map to the scenarios and regardless of that, a testing level down, that unit tests are being written for all pieces of code. Sounds like maybe we need to rethink how to cut tasks"; chosen: "Option A sounds right") replaced the frame, part and attach tasks, so the sections below describe a skill that is gone. write-code now builds the skeleton, or one scenario's task (or a part of a split one): the behavior tests first and seen failing; then, bit by bit, a unit test first and seen failing and only the code it needs, in the components the task names; the behavior tests pass at the end (a split part before the last leaves them red, named in the pending file). No stand-ins, no flow tests written red by a frame, no attach or part tasks. The base is the milestone branch (`milestone/m<N>`), which each task's pull request merges into; `components.md` is still the map the scope check reads, written by the skeleton and added to by each task for the components it names.

`check-code.py`: the behavior tests named exist and were red on the base (a test of code not there yet fails to build, which names its folder, and counts); each package or file of code the task adds or changes sits under a unit of the report whose tests were red on the base with only the commit's test files and the shared paths added, and are green on the commit (`units:`); the code it changed is covered at the standard's minimum, read from the `Covered:` lines `validate.sh` now writes from the standard's own coverage run (`coverage:`); only the components it names touched, `components.md` kept; at most 400 changed lines; no other task's behavior test edited; the pending file only for the test a split part leaves red or makes pass. The standard: coverage below the minimum now always fails (the warning while a flow was pending is gone with the stand-ins), and a behavior test of real components together can be named in the pending file as a flow test can. The reply gains a `Units:` line. The tiny app's chain is now the skeleton (T1), `01-1` with `01-2` (T2) and `01-3` (T3); the cases are the skeleton on an empty repository, the scenario task on the skeleton merged, a task whose tests pass before any code, and a task not approved with the one it waits on not merged.

Unit only: `test_check_code.py` (47, 9 and 1 rows, and the inputs gate), `test_finish.py` (8 tests), `test_standard.py` (7 tests), `test_grade.py` (18 rows and the right trial of each case), 195 s together, most of it each row's Go runs. No trials run yet. One try per case, new arm, is estimated at about $0.95: the first run of the old cut measured $1.06 for five cases; four cases now, the skeleton about $0.35 (it installs the standard, writes one behavior test, one unit and its code), the scenario task about $0.35 (two behavior tests, two units), the passing-first case about $0.15, the not-approved case about $0.05; `both` arms about $1.90.

## Several frame tasks

plan-tasks now splits a big frame into several frame tasks (each with `Parts:` and `Lines:` their sum, all before any part or attach task, a part or attach waiting on every one). write-code builds each as a frame task: what it does for "the frame" it does for each, by what that task's `Builds:`, `Parts:` and `Tests:` say. The first frame task, on a base with no standard checks, installs them; each adds a stand-in behind the components its `Builds:` names and its lines to `components.md` (the lines the base has stay as they are), names the flow tests it writes in the pending file (below the lines there, none taken off), and may change only those components' paths, its tests' files, `shared:` paths, `components.md`, the pending file and, for the installer, the standard's files. The inputs gate asks each frame task it waits on merged, and `components.md` on the base only of a part or attach task.

The chain's tasks are now T1 and T2 frame tasks (T1: the `commands` stand-in, the app installing and starting, the flow test red; T2: the `counts` stand-in, no test), T3 and T4 the parts, T5 and T6 the attaches; the cases follow (part and question cases are T4, the not-approved case T6, which now also lacks T2), and `frame-second-repo` is new: T2 on T1 merged in. Unit only again: `test_check_code.py` 51 rows (12 new for the frame tasks, 3 of the first frame task's changed) and 13 tests (4 new: the second frame task's rows and three in the inputs gate), `test_finish.py` 9 tests, `test_grade.py` 16 rows and the right trial of every case, 29 tests, 137 s. No trials run. `run.sh <folder> 1` (one try per case, new arm) is estimated at about $0.95: the first frame task about $0.30 (one component now), the second about $0.20 (one stand-in, no test, the standard already there), the part about $0.25, the passing-tests chaos case about $0.15, the not-approved case about $0.05; `both` arms about $1.90.

## December 8th, 2026: one task, from approved tasks, scripted tests

write-code rebuilt to `contract.md`, the way design-system, design-api, plan-milestones, write-stories and plan-tasks were; it replaces build-task (whose input, a per-milestone design file, no longer exists) and the coding plugin's write-code (owner: "we are going to call the new one `write-code` because then it won't be confusing"). It reads plan-tasks' approved `tasks.md` (gated by `check-code.py --inputs`: plan-tasks' own check, its approval, the task, the repository and branch, each task it waits on merged, the frame's `components.md`), builds the task in its own worktree and branch, tests first and seen failing, one local commit, the standard checks once (`scripts/validate.sh`), and writes `T<n>/report.md` in the tasks folder; `scripts/check-code.py` has one check per contract line and reruns each test by its own command, red on the base with the task's tests added and green on the commit; `scripts/finish.py` writes the report's `## Built` from git and prints the reply's lines. The old model-judged `evals/` and `check-answers.py` are gone (kept as `baseline/`); `tests/` replaces them.

Kept from build-task's `standard/`: the Taskfile (Taskfile, never Makefile), `scripts/checks.sh` and its steps, `install.sh`, the CI workflow and the web configs. Changed: the Go lint gained the limits the coding references state (function and line length, complexity, parameters, file length, wrapped errors, contexts, closed bodies, test helpers, nolint reasons, goimports), the web lint its nesting, file length, exhaustive switches, no enums and no barrels; part and attach tests run shuffled; coverage below the minimum is a warning while `flows-pending.txt` names a flow (a frame's stand-ins have no tests until their part tasks; on the tiny app's frame it was 25%), and fails once every flow passes. What no tool checks is `references/code.md`.

The frame and part cases' right work was done by hand, following the skill, before any trial: the frame (94 lines changed against about 120) and the part (76 against about 90) each pass `task validate` in about 2 seconds and `finish.py` with `Ready: yes`; those trees are the fixtures the unit tests and the next cases build on.

Unit only: `test_check_code.py` (38 rows and 6 tests), `test_finish.py` (8 tests), `test_grade.py` (16 rows and the right trial of each case), 81 s together, most of it each row's Go runs. No trials run yet. One try per case, new arm, is estimated at about $0.80: plan-tasks' writing cases are estimated at $0.15 to $0.20 each; the frame here writes and runs more (the standard installed, three stand-ins, a flow test, the checks), about $0.35; the part about $0.25; the passing-tests chaos case about $0.15; the not-approved case writes nothing, about $0.05. `both` arms, about $1.60.

## 2026-12-08: first trial run

`2026-12-08-v1`, new arm, 1 try per case: 5 of 5 ($1.06): two frame tasks (the first on an empty repo, the second on the first merged), a part, a task whose tests pass before any code (a question, nothing committed), and a task whose inputs aren't approved or merged (four Missing lines).

## 2026-12-08: after the Astro standard and the first-real-run fixes

`2026-12-08-v3`, new arm, 1 try per case: 4 of 4 ($0.96): tests written and seen failing before their code (order checked), behavior tests red on their own check, commit messages plain.

`2026-12-08-v4`, after unit tests per file, settings files by name and the repo's identity: 4 of 4 ($1.10).

`2026-12-09-v10`, after the app's checks became code checks only, Fiber v3, Tailwind v4 and Gherkin behavior tests, 1 try per case: 4 of 5 ($1.64). The miss, `chaos-tests-pass-first`, was the fixture's: its base kept counts in memory only, so step definitions that run the app once per step were red and the build went ahead. The base now keeps the counts in the file; the case alone (`v11`) passed.
