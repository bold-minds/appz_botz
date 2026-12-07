---
name: write-requirements
description: Write an app's requirements, once per app, from what people said and the approved design, each with an id the milestones and stories can point to, and put what's missing and what's undecided to the owner as proposals and questions on a decision page; revise them from the owner's calls. Use whenever an app's requirements are written or revised, for any kind of app (screens, endpoints, commands or library functions).
---

# Write requirements

## In
- What people said the app should do: `design-app`'s `said.md`, in their own words, in the order said, with where each thing was said, marked apart from anything AI added.
- The design the owner approved at markup: `design-app`'s latest round folder, with `system.md` holding `## Interface` (one line per part, `- <part>: <path> (approved <date>)`; a `(proposed)` part is not agreed yet), `## Decisions` (each `proposed` or `approved`) and `## Questions` (each with a pick), and the interface files those paths point to.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: that folder as this skill left it, and the owner's calls, as the lines the decision page saves to its store (`P1: accept`, `P2: change: <sentence>`, `P3: reject`, `Q1: pick`, `Q2: answer: <text>`), with the date they were made.

## Out
Written in the folder, under `data/`:
- `said.md`: what people said, copied as given.
- `requirements.md`:
  ```
  # Requirements: <app>

  ## <area, in people's words>

  **A1. <one plain sentence in people's terms>.**
  Said: "<shortest exact quote>" (<where it was said, as said.md gives it>)
  Said: "<the sentence as accepted>" (accepted P<n>, <date>)
  From: <design part path, as in ## Interface>

  ## Look-only
  - <design part path>: <why it is there only for its look>

  ## Not requirements yet
  - <what>: Said: "<quote>" (<where>)
  ```
  Each requirement has at least one `Said:` or `From:` line. Ids run `A1`, `A2`, … across the file and never change.
- `decisions.md`: the proposals and questions, in the form `scripts/decisions.py` gives.
- `decide.html`: the decision page, built from `decisions.md` by `scripts/decisions.py page`. It is published with a store (the `db` capability) and saves the owner's calls there as they are made (doc `decisions/calls`: field `lines`, and `notes` for the note on each card); it has no copy button.

Returned to the caller:
- Where the four files are; the page is for the owner, and the caller publishes it.
- Each open proposal with its pick, and each open question with its pick.
- Each answer that changes the design, as a note for the design's next round.
- The last line of each check: `trace.py requirements`, `decisions.py check`, `check-requirements.py`.
- Whether the requirements are ready for the next step: only when no proposal or question is open.

## Think
- Where did a person say this, and is it a person and not an AI note?
- Is this sentence only what the quote says, in their words?
- Which part of the design is it built in, and is any part there only for its look?
- If no one said it, would people be surprised not to have it, or ask "why is this here?"
- Was this proposed before and rejected?
- Did people call it an idea, a maybe or a later thing?
- Is this answer a choice, or a question back asking for options?
- Would this answer change an earlier requirement's sentence?

## Act
1. Check each input against `## In`. If what people said or the design's `## Interface` is missing, write nothing; return what's missing and that `design-app` makes it. If any `## Interface` part is still `(proposed)`, write nothing; return those parts and that the owner approves them at design-app's markup first: a requirement may rest only on what a person said, a proposal the owner accepted, or a design part the owner approved. Revising without the owner's calls: return that the calls are missing.
2. First time: copy what people said to `data/said.md` as given.
3. Revising: write the owner's calls in with `python3 <this SKILL.md's folder>/scripts/decisions.py apply data/decisions.md <calls file> "<date>"`, the date written as the caller gives it, word for word (`December 6th, 2026`). Then:
   - For each accepted or changed proposal, add a requirement whose sentence is the proposal as accepted, with `Said: "<the sentence as accepted>" (accepted P<n>, <Decided date>)` and its `From:` lines.
   - For each answered question, write what it settles into the requirements, never as a `Said:` line. Where it would change an earlier requirement's sentence, keep the sentence and return the clash to the caller with a pick. Where it changes the design, return it as a note for the design's next round.
   - An answer that is a question back (asking for options): set its `Status:` back to `open`, delete its `Decided:` line, and rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer. It goes on the next page.
   - Keep every earlier requirement's id and sentence; new ones take the next ids.
4. Write `data/requirements.md` in `## Out`'s form, holding only three kinds of requirement:
   - What a person said: the sentence says what the quote says; `Said:` gives the shortest exact quote and where it was said. AI notes are not people. What people said about how it looks is a requirement too.
   - What the design needs to work: `From:` lines only, naming the part it is built in; the sentence says only what that part shows.
   - An accepted proposal, as in step 3.
   Add nothing else: no default, no line marked as added by AI, no sweep of lifecycles or limits. Take every number and limit from what people said or the design. Give every requirement a `From:` line for each design part it is built in. Group them under `##` areas named in people's words. List each part there only for its look under `## Look-only`, and what people called an idea, a maybe or later under `## Not requirements yet` with their quote.
5. Proposals: for what no one said and people would be surprised not to have, add `### P<n>` to `data/decisions.md`: `Proposal:` one plain sentence written as the requirement, `Why:` one line, `Pick: accept` or `reject`, `Status: open`. Skip what they'd ask "why is this here?" about, and anything proposed before and rejected. Keep them few.
6. Questions: list each choice the requirements can't be written without, each design `## Decisions` row still `proposed`, and each design `## Questions` line; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "requirements for <app>", `said.md` and `system.md`. Write in only a choice that comes back `settled` from what people said or the design. One that comes back `default` becomes a proposal (`### P<n>`, its answer as the sentence, `Pick: accept`); a proposed design decision stays a question with the answer as its pick. Add each as `### Q<n>`: `Question:`, `Blocks:`, `Pick:` (one named answer, from `Answer:` or `Pick:`), `Why:` (its `Why:` or `Source:`), `Status: open`. Settle each `New question:` line the same way. Revising: keep every earlier P and Q with its id and status; new ones take the next ids.
7. Run the checks, and fix until each ends with 0:
   - `python3 <this SKILL.md's folder>/../../scripts/trace.py requirements --design <round folder>/system.md --requirements data/requirements.md`. For each GAP, add the `From:` line to the requirement built in that part, write what the part needs to work as a `From:` requirement, or list it under `## Look-only`. A part no one would want goes to the decisions file as a question, picking to drop it from the design; the only gaps left may be those.
   - `python3 <this SKILL.md's folder>/scripts/decisions.py check data/decisions.md`.
   - `python3 <this SKILL.md's folder>/scripts/check-requirements.py <the folder>`.
8. Once they pass, build the page: `python3 <this SKILL.md's folder>/scripts/decisions.py page data/decisions.md data/decide.html`.
9. Return what `## Out` says. Not the whole requirements file.
