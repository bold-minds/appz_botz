---
name: write-stories
description: Write one milestone's stories - what people do in it, as Given, When, Then scenarios with plain names that become its tests - from its requirements, screens and APIs. Use when a plan is approved and its next milestone has no stories, or when a comment or a changed design bears on them.
arguments: [words, wants, design, requirements, system, milestones, milestone, earlier, notes, needs, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/write-stories/scripts/check_stories.py --hook'
          once: true
---

# Write stories

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it shows every word of the owner's is sorted, except comments and answers on these stories, and nothing is waiting on an answer |
| `design` | The design's folder: `board.json` and `screens/`, with no `open-board.json`. The owner approved it as it is now |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it |
| `system` | The technical design's folder: `system.json` and each `api-<service>.json`, with no `open-*.json`. The owner approved it as it is now |
| `milestones` | `milestones.json`, with no `open-milestones.json` beside it. The owner approved it as it is now |
| `milestone` | Its id, such as `M1` |
| `earlier` | The `stories.json` of each milestone before this one, separated by spaces. None for the first |
| `notes` | The owner's comments and answers on these stories, from `words notes <words.json> --step write-stories-m1`. None the first time |
| `needs` | `Missing: stories:` lines a later step gave, in a file. Usually none |
| `out` | The milestone's folder, such as `m1/`. A `stories.json` there is the last version |

Typed: `/appz:write-stories words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 earlier= notes= needs= out=m1`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/stories.json`. Then a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/stories.json`, when nothing has to change. The stories are still checked as always.
- `Missing: <input>: <what it must hold>`, a line for each problem, each path as the caller gave it. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the first line of the first two.

The same questions go in `<out>/open-stories.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-stories.schema.json`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there. Every question a `rests` names is in it.

`<out>/stories.json` is JSON that fits `${CLAUDE_SKILL_DIR}/stories.schema.json`. It holds the app's name, the milestone's id, and the milestone's stories. Each story is an action and its scenarios. Each scenario has a name, a screen, the requirements and failures it shows, what its steps rest on, and its Given, When and Then steps.

- `action`: what someone does, in people's words, such as "Add a chore". No two stories have the same action.
- `name`: what the scenario proves, in plain words, such as "A new chore shows on its day". No other scenario in the app has it, here or in an earlier milestone. Later steps point to it, so it stays the same when its steps are reworded.
- A name never holds an id or numbers the scenario: not `A4`, `M1`, `T3`, `01-3`, `part 2 of 3` or `scenario 5`.
- `screen`: the id of the screen it happens on. It is a screen of `board.json`. It is empty for something the app does by itself, and only then: none of the scenario's requirements has a screen.
- `requirements`: the ids of the requirements it shows, at least one. Each is a requirement of this milestone.
- Every requirement of this milestone is shown by a scenario.
- `failures`: each failure code it shows, written `<operationId>.<code>`, such as `add_chore.no_what`.
- A scenario shows each failure code of each built endpoint, here or in an earlier milestone. An endpoint is built once all its requirements are in this milestone or earlier ones. Every code a scenario names is in an API.
- A part breaking, such as a service that is down, is not a scenario, even when an API names it. That failure has an `x-failure`, and a later task tests it.
- `rests`: what its steps say that no requirement, screen or API gives. Each is the owner's words, as a word and its exact quote. Or a default, with why. Or a question, by its id, while it is open.
- A quote is one of `wants.json`'s wants, or comes from a comment or answer on these stories. It is never one `wants.json` lists as replaced.
- `given`, `when`, `then`: the steps, each without its keyword. The first of each kind is said with its keyword, the rest with `And`.
- No two scenarios have the same Given and When, here or in an earlier milestone. Case and punctuation don't count.
- No story uses a term `wants.json` rules out, not even to say it is left out.

For example, "A chore with no words is turned down" on `add-chore`: Given Sam lives in the house. When someone adds a chore for Sam and leaves what it is empty. Then the page asks what the chore is. And no chore is added. It shows `A4` and the failure `add_chore.no_what`.

## Think

- Which requirement of this milestone, and which screen, gives this scenario?

## Act

1. Check each input against `## In`. First run `words approved <words> --step design-app <design>/board.json <design>/screens`, then `words approved <words> --step design-system <system>`, then `words approved <words> --step plan-milestones <milestones>`. If an input is missing or not ready, or the plan, the screens or the technical design isn't approved as it is now, write nothing. Reply a `Missing:` line for every problem. This holds when revising too.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

| What happens | What the skill replies |
| --- | --- |
| The plan isn't approved as it is now. The same goes for the screens and the technical design | `Missing: milestones: the owner's approval of it as it is now; changed since W10: plan/milestones.json` |
| A question is still open in an input | `Missing: system: an answer to Q1, in open-system.json` |
| A requirement is in no milestone and isn't waiting, such as one added after the plan was approved. Step one checks this | `Missing: milestones: a place for A8` |
| The milestone holds a requirement that is gone. Step one checks this | `Missing: milestones: the plan without A3, which is gone` |
| Nothing in the app can cause a failure the API names | `Missing: system: what makes no_chore happen; nothing takes a chore away` |
| Nothing anyone does could show a requirement | `Missing: requirements: what someone would see if A9 were true` |
| A requirement needs something a later milestone adds | `Missing: milestones: People in M1; A4 gives a chore to someone` |
| An endpoint has no failure for something that obviously goes wrong | `Missing: system: what add_chore answers when the day has passed` |
| A screen has no way to do what a requirement says | `Missing: design: a way to mark a chore not done on Today's chores` |
| A comment could mean two things | `Q1: "simpler" on Add a chore: fewer steps, or fewer scenarios? Pick: Fewer scenarios` |
| A comment changes what the app does | `Missing: requirements: <what they asked for>, W21`. The stories stay as they were |
| A `needs` line the stories already meet | `Nothing to change: m1/stories.json` and `Took: <the scenario that meets it>. Why: <how it meets it>` |
| The run was cut off partway | When typed again, it reads the answers to `open-stories.json` from `words.json`, and goes on |

3. It makes the stories, and nothing else.
4. Revising, notes and comments: a note or a comment is the owner's words on a story or a scenario; change it as they say. One that asks rather than says changes nothing and is settled as a question (step 12).
5. Revising changes only the scenarios that a note, a need or a changed input touches. Every other scenario keeps its name and its words.
6. Each answered question: write what it settles into the stories it blocks.
7. Stories: one per action someone takes in the milestone's flows, titled with the action in the words people used.
8. Scenarios: each one moment of behaviour, with the ids of the milestone's requirements it shows.
   - A scenario is one moment, and says behaviour only: a real situation, something someone or the app does, and what can then be seen.
   - Take each requirement of the milestone: if someone or something can do something that shows it, write the scenario.
   - A scenario may show several requirements and a requirement may be shown by several scenarios. A requirement shown in more than one place has a scenario in each story where its action is taken.
   - The Given holds real names, numbers and words, as the screens show them, taken from the screen and the requirement that give it: the real name, title or figure, not "a thing" or "some items". "A chore" is too little. "Sam has Feed the cat today" is right. A screen has the data in it; use it.
   - The When is an action someone or the app takes, never looking or reading alone. Opening a page is an action. Looking or reading isn't.
   - The Then is what someone sees, or what the app does, in words a test can check. A goal is never a Then. What restates a goal, such as who it is for, what it rebuilds or where it keeps things, is no Then.
   - Where things sit and how text wraps belong to the design. No scenario says them. How something looks is in a Then only when a requirement says so.
   - Each story has the normal way first, then what people obviously need, then what obviously goes wrong. That means doing it twice, having nothing to do it to, and each failure its API names that people can cause.
   - A scenario sits in the story whose action it tries out, and two scenarios never test the same moment.
   - A result and then its effect is one scenario, not two: the same moment worded again or split in two is one scenario, its Then holding both.
   - Something kept, or never sent anywhere, is shown by doing something and then looking. For something kept: close, open again, and it is still there. A requirement like that is a scenario, not a line left over.
   - It shows only what exists once this milestone is done: what its requirements, flows, `after` and `adds` name. A screen may show a button that a later milestone makes work. That button is in no scenario here, even when a requirement's sentence mentions it, and a requirement this milestone carries in part is shown only in that part.
   - It says only what its requirement, screen or API gives: its behaviours, words, numbers and limits. Anything more goes in `rests`.
9. Put to the owner only what is unclear or in question: a gap that changes what people get, when nothing else settles it. For example: `Q1: Two people add the same chore for the same day. Keep both? Pick: Yes`.
10. Never ask the stories themselves. Never ask how something is worded or laid out, or a failure the API or the technical design already answers. Never ask what is easy to change later: take a default and say so in a `Took:` line.
11. Questions: each choice a story can't be written without that the requirements and screens don't settle, and each comment or note that asks; merge those about the same choice.
12. Before asking anything, settle each question with `/skillz:settle-question`, all at once, each in its own subagent (sonnet, low effort). Give each one a line for each of these:
    - `question=`: what must be chosen, and what the work can't do until it is.
    - `work=`: the paths of `wants`, `requirements`, `design`, `system` and `milestones`, and of `<out>/stories.json` when it is there.
    - `words=`.

    What it returns:
    - `settled`: write the answer into the stories where its question blocked.
    - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick it gives.
    - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the stories depend on, settle that once too. Don't settle the new questions that one gives.
    - If it can't run, or hands the question back twice, ask the question with your own pick.
13. Write `<out>/stories.json`. While something is asked, write `<out>/open-stories.json` too.
14. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_stories.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
