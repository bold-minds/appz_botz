---
name: plan-tasks
description: Cut one milestone into tasks, each a pull request small enough to review, with every scenario in exactly one task, and end with the journeys and chaos tests that finish the milestone. Use when a milestone has its stories and no tasks, or when a comment, a changed story or a review of the milestone affects them.
arguments: [words, wants, requirements, system, milestones, milestone, stories, notes, needs, out]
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
| `words` | `words.json`, the file of everything the owner has said |
| `wants` | `wants.json`. The `sorted.json` next to it must show that everything the owner said has been sorted, apart from comments and answers on these tasks, and that nothing is waiting on an answer. Approvals are never sorted, so a `through` before the last approvals is up to date |
| `requirements` | `requirements.json`, with no `open-requirements.json` next to it |
| `system` | The technical design's folder, with `system.json`, each `api-<service>.json` and each `interface-<service>.json`, and no `open-*.json` file. The owner must have approved it in its current state |
| `milestones` | `milestones.json`. The owner must have approved it in its current state |
| `milestone` | The milestone's id, such as `M1` |
| `stories` | The milestone's `stories.json`, with no `open-stories.json` next to it. Milestone 0 has no stories, so this isn't given for it |
| `notes` | The owner's comments and answers on the tasks page, from `words notes <words> --step plan-tasks-m1`, where `m1` is the milestone's id in lower case. Empty the first time |
| `needs` | A file of `Missing: tasks:` lines that a later step reported. Usually empty |
| `out` | The milestone's folder, such as `m1/`. If it already has a `tasks.json`, that is the latest version |

Typed: `/appz:plan-tasks words=words.json wants=wants.json requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 stories=m1/stories.json notes= needs= out=m1`

## Out

