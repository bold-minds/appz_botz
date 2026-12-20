---
name: write-requirements
description: Writes the numbered list of what an app must do, based on the owner's words and the approved screens, and proposes only what people would be surprised not to have. Use it when an app's design is approved and it has no requirements yet, or when the owner says something new or the design changes in a way that affects them.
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
| `words` | `words.json`, the owner's words |
| `wants` | `wants.json`. The `sorted.json` next to it must show that everything the owner said has been sorted, apart from their comments and answers about the requirements, and that nothing is waiting on an answer. Approvals are never sorted, so a `through` before the last approvals is up to date |
| `design` | The design folder, with `board.json` and `screens/` and no `open-board.json`. The owner must have approved the design in its current state |
| `notes` | The owner's comments and answers about the requirements that came in since the last version, as the JSON that `words notes <words.json> --step write-requirements --since <id>` prints. `<id>` is the last entry in `words.json` when the last version was written. There are none the first time |
| `needs` | A file of `Missing: requirements:` lines that a later step replied with. Usually there are none |
| `out` | `requirements/`. Anything already in it is the previous version |

Typed: `/appz:write-requirements words=words.json wants=wants.json design=design notes= needs= out=requirements`

## Out

The skill replies in one of these ways and says nothing else:

- `Wrote: <out>/requirements.json`, followed by a `Changed: <id> "<quote>": <what changed>` line for each comment and answer in `notes`, because those are the ones this revision worked in. Then comes a `Took: <what it chose>. Why: <why>` line for each default it took. `<id>` is the comment's or answer's id in `words.json`, `<quote>` is the shortest exact words from it that say what it asked for, and `<what changed>` says which requirements it added, rewrote or dropped, or which question it asked back. A first version has no `Changed:` lines.
- `Nothing to change: <out>/requirements.json`, when the list needs no changes. The list is still checked as usual.
- `Missing: <input>: <what it must hold>`, one line per problem. No files are written.
- `Q<n>: <question> Pick: <pick>`, one line per question. Questions can be the whole reply, or come under the `Wrote:` or `Nothing to change:` line.

The same questions also go in `<out>/open-requirements.json`, each with its pick and the reason for it. The file follows `${CLAUDE_SKILL_DIR}/open-requirements.schema.json` and contains exactly the questions in the reply. Delete it once they're all answered. If the reply asks nothing, the file shouldn't exist.

`<out>/requirements.json` follows `${CLAUDE_SKILL_DIR}/requirements.schema.json`. It contains the app's name, the highest id ever used, the requirements, and the wants that were set aside. Each requirement has an id, an area, its sentence, the owner's words it is based on, and the screens that implement it.

- `id`: `A1`, `A2` and so on. A requirement keeps its id forever.
- `last_id`: the highest id number ever used, so the id of a dropped requirement is never reused.
- `area`: the group the requirement belongs to, named in everyday words.
- `from`: the owner's words the requirement is based on. Each entry gives the id of an entry in `words.json` (`word`) and the exact words quoted from it (`quote`).
- Each quote must be one of the wants listed in `wants.json`, or be copied from the owner's comment or answer about the requirements. It can never be words that `wants.json` lists as replaced.
- When the owner said one yes to something long, such as a whole page, several wants quote that same yes, and each says in `agreed` which part of the page it comes from. Copy a want's `agreed` along with its quote, here and in `set_aside`, because that's how later steps know which part a requirement is based on, and a part the owner changes later doesn't take the rest of the page with it.
- A proposal the owner accepted points to the answer in which they accepted it.
- While a question is still open, its id can go in a `from`.
- `screens`: the ids of the screens that implement the requirement.
- Every requirement is based on the owner's words, on screens, or on both.
- Every screen in `board.json` belongs to at least one requirement, and every screen a requirement lists is in `board.json`.
- `set_aside`: each want that didn't become a requirement, with whether it is for `system` or `later`.
- `system` is for wants about how the app is built or where it runs. These never become requirements, because the requirements are what the business needs, and the technical design works from these wants instead.
- `later` is for anything the owner called an idea, a maybe, or something for later. These never become requirements, and the plan's page shows them.
- A want that's set aside never appears in a requirement's `from` as well.
- Every want appears either in some requirement's `from` or in `set_aside`.
- A requirement's sentence and area never use a term that `wants.json` rules out, not even to say the thing is left out.

## Think

- Which screens implement this requirement? Does it say only what those screens show?
- Is this answer, note or comment making a choice, or asking a question back?
- Would it change the sentence of an earlier requirement, or a screen?

