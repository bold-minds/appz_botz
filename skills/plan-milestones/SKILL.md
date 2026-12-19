---
name: plan-milestones
description: Split an app into milestones in order, based on its requirements and technical design. After each milestone the app installs, starts and does more than it did before. Use when an app's technical design is ready and there's no plan yet, or when a comment or a design change affects the plan.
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
| `words` | `words.json`, the list of everything the owner has said |
| `wants` | `wants.json`. The `sorted.json` next to it must show that all of the owner's words have been sorted, apart from comments and answers about the plan itself, and that nothing is still waiting for an answer |
| `requirements` | `requirements.json`, with no `open-requirements.json` next to it |
| `system` | The technical design's folder. It contains `system.json`, the drawings, an `api-<service>.json` for each service that a numbered HTTP arrow points to, and an `interface-<service>.json` for each service a numbered arrow calls by commands or functions. It has no `open-*.json` files, and the owner has approved the design as it is now |
| `notes` | The owner's comments and answers about the plan, from `words notes <words.json> --step plan-milestones`. There are none on the first run |
| `needs` | A file of `Missing: milestones:` lines that a later step sent back. Usually there are none |
| `out` | `plan/`. Anything already in it is the previous version |

Example call: `/appz:plan-milestones words=words.json wants=wants.json requirements=requirements/requirements.json system=system notes= needs= out=plan`

## Out

The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/milestones.json`, followed by `Page: <out>/milestones.html`. After those, a `Took: <what it chose>. Why: <why>` line for each default the skill took and for each thing it moved because the design changed.
- `Nothing to change: <out>/milestones.json` followed by the `Page:` line, when the plan doesn't need to change. The page is still rebuilt, and the plan is still checked as usual.
- `Missing: <input>: <what it must hold>`, one line per problem. No files are written.
- `Q<n>: <question> Pick: <pick>`, one line per question. The questions can be the whole reply, or come after the `Page:` line.

The same questions also go in `<out>/open-milestones.json`, each with the reason for its pick. The file must match `${CLAUDE_SKILL_DIR}/open-milestones.schema.json` and contain exactly the questions in the reply. Delete it once every question is answered. When the skill asks nothing, the file shouldn't exist.

`<out>/milestones.json` must match `${CLAUDE_SKILL_DIR}/milestones.schema.json`. It contains the app's name, the milestones in order, and everything that is waiting, meaning it isn't in any milestone yet. Each milestone has an id, a name, what people can do once it's done, why it comes at that point, the ids of its requirements, its flows, and what it adds.

- `id` is `M1`, `M2` and so on, in order. When there's a starting milestone, `M0`, it comes first.
- There's an `M0` only when the `start` field in `system.json` isn't empty. `M0` adds the services listed in `start` and nothing else: no requirements, flows or arrows.
- `flows` lists what people do from start to finish in this milestone. There's at least one, and no two flows share a name.
- `adds` lists the boxes and parts first built in this milestone, using the names `system.json` gives them.
- `arrows` lists the ids of the arrows first built in this milestone: a number for an arrow between boxes, a letter for an arrow inside a service.
- A milestone can add nothing new when what's already built is enough.
- `waiting` lists everything that isn't in any milestone, each with the reason.
- A requirement only waits if the owner put it off in a comment on the plan.
- A part or an arrow only waits if no milestone needs it.
- Every requirement is either in exactly one milestone or waiting, and every requirement id in the plan is a real requirement.
- Every box, part and arrow in the technical design is either added by exactly one milestone or waiting. The plan doesn't mention anything the design doesn't have.
- Nothing is used before the milestone that builds it. A part needs its service, a connection needs both things it connects and the part that sends or receives it, and a requirement needs the part that decides it.
- The plan never uses a term that `wants.json` rules out, not even to say that thing is left out.
- A milestone counts as merged when `m<N>/pull.json`, next to `<out>`, says `merged`.
- A merged milestone stays as it is. The checks don't fail on it, even if a requirement or part in it no longer exists.
- A new requirement goes into a milestone that hasn't been merged, or into a new milestone at the end.
- `settled` lists the answers the owner gave on the technical design since they last approved the plan, when a revision applies them. Each entry has the answer's `word` id and the ids of the milestones it changes, or `waiting` when it changes what's waiting. Leave it out when there are none.
- `<out>/approved-milestones.json` is a byte-for-byte copy of `milestones.json` as the owner last approved it. The skill keeps it so the approval can carry over, as step 17 says.
- `<out>/milestones.html` is built after the last change to any file it shows.

## Think

- Which parts of the technical design does this milestone need? Which arrows do the things people do in it travel along?
- Is this answer, note or comment making a choice, or asking a question back?

## Act

1. Check each input against `## In`, running `words approved <words> --step design-system <system>` first. If an input is missing or not ready, or the owner hasn't approved the design as it is now, don't write anything. Reply with a `Missing:` line for every problem. This applies when revising too.
2. When something is missing or has changed, do what the table below says, and reply with every line that applies.

   | What happens | What the skill does |
   | --- | --- |
   | An API or interface hasn't been written yet | `Missing: system: the API of chores-program, from /appz:design-api` |
   | The owner hasn't approved the technical design as it is now | `Missing: system: the owner's approval of the technical design`. If the design changed after they approved it, add `as it is now; changed since W10: system/system.json` |
   | The design, an API or the requirements still has an open question | `Missing: system: an answer to Q1, in open-system.json` |
   | No part of the design decides a requirement | `Missing: system: a home for A5` |
   | A comment about the order | Change the order as asked, if the parts allow it. If they don't, ask: `Q1: Texts need chores to be late with. Put both in milestone 1? Pick: Yes` |
   | A comment could mean two different things | `Q1: "split this" on M1: by screen, or the adding apart from the list? Pick: The adding apart` |
   | The design changed after the plan was approved | Update the plan to fit, with a `Took: <what moved, and where to>. Why: <why>` line for each thing that moved. When a change only applies an answer the owner gave on the technical design, the why names it: `Why: settled by the technical design's Q2, "Agree"`. If `milestones.json` changed in a way that step 17 doesn't carry the approval over, the old approval no longer counts, so the owner looks at the page and approves it again. If it didn't change, the approval still stands |
   | A comment that changes what the app does | `Missing: requirements: <what they asked for>, W21`. The plan stays as it is |
   | A later step can't build a milestone the way it's split | That step's lines arrive as `needs`. Re-split what they ask for, plus anything that change forces. If `milestones.json` changed, the owner has to approve it again |
   | `needs` says a requirement no longer exists: `Missing: milestones: the plan without A3, which is gone` | Remove it from its milestone, unless that milestone is already merged |
   | A `needs` line the plan already meets | `Nothing to change: <out>/milestones.json`, `Page: <out>/milestones.html` and `Took: <the milestone that meets it>. Why: <how it meets it>` |
   | The run was interrupted partway | When the skill is called again, read the answers to the questions in `open-milestones.json` from `words.json`, and carry on |

