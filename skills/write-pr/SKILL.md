---
name: write-pr
description: Write the title and description of the pull request for one built task of a milestone, once per task after write-code, from the task, its stories, write-code's report and the diff, and revise them from a reviewer's comments - a title, a Why (one line on what the task gives the milestone, the milestone, and the issue the pull request closes; the tasks live as the milestone's GitHub issues, not in the description), a What (one short plain bullet per change, saying what it does and never how or why, no file or function names) and a How to check, then, after the task's staff review, one line of its counts and any question for the owner with its pick, checked by script for what would mislead. Writes only; pushing the branch and opening the pull request stay with the caller. Use whenever a task's pull request text is written or revised.
---

# Write PR

## In
- `<tasks folder>/data/tasks.md` and `<tasks folder>/T<n>/report.md`, `validate.txt`: the task `T<n>` (its heading, `Builds:`, tests, `Components:`) and the milestone's name, and write-code's report on it, ready: its `check-code.py` at `FAILS: 0`, no question open, a commit.
- `<tasks folder>/data/issues.md`, from `plan-tasks`' `publish-issues.py`: the GitHub issue of each task, one line `- T<n>: #<number> <url>`.
- `<stories folder>/`: each scenario the task's tests prove, in the stories' words.
- `<system folder>/data/system.md`: the tech design, read when the diff brings in something new to the repo.
- `<plan folder>`, the milestone's number `N`, `<requirements folder>`, `<design folder>/round-<k>/`: what write-code's check reads.
- `<repo>` and `<base>`, the milestone branch: the task's branch `task/m<N>-t<n>` and its diff.
- When revising: `pr.md` as it left, and `<tasks folder>/T<n>/comments.md`, the reviewer's comments on it, one per line, as given.
- After the task's staff review: `<tasks folder>/T<n>/staff/findings.md` from `staff-review`, and its round from `address-review --staff` (`<tasks folder>/T<n>/review-<r>/review.md`, each block's `Kind:` and `Reply:`).

## Out
Written in `<tasks folder>/T<n>/`, nothing pushed or opened:
- `pr.md`, in this form, for a reader who is not an engineer; the caller uses its first line as the pull request's title and the rest as its body:

```
M<N> T<n>: <the task's name as tasks.md gives it>

## Why
<what this task gives the milestone, one line, plain words a non-engineer reads once>

Milestone: M<N> — <the milestone's name as tasks.md's first line gives it>
Closes #<the task's issue number, from issues.md>

## What
- <one bullet per change, one short plain line, twelve words at most, saying what the change does>
- <the last bullet says what did not change, when that is the point>

## How to check
<one or two sentences: what a person runs and what they should see>

Staff review: <k> findings, <f> fixed[, <q> kept as is][, <c> your call][, <l> later].
- <each question for the owner: its block's Reply, as written, with its Pick:>
```

  The staff line and its questions close the body once the task's staff review is answered (every block of its round with a Kind and a Reply), and only then: the counts are the round's Kinds (fix, question, owner's call, later; a part only when not zero), a question each block whose Reply holds `Pick:`; `Staff review: nothing found.` when findings.md says `Nothing.`. Nothing else of the staff review goes in the description.

  Title: `, part <k> of <m>` after the name for a part. Why: no list of the milestone's tasks (the milestone's issues hold them); `Closes #<N>` names this task's issue only, and for a part, the issue of the part. What: never how or why; no file names, function names, paths or line counts; a library only when it is the point. No session link, attribution line, home-folder or worktree path, or name or email of a person.
- `pr-changes.md`, when revising: one line per comment, `- "<the comment, as given>": <what changed, or why nothing did>`.

