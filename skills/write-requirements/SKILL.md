---
name: write-requirements
description: Write the numbered list of what an app must do, from the owner's words and the approved screens, and propose only what people would be surprised not to have. Use when an app's design is approved and it has no requirements yet, or when new words or a changed design bear on them.
arguments: [words, wants, design, notes, needs, out]
model: sonnet
effort: medium
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/write-requirements/scripts/check_requirements.py --hook'
          once: true
---

# Write requirements

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it shows every word of the owner's is sorted, except comments and answers on the requirements, and nothing is waiting on an answer |
| `design` | The design's folder: `board.json` and `screens/`, with no `open-board.json`. The owner approved it as it is now |
| `notes` | The owner's comments and answers on the requirements, from `words notes <words.json> --step write-requirements`. None the first time |
| `needs` | `Missing: requirements:` lines a later step gave, in a file. Usually none |
| `out` | `requirements/`. Whatever is there is the last version |

Typed: `/appz:write-requirements words=words.json wants=wants.json design=design notes= needs= out=requirements`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/requirements.json`. Then a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/requirements.json`, when nothing has to change. The list is still checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the first line.

The same questions go in `<out>/open-requirements.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-requirements.schema.json`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there.

`<out>/requirements.json` fits `${CLAUDE_SKILL_DIR}/requirements.schema.json`. It holds the app's name, the highest id ever used, the requirements, and the wants set aside. Each requirement has an id, an area, its sentence, the owner's words it comes from, and the screens it is built in.

- `id`: `A1`, `A2` and so on. A requirement keeps its id for good.
- `last_id`: the highest number ever used. A dropped id is never given out again.
- `area`: the group a requirement is in, named in people's words.
- `from`: the owner's words it comes from. Each is a pair: an entry of `words.json`, by its id, and its exact words.
- A pair is one of `wants.json`'s `wants`, or it quotes a comment or answer on the requirements. It is never one `wants.json` lists as replaced.
- An accepted proposal points to the answer that accepted it.
- While a question is open, its id can stand in a `from`.
- `screens`: the ids of the screens it is built in.
- A requirement has words it comes from, or screens, or both.
- Every screen of `board.json` has a requirement. Every screen named is in `board.json`.
- `set_aside`: each want that is no requirement, with what it is for.
- `system` is for how the app is built or where it runs. The technical design works from it.
- `later` is for what the owner called an idea, a maybe or later. It is never made a requirement. The plan's page shows it.
- Every want is in a requirement's `from`, or in `set_aside`.
- A requirement's sentence and area never use a term `wants.json` rules out, not even to say it is left out.

## Think

- Which screens is it built in? Does it say only what they show?
- Is this answer, note or comment a choice, or a question back?
- Would it change an earlier requirement's sentence, or a screen?

## Act

1. Check each input against `## In`. First run `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the design isn't approved as it is now, write nothing. Reply a `Missing:` line for every problem.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The design was never approved | `Missing: design: the owner's approval of the screens` |
   | It changed after it was approved | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A question on the design is still open | `Missing: design: an answer to Q1, Can a chore repeat?` |
   | The sorting is behind | `Missing: wants: the words sorted through W12; it stops at W8` |
   | A comment or an accepted proposal changes a screen | `Missing: design: a screen that shows who did each chore last week, W12`. The list stays as it was |
   | A comment could mean two things | `Q1: "not for guests" on A4: guests can't add chores, or can't see them? Pick: Can't add them` |
   | A later step lacks a requirement | That step's lines come in as `needs`. Write what they ask for when the owner's words or an approved screen say it. When neither does, it is a proposal: ask it |
   | A `needs` line the list already meets | `Nothing to change: <out>/requirements.json` and `Took: <the requirement that meets it>. Why: <how it meets it>` |
   | The design changed, and the owner approved it again | Change only what its new words and screens force. Drop a requirement whose only screen is gone and that has no words |
   | The run was cut off partway | When typed again, read the answers to `open-requirements.json` from `words.json`, and go on |

3. A requirement is one of three things: what the owner said, what an approved screen needs to work, or a proposal they accepted. Nothing else.
4. A requirement's sentence says only what its words or its screens say. It says it in people's terms, looks too. It adds no number, limit or default of its own.
5. Propose only what people would be surprised not to have. If they would ask "why is this here?", leave it out. Keep proposals few.
6. Never propose what the owner turned down before, here or on the design, or what `wants.json` rules out.
7. A proposal goes straight to the owner as a question: `Q1: Can a chore marked done by mistake be put back? Pick: Yes`. When taking it would change a screen, the pick says so: `Pick: No. Yes takes you back to the screens.`
8. New words can clash with an earlier requirement's sentence. Then write the new requirement, and keep the old one. Ask which of the two holds, and pick what the later words say. While it is open, the old requirement's `from` names the question in place of the pair the later words replaced.
9. Ask only what the list can't be written without, and nothing else settles. Ask once about each choice, even when several comments ask it. Never ask about the list itself, what the design settled, what the owner turned down before, or how the app is built.
10. Before asking any other question, settle it with `/skillz:settle-question`. Proposals skip this: they go straight to the owner. Start them all at once. Give each one a line for each of these:
    - `question=`: what must be chosen, and what the work can't do until it is.
    - `work=`: the paths of `<out>/requirements.json`, `design` and `wants`.
    - `words=`.

    What it returns:
    - `settled`: write the answer into the requirement it settles.
    - `default`: write it into the requirement it settles, never as a requirement of its own. Reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick it gives.
    - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the list depends on, settle that once too. Don't settle the new questions that one gives.
    - If it can't run, or hands the question back twice, ask the question with your own pick.
11. When revising, change only what a comment or a new want touches.
    - A comment that says what a requirement should be rewrites its sentence. The requirement keeps its id, and the comment joins its `from`.
    - A comment that drops a requirement takes it out.
    - A comment that asks changes nothing. Answer it with a question.
    - Every other requirement keeps its id and its sentence, because later steps point to them. New ones take the next ids.
12. Write `<out>/requirements.json`. While something is asked, write `<out>/open-requirements.json` too.
13. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_requirements.py <the file> <input>=<value> ...` as it is, never through `python`: its first line starts it. Quote each value so the shell keeps it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence and nothing else.
