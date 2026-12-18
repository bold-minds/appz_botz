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
| `wants` | `wants.json`. The `sorted.json` beside it says `through` the last of those words that isn't an answer or comment about the plan, and nothing in `asked` |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it |
| `system` | The technical design's folder: `system.json`, its drawings, an `api-<service>.json` for each service a numbered HTTP arrow ends at, approved as it is now, and no `open-*.json` |
| `notes` | Comments and answers on the plan, from `words notes <words.json> --step plan-milestones`. None the first time |
| `needs` | `Missing: milestones:` lines a later step gave, in a file. Most often none |
| `out` | `plan/`. What is there already is the last version |

Typed: `/appz:plan-milestones words=words.json wants=wants.json requirements=requirements/requirements.json system=system notes= needs= out=plan`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/milestones.json`, `Page: <out>/milestones.html`, and a `Took: <what it chose>. Why: <why>` line for each default and for each thing moved because the design changed.
- When nothing has to change: `Nothing to change: <out>/milestones.json`, the page is still made again, and what is there is checked as always.
- `Missing: <input>: <what it must hold>`, a line each, and nothing written.
- `Q<n>: <question> Pick: <pick>`, a line each, alone or under the lines of the first. A pick is one named answer, never two joined by `or` or a `/` between words, but for a path or an address.
- The same questions, with why each pick, go in `<out>/open-milestones.json`, in the form `{"title", "questions": [{"id", "question", "pick", "why"}]}`, holding exactly the reply's `Q<n>:` lines, taken away once all are answered, and not there when there are none:

```json
{"title": "Chores: the milestones", "questions": [
  {"id": "Q1", "question": "Texts need chores to be late with. Put both in milestone 1?", "pick": "Yes", "why": "Nothing else is late without a chore"}]}
