---
name: write-code
description: Build one task of a milestone from its approved tasks (a frame task, one part or one attach), once per task, after plan-tasks - in its own git worktree and branch from the branch it builds on, the tests the task names written first, each run alone and seen failing on its own check, then the code until they pass, a fast loop while building and the full standard checks once at the end, one local commit, never pushed; a frame task builds what its own Builds, Parts and Tests name on the frame tasks before it, merged in: the first installs the standard checks, each puts a stand-in behind the new interfaces it names, writes the red flow tests it names and adds its components to the map of each component to its paths; a part replaces its stand-in; an attach joins two real parts; never a flow test, another task's tests or another component's code touched; a report in the task's folder, checked by script; when the tech design can't serve the task, or a test passes before its code, a question with a pick and nothing built on it. Use whenever a task of an approved milestone is built.
---

# Write code

## In
- `<tasks folder>/data/tasks.md`, from `plan-tasks`, ready and approved: its `check-tasks.py` passing, nothing open in its `decisions.md`, and the owner's approval standing for it: `check-tasks.py --approved <tasks folder>` printing `Approved: yes` (her words in `data/approved.md`, whatever they are, and `data/approved-tasks.md` byte for byte `tasks.md`). The task, `T<n>`: its heading, `Builds:`, `Tests:`, `Lines:` and `Waits on:`; each of its tests' lines in `## Tests`: its file, where it runs, the scenarios it proves.
- `<stories folder>/`: each scenario `<NN>-<n>` the task's tests prove.
- `<system folder>/data/system.md` and its `api-<service>.md` files: the task's component (its job, `Owns:`, `Interface:`) or arrow (what crosses, `Fails:`); for a frame task each component its `Builds:` names; `## Built with`, `## How it runs`, `## How it's tested`.
- `<plan folder>`, the milestone's number `N`, `<requirements folder>`, `<design folder>/round-<k>/`: what plan-tasks' check reads.
- `<repo>`, the app's git repository, and `<base>`, the branch to build on: each task this one waits on merged in (a commit `M<N> T<k>: …`, each frame task among them); for a part or attach task, the frame tasks' `components.md` at its root.
- `standard/` beside this file: the standard checks (`install.sh`, `Taskfile.yml`, `scripts/checks.sh`, the lint configs, the CI workflow), with their defaults: coverage at least `COVERAGE_MIN` (80%), and while `flows-pending.txt` names any flow, coverage below it is a warning, not a failure (a stand-in has no tests until its part task); once every flow passes, it fails; the Go lint fails a JSON tag not snake_case. `references/code.md`: how the code is written, past what the checks check.

## Out
In the repo, nothing on `<base>` and nothing pushed:
- the branch `task/m<N>-t<n>` from `<base>`, in its own worktree `<repo>-m<N>-t<n>` beside the repo;
- one commit, subject `M<N> T<n>: <the task's heading as tasks.md gives it>`, holding the task's tests (named and placed exactly as tasks.md names them) and its code. A frame task's also holds what its own `Builds:`, `Parts:` and `Tests:` name: when `<base>` has no standard checks (the first frame task), the standard checks with each spot filled and the app installing and starting as the tech design says; a stand-in behind each new interface its `Builds:` names; its flow tests, each named in the pending file (`flows-pending.txt`); and its components' lines in `components.md`, which it adds to, the lines `<base>` has staying as they are:
  ```
  # Components: <app>

  - `<component>` in `<service>`: `<path>`, `<path>`
  - shared: `<path>`, `<path>`
  ```
  one line per component the task's `Builds:` names that the milestone adds; `shared:` only for paths every task may change (a module file and its sums).

In `<tasks folder>/T<n>/`:
- `validate.txt`, written by `scripts/validate.sh`.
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
  ```
  `## Tests` holds each test the task names, or the one line `none`; a frame task's flow tests are `Green: pending`. `## Note` only when the changed lines are past 1.5 times the estimate; `## Questions` only when there is one. `finish.py` writes `## Built` below them.
- The commit changes at most 400 lines, tests included (less the standard's own files), note or not: the owner, November 19th, 2026, "Keep PRs under 400 lines of changes, tests included".

Returned when an input is missing or isn't ready: nothing written, no branch, and the `Missing:` lines `check-code.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Report: …`; `Branch: …`; `Commit: …`; `Pushed: …`; `Tests: …`; `Lines: …`; `Standard checks: …`; each question `Q<n>: <question> Pick: <pick>`; `check-code.py: <its last line>`; `Ready: yes|no`.

## Think
- Which scenario or arrow line does this test prove, and does it check exactly that, through the package's exported surface only?
- Did this test fail on what it checks, with its own name on the failing line, and not on a build error, a missing file or the app not starting?
- Did any test pass before any of its code? Then the code it would drive is already there, or the test checks nothing.
- Is each stand-in the simplest answer its interface allows, with the interface's real names and types?
- Does every path this change touches belong to the task's own components (a frame task's: the ones its `Builds:` names), its own tests or a shared path, and does it leave alone what the tasks before it built?
- Does the tech design give every interface, call and failure this task needs? If not, what one named answer would I pick?
- Is the change the smallest that makes the tests pass, near its estimate and at most 400 lines, tests included?
- Did the standard checks run on the commit as it stands, the tree clean?