Pushing the branch and opening the pull request stay with the caller, and `scripts/push-as-app.py` and `scripts/open-pr.py` are the caller's tools for them; write-pr itself never runs either:
- `python3 scripts/push-as-app.py <repo dir> <owner>/<name> <task branch> [--force]` pushes the branch as the GitHub App (a token for that one repository in a one-off header, never saved in `.git/config` or a remote URL; `--force` leases on the branch's current commit). With no App configured it is a plain `git push origin`.
- `python3 scripts/open-pr.py <args> <owner>/<name> <task branch> [--ready]`, run after the branch is pushed and `finish.py` says `Ready: yes`. It opens the pull request as a draft, or updates the one open (leaving it draft or ready), and sets its milestone, labels, project and assignee from the task's issue, never pushing and requesting no review; `--ready` then marks it ready for review and requests the signed-in gh user's review, and refuses while the task's staff review is there and not answered. With the App configured every call runs on its repository-scoped token, so the pull request shows the bot as author (`Author: <slug>[bot]`), and the signed-in gh user is assigned and, with `--ready`, requested as reviewer; with none it falls back to the signed-in user (`Author: <login> (no App: the signed-in gh user)`), no reviewer. It prints `Draft: yes|no` and `Reviewer: <login>|none`.

The App is configured in `~/.config/appz/app.json` (`{id, slug, client_id, key, owner}`; `key` is the path to the PEM, mode 0600), or the file `APPZ_APP` names; no file means no App. `scripts/app_token.py <owner>/<name>` checks it (it prints no token unless `--env`). Once per repository the caller runs `python3 scripts/app_identity.py <repo dir>`, which sets that repository's local git identity to the bot (`user.name` `<slug>[bot]`, `user.email` `<bot user id>+<slug>[bot]@users.noreply.github.com`), so the commits write-code makes show the bot as author.

Returned when an input is missing or isn't ready: nothing written, and the `Missing:` lines `check-pr.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `File: <tasks folder>/T<n>/pr.md`; `Title: <its first line>`; `Changes: <tasks folder>/T<n>/pr-changes.md` when revising; `check-pr.py: <its last line>`; `Ready: yes|no`.

## Think
- What does this task give the milestone, said so a non-engineer reads it once?
- Does each What bullet say what the change does, not how it is built or why?
- Is anything the diff leaves alone called a change?
- What would a reader assume this PR does that it doesn't, when that is the point?
- What does a person run to see it work, and what do they see?
- Is this comment a change, or a question back?

## Act
`scripts/` is this SKILL.md's folder's. Arguments, in this order: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>` (call them `<args>`).

1. Check each input against `## In`: run `python3 scripts/check-pr.py --inputs <args>`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed. This holds when revising too.
2. Read the task in `tasks.md` and its issue number in `issues.md`; the scenarios its tests prove, in the stories; the report; the diff, `git -C <repo> diff <the report's base sha>..<the task's branch>`, enough to say what it does.
3. Revising: apply each comment as its words say to `pr.md`, and keep every line no comment touches. A comment that asks rather than says changes nothing: its line in `pr-changes.md` says why, from the inputs. Write `pr-changes.md` in `## Out`'s form.
4. Write `pr.md` in `## Out`'s form. Cut any statement with no line in the inputs behind it. After an answered staff review, end it with the staff line and its questions, from the round.
5. Run `python3 scripts/finish.py <args>`: it runs `check-pr.py` and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `inputs:` return the `Missing:` lines step 1 gives;
    - `title:` the first line is the task's title;
    - `why:` a sentence on what the task gives the milestone, the `Milestone:` line, and no checklist;
    - `closes:` one `Closes #<N>` line, N this task's issue in `issues.md`;
    - `what:` twelve words at most per bullet; take out the file, path or function name and say what it does;
    - `how:` write how to check;
    - `private:` take out the link, attribution, path or name;
    - `changes:` one line in `pr-changes.md` for each comment;
    - `staff:` the staff line's counts from the round's Kinds, a line for each question; none before the round is answered.
    It is the last thing run: after any change to `pr.md` or `pr-changes.md`, run it again, every time.
6. Return what `## Out` says: its fixed lines copied from finish.py's last run as printed, never written by hand.