3. Split the requirements into milestones.
4. After each milestone, with only that milestone and the ones before it built, the app installs, starts and can be used, and people can do something they couldn't do before.
5. Put first whatever everything else is built on or reached through.
6. Build each part in a milestone that uses it by the time that milestone ends. Don't build a part that nothing can reach yet.
7. Anything a requirement's own wording depends on comes in the same milestone or earlier. For example, "A chore, with who does it" needs people.
8. A requirement that covers the whole app, like working on a phone, goes in the earliest milestone where it can be true, and later milestones keep it true.
9. Don't add anything out of habit. Don't follow a fixed checklist, and don't add anything this app doesn't have.
10. Give each milestone a name, and say what people can do once it's done, in everyday words.
11. Don't ask the owner about the order or where to split. Choose them yourself and explain why in each milestone. Don't ask about anything the technical design already settled.
12. Only ask questions the plan can't be written without and that nothing else answers.
13. The owner talks the plan through in the session until they approve it. A change to the plan affects a lot of other things, so each change is talked through first. Whatever they agree to comes back in `notes` as an `answer`, and its `about` field lists everything it changes.
14. Before asking anything, try to settle each question with `/skillz:settle-question`, starting them all at once. Give each one these lines:
    - `question=`: what has to be chosen, and what the work can't do until it is.
    - `work=`: the paths to `wants`, `requirements` and `system`, plus `<out>/milestones.json` if it exists.
    - `words=`.

    Then act on what it returns:
    - `settled`: write the answer into the plan at the point the question was holding up.
    - `default`: use the answer, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask the question, with the pick it suggests.
    - `returned`: add whatever its `Lacks:` line asks for, and run it one more time. If it comes back with a `New question:` the plan depends on, settle that one once too. Don't settle any new questions that one raises.
    - If it can't run, or hands the question back twice, ask the question yourself with your own pick.
15. When revising, change only what a comment or a design change affects. Every other milestone keeps its number, name, requirements and flows, because later steps refer to them.
16. Write `<out>/milestones.json`. If there are open questions, write `<out>/open-milestones.json` as well.
17. The owner's approval of the plan carries over to a revision that only gives parts and arrows the names the technical design now uses, or only applies answers the owner already gave on the technical design, because what they settled there is never put to them again. Any other change needs their approval again. Before you change a plan, run `words approved <words> --step plan-milestones <out>/milestones.json`. If it prints `Approved:`, copy `<out>/milestones.json` to `<out>/approved-milestones.json` first. List each answer the revision applies in `settled`, with what it changes. Never record an approval yourself. Later steps run `${CLAUDE_SKILL_DIR}/scripts/check_milestones.py --approved <words> <out>/milestones.json <system>`, which accepts the earlier approval when those are the only changes.
18. Build the page and put its path in the `Page: <out>/milestones.html` line. Pass the drawings with Level 1 first, then one per service in the order `system.json` lists them:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/milestones.json <out>/milestones.html requirements=<requirements> system=<system>/system.json drawings[]=<system>/level-1.svg drawings[]=<system>/level-2-<service>.svg
    ```

19. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_milestones.py <the file> <input>=<value> ...` directly, not through `python`, because its first line tells the shell how to run it. Quote each value so the shell passes it through unchanged, including apostrophes, backticks and `$`. Fix whatever it reports until it prints `FAILS: 0`. Then reply with the file's contents, word for word, with no code fence and nothing else.
