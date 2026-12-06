# write-requirements contract

What write-requirements reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it.

## Reads

- `<design folder>/said.md`: what people said, from design-app, each with where it was said. AI notes are not people.
- `<design folder>/round-<N>/system.md`, approved at markup: `## Interface` (`- <part>: <path> (approved <date>)`), `## Decisions` (each `proposed` or `approved`), `## Questions`, and the files the paths point to. If any part is still `(proposed)`, nothing is written and the reply says the owner approves it at markup first. Every requirement rests on a person: a quote, a proposal the owner accepted, or a design part the owner approved.
- When revising: its own folder as it left it, and the owner's calls, one per line, with the date they were made, which every `Decided:` and `(accepted P<n>, <date>)` writes word for word as given (`December 6th, 2026`):
  `P1: accept` · `P2: change: <sentence>` · `P3: reject` · `Q1: pick` · `Q2: answer: <text>`

## Writes, in `<folder>/data/`

- `said.md`: what people said, copied as given.
- `requirements.md`:
  ```
  **A1. <one plain sentence in people's terms>.**
  Said: "<shortest exact quote>" (<where it was said>)
  Said: "<the sentence as accepted>" (accepted P<n>, <date>)
  From: <design part path, as in ## Interface>
  ```
  Every requirement has a `Said:` or `From:` line; ids never change; nothing marked as AI-added. Then `## Look-only` and `## Not requirements yet`.
- `decisions.md`: proposals (`### P<n>`: Proposal, Why, Pick accept|reject, Status, Decided) and questions (`### Q<n>`: Question, Blocks, Pick, Why, Status, Decided), in the form `scripts/decisions.py` checks.
- `decide.html`: the owner's decision page, built from `decisions.md` by `scripts/decisions.py page`; on claude.ai it saves the calls to its store (doc `decisions/calls`, field `lines`).

## Returns

Where the files are; each open proposal and question with its pick; answers that change the design, as notes for its next round; the last line of `trace.py requirements`, `decisions.py check` and `check-requirements.py`; whether the requirements are ready (nothing open).
