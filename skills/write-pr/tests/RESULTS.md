# write-pr test results

## 2026-12-09: open-pr.py, the caller's tool to open the pull request (unit only, no trials)

The owner ("go"), after a task's pull request showed an empty sidebar: `scripts/open-pr.py` opens or updates the pull request with `gh` and sets its milestone, labels, project and assignee from the task's issue; it refuses, with no call to GitHub, unless `check-pr.py` is at `FAILS: 0` and the branch is on origin. Unit: `test_open_pr.py` 7 tests (fake `gh`, no network); the write-pr suite 45 tests, all OK (250 s); plan-tasks' suite 36 tests, all OK. Each row was shown to fail with the script broken on a scratch copy: no update path (`test_updates_the_open_one…`, `test_a_second_run…`), milestone not set, labels not set, project add skipped, assignee skipped, a reviewer requested, project added again on a second run, the `check-pr.py` gate off, the origin gate off. No trial run; open-pr.py has not been run against live GitHub.

## 2026-12-09: the Why closes the task's issue instead of listing the tasks (unit only, no trials yet)

The owner: "use GitHub Projects, Milestones, Issues, etc to track all this instead of putting the entire list in every PR description". The Why is one line on what the task gives the milestone, then `Milestone: M<N> — <name>` and `Closes #<N>`, N the task's issue in plan-tasks' `issues.md`. `check-pr.py` lost the checklist checks (every task listed, this task and the merged ones ticked); the `why:` check now wants the line, the milestone line and no checklist; the new `closes:` check wants one `Closes #<N>` line, the task's. A missing `issues.md`, or one with no line for the task, is a `Missing:` input. Unit: `test_check_pr.py` 23 tests, `test_grade.py` 11, `test_finish.py` 4, all OK; each new check was shown to fail with the check switched off on a copy (`closes:` for another issue, none, two; the two `Missing:` lines). The cases' `setup.py` writes an `issues.md` for each (T<k> is issue #<10 + k>) and the fixtures' Why carries it. No trial run on the new form: one try per case, new arm, is estimated at about $0.40 (the last, `v2`, was $0.41 for seven cases; the Why is shorter, and the reply reads one more file).

## December 9th, 2026: rebuilt to the owner's approved template (Why with the task checklist, What, How to check)

`check-pr.py` keeps the title, the Why checklist (every task of the milestone in tasks.md's order; this task and the merged ones ticked), the What bullets (twelve words at most; no backticks, file names, paths or function names), How to check, private information and the changes file. The numbers, tests, components and claims checks went with the sections they belonged to. The unit suites pass (`test_check_pr.py`, `test_finish.py`, `test_grade.py`). `run.sh` has not been run on the new form: the model trials of the cases are still to do.

Earlier runs (the by-area form, now replaced) are not carried over.

## 2026-12-09: the Why / What / How to check template

`2026-12-09-v2`, 1 try per case: 3 of 7 ($0.41). All four misses were the grader's: three replies printed paths from inside `case/` (`File: tasks/T2/pr.md`, `Missing: tasks/…`), which the grader didn't match; one revise fact looked for the phrase "cup 3, then tea 1" instead of the values. The grader now reads a path from the trial or the case folder as the same file (a row proving it), and the revise fact looks for "cup 3" and "tea 1". Regraded on the saved trials: 7 of 7.

`2026-12-09-v3`, after Why became one line, the milestone and `Closes #N` (tasks tracked as GitHub issues), 1 try per case: 7 of 7 ($0.48).
