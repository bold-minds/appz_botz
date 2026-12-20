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
| `words` | `words.json`, the file of everything the owner has said |
| `wants` | `wants.json`. The `sorted.json` next to it must show that everything the owner said has been sorted, apart from comments and answers on these stories, and that nothing is waiting on an answer. Approvals are never sorted, so a `through` before the last approvals is up to date |
| `design` | The design folder, with `board.json` and `screens/` and no `open-board.json`. The owner must have approved it in its current state |
| `requirements` | `requirements.json`, with no `open-requirements.json` next to it |
| `system` | The technical design folder, with `system.json`, each `api-<service>.json` and each `interface-<service>.json`, and no `open-*.json` file. The owner must have approved it in its current state |
| `milestones` | `milestones.json`, with no `open-milestones.json` next to it. The owner must have approved it in its current state |
| `milestone` | The milestone's id, such as `M1` |
| `earlier` | The `stories.json` of every milestone before this one, separated by spaces. Empty for the first milestone |
| `notes` | The owner's comments and answers on these stories, from `words notes <words.json> --step write-stories-m1`. Empty the first time |
| `needs` | A file of `Missing: stories:` lines that a later step reported. Usually empty |
| `out` | The milestone's folder, such as `m1/`. If it already has a `stories.json`, that is the latest version |

Typed: `/appz:write-stories words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 earlier= notes= needs= out=m1`

## Out