The skill writes the task list and its page, and nothing else. The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/tasks.json`, followed by `Page: <out>/tasks.html`. After those, a `Took: <what it chose>. Why: <why>` line for each default the skill took, including any that `/skillz:settle-question` returned as a `default`.
- `Nothing to change: <out>/tasks.json` followed by the `Page:` line, when the tasks don't need to change. The page is still made again, and the tasks are still checked as usual.
- `Missing: <input>: <what it must hold>`, one line per problem. No files are written.
- `Q<n>: <question> Pick: <pick>`, one line per question. The questions can be the whole reply, or come after the `Page:` line.

The same questions also go in `<out>/open-tasks.json`, each with the reason for its pick. The file must match `${CLAUDE_SKILL_DIR}/open-tasks.schema.json` and contain exactly the questions in the reply. Delete it once every question is answered. When the skill asks nothing, the file shouldn't exist.

Every file the skill reads or writes is JSON, and nothing is read out of markdown. `<out>/tasks.json` must match `${CLAUDE_SKILL_DIR}/tasks.schema.json`. It contains the app's name, the milestone's id, and the milestone's tasks in the order they're built. Each task has an id, a kind, a name, what it builds, the scenarios it builds, any scenarios of its own, its journeys and chaos tests, the parts of the technical design it touches, the parts it mocks, its size in source lines, and the tasks it waits on.

- `id`: `T1`, `T2` and so on. Once the owner has approved the tasks, each task keeps its id, and a new task takes the next number. Tasks are built in the order of the list, so after a revision the ids may be out of order.
- `kind`: `foundation`; `scenarios`; `piece`, for part of a scenario that's too big for one task; `journeys`; or `change`, for something already merged that has to be different.
- `name`: the title of the task's commit and pull request, in plain words. Every task, journey, chaos test and scenario of a task's own has a name of its own, and no name contains an id or a count, such as `T3` or `part 2 of 3`. Scenarios have names, not numbers.
- `builds`: what the task builds, in plain words.
- `scenarios`: the names of the scenarios in `stories.json` that the task builds. Every scenario in `stories.json` is in a task, and in only one task that isn't merged yet. Every scenario that an unmerged task lists is in `stories.json`. A behaviour test takes its scenario's name, so the plan doesn't name tests or test files separately.
- `own`: scenarios that don't come from a story, each with a name and Given, When and Then steps like a story's scenario. The foundation has one, such as "The app opens at its address". A piece or a change has one for what it proves by itself.
- `journeys`: each has a name, the flow of the plan it follows, and the names of the scenarios it walks through, in the order a person does them.
- `chaos`: each chaos test has a name, the id of the failure in `system.json` that it tests, such as `X1`, and `named_by`, which points to where the failure is asked for. That's either a `requirement` in the plan, or the `word` and exact `quote` of the owner's answer accepting a proposal. The requirement's text, or the proposal and the answer, must mention the failure by its id or by the words `system.json` uses for when it happens. The failure says what to break and what people should see then.
- `parts`: the parts of the technical design the task touches, named the way `system.json` names them. Every part a task lists is in `system.json`, and is added in this milestone or an earlier one.
- `fakes`: each part that a later task builds and that this task mocks until then, with the id of that later task. Usually there are none.
- `lines`: how many source lines the task will change. Aim for about 300, and never go over 400 unless the task has a `limit`. Tests, test data and lock files don't count. In the foundation, the starter's files count only for the lines it changes in them, even when it moves or renames them. A task is never cut because of the tests it needs: the limit is there to keep too many features out of one review, not to limit tests.
- `limit`: only when the owner's own words lift the 400-line limit for this task. It gives the higher number of `lines`, and the `word` and exact `quote` where they said so, and the quote contains that number. write-code reads it the same way and uses it as the task's limit in place of 400. Never give a task a limit on your own, from a guess or a default.
- No task uses a term that `wants.json` rules out, not even to say the thing is left out.
- `waits`: the ids of the tasks it waits on, which are the tasks before it whose code it builds on. A task waits only on tasks before it in the list, and every task except the first waits on at least one.
- `for`: only on a `change`, which has at least one. It says what asked for the change: the id a `needs` line ends with, which is the comment or the owner's words behind it (`W13`), a requirement that's gone (`A3`), or a screen as it's drawn now (`today@5c2e90`). Otherwise it's `checks`, for red checks or a conflict.

Every task has a test: a scenario from the stories, one of its own, a journey or a chaos test. A `change` may have none when no scenario could describe it, because it redraws a screen, takes something out, or changes something nobody sees. Its `builds` then says which of these it is, and its unit tests prove it. A `foundation`, a `scenarios` task and a `piece` have no journeys and no chaos tests. A `foundation` lists no scenario from the stories, and a `piece` lists at most one. A `journeys` task lists none, and has at least one journey or chaos test.

A task counts as merged when the `t<k>/pull.json` next to `tasks.json` says `merged`, where `<k>` is the number in the task's id. That file is written right after the merge. The title of the task's pull request is in `t<k>/pr.json`.

For example, part of Chores' first milestone: "Add a chore" builds the Add a chore screen and keeps the chore, with the scenarios "A new chore shows on its day" and "A chore with no words is turned down". Last comes "Journeys through the first milestone", which waits on it. Its journey, "Someone forgets to say what the chore is, then adds it", follows the flow `add-and-finish` and walks the second scenario, then the first. Its chaos test, "The page says so while the program is down, and works once it is back", tests `X1`, because a requirement mentions it: "The page says so when the program is down."

## Think

- Where could the person get stuck, and which journey shows that they don't?

## Act

1. Check each input against `## In`, running `words approved <words> --step design-system <system>` and then `${CLAUDE_SKILL_DIR}/../plan-milestones/scripts/check_milestones.py --approved <words> <milestones> <system>` first. The second one says whether the owner's approval of the plan stands, including one that carries over to a plan that only took the technical design's names and answers. The milestones must include the milestone, the stories must have at least one scenario (milestone 0 has no stories, so they aren't given for it), and nothing can be open in the stories or the technical design. If an input is missing or not ready, or the owner hasn't approved the technical design or the plan as they are now, don't write anything. Reply with a `Missing:` line for every problem. This applies when revising too.
2. When something is missing or has changed, do what the table below says, and reply with every line that applies.

   | What happens | What the skill does |
   | --- | --- |
   | A question about the stories is still open | `Missing: stories: an answer to Q1, in open-stories.json` |
   | A flow of the plan has no scenario that walks it | `Missing: stories: a scenario for marking the added chore done; the flow add-and-finish needs it` |
   | A task needs a part that a later milestone adds | `Missing: milestones: People in M1; three scenarios give a chore to someone` |
   | A comment on a scenario | `Missing: stories: <what they said>, W18`. The stories change first, and then this skill runs again |
   | A comment that splits or joins tasks | Do what it asks, as long as every task still waits only on tasks before it and stays within 400 lines. If it wouldn't, ask a question with a pick |
   | write-code found a task too big | Its `needs` line says how far it got. Cut the task in two. The task under way keeps its id and the smaller part it has started. The other part takes the next number and goes right after it in the list, before anything that waits on both |
   | The stories changed after the owner approved the tasks | Change only what the new stories force. The owner has to approve again, because what they approved has changed |
   | A `needs` line the tasks already meet | `Nothing to change: <out>/tasks.json`, `Page: <out>/tasks.html` and `Took: <the task that meets it>. Why: <how it meets it>` |
   | The run was interrupted partway | When the skill is called again, read the answers to the questions in `open-tasks.json` from `words.json`, and carry on |

