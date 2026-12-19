---
name: write-pr
description: Write the title and description of a pull request for one built task or a finished milestone - why, what in short plain lines, and how to check it. Use when a task is built or a milestone's tasks are all merged, and again when fixes changed what it does.
arguments: [milestones, milestone, stories, tasks, task, report, issue, repo, out]
model: sonnet
effort: low
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/write-pr/scripts/check_pr.py --hook'
          once: true
---

# Write a pull request

## In

| Input | What it must hold |
| --- | --- |
| `milestones` | `milestones.json`, from plan-milestones |
| `milestone` | The milestone's id, such as `M1` |
| `stories` | The milestone's `stories.json`. Milestone 0 has no stories, so this isn't given for it |
| `tasks` | The milestone's `tasks.json`, from plan-tasks |
| `task` | The task's id, such as `T3`. Empty for a milestone |
| `report` | The task's `report.json` from write-code, with no `open-report.json` next to it. Empty for a milestone |
| `issue` | The number of the task's issue on GitHub. Empty for a milestone, or when the task has no issue |
| `repo` | The app's own clone, where the task's branch is |
| `out` | The task's folder, such as `m1/t3/`, or the milestone's, such as `m1/`. If it already has a `pr.json`, that's the latest version |

Typed, from the app's folder:

```
/appz:write-pr milestones=plan/milestones.json milestone=M1 stories=m1/stories.json tasks=m1/tasks.json task=T3 report=m1/t3/report.json issue=12 repo=../chores-repo out=m1/t3
/appz:write-pr milestones=plan/milestones.json milestone=M1 stories=m1/stories.json tasks=m1/tasks.json task= report= issue= repo=../chores-repo out=m1
```

## Out

The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/pr.json`, such as `Wrote: m1/t3/pr.json`.
- `Nothing to change: <out>/pr.json`, when nothing has to change, followed by `Took: <what already meets it>. Why: <how it meets it>`. The file is still checked as always.
- `Missing: <input>: <what it must hold>`, one line for each problem. Nothing is written.

It never asks, so there is never an `open-pr.json`. Everything it writes comes from its inputs.

It writes one file, `<out>/pr.json`, such as `m1/t3/pr.json` for a task or `m1/pr.json` for a milestone. Its form is in `${CLAUDE_SKILL_DIR}/pr.schema.json`, and it contains:

- `title`: the task's `name`, or the milestone's, with no id or part in front of it or after it. For example, "Add a chore and see it on its day".
- `why`: one sentence saying what people or the app would lack without it. For example, "The page shows nothing until someone can add a chore." It has no list of the milestone's tasks, because the milestone's issues hold them, and no line for the milestone, because GitHub shows the milestone next to the description.
- `what`: one to eight lines saying what it does, never how it's built or why, with at most twelve words in a line. For example, "Anyone can add a chore for a person and a day." and "A chore with no words is turned down."
- `check`: one or two sentences saying what a person runs or does, and what they should see. This is the only place a command may appear. For example, "Run `task run`, open the page, add a chore for Sam, and see it under Sam's name."
- `closes`: the number of this task's issue only, such as 12, or `null` when there's no issue.

Write it for someone who isn't an engineer, to be read once. The title, the why and the what have no backticks, path, file name or name from code (`a()`, `a_b`, `aB`, `a.B`), though a product's name, such as GitHub or Node.js, is fine, and so is a word with a slash that isn't a path, such as CI/CD or 24/7. Give no line counts, and name a library only when the library is the point.

A reviewer acts on every fact in the file, so each one has to be true. A file named in `check` is one the branch changes, given by its path in the repo or by its name. When you name a scenario, a test or a journey, put its exact name in double quotes, as the stories, the tasks or the report write it. A number of commits, fixes or libraries is the number the report lists.

Call nothing a change that the change leaves alone. When a reader is likely to assume it does something it doesn't, a line of `what` says so, and the last line may say what didn't change when that's the point.

Nothing in the file is a link, except that `check` may give an address on the reader's own machine. It also has no attribution or session link, home-folder or worktree path, email, or id such as `T3`, `A4` or `W12`. It has no name or email of anyone who made a commit on the task's branch since its base, or on the milestone's branch, except in the title, which is the name exactly even when a committer's name is part of it. It doesn't mention Claude or a skill by name, and it has no dated ruling or quote of the owner.

A later step builds the pull request's description from the file:

```
## Why
The page shows nothing until someone can add a chore.

Closes #12

## What
- Anyone can add a chore for a person and a day.
- Today's page lists everyone's chores.
- A chore with no words is turned down.

## How to check
Run `task run`, open the page, add a chore for Sam, and see it under Sam's name.
```

Don't write the fresh review's line, such as `Fresh review: 2 found, 1 fixed, 1 left as it was.`, because code counts it and adds it once the review is done. The review's findings stay off the pull request.

The skill never pushes, opens a pull request or handles the app's bot, tokens or git identity, which a later step does. The workflow stops for the owner to review the pull request, and merges it once they approve. This skill never does either.

It doesn't revise its wording from comments. A comment on the description is a comment like any other, and it goes to the step that sorts comments.

## Act

1. Check each input against `## In`, after running `git -C <repo> fetch origin`. If an input is missing or incomplete, don't write anything, and reply with a `Missing:` line for each problem.
2. The task's branch is named `task/m<N>-t<n>`, and the milestone's is `origin/milestone/m<N>`. When things are missing or change, do what this table says.

   | What happens | What the skill replies |
   | --- | --- |
   | A question about the code is still open | `Missing: report: an answer to <the question's id>, in open-report.json` |
   | The branch has commits the report doesn't list | `Missing: report: the branch's last commit, <its short hash>` |
   | A milestone has a task that isn't merged, meaning no commit on the milestone's branch on GitHub has the task's `name` as its title | `Missing: tasks: <the task's id>, <its name>, merged` |
   | The fixes changed nothing people see | `Nothing to change: <out>/pr.json` and `Took: the description as it is. Why: the fixes change how the list is read, not what people see`, with the reason that fits these fixes |
   | The run was cut off partway | When typed again, it writes the file again |

3. For a task, read what it does from the diff (`git -C <repo> diff <the report's base> task/m<N>-t<n>`), its scenarios and the report, not from the task's plan. Cut any statement or line with nothing in the inputs behind it.
4. For a milestone, take the why from the milestone's `after`, saying what people can do now. Write one line of `what` for each thing people can do, not one for each task, and make `check` walk through one of its journeys.
5. Once every input is ready, write `<out>/pr.json`. A reply with `Missing:` lines writes nothing, not even part of the file. If there's one already and nothing in it has to change, leave it as it is.
6. Write your reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_pr.py <the file> <input>=<value> ...` directly, never through `python`, because its first line starts it. Quote each value so the shell passes it exactly as written, including any apostrophes, backticks and `$`. Fix whatever it prints until it prints `FAILS: 0`. Then reply with exactly what the file contains, with no code fence around it and nothing else.
