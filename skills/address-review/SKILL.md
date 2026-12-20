---
name: address-review
description: Sort what a review of a pull request says - the owner's comments or the fresh review's findings - into fixes, answers, the owner's calls and things for later, each with its cause and what to change or answer. Use when a pull request has new comments, or a built task has findings.
arguments: [words, findings, notes, stories, tasks, task, system, repo, out]
model: opus
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/address-review/scripts/check_review.py --hook'
          once: true
---

# Address review

## In

| Input | What it must hold |
| --- | --- |
| `words` | The app's `words.json`, which records everything the owner said |
| `findings` | The task's `findings.json`, from staff-review. Empty when the owner reviewed |
| `notes` | The owner's comments on this pull request, from GitHub and from chat, as `words notes words.json --step review-m1-t3` prints them. Empty when there are only findings. One of `findings` and `notes` is always given |
| `stories` | The milestone's `stories.json`, from write-stories. Milestone 0 has no stories, so this isn't given for it |
| `tasks` | The milestone's `tasks.json`, from plan-tasks |
| `task` | The task's id, such as `T3`. Empty for a milestone's own pull request |
| `system` | The technical design's folder |
| `repo` | The app's clone, where the branch is |
| `out` | The task's folder, such as `m1/t3/`, or the milestone's, such as `m1/`. If it already has a `review.json`, that's the latest version |

Typed:

```
/appz:address-review words=words.json findings=m1/t3/findings.json notes= stories=m1/stories.json tasks=m1/tasks.json task=T3 system=system repo=../chores-repo out=m1/t3
/appz:address-review words=words.json findings= notes=notes/review-m1-t3.json stories=m1/stories.json tasks=m1/tasks.json task=T3 system=system repo=../chores-repo out=m1/t3
```

No skills repo is given, because no skill is changed.

## Out

The reply takes these forms and has nothing else:

- `Wrote: <out>/review.json`, such as `Wrote: m1/t3/review.json`. When every comment and finding already has its item, reply `Nothing to change: <out>/review.json` instead, and the file is still checked as always.
- `Missing: <input>: <what it must hold>`, one line for each problem, and nothing written.
- `Q<n>: <question> Pick: <pick>`, one line for each question, under the `Wrote:` or `Nothing to change:` line.

Under the `Wrote:` or `Nothing to change:` line there is also a `Took: <the answer>. Why: <the why>` line for each default the skill took.

A question here is only ever about a finding, so nothing about the owner's own comment is asked in this session.
The same questions, each with the reason for its pick, go in `<out>/open-review.json`, the way every skill keeps its open questions, and that file is deleted once all of them are answered. It has a `title`, written `<the task or milestone>: the review`, and `questions`, each with its `id`, `question`, `pick` and `why`.

The skill writes `<out>/review.json`, such as `m1/t3/review.json`, or `m1/review.json` for a milestone.
It's one file for the whole review, and each run adds its items to it.
Its form is in `${CLAUDE_SKILL_DIR}/review.schema.json`, and it contains `items`, one for each finding in `<out>/findings.json` and each comment in `notes`, and no others:

- `id`: the finding's id, such as `F1`, or the comment's entry in `words.json`, such as `W12`.
- `kind`, which is one of these:
  - `fix`: something changes.
  - `question`: it's answered, and nothing changes.
    A finding that isn't right is closed this way, with a reply that says why the code stays, and isn't fixed just to be safe.
  - `call`: there are two good ways, and the owner chooses. Only the owner's own comments can be a call, because nobody would be asked about a finding.
  - `later`: it's past this task.
- A `fix` has three more fields:
  - `cause`: one plain line saying why the work came out this way, found in the code, the task, the story or the design. It isn't the comment said again. For example, "Each person's chores are read separately."
  - `starts`: where it would have had to be right. That's `code`, or the input an earlier step makes: `tasks`, `stories`, `milestones`, `system`, `requirements` or `design`. On a milestone's pull request, a fix to the code starts in `tasks`, because it becomes a task of its own.
  - `change`: what has to be true afterwards, so whoever makes it needs nothing else. For example, "Read the day's chores once and share them out by person."
- `reply`: what gets posted, for every kind except a `fix`. A fix is answered later with what write-code says it did. A reply says what is so, in plain words, for someone who won't open the diff.
  A `call`'s reply gives both ways and ends `Pick: <one of them>.`, using the words the reply used for that way.
- `issue`: for a `later`, the `title` and `why` of the issue that gets opened for it. For example, the title "Sort a day's chores by person", because "On a busy day it's hard to find your own".
- `preference`: only on one of the owner's own comments, when it says how something should always be done. A finding never has one, because a skill changes only from the owner's own words.
  Its `skill` is the skill it belongs to, written `<plugin>:<skill>` such as `appz:write-code`, or `starter` when it's about what every app starts with: its commands, its linters, its tests or its GitHub checks.
  Its `quote` is the owner's words that say it, copied exactly.

