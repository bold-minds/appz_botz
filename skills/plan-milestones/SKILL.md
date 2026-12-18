---
name: plan-milestones
description: Cut an app into milestones in order, each leaving an app that installs, starts and does more than before, from its requirements and technical design. Use when an app's technical design is ready and it has no plan, or when a comment or a changed design bears on the plan.
arguments: [words, wants, requirements, system, notes, needs, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/plan-milestones/scripts/check_milestones.py --hook'
          once: true
---

# Plan milestones

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it is sorted up to the last word that isn't a comment or answer on the plan. Its `asked` is empty |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it |
| `system` | The technical design's folder. It holds `system.json`, its drawings, and an `api-<service>.json` for each service a numbered HTTP arrow ends at. It has no `open-*.json`. The owner approved it as it is now |
| `notes` | The owner's comments and answers on the plan, from `words notes <words.json> --step plan-milestones`. None the first time |
| `needs` | `Missing: milestones:` lines a later step gave, in a file. Usually none |
| `out` | `plan/`. Whatever is there is the last version |

Typed: `/appz:plan-milestones words=words.json wants=wants.json requirements=requirements/requirements.json system=system notes= needs= out=plan`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/milestones.json`, then `Page: <out>/milestones.html`. Then a `Took: <what it chose>. Why: <why>` line for each default it took, and for each thing it moved because the design changed.
- `Nothing to change: <out>/milestones.json`, then the `Page:` line, when nothing has to change. The page is still made again, and the plan is checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the `Page:` line.

The same questions go in `<out>/open-milestones.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-milestones.schema.json`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there.

`<out>/milestones.json` fits `${CLAUDE_SKILL_DIR}/milestones.schema.json`. It holds the app's name, its milestones in order, and what waits. Each milestone has an id, a name, what people can do after it, why it comes where it does, its requirements by id, its flows, and what it adds.

- `id`: `M1`, `M2` and so on, in order. `M0`, the start, comes first when there is one.
- There is an `M0` when `system.json`'s `start` holds something, and only then. It adds the services `start` names, and nothing else: no requirement, no flow, no arrow.
- `flows`: what people do from start to end in this milestone. At least one. Each flow has its own name.
- `adds`: the boxes and parts first built here, named as `system.json` names them.
- `arrows`: the arrows first built here, by id. A number for one between boxes, a letter for one inside a service.
- A milestone may add nothing new, when what is already there is enough.
- `waiting`: what is in no milestone, each with why.
- A requirement waits only when the owner put it off in a comment on the plan.
- A part or an arrow waits only when no milestone needs it.
- Every requirement is in one milestone, or waits. None is in two. Every id named is a real requirement.
- Every box, part and arrow of the technical design is added by one milestone, or waits. None is added twice. Nothing is named that the design doesn't have.
- Nothing is used before the milestone that builds it. A part needs its service. A connection needs both things it connects, and the part that sends or receives it. A requirement needs the part that decides it.
- The plan never uses a term `wants.json` rules out, not even to say it is left out.
- A milestone is merged when the `m<N>/pull.json` beside `<out>` says `merged`.
- A merged milestone stays as it was. The checks don't fail on it, even when a requirement or part in it is gone.
- A new requirement goes in a milestone that isn't merged, or in a new one at the end.
- `<out>/milestones.html` is made after the last change to the files it shows.

## Think

- Which parts of the technical design does this milestone need? Which arrows carry what people do in it?
- Is this answer, note or comment a choice, or a question back?

## Act

1. Check each input against `## In`. First run `words approved <words> --step design-system <system>`. If an input is missing or not ready, or the design isn't approved as it is now, write nothing. Reply a `Missing:` line for every problem. This holds when revising too.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | An API isn't written yet | `Missing: system: the API of chores-program, from /appz:design-api` |
   | The owner hasn't approved the technical design as it is now | `Missing: system: the owner's approval of the technical design`. When it changed since, add `as it is now; changed since W10: system/system.json` |
   | A question is still open in the design, an API or the requirements | `Missing: system: an answer to Q1, in open-system.json` |
   | No part decides a requirement | `Missing: system: a home for A5` |
   | A comment on the order | Change the order as they say, when the parts allow it. When they don't: `Q1: Texts need chores to be late with. Put both in milestone 1? Pick: Yes` |
   | A comment could mean two things | `Q1: "split this" on M1: by screen, or the adding apart from the list? Pick: The adding apart` |
   | The design changed after the plan was approved | Make the plan fit, with a `Took: <what moved, and where to>. Why: <why>` line for each thing moved. If `milestones.json` changed, the old approval is gone: the owner sees the page and approves again. If it didn't change, the approval stands |
   | A comment that changes what the app does | `Missing: requirements: <what they asked for>, W21`. The plan stays as it was |
   | A later step can't build a milestone as it is cut | That step's lines come in as `needs`. Cut again what they ask for, and what that forces. If `milestones.json` changed, the owner approves it again |
   | `needs` says a requirement is gone: `Missing: milestones: the plan without A3, which is gone` | Take it out of its milestone, unless that milestone is merged |
   | A `needs` line the plan already meets | `Nothing to change: <out>/milestones.json`, `Page: <out>/milestones.html` and `Took: <the milestone that meets it>. Why: <how it meets it>` |
   | The run was cut off partway | When typed again, read the answers to `open-milestones.json` from `words.json`, and go on |

3. Cut the requirements into milestones.
4. After each milestone, the app installs, starts and can be used, with only the milestones up to it. People can do something they couldn't before.
5. Put first what everything else is built on or reached through.
6. Build a part in a milestone that uses it by its end. Never build one that nothing reaches yet.
7. What a requirement's own sentence needs comes in the same milestone or earlier. "A chore, with who does it" needs people, so people come in the same milestone or an earlier one.
8. Put a requirement in the milestone that makes it true everywhere it applies.
9. Put a rule that holds everywhere where it first applies.
10. Add nothing out of habit. No fixed checklist, and nothing this app doesn't have.
11. Name each milestone, and say what people can do after it, in everyday words.
12. Never ask the order or where to cut. Pick them, and say why in each milestone. Never ask what the technical design settled.
13. Ask only what the plan can't be written without, and nothing else settles.
14. The owner talks the plan through in the session until they approve it. A change here touches much else, so each is talked through first. What they agree to comes back in `notes` as an `answer`. Its `about` says everything it changes.
15. Before asking anything, settle each question with `/skillz:settle-question`. Start them all at once. Give each one a line for each of these:
    - `question=`: what must be chosen, and what the work can't do until it is.
    - `work=`: the paths of `wants`, `requirements` and `system`, and of `<out>/milestones.json` when it is there.
    - `words=`.

    What it returns:
    - `settled`: write the answer into the plan where its question blocked.
    - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick it gives.
    - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the plan depends on, settle that once too. Don't settle the new questions that one gives.
    - If it can't run, or hands the question back twice, ask the question with your own pick.
16. When revising, change only what a comment or a changed design touches. Every other milestone keeps its number, name, requirements and flows, because later steps point to them.
17. Write `<out>/milestones.json`. While something is asked, write `<out>/open-milestones.json` too.
18. Make the page, and name it in the line `Page: <out>/milestones.html`. Give the drawings Level 1 first, then one per service in `system.json`'s order:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/milestones.json <out>/milestones.html requirements=<requirements> system=<system>/system.json drawings[]=<system>/level-1.svg drawings[]=<system>/level-2-<service>.svg
    ```

19. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_milestones.py <the file> <input>=<value> ...` as it is, never through `python`: its first line starts it. Quote each value so the shell keeps it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence and nothing else.
