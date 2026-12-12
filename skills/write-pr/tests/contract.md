# write-pr contract

What write-pr reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. write-pr writes the title and description of the pull request for one built task of a milestone, once per task, after write-code and before build-app pushes the branch and opens the pull request. Its input is write-code's output (its report, its branch), read as write-code's own contract (December 8th, 2026) writes it.

The chain (the owner, December 8th, 2026): `main`, then `milestone/m<N>`, then `task/m<N>-t<n>`; one task, one pull request, into the milestone branch; write-code builds and commits locally and never pushes; the caller (build-app later; for now the main session) pushes and opens the pull request with write-pr's title and body. Commit messages and pull-request bodies in public repos carry no session links and no owner name.

The owner's ruling on descriptions (December 9th, 2026): they rejected a description by area ("PR description summarizes....not describe what i can already see in code") and approved the coding plugin's template (`plugins/coding/shared/hil/templates/pr.md`): Why, with the task checklist; What, one short plain bullet per change; How to check. The checklist went on December 9th, 2026, at the owner's word: "use GitHub Projects, Milestones, Issues, etc to track all this instead of putting the entire list in every PR description"; the Why is now one line on what the task gives the milestone, then the milestone and the issue the pull request closes. The approved example was the first task of a real app: Why "Milestone 1: follow feeds and read them. This first task sets up both programs every later task builds on."; What bullets like "The Feedling program installs and starts on this computer.", "Every check runs on each pull request: lint, types, tests, coverage.", "No features yet: nothing reads or saves feeds."; How to check "Run task install, task start and task web-start, then open the site's address: you should see "Feedling" in green. Or let CI run, which does the same in a hidden browser." The limit of 400 changed lines per pull request (November 19th, 2026) is write-code's to hold; the description doesn't restate it.

## Reads

