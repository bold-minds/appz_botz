# write-code contract

What write-code reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. write-code builds one task of a milestone, once per task, after plan-tasks and before build-app opens its pull request. It reads what plan-tasks, write-stories, design-system and design-api write under their contracts of December 8th, 2026, and is rebuilt the same way: built only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`. It replaces build-task and the coding plugin's write-code (owner, December 8th, 2026: "we are going to call the new one `write-code` because then it won't be confusing"); what it keeps of their standards is in `standard/` and `references/code.md`.

The owner's standing rulings this step keeps (November 19th to December 7th, 2026): tests are code, never an AI walking the app; levels part, attach and flow, each a black box at its package's exported surface; one test per scenario, at the lowest level that proves it (plan-tasks names each); tasks are frame (several when plan-tasks splits a big frame), part and attach, about 300 changed lines each, tests included, one pull request each (December 5th, 2026), and no pull request past 400 changed lines, tests included (November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"; "Let's have the 400 include tests to start with and see how it goes"); a JSON field is snake_case, browser-facing APIs included (November 19th, 2026: "snake_case for every JSON field, browser-facing APIs included"); tests first, each seen failing on its own check before the code; a task never edits a flow test or another task's tests; the standard checks run in every repo (linters per repo gate; Taskfile, never Makefile); nothing pushed or merged by the task (build-app does that later); browsers headless only.

## Reads

- `<tasks folder>/data/tasks.md`, from plan-tasks, ready and approved: plan-tasks' `check-tasks.py` passes on it (`FAILS: 0`, which holds the plan approved, the stories and the tech design ready), nothing is open in its `decisions.md`, and the owner's approval stands for it: plan-tasks' `check-tasks.py --approved <tasks folder>` prints `Approved: yes` (`data/approved.md` holds a line `- (<where>, <date>, owner) "<her words, as given>"`, whatever her words, December 8th, 2026: "milestone 1 lgtm", and `data/approved-tasks.md` is byte for byte `tasks.md` as it is now). The task: `### T<n>:` of the file, with its `Builds:`, `Tests:`, `Lines:` and `Waits on:`, and each of its tests' lines in `## Tests` (its file, where it runs, the scenarios it proves).
- `<stories folder>/`, the milestone's stories: each scenario the task's tests prove, `<NN>-<n>`.
- `<system folder>/data/system.md` and its `api-<service>.md` files: the task's component (its job, `Owns:`, `Interface:`) or arrow (what crosses, `Fails:`), for a frame task each component its `Builds:` names; `## Built with`, `## How it runs`, `## How it's tested`.
- `<plan folder>`, `<requirements folder>`, `<design folder>/round-<k>/`: as plan-tasks' check reads them.
- `<repo>`, a git repository, and `<base>`, the branch to build on: every task this one waits on merged in, each frame task among them (a commit whose subject starts `M<N> T<k>: ` in its history); for a part or attach task, `components.md` at its root (the frame tasks' map); a frame task builds on the frame tasks before it, and needs no `components.md` on `<base>`, since the first frame task that names a component writes it.
- The standard checks, `standard/` beside this skill: `install.sh`, the `Taskfile.yml`, `scripts/checks.sh`, the lint configs and the CI workflow; and `references/code.md`. Their defaults: coverage at least `COVERAGE_MIN` (80%); while the pending file names any flow, the milestone is being built and coverage below it is a warning (a stand-in has no tests until its part task); once no flow is pending, it fails (`test_standard.py`); the Go lint fails a JSON field's tag that isn't snake_case (`tagliatelle`, `test_standard.py`).

## Writes

In the repo, nothing on `<base>` and nothing pushed:
- one branch, `task/m<N>-t<n>`, from `<base>`, in its own git worktree, `<repo>-m<N>-t<n>` beside the repo;
- one commit on it, subject `M<N> T<n>: <the task's heading as tasks.md gives it>`, holding:
  - the task's tests, each named exactly as tasks.md names it, in the file it names;
  - a frame task, what its own `Builds:`, `Parts:` and `Tests:` say, on the frame tasks before it: when `<base>` has no standard checks (the first frame task), the standard checks (`standard/install.sh`, each spot it lists filled) and the app installing and starting as `## How it runs` says; a stand-in behind each new interface its `Builds:` names (its real names and types, the simplest answer); its flow tests, each named in the pending file (`flows-pending.txt`, the Taskfile's `FLOWS_PENDING`), below the lines the file has; and `components.md`, written when `<base>` has none and else added to, the lines `<base>` has unchanged:
    ```
    # Components: <app>

    - `<component>` in `<service>`: `<path>`, `<path>`
    - shared: `<path>`, `<path>`
    ```
    one line per component the milestone adds, its folders or files, each in the frame task whose `Builds:` names it; `shared:`, when there are any, the paths every task may change (a module file, its sums);
  - a part: its component's code behind the same interface, replacing its stand-in; an attach: the two real components at its ends joined;
  - nothing else: a part or attach task changes only its components' paths (an attach task's are the components at its ends, as plan-tasks reads them), its own tests' files and `shared:` paths, and may take a line off the pending file, never add one; a frame task changes only the paths of the components its `Builds:` names, its own tests' files, `shared:` paths, the pending file (adding the lines of its own flow tests, taking none off), `components.md` and, when it installs the standard checks, the standard's files; no task changes a flow test's file or another task's tests' file; only a frame task writes `components.md`.