The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/stories.json`. Below it, or below `Nothing to change:`, add a `Took: <what it chose>. Why: <why>` line for each default the skill took.
- `Nothing to change: <out>/stories.json`, when the stories need no changes. They still get checked as usual.
- `Missing: <input>: <what it must hold>`, one line for each problem. In this case no file is written.
- `Q<n>: <question> Pick: <pick>`, one line per question. The questions can be the whole reply, or come below the `Wrote:` or `Nothing to change:` line.

The same questions also go in `<out>/open-stories.json`, each with its pick and the reason for that pick. The file follows `${CLAUDE_SKILL_DIR}/open-stories.schema.json` and contains exactly the questions in the reply. Delete it once they are all answered, and don't write it when nothing is asked. Every question that a scenario's `rests` field points to must be in it.

`<out>/stories.json` follows `${CLAUDE_SKILL_DIR}/stories.schema.json`. It contains the app's name, the milestone's id and the milestone's stories. A story is one action someone takes, with a line for its normal path, a record of what changed in it, and the scenarios that try it out. Each scenario has a name, a screen, the requirements and failures it covers, what its steps are based on, and its Given, When and Then steps.

- `action`: what the person does, in the words people use, such as "Add a chore". Each story has a different action.
- `shows`: the story's normal path, in one plain line, such as "Someone adds a chore and sees it on its day".
- `changelog`: one line for each change made to the story when it was revised, saying what changed and what asked for it, such as "Feed the cat now goes to Alex, from W21". It's empty in a first version, and a revision keeps the earlier lines and adds its own after them.
- `name`: what the scenario proves, in plain words, such as "A new chore shows on its day". The name is unique across the app, including earlier milestones. Later steps refer to a scenario by its name, so keep the name when you reword the steps.
- A name never contains an id or a scenario number, such as `A4`, `M1`, `T3`, `01-3`, `part 2 of 3` or `scenario 5`.
- `screen`: the id of the screen where the scenario happens, which must be one of the screens in `board.json`. Leave it empty only for something the app does by itself, which means none of the scenario's requirements has a screen.
- `requirements`: the ids of the requirements the scenario covers. There is at least one, and each belongs to this milestone.
- Every requirement of this milestone is covered by a scenario.
- `failures`: the failure codes the scenario covers, each written as `<operationId>.<code>`, such as `add_chore.no_what`.
- Every failure code of every built endpoint is covered by a scenario, in this milestone or an earlier one. An endpoint counts as built once all its requirements are in this milestone or earlier ones. Every code a scenario lists must exist in one of the APIs.
- Part of the system breaking, such as a service being down, doesn't get a scenario, even when an API lists that failure. Such a failure is marked with an `x-failure` in the API, and a later task tests it.
- `rests`: where anything comes from that the steps say that the requirements, screens, APIs, plan and technical design don't already say. Each entry is one of three things: the owner's words, given as the id of their entry in `words.json` and an exact quote from it; a default the skill took, with the reason; or the id of a question, for as long as it is open.
- Each quote must match one of the entries under `wants` in `wants.json`, or come from a comment or answer on these stories. It can never be one that `wants.json` lists as replaced.
- When the owner said one yes to something long, such as a whole page, several wants quote that same yes, and each says in `agreed` which part of the page it comes from. Copy a want's `agreed` along with its quote, because that's how later steps know which part a scenario is based on, and a part the owner changes later doesn't take the rest of the page with it.
- A default is only ever used for wording. It never supplies a number, a limit or a behaviour. A behaviour comes from a requirement, a screen, an API, or a proposal the owner accepted, and anything else stays out. A limit for whoever builds the app, such as a timeout or a size cap, is left to the code and never becomes a scenario.
- A number in a story's `shows` or in a scenario may come only from a requirement, a screen, an API, or a quote of the owner's words in the scenario's `rests`. Leave out any number or limit that none of them gives.
- `given`, `when`, `then`: the steps, written without their keywords. When the scenario is read out, the first step of each kind gets its keyword and the rest get `And`.
- No two scenarios, in this milestone or an earlier one, have the same Given and When. Differences in case and punctuation don't count.
- No story uses a term that `wants.json` rules out, not even to say the thing is left out.

For example, the scenario "A chore with no words is turned down" on the `add-chore` screen reads: Given Sam lives in the house. When someone adds a chore for Sam and leaves what it is empty. Then the page asks what the chore is. And no chore is added. It covers `A4` and the failure `add_chore.no_what`.

## Think

- Which requirement of this milestone, and which screen, does this scenario come from?

## Act

1. Check each input against `## In`. Start by running `words approved <words> --step design-app <design>/board.json <design>/screens`, then `words approved <words> --step design-system <system>`, then `${CLAUDE_SKILL_DIR}/../plan-milestones/scripts/check_milestones.py --approved <words> <milestones> <system>`. That last one says whether the owner's approval of the plan stands, including one that carries over to a plan that only took the technical design's names and answers. If an input is missing or not ready, or the owner hasn't approved the current version of the plan, the screens or the technical design, don't write anything. Reply with a `Missing:` line for each problem. This applies when revising, too.
2. When something is missing or has changed, reply as the table below says, with every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The owner hasn't approved the plan as it is now. The same goes for the screens and the technical design | `Missing: milestones: the owner's approval of it as it is now; changed since W10: plan/milestones.json` |
   | A question is still open in an input | `Missing: system: an answer to Q1, in open-system.json` |
   | A requirement isn't in any milestone or on the plan's waiting list, such as one added after the plan was approved. You find this by comparing the plan's requirements with `requirements.json` | `Missing: milestones: a place for A8` |
   | The milestone includes a requirement that no longer exists. You find this by comparing the plan's requirements with `requirements.json` | `Missing: milestones: the plan without A3, which is gone` |
   | The API lists a failure that nothing in the app can cause | `Missing: system: what makes no_chore happen; nothing takes a chore away` |
   | Nothing anyone could do would show that a requirement is met | `Missing: requirements: what someone would see if A9 were true` |
   | A requirement needs something that a later milestone adds | `Missing: milestones: People in M1; A4 gives a chore to someone` |
   | An endpoint has no failure for something that obviously can go wrong | `Missing: system: what add_chore answers when the day has passed` |
   | A screen gives people no way to do what a requirement says | `Missing: design: a way to mark a chore not done on Today's chores` |
   | A comment could mean two things | `Q1: "simpler" on Add a chore: fewer steps, or fewer scenarios? Pick: Fewer scenarios` |
   | A comment would change what the app does | `Missing: requirements: <what they asked for>, W21`. The stories stay as they are |
   | A line in `needs` that the stories already satisfy | `Nothing to change: m1/stories.json` and `Took: <the scenario that meets it>. Why: <how it meets it>` |
   | The run stopped partway through | When it is run again, read the answers to the questions in `open-stories.json` from `words.json`, and carry on |

