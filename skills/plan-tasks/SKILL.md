---
name: plan-tasks
description: Cut one milestone into tasks, each a pull request small enough to review, with every scenario in exactly one task, and end with the journeys and chaos tests that finish the milestone. Use when a milestone has its stories and no tasks, or when a comment, a changed story or a review of the milestone affects them.
arguments: [words, system, milestones, milestone, stories, notes, needs, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/plan-tasks/scripts/check_tasks.py --hook'
          once: true
---

# Plan tasks

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `system` | The technical design's folder: `system.json` and each `api-<service>.json`, with no `open-*.json`. The owner approved it as it is now |
| `milestones` | `milestones.json`. The owner approved it as it is now |
| `milestone` | Its id, such as `M1` |
| `stories` | The milestone's `stories.json`, with no `open-stories.json` beside it. Milestone 0 has no stories, so it isn't given there |
| `notes` | The owner's comments and answers on the tasks page, from `words notes <words> --step plan-tasks-m1`, where `m1` is the milestone's id in lower case. None the first time |
| `needs` | `Missing: tasks:` lines a later step gave, in a file. Usually none |
| `out` | The milestone's folder, such as `m1/`. A `tasks.json` there is the last version |

Typed: `/appz:plan-tasks words=words.json system=system milestones=plan/milestones.json milestone=M1 stories=m1/stories.json notes= needs= out=m1`

## Out

The skill makes the task list and its page, and nothing else. It replies in one of these ways, and with nothing else:

- `Wrote: <out>/tasks.json`, then `Page: <out>/tasks.html`. Then a `Took: <what it chose>. Why: <why>` line for each default it took, or that `/skillz:settle-question` returned as a `default`.
- `Nothing to change: <out>/tasks.json`, then the `Page:` line, when nothing has to change. The page is still made again, and the tasks are checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the lines of the first two ways.

The same questions go in `<out>/open-tasks.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-tasks.schema.json`. It contains the reply's questions and no others, and it is deleted once all of them are answered. When the reply asks nothing, the file isn't there. A question that is still open keeps its id when it is asked again, and a new one takes the next number.

Every file it reads or writes is JSON, and nothing is read out of markdown. `<out>/tasks.json` fits `${CLAUDE_SKILL_DIR}/tasks.schema.json`. It contains the app's name, the milestone's id, and the milestone's tasks in the order they are built. Each task has an id, a kind, a name, what it builds, the scenarios it builds, any scenarios of its own, its journeys and chaos tests, the parts of the technical design it touches, the parts it mocks, its size in source lines, and the tasks it waits on.

- `id`: `T1`, `T2` and so on. Once the owner has approved the tasks, each one keeps its id, and a new task takes the next number. Tasks are built in the order of the list, which after a revision may not be the order of their ids.
- `kind`: `foundation`; `scenarios`; `piece`, for part of a scenario too big for one task; `journeys`; or `change`, for something already merged that has to be different.
- `name`: the title of the task's commit and of its pull request, in plain words. A task, a journey, a chaos test and a scenario of a task's own each have a name of their own, and no name contains an id or a number such as `part 2 of 3`. Scenarios have names, not numbers.
- `builds`: what the task builds, in plain words.
- `scenarios`: the names of the scenarios from `stories.json` that the task builds. Every scenario in `stories.json` is in a task, and in only one task that isn't merged. Every scenario that a task not yet merged lists is in `stories.json`. A behaviour test takes its scenario's name, so no separate test name or test file is planned.
- `own`: scenarios that come from no story, each with a name and Given, When and Then steps like a story's scenario. The foundation has one, such as "The app opens at its address". A piece or a change has one for what it proves by itself.
- `journeys`: each has a name, the flow of the plan it follows, and the scenarios it walks through, by name, in the order a person does them.
- `chaos`: each chaos test has a name and the id of the failure in `system.json` it tests, such as `X1`. That failure says what to break and what people must then see.
- `parts`: the parts of the technical design the task touches, in the design's words, named the way `system.json` names them, each in its service. Every part a task lists is in `system.json`, and is added in this milestone or an earlier one.
- `fakes`: each part that a later task builds and that this task mocks until then, with the id of that later task. Usually there are none.
- `lines`: the source lines the task will change, about 300 aimed at and never over 400. Tests, test data, lock files and the files every app starts with never count, and a task is never cut for the tests it needs, because the limit keeps too many features out of one review, not tests. A `journeys` task changes app code only for a bug a journey finds, so its `lines` is most often 0.
- `waits`: the ids of the tasks it waits on: the tasks before it whose code it builds on, and a piece waits on the piece before it. A task waits only on tasks before it in the list, and every task but the first waits on at least one.
- `for`: only on a `change`, and at least one. It says what asked for the change: the id a `needs` line ends with, which is a comment or the owner's words behind it (`W13`), a requirement that is gone (`A3`), or a screen as it is drawn now (`today@5c2e90`). Or it is `checks`, for red checks or a conflict.

Every task has a test: a scenario from the stories, one of its own, a journey or a chaos test. A `change` may have none when no scenario could describe it: a screen drawn again, something taken out, or a change nobody sees. Then its `builds` says which of these it is, and its unit tests show it. A `foundation`, a `scenarios` task and a `piece` list no journeys and no chaos tests. A `foundation` lists no scenario from the stories, a `piece` at most one. A `journeys` task lists none, and has at least one journey or chaos test.

A task is merged when `t<k>/pull.json` beside `tasks.json` says `merged`, where `<k>` is the number in its id. That file is written right after the merge. The title of the task's pull request is in `t<k>/pr.json`.

For example, part of Chores' first milestone: "Add a chore" builds the Add a chore screen and keeps the chore, with the scenarios "A new chore shows on its day" and "A chore with no words is turned down". Last comes "Journeys through the first milestone", which waits on it. Its journey, "Someone forgets to say what the chore is, then adds it", follows the flow `add-and-finish` and walks the second scenario, then the first. Its chaos test, "The page says so while the program is down, and works once it is back", tests `X1`.

## Think

- Is each scenario proved by a behaviour test that runs the real app, or real components together, and never by one component alone?
- Do the parts it touches hold only what this task's scenarios need?
- Can this task fit about 300 source lines, 400 at most, or must it be built in pieces, each with a behaviour test of its own and the whole in the last piece?
- Does this task wait on every task whose code it builds on, and on nothing after it?
- Where could the person be stuck, and which journey shows they are not?

## Act

1. Check each input against `## In`. The first step checks both approvals: run `words approved <words> --step design-system <system>`, then `words approved <words> --step plan-milestones <milestones>`. Each input must be ready as `## In` says: the milestones have the milestone, the stories have at least one scenario (milestone 0 has no stories, so they aren't given there), the technical design passes `design-system`'s own check, and nothing is open in the stories or the design. If an input is missing or short, write nothing and reply a `Missing:` line for every problem. This holds when revising too.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

| What happens | What the skill replies |
| --- | --- |
| A question about the stories is still open | `Missing: stories: an answer to Q1, in open-stories.json` |
| A flow of the plan has no scenario that walks it | `Missing: stories: a scenario for marking the added chore done; the flow add-and-finish needs it` |
| A task needs a part that a later milestone adds | `Missing: milestones: People in M1; three scenarios give a chore to someone` |
| A comment on a scenario | `Missing: stories: <what they said>, W18`. The stories change first, then this skill runs again |
| A comment that splits or joins tasks | Do as they say, as long as `waits` and `lines` still hold. When they wouldn't, ask a question with a pick |
| write-code found a task too big | Its `needs` line says how far it got. A task that comes out too big is cut again: the one under way keeps its id and the smaller part it has started, and the other takes the next number and goes right after it in the list, before anything that waits on both |
| The stories changed after the approval | Change only what the new stories force. The owner approves again, because what they approved has changed |
| A `needs` line the tasks already meet | `Nothing to change: <out>/tasks.json`, `Page: <out>/tasks.html` and `Took: <the task that meets it>. Why: <how it meets it>` |
| The run was cut off partway | When typed again, it reads the answers to `open-tasks.json` from `words.json`, and goes on |

3. When something already merged has to be different, or a task is merged, run `cat ${CLAUDE_SKILL_DIR}/references/changes.md` and follow every rule it prints.
4. Read the app's code, when there is any, and build only from the inputs and the code. Read each note as a comment on its card. When revising, change only what a comment, a `needs` line or a changed story touches, and what that forces. Every other task keeps its id and its words.
5. Cut tasks by behaviour: the foundation first, then a task for each scenario, or for a few scenarios that share new code, from one story or from several. Each task is one pull request. Never plan a unit test, since unit tests are written with the code, and never a task for code that no scenario, journey or chaos test proves.
6. When the milestone is milestone 0, run `cat ${CLAUDE_SKILL_DIR}/references/foundation.md` and follow every rule it prints.
7. What other tasks build on comes first, and a scenario's task also builds what its Given needs. A service that a later milestone adds comes with the first task that needs it.
8. Size each task from what it changes, part by part, not from a feeling. Once earlier tasks have merged, their real sizes in source lines, and what each held, are the best guide. A scenario that needs more than 400 lines is built in pieces, from the inside out. Each piece proves something by itself through the running app, and the last piece's task has the scenario.
9. When a task's code can be reached through the running app only by something a later task builds, run `cat ${CLAUDE_SKILL_DIR}/references/mocks.md` and follow every rule it prints.
10. Content the app ships that depends on the owner's taste, such as the list of feeds an app ships with, is never made up in a task. A task that ships it builds from a list the owner approved first, which its `builds` names. When there is none, ask a question whose pick is a sourced proposal for the list, and the task waits on its answer.
11. Plan the journeys last. Run `cat ${CLAUDE_SKILL_DIR}/references/journeys.md` and follow every rule it prints.
12. Last come the `journeys` tasks, waiting on every other task: for each flow, as many focused journeys as it needs, each a few scenarios in the order a person does them, and no scenario the point of two. Each journey has a point no other journey has, and none is one long walk through everything. Each failure the technical design lists gets a chaos test, in the milestone that adds its last arrow.
13. Ask about only two things. One is a choice that is hard to undo and that the stories, the technical design, the milestones and the code don't settle, and otherwise it is no question. The other is content only the owner can give. For example: `Q1: Which chores should a new house start with? Pick: None`. Merge the questions that are about one choice.
14. A comment that only asks something is a question back: it changes nothing and goes straight to the owner as a question. Never ask the order of the tasks, which scenarios share a task, how big a task is, or which tests there are. Never ask which tools to test with, and never name one. They are the same for every app.
15. Every other question goes through `/skillz:settle-question` first. Start them all at once. Give each one a line for each of these:
- `question=`: what must be chosen, and what the work can't do until it is.
- `work=`: the paths of `stories`, `system` and `milestones`, and of `<out>/tasks.json` when it is there.
- `words=`.

What it returns:
- `settled`: use the answer.
- `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
- `question`: ask it, with the pick it gives.
- `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the tasks depend on, settle that once too. Don't settle the new questions that one gives.
- If it can't run, or hands the question back twice, ask the question with your own pick.

16. Write `<out>/tasks.json`. While something is asked, write `<out>/open-tasks.json` too.
17. Run `cat ${CLAUDE_SKILL_DIR}/references/page.md` and follow every rule it prints. Make the page as it says, and name it in the line `Page: <out>/tasks.html`.
18. The owner comments on the page or approves it when the workflow shows it. The approval is for the step `plan-tasks-m1`, where `m1` is the milestone's id in lower case, and covers `<stories>`, when there are any, and then `<out>/tasks.json`, because the page shows both.
19. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_tasks.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