No reply and no issue mentions a skill, an id such as `T3`, `F1` or `W12`, or a path on someone's computer.

The skill sorts, and nothing else. Reading GitHub, fixing code, editing a skill or a plan, writing the pull request's description, pushing, posting, opening issues and keeping a log all happen elsewhere.
It only says there's a lasting preference.
The skill that a preference belongs to changes in the owner's own session, through write-skill, in a pull request of its own.
That never happens in this skill or in the session that fixes the code, even when the rule is the owner's own words, because the owner reviews every skill change as a pull request.

`scripts/check_review.py` checks the reply and the file. Your last step, the hook and the runner all run it.
The hook doesn't have the inputs, so only your last step and the runner check the rules that need them.

## Think

- Does this comment ask for a change, ask a question, leave two reasonable ways, or ask for what lies past this task?

## Act

1. Check each input against `## In`. If one is missing or incomplete, don't read the review or write anything, and reply with a `Missing:` line for each problem.
2. If `<out>/review.json` is there, keep the items in it as they are, and add items only for what doesn't have one yet.
   A new comment on the same thing gets a new item.
3. Read each comment with the code it's on, the task and its scenarios, and the thread above it, which is the owner's earlier notes in `notes` on the same file and line.
   Only the owner's words direct the work, and nothing is read from GitHub.
4. For each fix, ask where it would have had to be right:
   - A story that says the wrong thing starts in `stories`.
   - A part or an answer that the technical design lacks starts in `system`.
   - Work that was asked for and done badly starts in `code`.
5. A fix changes what the comment asks for, plus what that plainly needs in order to work, and nothing else.
6. When a finding has two good fixes, take the better one and say so in its `change`.
7. Decide whether each of the owner's comments has a preference:
   - A preference says how things are always to be done, such as a form or format, a library, a practice or a way of working.
   - Words that only judge this one case, such as a name or where a file goes, are a fix and nothing more, however firmly they're put.
   - The preference is what the owner said, with nothing read into it.
   - When the words could be a rule or only about this case, the item is a `call`, with both readings and a pick.
8. A slip is a fix that starts in `code` and has no preference, and its cause is one plain line.
   A slip that comes back isn't made into a test of a skill, because a list of rules for every catch never ends, and a one-off never takes one.
9. When things are missing or change, do what this table says.

    | What happens | What the skill does |
    | --- | --- |
    | Neither findings nor comments are given | Reply `Missing: notes: the owner's comments, from pull-request read` |
    | A comment could mean two things | A `call`, posted under the comment on GitHub, where they answer it, such as `Do you mean the button, or the words on it? Pick: the words.` |
    | A `call` is on a comment made in chat | It's said in chat |
    | Two comments disagree | The later one is the fix. The earlier one is a `question`, answered with which one stands |
    | A comment changes what the app does | A `fix` that starts in `requirements`, with the owner's words as its `change` |
    | A comment only says that something is good | A `question`, with a one-line reply |
    | The owner answers a `call` | The answer is a new entry, so it gets a new item. The old item stays |
    | A question on a milestone's pull request | It's answered, and no task is made for it |
    | It was cut off partway | When it's typed again, it keeps the items that are there and carries on |

10. Never ask whether a finding is right, which skill a preference belongs to, or anything the owner's earlier words in `words.json` already settle.
11. A finding becomes a question for the owner only when `/skillz:settle-question` hands it back as theirs, because acting on it, or leaving it, is hard to undo and changes what comes next.
    Run it on each such finding, all at once, with one line each for `question=` (what must be chosen, and what the work can't do until it is), `work=` (the paths of `stories`, `tasks`, `system` and `repo`) and `words=`. Then act on the result.
    For `settled`, use the answer. For `default`, use it and reply `Took: <the answer>. Why: <the why>`. For `question`, ask it with the pick it gives.
    When the result has `Would answer:` lines, add each MCP and what it would answer to the end of the `Took:` line, or of the question just before ` Pick:`.
    For `returned`, add what its `Lacks:` line asks for and run it once more. If it gives a `New question:` that the output depends on, run that once too, but not any new question that run gives.
    When it can't run, or returns a question twice, ask the question with a pick of your own.
12. Write `<out>/review.json`, and `<out>/open-review.json` if there are questions. If there are none, delete any `<out>/open-review.json`.
13. Write your reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_review.py <the file> <input>=<value> ...` directly, never through `python`, because its first line starts it. Quote each value so the shell passes it exactly as written, including any apostrophes, backticks and `$`. Fix whatever it prints until it prints `FAILS: 0`. Then reply with exactly what the file contains, with no code fence around it and nothing else.