3. Merged work is never reopened.
   - A merged task keeps its entry exactly as it was. It stays in the list under its id, and its `name` is still the title of its pull request.
   - What a merged task built still counts, as a scenario built or a flow walked. Its own entry can only fail the rules about the form of the tasks, unique ids and names, the foundation, what a task waits on, and its pull request's title.
   - Anything in merged work that has to be different becomes a `change` task in the milestone under way, and its `for` is the id the `needs` line ends with. The line can come from a comment on the milestone's pull request, a screen that was drawn again (`today@5c2e90`), or a requirement that's gone (`A3`, as in `Missing: tasks: take out "A chore marked done by mistake can be put back", A3`). For red checks or a conflict on the milestone, its `for` is `checks`.
   - The `change` goes before the journeys tasks while they aren't merged, and at the end of the list once they are. If a scenario changed, the `change` lists it too.
   - When a `change` that isn't merged yet already does what's asked, add the new id to its `for`.
4. Read the app's code, if there is any, and plan only from the inputs and the code. Treat each note as a comment on a card: its `about` is the card's title or the scenario's name. When revising, change only what a comment, a `needs` line or a changed story affects, plus anything that forces. Every other task keeps its id and its wording.
5. Cut the tasks by behaviour: the foundation first, then a task for each scenario, in the stories' order. Neighbouring scenarios of one story can share a task: ones that come one after another in the story, listed in its order, never from two stories and never moved out of order to fill a task. Each task is one pull request. Don't plan unit tests, because they're written with the code.
6. The foundation is milestone 0's only task, and no other milestone has one. Always call it the foundation, never the skeleton. It copies the starter at the tag given in the technical design's `start`, and builds what `start` lists and nothing more. Once it's done, the app installs, starts and opens at its address with the least code that does that, each service exists and is empty, the test setup the technical design needs is ready, and one test opens the app and passes. Nothing a scenario asks for goes in it.
7. Whatever other tasks build on comes first, and a scenario's task also builds what its Given needs. A service that a later milestone adds comes with the first task that needs it.
8. Size each task part by part from what it changes, not from a feeling. Once earlier tasks have merged, their real sizes in source lines, and what each one contained, are the best guide. A scenario that needs more than 400 lines is built in pieces, from the inside out. Each piece proves something by itself through the running app, and the last piece's task has the scenario.
9. Build what a task depends on first, so that each task's behaviour test reaches its code through the running program once the tasks before it are in. Only when no plain order works, because the running app could reach a part only through something built later, swap the two tasks and use a mock:
   - The task that builds the way in goes first and mocks the part, and its own behaviour tests run through the real program. It lists the mock in its `fakes`, with the id of the later task.
   - The part's task comes after it. It lists the part in its `parts`, puts the real part in, removes the mock and its setting, and waits on the task with the mock, directly or through other tasks.
