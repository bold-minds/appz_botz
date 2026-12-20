---
name: staff-review
description: Read one task's change with fresh eyes and list what a staff engineer would find weird or wrong, each with its place and why it matters. Use once a task is built, before its owner looks at it.
arguments: [repo, base, commit, stories, tasks, task, system, out]
model: opus
effort: high
context: fork
background: false
---

# Staff review

## In

| Input | What it must hold |
| --- | --- |
| `repo` | The app's clone, with both commits in it |
| `base` | The commit the task was built on, which is `base` in its `report.json` from write-code |
| `commit` | The commit the task's branch ends at, which is the last of `commits` in the same file |
| `stories` | The milestone's `stories.json`, from write-stories. Milestone 0 has no stories, so this isn't given for it |
| `tasks` | The milestone's `tasks.json`, from plan-tasks |
| `task` | The task's id |
| `system` | The technical design's folder |
| `out` | The task's folder, such as `m1/t3/` |

Typed:

```
/appz:staff-review repo=../chores-repo base=4be1f0c commit=9d2c7aa stories=m1/stories.json tasks=m1/tasks.json task=T3 system=system out=m1/t3
```

The task's report isn't an input, because what the builder says about their own work would lead the reader.

## Out

The reply is one of these and nothing else:

- `Wrote: <out>/findings.json`, such as `Wrote: m1/t3/findings.json`.
- `Missing: <input>: <what it must hold>`, one line for each problem, and nothing written. For a commit that isn't in the clone, the line is `Missing: <input>: <the commit> in <repo>`, such as `Missing: commit: 9d2c7aa in ../chores-repo`.

It never asks a question, so it writes no `open-findings.json` and doesn't run `/skillz:settle-question`.

It writes one file, `<out>/findings.json`, such as `m1/t3/findings.json`.
Its form is in `${CLAUDE_SKILL_DIR}/findings.schema.json`, and it contains:

- `commit`: the commit that was reviewed, in full.
- `findings`: one entry for each thing that is weird or wrong.
  - Each has an `id` (`F1`, `F2` and so on) that no other finding has, a `what` that says what is there, and a `why` that says why it matters to someone.
  - If you can't say why it matters, leave the finding out.
  - `file` and `line` say where it is, in the file as it is at `commit`.
  - `line` is `null` when the finding is about a whole file, and both are `null` when it is about the change as a whole.
  - Take the line number from the file itself, not from a hunk in the diff, and use the path the file has now, not the one from before a rename. Otherwise whoever answers the finding reads the wrong code.

The list is empty when nothing is weird or wrong, and that is a good answer.

`scripts/check_findings.py` checks the reply and the file. Your last step runs it, and so does the runner.

The skill makes the findings and nothing else. Answering them, writing the pull request, marking it ready, asking the owner and checking what is on GitHub all happen elsewhere.
The findings, and how they were handled, stay in the task's folder, so post nothing of the review on the pull request or anywhere else on GitHub.

## Think

- Is each finding right?

## Act

1. Check each input against `## In`. If one is missing or incomplete, don't write anything, and reply with a `Missing:` line for each problem.
2. Read the diff from `base` to `commit`, the task, the scenarios it builds and the technical design yourself, and then any file you need to understand them. Read each file as it is at `commit`.
3. You know nothing about how the change was built, so don't look for anything that would tell you.
4. Ask this question, word for word: "What would a Staff Software Engineer reviewing this PR find weird or wrong?"
5. Add nothing to the question: no list of things to look for, no checklist, no rule from an earlier review and no past comment.
6. Answer it yourself. You run in your own context, so don't start another reviewer.
7. Write `<out>/findings.json`. When things are missing or change, do what this table says.

   | What happens | What the skill does |
   | --- | --- |
   | It is typed in the session that built the task | It still starts with nothing from that session, because it runs in its own context |
   | The task has been fixed since | Nothing changes. It reads the commit it was given. Each task gets this review once, before the owner sees it |
   | It was cut off partway | When it's typed again, it reads everything again and writes the whole file |

8. Write your reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_findings.py <the file> <input>=<value> ...` directly, never through `python`, because its first line starts it. Quote each value so the shell passes it exactly as written, including any apostrophes, backticks and `$`. Fix whatever it prints until it prints `FAILS: 0`. Then reply with exactly what the file contains, with no code fence around it and nothing else.
