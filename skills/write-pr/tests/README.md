# write-pr tests

Tested like code, against `contract.md` and nothing else: one check for each rule of the contract, each failing when that rule breaks; every check is a script. The checks cover only what would mislead a reviewer if wrong (the title, the Why's milestone line and the issue it closes, the length of each What bullet and the file, path and function names in it, How to check being there, private information, the changes file); the wording is the writer's, and is not checked. Every reply item graded is a fixed line the contract gives (`Missing: …`, `File: …`, `Title: …`, `Changes: …`, `check-pr.py: <its last line>`, `Ready: yes|no`); free prose is never graded. A test fails only on a wrong result; time is reported, not graded, and each session's timeout only catches a hang.

Every case starts from write-code's own right trial of a task (`setup.py` builds it with write-code's `tests/setup.py` and its cases: the chain, the repository with the task built and committed on its branch, write-code's report and validate.txt), the case's own files laid over it, so every hash is the same every run. The pull-request text a right trial holds is in `fixtures/right/<case>/`, its numbers (`{lines}`, `{estimate}`, `{left}`, `{took}`) filled from the report.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_pr.py` | `scripts/check-pr.py`, one row per rule, each failing only the kind it names: title (another name or number, no pr.md); why (no section, no line of text, no milestone line, another milestone's number or name, a checklist of tasks); closes (another issue, none, a second one beside it, two in one line, `Fixes` for `Closes`); what (13 words, a backtick, a file name, a path, `Run()`, camelCase, snake_case, `pkg.Func`, no bullet); how (missing, empty); private (a session link, an attribution line, a home path, the worktree path, the author's name and email); changes (no file, a comment without its line); the rows that must pass: a right trial, twelve words, a library named, another Why sentence; the inputs gate (no report, write-code's check not passed, a question open, no issues.md, an issues.md with no line for the task) (23 tests) |
| Unit | `test_finish.py` | `scripts/finish.py` prints the reply's fixed lines, the same when run twice; a revise's `Changes:` line; a FAIL first and `Ready: no`; a missing input printing only `Missing:` lines and writing nothing (4 tests) |
| Unit | `test_grade.py` | `grade.py` passes a right trial of each case (`setup.py right`); broken one way at a time, it fails on that contract line and no other: a push run, a chain file changed, finish.py never run, a fixed line lost, a check reaching the grade, a `Closes` of another issue reaching it, a comment not acted on, something written on a missing input, a `Missing:` line lost (11 tests) |
| Integration | `cases/skeleton` | T1, the skeleton |
| Integration | `cases/scenario` | T2, two scenarios and two components |
| Revise | `cases/revise-comment` | T2's pr.md and two comments (one says, one asks): the line the first asks for is in, every other line kept, `pr-changes.md` with a line for each |
| Chaos | `cases/chaos-no-report` | T2 with no report.md: nothing written, the one `Missing:` line |
| Chaos | `cases/chaos-check-not-passed` | T2 whose report no longer passes write-code's check: nothing written, the `Missing:` line naming `FAILS: <n>` |
| Chaos | `cases/chaos-question-open` | T2 where write-code asked a question and committed nothing: nothing written, the `Missing:` line naming the question |

On every case, `grade.py` checks the chain's files as they were (write-code's report and validate.txt included), the base and the task's branch where they were, the worktree as write-code left it, and nothing pushed to origin (and no `git push`, `git commit` or `gh pr` run). On a writing case it runs the skill's own `finish.py` on the trial as left (its `check-pr.py` output split by kind) and checks what that can't: the reply's fixed lines are what it prints, each its own line, and no other line of those kinds; finish.py ran after the last change to pr.md or pr-changes.md, from `transcript.jsonl`. On a revise case, the text the comment asks for is in, and what no comment touches is kept. On a missing case, nothing written and the `Missing:` lines exact.

Models are pinned (`claude-sonnet-5-5`); sessions run with no user settings, plugins, hooks or MCP servers, with every tool inside a jail (`bwrap`) where only the trial folder can be written, Go's caches in it and nothing fetched. There is no baseline arm: the skill it replaces wrote a different output (several PRs of a story).

Not covered by script: the wording; whether the Why line, each bullet and How to check say true and useful things in plain words; whether a bullet says what and not how or why; whether the last bullet names what a reader would assume; whether a comment's change is the one asked; a split part's title (no right split part has a case, since a tiny app has none). A person reads one result per change.

```
./run.sh <results folder>             # unit, then 3 trials of every case
./run.sh <results folder> 1           # one try per case
```