- `<tasks folder>/data/tasks.md`, from plan-tasks, and write-code's `<tasks folder>/T<n>/report.md` and `validate.txt` for the task `T<n>`: the task's heading and short name and the milestone's name (the first line); `Builds:`, the tests, `Components:`; the report's `## Built` (the branch and the base's sha, the commit, the worktree). Ready means write-code's own check passes (`check-code.py` at `FAILS: 0`), no question is open in the report, and the report names a commit.
- `<tasks folder>/data/issues.md`, from plan-tasks' `publish-issues.py` (owner, December 9th, 2026): the milestone's tasks are tracked on GitHub, a Milestone, an Issue per task and a Project board. Its lines `- T<n>: #<number> <url>` give each task's issue; the pull request closes the task's.
- `<stories folder>/`: each scenario the task's tests prove, in the stories' words.
- `<system folder>/data/system.md`: the tech design, read when the diff brings in something new to the repo.
- `<plan folder>`, `<N>`, `<requirements folder>`, `<design folder>/round-<k>/`: what write-code's check reads.
- `<repo>` and `<base>`: the task's branch `task/m<N>-t<n>` and `git diff <the report's base sha>..<branch>`; the commits' author names and emails.
- When revising: `pr.md` as it left, and `<tasks folder>/T<n>/comments.md`, the reviewer's comments on the pull-request text, one per non-blank line, as given.
- After the task's staff review (the owner: "findings stay off the PR"): `<tasks folder>/T<n>/staff/findings.md` (staff-review's) and the latest round of address-review `--staff` (`review-<r>/review.json` saying `"staff": true`, its `review.md` blocks' `Kind:` and `Reply:`).

## Writes

In `<tasks folder>/T<n>/`, nothing pushed or opened, nothing in the repository, nothing of write-code's changed:
- `pr.md`, in the approved form. The first line is the title, `M<N> T<n>: <the task's name as tasks.md gives it>` (`, part <k> of <m>` for a part); the caller uses it as the pull request's title and the rest as its body.
  - `## Why`: one line saying what this task gives the milestone, in plain words; a blank line; the line `Milestone: M<N> — <the milestone's name>` (the name as tasks.md's first line gives it); the line `Closes #<N>`, N the task's issue in issues.md. No list of the milestone's tasks: the milestone's issues hold them.
  - `## What`: one bullet per change, one short plain line of twelve words at most, saying what the change does and never how or why; no file names, paths, function names or line counts; a library only when it is the point; a last bullet saying what did not change, when that is the point.
  - `## How to check`: one or two sentences: what a person runs and what they should see.
  - No session link, attribution line, home-folder or worktree path, or name or email of a person.
  - After `## How to check`, once the staff review is answered (every block of its round with a Kind and a Reply), and only then: the line `Staff review: <k> findings, <f> fixed[, <q> kept as is][, <c> your call][, <l> later].` (the counts of the round's Kinds fix, question, owner's call and later, a part only when not zero; `Staff review: nothing found.` when findings.md says `Nothing.`), then a line `- <the Reply>` for each block whose Reply asks the owner (`Pick:`). The findings themselves never go in the description.
- `pr-changes.md`, only when revising: one line for each comment, `- "<the comment, as given>": <what changed, or why nothing did>`.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-pr.py --inputs` prints, each path as the caller gave it:
- write-code's own `Missing:` lines, as its `check-code.py --inputs` prints them;
- `Missing: <tasks folder>/T<n>/report.md: write-code's report for T<n>`;
- `Missing: <tasks folder>/T<n>/report.md: write-code's check passing; check-code.py prints FAILS: <n>`;
- `Missing: <tasks folder>/T<n>/report.md: no open question; open: <Q<n>, …>`;
- `Missing: <tasks folder>/T<n>/report.md: a commit; its ## Built says none`;
- `Missing: <tasks folder>/data/issues.md: the issue of each task, from plan-tasks' publish-issues.py`;
- `Missing: <tasks folder>/data/issues.md: a line `- T<n>: #<number> <url>` for T<n>`.

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `File: <tasks folder>/T<n>/pr.md`; `Title: <the first line of pr.md>`; `Changes: <tasks folder>/T<n>/pr-changes.md` when `comments.md` is there; `check-pr.py: <its last line>`; `Ready: yes` only when every check passes, else `Ready: no`.

## Checks

- `scripts/check-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>` (write-code's arguments), one check per rule, each FAIL starting with its kind; it checks what would mislead a reader if wrong, and nothing of wording:
  - `inputs:` each `Missing:` line `--inputs` gives;
  - `title:` pr.md is there and its first line is exactly `M<N> T<n>: <the task's name>` (`, part <k> of <m>` for a part);
  - `why:` `## Why` has a line of text, the line `Milestone: M<N> — <the milestone's name>`, and no checklist line (`- [ ]`, `- [x]`);
  - `closes:` `## Why` has exactly one line `Closes #<N>`, N the task's issue in issues.md (another number, no line, or a second `Closes` line fails);
  - `what:` `## What` has at least one bullet; each bullet is twelve words at most, has no backticks, no path (a word with a slash, other than all-capital ones such as CI/CD), no file name (`name.ext`) and no function name (`f()`, camelCase, snake_case, `pkg.Func`);
  - `how:` `## How to check` has a line of text;
  - `private:` no session link, no attribution line (`Co-Authored-By`, `Generated with`), no home-folder path, no worktree path, no name or email of a commit's author;
  - `changes:` when `comments.md` is there, `pr-changes.md` has one line `- "<comment>": <what changed>` for each comment and no line for another;
  - `staff:` once the staff review is answered, exactly one `Staff review:` line, the round's counts, and a line for each question to the owner; with no findings.md, no `Staff review:` line. `## How to check` counts only its lines before the staff line.
- `check-pr.py --inputs <the same arguments>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `scripts/finish.py` with the same arguments: the `Missing:` lines when an input is missing; else it runs `check-pr.py` and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.

## Opening (the caller's tool; owner, December 9th, 2026, "go", after a task's pull request showed an empty sidebar: milestone, project, labels, assignee)

write-pr never pushes or opens. `scripts/open-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <local repo> <base> <owner>/<name> <task branch> [--ready]` (write-pr's ten arguments, then the app's GitHub repository and the task's branch) is what the caller runs to open it, with `gh`, after pushing the branch.
- Refuses, calling GitHub not at all, unless `check-pr.py` on the task prints `FAILS: 0` and the branch is on the local repo's `origin` (it never pushes). Prints `FAIL check-pr: <what>` or `FAIL branch: <what>`, then `FAILS: 1`; exits 1.
- Opens the pull request, `<base>` <- `<task branch>`, as a draft, when none is open for that head; else updates it, only when its title, body or base differ, leaving it draft or ready as it is. Title: pr.md's first line; body: its lines from the third on (`tail -n +3`). The owner is asked only once staff-review has had its say: a draft first, ready with `--ready`.
- Sets, each only when it isn't so already: the milestone to the task's issue's (the issue from issues.md's `- T<n>: #<number> <url>`, read with `gh`); the issue's labels, added, none removed; the pull request in the Project named by issues.md's `Project: <url>` line; the authenticated user (`gh api user`) as assignee.
- Without `--ready`, requests no review. With `--ready`: marks a draft ready for review (GraphQL `markPullRequestReadyForReview`), then, with an App, requests the signed-in user's review when it isn't requested already; with no App none (the author would be the reviewer, and GitHub refuses that). `--ready` refuses, calling GitHub not at all (`FAIL staff:`), while `staff/findings.md` is there and its round isn't answered: the owner is asked only after the staff line is in the description.
- A second run changes nothing and opens no second pull request.
- Prints, each on its own line, `FAILS: <n>` last: `PR: <url>`; `Author: <login>`; `Milestone: <title, or none>`; `Labels: <names, comma-separated, or none>`; `Project: <title>`; `Assignee: <login>`; `Draft: yes|no`; `Reviewer: <login>|none` (the signed-in user when GitHub shows their review requested); `Closes: #<the task's issue>`.

Not checked by script: that open-pr.py works against live GitHub (the fake `gh` answers as GitHub's REST and GraphQL descriptions say; it has opened nothing on a real repository); that the Project's card lands in the right column.

Not checked by script: that the Why line, each bullet and How to check say true and useful things in plain words; that a bullet says what and not how or why; that a function or file is never named in a way the patterns miss; that issues.md's issue is the right one on GitHub; that the last bullet names what a reader would assume; that a comment's change is the one asked; a split part's title (no right split part has a case).
