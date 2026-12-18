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

It makes the list, working from `wants.json`.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it says `through` the last of those words that isn't an answer or comment about the requirements, or a later one, and nothing in `asked` |
| `design` | The design's folder: `board.json` and `screens/`, approved as they are now, and no `open-board.json` |
| `notes` | Comments and answers about the requirements, from `words notes <words.json> --step write-requirements`. None the first time |
| `needs` | `Missing: requirements:` lines a later step gave, in a file. Most often none |
| `out` | `requirements/`. What is there already is the last version |

Typed: `/appz:write-requirements words=words.json wants=wants.json design=design notes= needs= out=requirements`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/requirements.json`, and a `Took:` line for each default. When nothing has to change: `Nothing to change: <out>/requirements.json`, and what is there is checked as always.
- `Missing: <input>: <what it must hold>`, a line each, and nothing written.
- `Q<n>: <question> Pick: <pick>`, a line each, alone or under the line of the first. A pick is one named answer, never two joined by `or`, `either` or `/`, but for a path or an address. The same questions, with why each pick, go in `<out>/open-requirements.json`, in the form `{"title", "questions": [{"id", "question", "pick", "why"}]}`, taken away once all are answered.

`<out>/requirements.json`:

```json
{
  "app": "Chores",
  "last_id": 7,
  "requirements": [
    {"id": "A3", "area": "Today", "text": "A chore marked done by mistake can be put back.",
     "from": [{"word": "W8", "quote": "Yes"}], "screens": ["today"]},
    {"id": "A6", "area": "Texts", "text": "Whoever has a chore not done at 7 in the evening gets a text.",
     "from": [{"word": "W6", "quote": "text them at 7 instead"}], "screens": []},
    {"id": "A7", "area": "Texts", "text": "Each person has a name and a phone number.",
     "from": [], "screens": ["people"]}
  ],
  "set_aside": [
    {"word": "W2", "quote": "it runs at home only", "for": "system"},
    {"word": "W3", "quote": "maybe points for the kids later", "for": "later"}
  ]
}
```

- `id`: `A1`, `A2`, … kept for good. No `id` is there twice, and none is above `last_id`.
- `last_id` is the highest number ever used, so a dropped one is never given out again.
- `from`: pairs of an entry of `words.json` and its exact words, which may differ from the entry's in spaces, curly quotes, case and the quote's end punctuation.
- A pair is good when it is one of `wants.json`'s `wants`, or quotes a comment or answer about the requirements; never when `wants.json` lists it as replaced, nor when the quote holds words it lists as replaced.
- An accepted proposal links to the answer that accepted it.
- `screens`: the `id`s of the screens it is built in. Every screen of `board.json` is named by a requirement, and every screen named is in `board.json`.
- A requirement has a `from`, a `screens`, or both.
- `set_aside`: each want that is no requirement. Every want of `wants.json` is in a `from` or in `set_aside`.
- `system`, for how the app is built or where it runs, which the tech design works from.
- `later`, for what the owner called an idea, a maybe or later, which the plan's page shows.
- While a question is open, `{"question": "Q1"}` may stand in a `from`.
- No term `wants.json` rules out is in a requirement's `text` or `area`, or in a quote of its `from`.

`<out>/open-requirements.json`, only while something is asked:

```json
{"title": "Chores: the requirements", "questions": [
  {"id": "Q1", "question": "Can a chore marked done by mistake be put back?", "pick": "Yes", "why": "People would be surprised not to be able to undo it"}]}
