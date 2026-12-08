---
name: build-task
description: Build one task of a milestone's approved design (the frame, one part, or one attachment), in its own git worktree on its own branch: the tests the task lists first, each seen failing on its own check, then the code until they pass, a fast loop while building and the full standard checks once at the end, committed locally and never pushed. Never edits a flow script or another task's tests; a change one needs goes back to the caller. Works for any interface: screens, endpoints, commands or library functions. Use once per task the milestone's design lists, after the design is approved.
---

# Build task

## In
- The milestone's design, marked approved: its parts, each with its interface and rules; its arrows and what crosses each; its flows, each with its script, how the app is installed and started, and its stand-in; its `## Scenario → test` map; and its `## Tasks`.
- Which task to build, by its id in `## Tasks`.
- The milestone's stories: each scenario with its id, `<story number>-<scenario number>` (for example `03-2`).
- The app's code, with its gate (the checks every change must pass, such as CI) if it has one, and the branch to build on: the main branch, with every task this one waits on merged. Default: the main branch.
- The `skillz:settle-question` skill.

## Out
Returned to the caller:
- The task's branch and the git worktree it was built in, with its commits, committed locally and not pushed.
- The full checks' result, and how long they took.
- The code lines and the test lines this task changed, counted apart, config left out (the Taskfile, the CI workflow and any other build or CI config), summed from the rows the counting command gives, with the command.
- The questions from `skillz:settle-question`, each with its pick; each change a flow script or another task's test needs, with what it is and why, not made; and each default taken below the design, with the design line it falls under.
- This skill's Think answers, one line per question in step 12's form: the verdict, then only quotes, each with where it is. Kept apart from the work, and followed by the command that checked them and what it printed.

## Think
- Is each test I added one this task lists, named as the map names it?
- Does each test check what its scenario says?
- Does the code do only what this task lists?
- Did each listed test fail on its own check before the code that passes it was written?
- Did I leave every flow script and every other task's tests as they were?
- Did anything need a design change?
- Does every quote and claim in these answers check out by command?

## Act
1. Check each input against `## In` before anything else. If the design isn't marked approved, return to the caller that it must be approved before it is built, and build nothing. If another input is missing or falls short, return to the caller exactly what's missing and what it must contain.
2. Read the task's line in `## Tasks`: its kind, the part or arrow it builds, its tests and what it waits on. Read each listed test's scenario ids in the map, and those scenarios in the stories. Read the part's interface and rules, the arrow's call, data and errors, or, for the frame, every new interface and the flows.
3. Settle each design line the work needs changed (an interface, where a rule sits, a test's kind or name, the size well past its estimate) with `skillz:settle-question`, and return it to the caller as a question with its pick. Return each change a flow script or another task's test needs to the caller, with what and why; never make it. Stop the work that rests on the answer, go on with work that holds for every answer, and still do steps 11 to 15. Decide anything below the design yourself.
4. Make the task's branch in its own git worktree, from the branch to build on.
5. Frame, when the repo has no CI or gate: install the standard checks with `bash <the folder holding this SKILL.md>/standard/install.sh <worktree>`. Fill each spot it lists: `install` builds the app with the given `BUILD_FLAGS` and installs it as the design says (a library installs the program its flows call), and `start` starts it. Add the other frame tasks the design names (stop, update, release to test). The standard checks' `task validate` is then the gate. The standard checks cover Go and TypeScript/Svelte; settle another stack's gate through step 3.
6. Frame: put a stand-in behind each new interface, with the interface's real names and types, returning the simplest fixed answer. Wire them so the app installs, starts, and stops cleanly on an interrupt (Ctrl-C).
7. Frame: write the flow scripts `## Flows` gives, each flow and variant a test of its own, named as the map names it, the stand-in only at the outside edge. Start the app the way the design says, and stop it with an interrupt, not a kill: a killed app writes no coverage. Install the build, run them, and see each fail on its own check (its message says what it wanted and what it got), not on install or start. Name each in `flows-pending.txt`, one per line, so the checks expect it red until its parts are in.
8. Part: write the part's listed tests at its interface, the part a black box (only what it exports). Run each and see it fail on its own check, against the stand-in or the missing code. Then write the part behind the same interface, replacing its stand-in, until they pass.
9. Attach: write the listed attach tests (with the standard checks, tagged `attach`), the two real parts across the arrow: the main case, and how an error crosses it. Run each and see it fail on its own check, then wire the parts until they pass.
10. Write only the tests the task lists, each named as the map names it, with a comment carrying its scenario ids (for example `// 03-2`). While building, run `task fast` and the one test at hand. When a flow on the pending list passes after your change, take its line off.
11. Evaluate the work against each `## Think` question and fix what fails one.
12. Write the answers to a file beside the worktree, in the form step 13's script prints when run with no arguments. Quote:
   - Listed: the task's `## Tasks` line, and each added test's map line.
   - Check: each scenario's story line, then the test lines checking each step it names.
   - Only the task: each changed file, committed or not, from a saved file list, beside the design line naming what it builds.
   - Red first: each listed test's failing output line, from a run saved before its code.
   - Left as they were: the output of the diff or search over the flow scripts and other tasks' tests.
   - Design change: the task's `## Tasks` line, with an output line measuring the changed lines against its estimate. A number well past it makes it `Yes`, settled through step 3.
   - Not reached: what was checked and what stopped it.
   - The last: `«FAILS: 0»` from step 13's final run.
13. Write a tests file beside the answers, one name per line of each test this task adds, from a command against the base. Run `python3 <the folder holding this SKILL.md>/scripts/check-answers.py <answers file> <tests file> <base> <worktree> <design> <task id>`, saved as its usage shows. Fix each FAIL, and run it again until it prints `FAILS: 0`. Then confirm by reading that each test line checks the step of the scenario it is beside.
14. Commit locally and leave the branch unpushed. Run `task validate` once, timed, its output saved beside the worktree, in one command starting `test -z "$(git status --short)" && git rev-parse HEAD`; confirm the HEAD it prints is your last commit. Take the line counts from `git diff --numstat <base>...HEAD`, summed by command into code, test and config.
15. Return only what `## Out` lists. Start with the Think answers: the checked file copied whole into a fenced block, then step 13's last check run, command and output, in a second block. Then the branch, worktree and commits, the checks' result and time, the code and test lines with the command, each question with its pick, each change returned, and each default taken.
