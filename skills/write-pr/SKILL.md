---
name: write-pr
description: Write the title and description of the pull request for one built task of a milestone, once per task after write-code, from the task, its stories, write-code's report and the diff, and revise them from a reviewer's comments - a title, a Why (the milestone, and the milestone's tasks as a checklist), a What (one short plain bullet per change, saying what it does and never how or why, no file or function names) and a How to check, checked by script for what would mislead. Writes only; pushing the branch and opening the pull request stay with the caller. Use whenever a task's pull request text is written or revised.
---

# Write PR

## In
- `<tasks folder>/data/tasks.md` and `<tasks folder>/T<n>/report.md`, `validate.txt`: the task `T<n>` (its heading, `Builds:`, tests, `Components:`) and every other task of the milestone, and write-code's report on it, ready: its `check-code.py` at `FAILS: 0`, no question open, a commit.
- `<stories folder>/`: each scenario the task's tests prove, in the stories' words.
- `<system folder>/data/system.md`: the tech design, read when the diff brings in something new to the repo.
- `<plan folder>`, the milestone's number `N`, `<requirements folder>`, `<design folder>/round-<k>/`: what write-code's check reads.
- `<repo>` and `<base>`, the milestone branch: the task's branch `task/m<N>-t<n>` and its diff; the commits on `<base>` are the tasks already merged.
- When revising: `pr.md` as it left, and `<tasks folder>/T<n>/comments.md`, the reviewer's comments on it, one per line, as given.

## Out
Written in `<tasks folder>/T<n>/`, nothing pushed or opened:
- `pr.md`, in this form, for a reader who is not an engineer; the caller uses its first line as the pull request's title and the rest as its body:

```
M<N> T<n>: <the task's name as tasks.md gives it>

## Why
<the milestone and what this task is for, one line>

- [x] T1: <this task, plain words a non-engineer reads once>
- [ ] T2: <each other task of the milestone, one line each, in tasks.md's order>

## What
- <one bullet per change, one short plain line, twelve words at most, saying what the change does>
- <the last bullet says what did not change, when that is the point>

## How to check
<one or two sentences: what a person runs and what they should see>
```

  Title: `, part <k> of <m>` after the name for a part. Checklist: every task of the milestone, with this task and each task already merged on `<base>` ticked `[x]` and the rest `[ ]`. What: never how or why; no file names, function names, paths or line counts; a library only when it is the point. No session link, attribution line, home-folder or worktree path, or name or email of a person.
- `pr-changes.md`, when revising: one line per comment, `- "<the comment, as given>": <what changed, or why nothing did>`.

Returned when an input is missing or isn't ready: nothing written, and the `Missing:` lines `check-pr.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `File: <tasks folder>/T<n>/pr.md`; `Title: <its first line>`; `Changes: <tasks folder>/T<n>/pr-changes.md` when revising; `check-pr.py: <its last line>`; `Ready: yes|no`.

## Think
- What does this task make work, said so a non-engineer reads it once?
- Does each What bullet say what the change does, not how it is built or why?
- Is anything the diff leaves alone called a change?
- What would a reader assume this PR does that it doesn't, when that is the point?
- What does a person run to see it work, and what do they see?
- Is this comment a change, or a question back?

## Act
`scripts/` is this SKILL.md's folder's. Arguments, in this order: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>` (call them `<args>`).

1. Check each input against `## In`: run `python3 scripts/check-pr.py --inputs <args>`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed. This holds when revising too.
2. Read the task and its milestone's other tasks in `tasks.md`; the scenarios its tests prove, in the stories; the report; the diff, `git -C <repo> diff <the report's base sha>..<the task's branch>`, enough to say what it does; `git -C <repo> log --format=%s <base>` for the merged tasks.
3. Revising: apply each comment as its words say to `pr.md`, and keep every line no comment touches. A comment that asks rather than says changes nothing: its line in `pr-changes.md` says why, from the inputs. Write `pr-changes.md` in `## Out`'s form.
4. Write `pr.md` in `## Out`'s form. Cut any statement with no line in the inputs behind it.
5. Run `python3 scripts/finish.py <args>`: it runs `check-pr.py` and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `inputs:` return the `Missing:` lines step 1 gives;
    - `title:` the first line is the task's title;
    - `why:` a sentence, then one checklist line per task of the milestone in tasks.md's order, this task and the merged ones ticked;
    - `what:` twelve words at most per bullet; take out the file, path or function name and say what it does;
    - `how:` write how to check;
    - `private:` take out the link, attribution, path or name;
    - `changes:` one line in `pr-changes.md` for each comment.
    It is the last thing run: after any change to `pr.md` or `pr-changes.md`, run it again, every time.
6. Return what `## Out` says: its fixed lines copied from finish.py's last run as printed, never written by hand.