```

## Think

- Which screens is it built in, and does it say only what they show?
- Is this answer, note or comment a choice, or a question back?
- Would it change an earlier requirement's sentence, or a screen?

## Act

1. Check each input against `## In`. When one is missing or short, write nothing and reply `Missing:`. Run `words approved <words> --step design-app <design>/board.json <design>/screens` first.
2. Reply as this table says when things are missing or change:

   | What happens | What the skill replies |
   |---|---|
   | The design was never approved | `Missing: design: the owner's approval of the screens` |
   | It changed after it was approved | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | `open-board.json` is there | `Missing: design: an answer to Q1, Can a chore repeat?` |
   | The sorting is behind | `Missing: wants: the words sorted through W12; it stops at W8` |
   | A comment or an accepted proposal changes a screen | `Missing: design: a screen that shows who did each chore last week, W12`. The list stays as it was. The words are sorted, design-app draws it, the owner approves, and this skill runs again |
   | A comment could mean two things | `Q1: "not for guests" on A4: guests can't add chores, or can't see them? Pick: Can't add them` |
   | A later step lacks a requirement | It is run with that step's lines as `needs`, and writes what they ask for when the owner's words or an approved screen say it. When neither does, it is a proposal: `Q1: ... Pick: Yes` |
   | A `needs` line the list already meets | `Took: <the requirement that meets it>. Why: <why nothing changes for it>`, and nothing changes |
   | The design changed and was approved again | Only what its new words and screens force. A requirement whose only screen is gone and that has no words is dropped |
   | Cut off partway | Typed again, it reads the answers to `open-requirements.json` from `words.json` and goes on |

3. A requirement is one of three things: what the owner said, what an approved screen needs to work, or a proposal they accepted. Nothing else.
4. Its sentence says only what its words or its screen say, in people's terms, looks included. It adds no number, limit or default of its own: each comes from the owner's words or the design. Leave out anything a `ruled_out` entry names, and never use one of its `terms` in a sentence or quote, not even to say it is left out.
5. Read every screen: each gets at least one requirement.
6. What people called an idea, a maybe or later is set aside, not turned into a requirement. Group the rest by area, named in people's words; what is set aside goes in `set_aside` with its quote.
7. Questions:
   - A proposal is something nobody said that people would be surprised not to have: `Q1: Can a chore marked done by mistake be put back? Pick: Yes`. It goes straight to the owner.
   - When taking it would change a screen, the question says so: `Pick: No. Yes takes you back to the screens.`
   - A proposal passes one test: would people be surprised not to have it? If they would ask "why is this here?", leave it out. Keep them few. Never one that was turned down before, here or at design, or that a ruled-out entry names.
   - When new words or an answer clash with an earlier requirement's sentence, write the new one, keep the earlier sentence, and ask which of the two holds, with `Pick:` what the later words say. While the question is open, the earlier requirement's `from` has `{"question": "Q<n>"}` in place of the pair the later words replaced.
   - List each choice the requirements can't be written without, and each comment that asks; merge those about the same choice.
   - A choice the list can't be written without that nothing settles goes through `/skillz:settle-question` first: run it on each, starting independent ones together, with a line each for `question=`, what must be chosen and what the work can't do until it is, `work=`, the paths of `<out>/requirements.json`, `design` and `wants`, and `words=`. `settled`: use the answer. `default`: use the answer in the requirement it settles, never as a requirement of its own, and reply `Took: <the answer>. Why: <the why>`. `question`: ask it, with the pick given. `returned`: add what its `Lacks:` line names, and run it once more. Settle each `New question:` line it gives the same way, once, when the output depends on it, and none that those give. When it can't run, or returns a question twice, ask the question with a pick of your own.
   - Never asked: the list itself; what the design settled; what they turned down before, here or at design; how the app is built.
8. Revising works in `notes`, and any want in `wants.json` that no requirement or `set_aside` holds yet is written as above.
   - A comment that says what a requirement should be rewrites its sentence, keeps its id and adds the comment to its `from`.
   - One that drops it removes it, and its id is never used again.
   - One that asks changes nothing and is answered with a question.
   - All others keep their ids and sentences; new ones take the next ids.
9. Write `requirements.json` and, while something is asked, `open-requirements.json`.
10. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_requirements.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
