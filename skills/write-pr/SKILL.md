---
name: write-pr
description: Write the title and description of the pull request for one built task of a milestone, once per task after write-code, from the task, its stories' scenarios, write-code's report and the diff, and revise them from a reviewer's comments - a clear, accurate picture a reviewer reads in a minute (what it does, what is new by component and area, which tests prove which scenario, how big, how long the checks take, and what it does not do when a reviewer would assume it does), every number copied from write-code's report and every file named one the diff changes, no session link and no name, checked by script for what would mislead. Writes only; pushing the branch and opening the pull request stay with the caller. Use whenever a task's pull request text is written or revised.
---

# Write PR

## In
- `<tasks folder>/data/tasks.md` and `<tasks folder>/T<n>/report.md`, `validate.txt`: the task `T<n>` (its heading, `Builds:`, `Behavior tests:` with each test's scenario, or in an e2e task `E2E tests:` with each test's flow and `Chaos tests:`, `Components:`, `Lines:`), and write-code's report on it, ready: its `check-code.py` at `FAILS: 0`, no question open, a commit.
- `<stories folder>/`: each scenario `<NN>-<n>` the task's tests prove, in the stories' words.
- `<system folder>/data/system.md`: the tech design, read when the diff brings in a pattern the repo didn't have.
- `<plan folder>`, the milestone's number `N`, `<requirements folder>`, `<design folder>/round-<k>/`: what write-code's check reads.
- `<repo>` and `<base>`, the milestone branch: the task's branch `task/m<N>-t<n>` and its diff.
- When revising: `pr.md` as it left, and `<tasks folder>/T<n>/comments.md`, the reviewer's comments on it, one per line, as given.

## Out
Written in `<tasks folder>/T<n>/`, nothing pushed or opened:
- `pr.md`. Its first line is the title, `M<N> T<n>: <the task's name as tasks.md gives it>` (`, part <k> of <m>` for a part); the caller uses it as the pull request's title and the rest as its body. The body is guidance, not a template: a clear and accurate picture of what the task does, what it includes and how long its checks take, in sections by area, each a few bullets. What a reviewer needs:
  - one line of what the task makes work, in the stories' words, then what a person sees or a caller gets;
  - what is new, by component (each component the task names, by its name) and by other area that changed; a dependency group naming only what is notable, with the diff's versions; the checks setup as one line of what triggers it and what it runs, never every check; a pattern new to the repo explained once (what it is, why it was chosen, how it works here, where to look);
  - the tests: each behavior test (it proves one scenario) by name with the scenario it proves and that it was seen red then green; each e2e test (it travels a milestone flow) by name with its flow, and each chaos test with the scenario it shakes, and that it passes (an e2e task writes them after the code); each unit's package or file on one line, the counts;
  - the size: the changed lines against the estimate and the limit of 400, what is left out of the count, and why when past the estimate;
  - the checks: that the standard checks passed, in the time validate.txt gives, and what CI is to run; never that CI has passed;
  - what it does not do, only where a reviewer would assume it does, and where that comes.
  Numbers come from the report; a file or folder in backticks is one the diff changes (what it leaves alone is said as a thing the PR does not do); no session link, attribution line, home-folder or worktree path, or name or email of a person.
- `pr-changes.md`, when revising: one line per comment, `- "<the comment, as given>": <what changed, or why nothing did>`.

Returned when an input is missing or isn't ready: nothing written, and the `Missing:` lines `check-pr.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `File: <tasks folder>/T<n>/pr.md`; `Title: <its first line>`; `Changes: <tasks folder>/T<n>/pr-changes.md` when revising; `check-pr.py: <its last line>`; `Ready: yes|no`.

## Think
- What does this task make work, said as the stories say it?
- What does a reviewer need to read this diff in a minute, and what is only detail they can open?
- Does each bullet change how the reviewer reads the PR?
- Which of what changed is new to the repo: a pattern, a tool, a dependency? Is it explained once, with why it was chosen?
- What would a reviewer assume this PR does that it doesn't?
- Does each number, test, file and claim come from the report, the diff or the tasks, and is nothing the diff leaves alone called new?
- Is this comment a change, or a question back?

## Act
`scripts/` is this SKILL.md's folder's. Arguments, in this order: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>` (call them `<args>`).

1. Check each input against `## In`: run `python3 scripts/check-pr.py --inputs <args>`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed. This holds when revising too.
2. Read the task in `tasks.md`; each scenario its tests prove, in the stories; the report (each behavior test with its red and green, each e2e and chaos test with its green, each unit, `## Built` with its files and lines); the diff, `git -C <repo> diff <the report's base sha>..<the task's branch>`, enough to say what each area does; the repo at `<base>` for what already exists; and `system.md` when something in the diff looks like a pattern or tool the repo didn't have.
3. Revising: apply each comment as its words say to `pr.md`, and keep every line no comment touches. A comment that asks rather than says changes nothing: its line in `pr-changes.md` says why, from the inputs. Write `pr-changes.md` in `## Out`'s form.
4. Write `pr.md`. Say what the PR does for a person or a caller, not how the code is laid out. Group what changed by component and area, a few bullets each, never a list of every file or check. Name a dependency only when it is notable. Say what the PR does not do only where a reviewer would assume it does. Cut or reword any statement with no line in the inputs behind it.
5. Run `python3 scripts/finish.py <args>`: it runs `check-pr.py` and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `inputs:` return the `Missing:` lines step 1 gives;
    - `report:` write-code's report is stale: return that to the caller, write nothing more;
    - `title:` the first line is the task's title;
    - `numbers:` copy the report's changed lines and estimate, say the limit, and the report's counts;
    - `tests:` name each behavior test with its scenario on one line, each e2e test with its flow, each chaos test with its scenario, each unit by its path;
    - `components:` mention each component the task names, in bold or backticks;
    - `claims:` take out, or say as a thing it doesn't do, a file the diff doesn't change;
    - `private:` take out the link, attribution, path or name;
    - `changes:` one line in `pr-changes.md` for each comment.
    It is the last thing run: after any change to `pr.md` or `pr-changes.md`, run it again, every time.
6. Return what `## Out` says: its fixed lines copied from finish.py's last run as printed, never written by hand.