3. Write the stories and nothing else.
4. Notes and comments are what the owner said about a story or a scenario. Make the change they ask for, unless it would change what the app does; in that case, reply as the table says. A note or comment that only asks a question changes nothing: put the question back to the owner, with a pick.
5. When revising, change only the scenarios affected by a note, a line in `needs` or a changed input. Every other scenario keeps its name and its wording. Add a line to the story's `changelog` for each change.
6. When an answer settles a question, update the stories that were waiting on it.
7. Write a story for each action someone takes in the milestone's flows. Its `action` says what they do, in the words people used, and its `shows` says the normal path in one line.
8. Write each story's scenarios, and list in each one the requirements of the milestone that it covers.
   - A scenario is a single moment: a real situation, something a person or the app does, and what you can see as a result.
   - One scenario can cover several requirements, and one requirement can be covered by several scenarios.
   - The Given uses real names, numbers and words, the way the screens show them. "A chore" is too vague; "Sam has Feed the cat today" is right.
   - The When is an action. Opening a page counts as an action, but looking at or reading something doesn't.
   - The Then is something a person sees or the app does, so that a test can check it. A goal is never a Then.
   - Layout and how text wraps belong to the design, so no scenario mentions them. A Then describes how something looks only when a requirement asks for it.
   - Each story starts with the normal path, then covers what people obviously need, then what obviously goes wrong. What goes wrong includes doing the action twice, doing it when there is nothing to do it to, and every failure in its API that people can cause.
   - Write the scenarios for these obvious needs and failures straight away, without asking, because the owner wants each failure people plainly expect to have its own scenario. What the app does in each one comes from the requirements, the screens and the API. When the API has no answer for something that obviously can go wrong, reply with a `Missing: system:` line, as the table in step 2 says.
   - A behaviour that isn't one of these obvious needs or failures, and that no requirement, screen or API covers, goes to the owner as a proposal first, as step 9 says. Write its scenario only once they accept it. Its `rests` then quotes the answer in which they accepted it, so the scenario can be traced back to the proposal.
   - Each scenario belongs to the story whose action it tries out.
   - A result and its follow-on effect belong in one scenario, not two.
   - To show that something is saved, or that something is never sent anywhere, do something and then look. For something saved, that means closing, opening again, and seeing it is still there.
   - A scenario uses only what exists once this milestone is done, meaning what this milestone and earlier ones build. So an M2 scenario can use a chore added in M1. A screen may show a button that only works after a later milestone; leave that button out of this milestone's scenarios.
   - A scenario says only what its requirements, its screen, the APIs, the plan and the technical design support. Anything beyond that needs an entry in `rests`.
   - Leave out any number or limit that no requirement, screen, API or quote of the owner's words gives.
9. Only ask the owner about a gap that changes what people get, and only when nothing else settles it. A behaviour that isn't an obvious need or failure, and that nothing covers, goes to them as a proposal straight away and without `/skillz:settle-question`, because only the owner can accept it. For example: `Q1: When someone marks a chore done, should it move to the bottom of today's list? Pick: Yes`. Obvious needs and failures are never proposals, because step 8 writes them straight in.
10. Take a default, and say so in a `Took:` line, instead of asking about the stories themselves, how something is worded or laid out, a failure that the API or the technical design already answers, or anything else that is easy to change later. A default never adds a number, a limit or a behaviour.
11. Before asking any other question, try to settle it with `/skillz:settle-question`. The exceptions are a proposal, and a comment or note that only asks a question: those go straight to the owner. Start all the settle-question runs at once, and give each one a line for each of these:
    - `question=`: what has to be decided, and what the work can't do until it is.
    - `work=`: the paths of `wants`, `requirements`, `design`, `system` and `milestones`, and of `<out>/stories.json` if it exists.
    - `words=`.

    What to do with each result:
    - `settled`: write the answer into the stories that were waiting on the question.
    - `default`: use it, and add `Took: <the answer>. Why: <the why>` to the reply.
    - `question`: ask the owner, with the pick it suggests.
    - `returned`: add what its `Lacks:` line asks for, and run it once more. If it comes back with a `New question:` that the stories depend on, settle that one too, once. If settling it raises more new questions, don't settle those.
    - If it can't run, or returns the question twice, ask the owner yourself, with your own pick.
12. Write `<out>/stories.json`, and also `<out>/open-stories.json` if the reply asks any questions.
13. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_stories.py <the file> <input>=<value> ...` directly, not through `python`, because its first line says how to run it. Quote each value so the shell passes it through unchanged, apostrophes, backticks and `$` included. Fix whatever it reports until it prints `FAILS: 0`. Then send the file's contents as your reply, word for word, with no code fence and nothing else.
