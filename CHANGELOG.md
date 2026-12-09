# Changelog

## Unreleased

Changes of December 9th, 2026.

- `plan-tasks`: a task holds one scenario, or two that share all their new code (said in a `Shares` line); no grouping of three or more. Each part of a split scenario has a behavior test of its own, red then green in that part, and the last part proves the whole scenario. Every failure a tech-design arrow names is in the `Failures` list, with a recovery journey or a question.
- `plan-tasks`, `write-code`: e2e tests are focused, non-overlapping journeys through the milestone's flows, with a recovery journey for every listed failure, written in the milestone's last task(s) after every scenario task; chaos tests only for named failures. No test is left red or pending outside its own task: every test a task writes is green at its end.
- `write-code`: a unit test is written, and seen failing, before the code of its unit, for every code file; settings files are covered by name; the commit uses the repo's own git identity; a compiler error naming the unit counts as red; `task fast` runs on its own line while building; the reply's fixed lines are printed whole.
- `write-pr`: rebuilt to the owner's template: a title, Why (the milestone and a checklist of its tasks, this task and the merged ones ticked), What (plain bullets of twelve words at most, no file or function names), How to check. `check-pr.py` checks the checklist against `tasks.md`, the bullet length, names in What, and private information. Each e2e test is named with its flow.
- `plan-tasks`: once the owner approves the tasks, `scripts/publish-issues.py` tracks the milestone on GitHub: a Milestone `M<N>: <name>`, a label per story, an Issue per task (type `Task` when the repository has issue types, its scenarios, tests, components, size, `Waits on:` and GitHub's "blocked by" links), and one Project titled with the app's name, linked to the repository and holding every issue. It writes `issues.md`, one line `- T<n>: #<number> <url>` per task. A re-run updates by a hidden marker and never duplicates; an open issue whose task is gone is closed as not planned. The Project's built-in workflows (closed or merged moves the card to Done) can't be set by the API, so the `Project:` line says to turn them on.
- `write-pr`: the Why no longer lists the milestone's tasks (the owner: track them with GitHub Projects, Milestones and Issues instead of a list in every description). It is one line on what the task gives the milestone, then `Milestone: M<N> — <name>` and `Closes #<N>`, N the task's issue in `issues.md`. `check-pr.py` drops the checklist checks, adds `closes:` (the line names the task's issue and no other), and an `issues.md` that is missing, or has no line for the task, is a `Missing:` input.
- Test graders for `plan-tasks`, `write-pr` and `write-code` read paths as the trial printed them, from wherever the script ran.
- README: says which skills are rebuilt and tested and which are old (`build-app`, `build-story`, `design-tech`, `ship-milestone`), and that `build-app` does not yet run the rebuilt chain; install leads with the `botz` marketplace; how to run the tests and how long they take.
- `MODELS.md`: a row per rebuilt skill, with where its results are.
- CI: `.github/workflows/checks.yml` validates the plugin with `claude plugin validate --strict` and runs every unit suite on each push and pull request. The marketplace category is now `development`.

## 1.0.0 — 2026-12-08 — own repository

- Moved into its own repository, `bold-minds/appz_botz`, which is its own marketplace. Install with `claude plugin marketplace add bold-minds/appz_botz`, then `claude plugin install appz@appz`; it needs `skillz` (`bold-minds/skillz_botz`) installed too.
- Skills: `build-app`, `write-requirements`, `design-system`, `design-api`, `plan-milestones`, `write-stories`, `design-app`, `design-tech`, `plan-tasks`, `build-story`, `write-code`, `write-pr` and `ship-milestone`.