10. Content the app ships that depends on the owner's taste, such as the list of feeds an app starts with, is never made up in a task. A task that ships it builds from a list the owner approved first, and its `builds` says which list. If there isn't one, ask the owner, with a pick that proposes a list and says where it comes from, and the task waits on their answer.
11. Plan the journeys last, in `journeys` tasks that come after every other task except a `change`, and wait on all of them, directly or through other tasks.
    - A journey is what one person does from start to finish, across several scenarios. When something in its flow can go wrong, one of those scenarios is that thing going wrong.
    - Each journey follows one of the milestone's flows and walks the milestone's scenarios in the order a person does them: two or more of them, or the only one there is.
    - Every flow has a journey, and as many focused journeys as it needs. Each journey has a point no other journey has, no scenario is the point of two journeys, and no journey is one long walk through everything. One journey's walk is never part of another's.
    - Every scenario that shows a failure is walked by a journey. It's never the journey's last step unless it's the only one, because after it the journey shows people getting on.
    - Every failure that the requirements, the stories or the technical design name, and that people can hit, needs a way on, so nobody is left stuck. When one has no way on, don't make one up: ask the owner, as step 12 says, with a pick that proposes one. For example: `Q1: A chore added while the program is down is lost, and the page can't keep it. Keep it on the phone until the program is back? Pick: Yes`.
    - A chaos test is only for a failure that a requirement or an accepted proposal mentions. Give such a failure one chaos test, in the milestone that adds the last arrow it can come from, and point its `named_by` to that requirement or answer. A failure that nothing mentions gets no chaos test.
12. Only ask the owner about two kinds of thing. One is a choice that's hard to undo and that the stories, the technical design, the milestones and the code don't settle. If a choice is easy to undo, or one of those settles it, don't ask about it. The other is content only the owner can give, or a failure with no way on. For example: `Q1: Which chores should a new house start with? Pick: Dishes, laundry and the bins, the chores on the design's sample screens`. Merge questions that are about the same choice.
13. A comment that only asks something is a question back to the owner. It changes nothing, and goes straight to them as a question. Never ask about the order of the tasks, which scenarios share a task, how big a task is, or which tests there are. Never ask which tools to test with, and never name one, because they're the same for every app.
14. Before asking any other question, try to settle it with `/skillz:settle-question`, starting them all at once. Give each one these lines:
    - `question=`: what has to be chosen, and what the work can't do until it is.
    - `work=`: the paths to `stories`, `system` and `milestones`, plus `<out>/tasks.json` if it exists.
    - `words=`.

    Then act on what it returns:
    - `settled`: use the answer.
    - `default`: use the answer, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask the question, with the pick it suggests.
    - `returned`: add whatever its `Lacks:` line asks for, and run it one more time. If it comes back with a `New question:` the tasks depend on, settle that one once too. Don't settle any new questions that one raises.
    - If it can't run, or hands the question back twice, ask the question yourself with your own pick.
15. Write `<out>/tasks.json`. If there are open questions, write `<out>/open-tasks.json` as well.
16. Make the page and put its path in the `Page: <out>/tasks.html` line. For milestone 0, which has no stories, leave out `stories=`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/tasks.json <out>/tasks.html stories=<stories> milestones=<milestones> system=<system>/system.json words=<words>
    ```

17. The owner comments on the page or approves it when the workflow shows it to them. The approval is for the step `plan-tasks-m1`, where `m1` is the milestone's id in lower case. It covers `<stories>`, if there are any, and then `<out>/tasks.json`, because the page shows both. The workflow shows the page and records the approval. This skill never does.
    - The approved tasks are what the workflow tracks on the app's GitHub repository once appz_botz #38 is built: a GitHub milestone for the milestone, an issue for each task and a project for the app. For that, this skill gives every task an id that stays the same across revisions, so an issue can be matched to its task after a re-cut, and a name that serves as the title of its issue and its pull request. Tracking is an outward action, so it belongs to the workflow, never to this skill.
18. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_tasks.py <the file> <input>=<value> ...` directly, not through `python`, because its first line tells the shell how to run it. Quote each value so the shell passes it through unchanged, including apostrophes, backticks and `$`. Fix whatever it reports until it prints `FAILS: 0`. Then reply with the file's contents, word for word, with no code fence and nothing else.