## Act
`scripts/`, `standard/` and `references/` are this SKILL.md's folder's. Arguments, in this order: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>` (call them `<args>`).

1. Check each input against `## In`: run `python3 scripts/check-code.py --inputs <args>`. Unless it prints `Inputs: ready`, make no branch, write nothing, and return its `Missing:` lines as printed.
2. Read the task: its heading, `Builds:`, `Tests:`, `Lines:` and `Waits on:`; each test's line in `## Tests` and each scenario it proves in the stories; the component's job, `Owns:` and `Interface:`, or the arrow's crossing and `Fails:`, in `system.md` and its APIs; for a frame task its `Parts:` and each component its `Builds:` names, each flow its `Tests:` names; `## Built with`, `## How it runs`, `## How it's tested`; the repo at `<base>`, with what the tasks before it built, and its `components.md` when there is one; `references/code.md`. Build only from these.
3. If the tech design can't serve the task (an interface, call or failure the task needs that `system.md` and its APIs don't give, or a test that can't be written where tasks.md places it), build nothing that rests on it: write the report with its `## Questions` (step 11), commit nothing, and go to step 12. Decide anything below the design yourself, in the tech design's names.
4. Make the worktree beside the repo, its path absolute: `git -C <repo> worktree add -b task/m<N>-t<n> <the repo's absolute path>-m<N>-t<n> <base>`. Work only there.
5. Frame task only: build what this task's `Builds:`, `Parts:` and `Tests:` say, no more and none of what another frame task says; the frame tasks before it are in `<base>`, built on and left as they are.
   - Only when `<base>` has no standard checks: write the module file the tech design's language needs first, then install the standard checks: `bash standard/install.sh <worktree>`. Fill each spot it lists: `install` builds the app with the given `BUILD_FLAGS` and installs it into `PREFIX/bin` as `## How it runs` says, `start` starts it; the lint's allow-list names only the libraries `## Built with` names. Never write a Makefile.
   - Put a stand-in behind each new interface its `Builds:` names: the component's package or folder, its interface's real names and types, the simplest answer (a fixed or empty result). Wire them so the app installs and starts, and stops cleanly on an interrupt.
   - Write `components.md`, or add to the one `<base>` has: each component its `Builds:` names that the milestone adds, and the paths that are its code, each path one the commit holds. Change no line it has.
   - Its flow tests are this task's tests (step 6); name each in `flows-pending.txt`, one per line, below the lines it has.
6. Tests first. Write each test the task names, by its exact name, in the file tasks.md gives, with the tool `## How it's tested` names for its level: a part test at its component's exported surface, a black box; an attach test across its arrow with the two real components, its `what crosses` or its `how it fails`; a flow test against the installed app as people use it, headless. Write no other test, and nothing else yet but what a frame task needs to install and start.
7. Run each test alone, by one command from the worktree's root that prints its name and its result (for Go, `go test -count=1 -run '^<name>$' -v ./<package>`, with the build tag and the installed app a flow or attach test needs). See it fail on its own check: the line naming it says what it wanted and what it got. A build error, a missing file or an app that doesn't start is not its own check: fix that, never the test's assertion. Keep the command and that line for the report.
   If a test passes before any of the task's code is written, don't change it to fail and don't write the code: write the report with a question (`## Questions`) naming the test and what already does its work, with one named answer as its pick, commit nothing, and go to step 12.
8. Write the code, the smallest change that makes the tests pass, as `references/code.md` says: a part replaces its stand-in behind the same interface; an attach joins the two real components at its ends; a frame task writes nothing past step 5. Touch only the task's components' paths (`components.md`; a frame task's: the components its `Builds:` names, and the standard's files when it installs it), its own tests' files and the shared paths. Never change a flow test's file but the one a frame task writes, another task's tests, or (but in a frame task) `components.md`; a part or attach task adds no line to `flows-pending.txt` and takes a flow's line off when it passes, a frame task adds only the lines for the flow tests it writes and takes none off. While building, run `task fast` and the test at hand, again and again.
9. Run each test again by the same command and keep the line that shows it pass; a frame task's flow test stays red, `Green: pending`.
10. Commit once: `git -C <worktree> add -A && git -C <worktree> commit -m "M<N> T<n>: <heading>"`. Never push. Then run the standard checks once, on the commit: `bash scripts/validate.sh <worktree> <tasks folder>/T<n>/validate.txt`. If they fail, fix the code, `git commit --amend --no-edit`, and run it again. Never lower a threshold or skip a check to pass.
11. Write `<tasks folder>/T<n>/report.md` in `## Out`'s form: each test's command, Red and Green lines as printed; `## Note` when the change is past 1.5 times its estimate, saying why; `## Questions` when there is one.
12. Run `python3 scripts/finish.py <args>`: it writes the report's `## Built`, runs `check-code.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0 or only a question keeps it at `Ready: no`:
    - `inputs:` return the `Missing:` lines step 1 gives;
    - `form:` put the report in `## Out`'s form, its title the task's;
    - `branch:`, `commit:` one branch from `<base>`, its worktree clean, one commit with its subject; none while a question is asked;
    - `pushed:` nothing undoes a push: never push, never set an upstream;
    - `tests:` each test the task names in the report and in its file by its exact name, and no other;
    - `red:` a test that doesn't fail on its own check without the task's code: write it so it checks what its scenario says, and run it red again;
    - `green:` make the code pass the test, never the test pass the code;
    - `others:`, `scope:` put back what isn't the task's; a frame task maps each component its `Builds:` names in `components.md`, keeps the lines before it, and names each flow test it writes in the pending file, adding and taking off no other line;
    - `lines:` cut the change to what the task needs, or say why in `## Note`; past 400 lines a note doesn't do: cut it, or ask (`## Questions`) with the split as the pick;
    - `standard:` install or fill the standard checks (the first frame task does), take out the Makefile, run `validate.sh` on the commit.
    It is the last thing run: after any change to the worktree, the report or `validate.txt`, run it again, every time.
13. Return what `## Out` says: its fixed lines copied from finish.py's last run as printed, never written by hand.