## Act

1. Check each input against the table in `## In`, starting by running `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the design hasn't been approved in its current state, don't write anything. Reply with a `Missing:` line for each problem.
2. When something is missing or has changed, reply as the table below shows, with every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The design was never approved | `Missing: design: the owner's approval of the screens` |
   | The design changed after it was approved | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A question about the design is still open | `Missing: design: an answer to Q1, Can a chore repeat?` |
   | Sorting hasn't caught up with the owner's latest words | `Missing: wants: the words sorted through W12; it stops at W8` |
   | A comment or an accepted proposal changes a screen | `Missing: design: a screen that shows who did each chore last week, W12`. The requirements stay as they were |
   | A comment could mean two things | `Q1: "not for guests" on A4: guests can't add chores, or can't see them? Pick: Can't add them` |
   | A later step needs a requirement that isn't there | That step's lines arrive as `needs`. Write the requirement they ask for if the owner's words or an approved screen already say it. If neither does, it's a proposal, so ask the owner |
   | The list already meets a `needs` line | `Nothing to change: <out>/requirements.json` and `Took: <the requirement that meets it>. Why: <how it meets it>` |
   | The design changed, and the owner approved it again | Change only what the new words and screens make necessary. Drop a requirement whose only screen is gone and that isn't based on any of the owner's words |
   | The run was cut off partway | When the skill is run again, read the answers to the questions in `open-requirements.json` from `words.json`, and carry on |

3. A requirement is only ever one of three things: something the owner said, something an approved screen needs in order to work, or a proposal the owner accepted. Base it only on what a person said, never on words an AI wrote, such as a summary, a note, or a proposal nobody accepted.
4. A requirement's sentence says only what its words or its screens say. It says it in people's terms, looks too. It doesn't add any number, limit or default of its own.
5. Only propose things people would be surprised not to have. If they'd ask "why is this here?", leave it out. Keep proposals few.
6. Don't propose anything the owner has already turned down, whether here or on the design, or anything `wants.json` rules out.
7. Send each proposal straight to the owner as a question: `Q1: Can a chore marked done by mistake be put back? Pick: Yes`. If accepting it would change a screen, say so in the pick: `Pick: No. Yes takes you back to the screens.`
8. Sometimes the owner's new words contradict an earlier requirement's sentence. When that happens, write the new requirement and keep the old one too. Ask the owner which of the two stands, and pick what the later words say. While that question is open, the old requirement's `from` lists the question in place of the quote that the later words replaced.
9. Only ask what the list can't be written without and nothing else answers. Ask about each choice once, even when several comments raise it. Don't ask about the list itself, anything the design already settled, anything the owner turned down before, or how the app is built.
10. Before asking any other question, run it through `/skillz:settle-question`. Proposals skip this step because they go straight to the owner. Start all the runs at once, and give each one a line for each of these:
    - `question=`: what has to be decided, and what the work can't do until it is.
    - `work=`: the paths of `<out>/requirements.json`, `design` and `wants`.
    - `words=`.

    What to do with what it returns:
    - `settled`: write the answer into the requirement it settles.
    - `default`: write it into the requirement it settles, never as a separate requirement, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask the owner, with the pick it suggests.
    - `returned`: add what its `Lacks:` line says is missing, and run it once more. If that gives a `New question:` the list depends on, settle that one too, once. Don't settle any new questions it raises in turn.
    - If it can't run, or hands the question back twice, ask the owner yourself with your own pick.
11. When revising, change only what a comment or a new want affects.
    - If a comment says what a requirement should be, rewrite its sentence. The requirement keeps its id, and the comment is added to its `from`.
    - If a comment drops a requirement, remove it.
    - If a comment asks something, change nothing and answer it with a question.
    - Every other requirement keeps its id and its sentence, because later steps refer to them. New requirements take the next ids.
    - Reply with a `Changed:` line for each comment and answer in `notes`, so the owner can see what each one changed: `Changed: W14 "guests can't add chores": rewrote A4`. A comment that only asked something gets one too, saying which question you asked back.
12. Write `<out>/requirements.json`. If any questions are being asked, write `<out>/open-requirements.json` as well.
13. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_requirements.py <the file> <input>=<value> ...` directly, not through `python`, because its first line tells the system how to run it. Quote each value so the shell passes it through exactly as written, including any apostrophes, backticks and `$`. Fix whatever it reports until it prints `FAILS: 0`. Then reply with exactly what's in the file, word for word, with no code fence and nothing else.