In `<tasks folder>/T<n>/`:
- `validate.txt`, written by `scripts/validate.sh <worktree> <file>`, the standard checks run once on the commit: `HEAD: <sha>`, `Clean: yes|no`, what `task validate` printed, `Took: <n>s`, `Exit: <code>`.
- `report.md`, in this form and no other:
  ```
  # Code: <app>, Milestone <N>, T<n>: <the task's heading>

  ## Tests
  - `<test>`: `<command>`
    Red: <a line of its output, as printed, showing it fail>
    Green: <a line of its output, as printed, showing it pass> | pending

  ## Note
  <why the change is past 1.5 times its estimate>

  ## Questions
  - Q<n>: <question> Pick: <pick>

  ## Built
  ...
  ```
  `## Tests`: each test the task names, once, with the one command that runs it alone from the repo's root (it prints the test's name and its result), the line it printed before any of the task's code (Red) and after (Green); for a flow test a frame task writes, `Green: pending`; the line `none` when the task names no test. `## Note` only when the changed lines are past 1.5 times the estimate; past 400 a note doesn't do. `## Questions` only when the design can't serve the task (an interface the task needs that the tech design doesn't give), a test passed before any of its code, or the task can't be built in 400 changed lines (its pick, the split): each with one named answer as its pick; nothing is then committed. `## Built` and below are `finish.py`'s, from git and `validate.txt`: the branch and its base, the worktree, the commit or `none`, whether it is pushed, each changed file with its lines added and removed, the changed lines less the standard's own files against the estimate, and the standard checks' result.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-code.py --inputs` prints, each path as the caller gave it:
- plan-tasks' own `Missing:` lines, as its `check-tasks.py --inputs` prints them; `Missing: <tasks folder>/data/tasks.md: plan-tasks' check passing; check-tasks.py prints FAILS: <n>`; `Missing: <tasks folder>/data/decisions.md: nothing open; open: <Q<n>, …>`;
- `Missing: <tasks folder>/data/approved.md: Approved: yes from check-tasks.py --approved; it prints <its Approved: no: line>; the owner approves the tasks first`;
- `Missing: <tasks folder>/data/tasks.md: a ### T<n>: task`;
- `Missing: <repo>: a git repository with the branch <base>`;
- `Missing: <repo> <base>: T<k> merged in, a commit "M<N> T<k>: …"; T<k> is built first`;
- `Missing: <repo> <base>: components.md, the frame tasks' map of each component to its paths` (for a part or attach task).

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `Report: <tasks folder>/T<n>/report.md`; `Branch: task/m<N>-t<n> in <worktree>, from <base> at <short sha>` (or `Branch: none`); `Commit: <short sha> <subject>` (or `Commit: none`); `Pushed: no` (or `yes`); `Tests: <k>: <test>, <test>` (or `Tests: none`); `Lines: <n> changed, estimate about <e>` with `; noted` when the report has a note; `Standard checks: passed on <short sha>` (or `failed on <short sha>`, or `not run`); each question `Q<n>: <question> Pick: <pick>`; `check-code.py: <its last line>`; `Ready: yes` only when every check passes and no question is asked, else `Ready: no`.

## Checks

- `scripts/check-code.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>`, one check per rule, each FAIL starting with its kind:
  - `inputs:` each `Missing:` line `--inputs` gives;
  - `form:` report.md in the form above, its title the task's;
  - `branch:` the branch there, one commit past `<base>`'s tip at most, its worktree at `<repo>-m<N>-t<n>` on it, clean;
  - `commit:` exactly one commit, its subject `M<N> T<n>: <heading>`; none when a question is asked;
  - `pushed:` the branch with no upstream, and no remote branch holding its commit;
  - `tests:` each test the task names in the report once and no other, and in its file at the commit by its exact name (a Go test as `func <name>(`, any other as a quoted string);
  - `red:` each test seen failing on its own check: its Red line holds its name and a failure; run again by its command in a fresh checkout of `<base>` with the task's test files from the commit added (a frame task's: of the commit), it exits non-zero with a line holding its name and a failure;
  - `green:` each test of a part or attach task: its Green line holds its name and a pass; run again in a fresh checkout of the commit, it exits 0 with a line holding its name and a pass and none holding it and a failure;
  - `others:` no file changed that holds a flow test or another task's tests (tasks.md's files, less the task's own), and the pending file's lines added only by a frame task, for the flow tests it writes, and taken off only by a task other than a frame task;
  - `scope:` a part or attach task changes only its components' paths (`components.md` on `<base>`), its tests' files, `shared:` paths and the pending file; a frame task changes only the paths of the components its `Builds:` names, its tests' files, `shared:` paths, `components.md`, the pending file and, when `<base>` has no Taskfile (it installs the standard checks), the standard's files; its `components.md` is in its form, maps each component its `Builds:` names that the milestone adds to paths at the commit, keeps each line and shared path `<base>`'s has, and the pending file names each flow test the task writes;
  - `lines:` the changed lines (`git diff --numstat`, added and removed, less the standard's own files and what `install.sh` writes), tests included, at most 400, a note or not (the owner, November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"); and at most 1.5 times the estimate, else a `## Note`;
  - `standard:` the standard's Taskfile and `scripts/checks.sh` at the commit, no `FILL-ME` left, no Makefile; `validate.txt` run on the commit (`HEAD:`), clean, and passing (`Exit: 0`, nothing failed).
  With a question asked, only `inputs:`, `form:`, `commit:` (none) and `pushed:` run.
- `check-code.py --inputs <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `scripts/finish.py` with the same arguments: the `Missing:` lines when an input is, and nothing written; else it writes report.md's `## Built`, runs `check-code.py`, and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.