```

`<out>/milestones.json`:

```json
{
  "app": "Chores",
  "milestones": [
    {"id": "M0", "name": "The start",
     "after": "The app installs, starts and its checks run, with nothing in it yet",
     "why_here": "Everything after it is built on this",
     "requirements": [], "flows": [],
     "adds": ["Chores site", "Chores program"], "arrows": []},
    {"id": "M1", "name": "Today's chores on one page",
     "after": "Everyone in the house can see today's chores, add one, and mark one done or not done",
     "why_here": "Every other piece shows or uses a chore",
     "requirements": ["A1", "A2", "A3", "A4", "A7"],
     "flows": [{"name": "add-and-finish", "what": "Someone adds a chore, sees it on today's page and marks it done"}],
     "adds": ["Pages", "Chore list", "People", "Chores file"], "arrows": ["1", "2"]},
    {"id": "M2", "name": "A text at 7",
     "after": "Whoever is late gets a text at 7 in the evening",
     "why_here": "It needs chores to be late with, and numbers to text",
     "requirements": ["A6"],
     "flows": [{"name": "late-text", "what": "Someone leaves a chore undone and gets a text at 7"}],
     "adds": ["Evening texts", "Text service"], "arrows": ["3", "a", "b"]},
    {"id": "M3", "name": "Chores that repeat",
     "after": "A chore can come back every week by itself",
     "why_here": "The page is useful without it",
     "requirements": ["A5"],
     "flows": [{"name": "weekly-chore", "what": "Someone adds a weekly chore and finds it there again next week"}],
     "adds": [], "arrows": []}
  ],
  "waiting": {"requirements": [], "parts": [], "arrows": []}
}
```

- `id`: `M1`, `M2`, … in order, after `M0`, the start, when there is one.
- `M0` is there exactly when `system.json`'s `start` holds something.
- It puts in what `start` names and nothing a requirement asks for: no requirement, no flow, and in `adds` the services `start` names.
- `flows`: what people do from start to end in this milestone, at least one, each named once in the file.
- `adds`: the boxes and parts of `system.json` that first exist here, by name, as `system.json` names them.
- `arrows`: the arrows that first exist here, by id: a number for one between boxes, a letter for one inside a service.
- A later milestone may add none, when it only needs what is there.
- `waiting`: what is in no milestone, each with why: `requirements` and `arrows` as `{"id", "why"}`, `parts`, boxes too, as `{"name", "why"}`.
- A requirement waits only when the owner puts it off in a comment on the plan.
- A part or an arrow waits when only what waits needs it: no requirement placed in a milestone and no milestone needs it.
- Every requirement is in exactly one milestone, or waiting, and every id named is a requirement.
- Every screen a requirement names is reached by one that is in a milestone, unless all that name it wait: an approved screen gets built.
- Every box, part and arrow of the technical design is added by exactly one milestone, or waits, and nothing is named that isn't in it.
- A part comes no earlier than its service. An arrow comes no earlier than both its ends and, at each end that is a service, one of the parts that carry it.
- The part whose rule names a requirement is there by the milestone that holds that requirement.
- No term `wants.json` rules out is in the plan or the reply, not even to say it is left out, and none of the words it lists as replaced.
- A milestone is merged when `m<N>/pull.json`, beside `<out>`, says `merged`.
- A merged milestone keeps its entry as it was, and the rules about its requirements, parts and arrows don't fail because of it.
- A new requirement goes in a later milestone, or in a new one at the end.
- `<out>/milestones.html` is no older than the files it is made from. The hook looks only at those beside it.

## Think

- Which of the technical design's parts does this milestone need, and which arrows carry what it does?
- Does the technical design build this requirement where the plan puts it, or does it say "not at this time"?
- Is this answer, note or comment a choice, or a question back?

## Act

1. Check each input against `## In`. Run `words approved <words> --step design-system <system>` first. Write nothing while one is missing or short or the design isn't approved as it is now, and reply a `Missing:` line for each that applies, every one; this holds when revising too.
2. Reply every line that applies, as this table says when things are missing or change:

   | What happens | What the skill replies |
   | --- | --- |
   | An API isn't written yet | `Missing: system: the API of chores-program, from /appz:design-api` |
   | The technical design isn't approved as it is now | `Missing: system: the owner's approval of the technical design`, and when it changed since, `as it is now; changed since W10: system/system.json` |
   | A question is open in the design, an API or the requirements | `Missing: system: an answer to Q1, in open-system.json` |
   | A requirement has no part that decides it | `Missing: system: a home for A5` |
   | A comment on the order | The order changes as they say, when the parts allow it. When they don't: `Q1: Texts need chores to be late with. Put both in milestone 1? Pick: Yes` |
   | A comment could mean two things | `Q1: "split this" on M1: by screen, or the adding apart from the list? Pick: The adding apart` |
   | The design changed after the plan was approved | The plan is made to fit, with a `Took: <what moved, and where to>. Why: <why>` line for each thing moved. When `milestones.json` changed, the approval no longer holds: the page is shown and the owner approves it again. When it didn't, it still holds |
   | A comment that changes what the app does | `Missing: requirements: <what they asked for>, W21`. The plan stays as it was |
   | A later step can't build a milestone as it is cut | It is run with that step's lines as `needs`, and cuts again what they ask for and what that forces. When `milestones.json` changed, an approval no longer holds, and the owner approves again |
   | A requirement is gone: `Missing: milestones: the plan without A3, which is gone` in `needs` | It is taken out of its milestone, unless that one is merged |
   | A `needs` line the plan already meets | `Took: <the milestone that meets it>. Why: <how it meets it>`, and nothing changes |
   | Cut off partway | Typed again, it reads the answers to `open-milestones.json` from `words.json` and goes on |

3. Build only from `wants.json`'s `wants`, the requirements and the technical design.
4. Read JSON only. Read nothing out of markdown.
5. Cut the requirements into milestones.
6. After each milestone the app installs, starts and can be used, with only the milestones up to it, and people can do something they couldn't before.
7. Put first what everything else is made or reached through, and a part after the parts it needs.
8. A part comes in a milestone whose running app uses it by its end, never one where nothing reaches it.
9. Never cut a milestone, or move a part to one of its own, only so it can be tested first, and no milestone ends on a mock: which part of a milestone is built first is `plan-tasks`', and a part reached only through another part's route or screen is built ahead on a mock.
10. What a requirement's own sentence needs comes no later than it. "A chore, with who does it" needs people, so people come in the same milestone or an earlier one.
11. A requirement sits in the milestone that makes it true everywhere it applies.
12. A rule that holds everywhere sits where it first applies.
13. Nothing is listed by habit: no fixed checklist, and no line for something this app doesn't have, so first run, settings, saved data and error states sit in the milestone that places the requirement asking for them.
14. A milestone's name and its `after` are in people's words.
15. Each milestone says why it is where it is.
16. Put no dated ruling and no example from a real app in the plan.
17. What the owner called later never becomes a requirement. The page shows it, and no milestone holds it.
18. Where the technical design can't build a requirement in the milestone that holds it, and an answer to one of its questions settles it, apply it as settled: move the requirement or reword the line as that answer says, and nothing more.
19. The order and where to cut are never asked. They are picked, and the page says why. Nor is anything the technical design settled.
20. Ask only a choice other than the order or the cut, that the plan can't be written without and nothing settles. The owner reads the plan and talks it through in the session, when the workflow shows it with `review-page`, until they approve it: a change here touches much else, so each is talked through first.
21. What they agree to comes back in `notes` as an `answer` whose `about` says all it changes.
22. Settle every question you ask at once with `/skillz:settle-question`, started together, with a line each for `question=`, what must be chosen and what the work can't do until it is, `work=`, the paths of `wants`, `requirements` and `system`, and of `<out>/milestones.json` when it is there, and `words=`. What it returns:
    - `settled`: write the answer in, and write each answer into the plan where its question blocked.
    - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick given.
    - `returned`: add what its `Lacks:` line names, and run it once more. Run a `New question:` it gives once too, when the output depends on it, and none that those give.
    - When it can't run, or returns a question twice, ask the question with a pick of your own.
23. Revising changes what a comment or a changed design touches, and every other milestone keeps its number, name, requirements and flows, because later steps point to them.
24. A comment on `M<n>` changes that milestone as its words say; a comment on a part changes that part wherever it is.
25. A comment that asks rather than says changes nothing and is settled as a question.
26. Write `<out>/milestones.json` and, while something is asked, `<out>/open-milestones.json`.
27. Run `cat ${CLAUDE_SKILL_DIR}/references/page.md` before making the page, and follow every rule it prints.
28. Make the page, and name it `Page: <out>/milestones.html`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/milestones.json <out>/milestones.html requirements=<requirements> system=<system>/system.json drawings[]=<system>/level-1.svg drawings[]=<system>/level-2-<service>.svg
    ```

    - Give each drawing, Level 1 first, then each service in order.
    - The page holds the technical design's drawings, as they are, each box and part coloured by the milestone that adds it, with a key.
    - A milestone has the same colour in every drawing and on its card. What waits has no colour.
    - A card for each milestone: what people can do after it, why it comes here, its flows, its requirements in words, and the parts and arrows it adds.
    - What is in no milestone and why, and what the owner called later, in their words, from the requirements' `set_aside`.
    - The look and order are those of the plan page kept for every app.
29. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_milestones.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
