---
name: write-requirements
description: Write an app's requirements, once per app, after the owner approves its design and the design's decision page has nothing open - only from what still stands of what people said and the proposals the owner accepted, and what each screen row needs to work - each with an id later steps point to, with only what's missing or undecided put to the owner on a decision page (the requirements themselves are not); revise them from the page's calls and notes and the owner's comments. Use whenever an app's requirements are written or revised.
---

# Write requirements

## In
- `<design folder>/said.md`, from `design-app`: what people said, each line with where it was said, including the board comments and decision-page calls `design-app` logged there. AI notes are not people.
- `<design folder>/round-<N>/`, the design round the owner approved: `said.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and after it only decision-page calls whose revisions changed nothing drawn, as `design-app`'s `check-design.py --approved` judges. In it:
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, trace lines, `Phone: screens/<stem>.html`, `Computer: screens/<stem>-desktop.html`) and the files they point to.
  - `decisions.md`: the design's proposals and questions with their status; the design is done only when none is `open`.
  - `stands.md`, from `design-app`: what stands, in its form: `## Wants` (each want with its shortest exact quote and where, as `said.md` gives it; accepted proposals among them), `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them). Its `## For the tech design`, when there, is the tech design's alone: never read here.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: this skill's folder as it left it, the date, written word for word in every `Decided:` and `(accepted P<n>, <date>)` (`December 7th, 2026`), and at least one of:
  - `calls.md`: the decision page's saved `lines` (`P1: accept` · `P2: change: <sentence>` · `P3: reject` · `Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `P1: <note>`, one per line;
  - `comments.md`: anything the owner says about a requirement, wherever she says it, `### A<n>` then the words as given;
  - a newer design round: the highest `round-<N>/` is past `round-<k>/`, the round the requirements were last written from, as the caller names it.

## Out
Written in `<folder>/data/`:
- `said.md`: what people said, copied as given. When revising, one line added per call, note and comment, in `design-app`'s forms:
  - `- (requirements decision page, <date>, owner, <accepted P<n>|changed P<n>|rejected P<n>|Q<n> picked|Q<n> answered>) "<the proposal as accepted, changed or rejected, the pick, or the answer>"`, its note added as `; note: "<note>"`; a note on a card with no call: `- (requirements decision page, <date>, owner, note on <P<n>|Q<n>>) "<note>"` (`requirements decision page` keeps these apart from the design's `decision page` lines, whose ids repeat);
  - `- (requirements comment on A<n>, <date>, owner) "<words>"`.
- `requirements.md`, in this form and no other:
  ```
  # Requirements: <app>

  ## <area, in people's words>

  **A1. <one plain sentence in people's terms>.**
  Said: "<shortest exact quote>" (<where it was said, as said.md gives it>)
  From: screens/<stem>.html (<n>. <row name>)

  ## Not requirements yet
  - <what>: Said: "<quote>" (<where>)
  ```
  A requirement is one of: what a person said (`Said:` the shortest exact quote, with where); what a screen row needs to work (`From:` only, the sentence saying only what that row shows); a proposal the owner accepted, here (`Said: "<the sentence as accepted>" (accepted P<n>, <date>)`) or at design (`Said:` the whole sentence exactly as `said.md` quotes it, its closing period included, with its `(decision page, <date>, owner, accepted P<n>)` from `said.md`). A `Said:` quoting a line of the design's `said.md` quotes a `## Wants` line of `stands.md`, never a `## Replaced` line or the words it lists; no sentence or `Said:` uses a `## Ruled out` term. Every requirement has a `Said:` or `From:` line; every screen row is named by a `From:` line; nothing comes from `stands.md`'s `## For the tech design`, and no `Said:` quotes its words: how the app is built or runs is the tech design's; ids run `A1`, `A2`, … in file order, never change, and a revision's new requirements take the next ids after all earlier ones; nothing no one said or accepted. `## Not requirements yet` holds what people called an idea, a maybe or later, and is there even when empty.
- `decisions.md`: this skill's proposals and questions (`### P<n>`, `### Q<n>`), in the form `scripts/decisions.py check` passes.
- `decide.html`: the decision page, built from `decisions.md` by `scripts/decisions.py page`; published with the `db` capability, it saves the calls and notes to its store; no copy button.
- When revising: `changes.md`, `- "<the call's line, the note or the comment's words, as given>": <what changed>`, one per call, note and comment, and `- "<the want's quote>" (<its where>): <what changed>` for each want new since `round-<k>/`.

Returned when an input is missing, the design isn't approved, or the design's `decisions.md` has anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it (`case/design/round-1/`, never shortened):
- `Missing: <the input as ## In names it>: <what it must contain>`; for what stands, `Missing: <design folder>/round-<N>/stands.md: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <design folder>/round-<N>/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise returned, each on its own line:
- The lines `scripts/finish.py` prints, as printed by its last run: `Files: <folder>/data/`; `Publish: decide.html with the db capability` when `decisions.md` holds any proposal or question, else `Publish: nothing to decide` (the requirements themselves are not put to the owner: what the approved design settles needs no second yes); each open proposal and question, `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`; the last line of each check, `trace.py requirements: <its last line>`, `decisions.py check: <its last line>`, `check-requirements.py: <its last line>`; `Ready: yes` only when nothing in `decisions.md` is open, else `Ready: no`.
- Each answer, note or comment that changes the design: `Design note: <what changes>`.

## Think
- Where did a person say this, and is it a person and not an AI note?
- Is this quote a `## Wants` line of `stands.md`, with none of the words its `## Replaced` lists?
- Does any word here name something `## Ruled out` names?
- Is this sentence only what the quote says, in their words?
- Which screen rows is it built in, and does it say only what that row shows?
- If no one said it, would people be surprised not to have it, or ask "why is this here?"
- Was this proposed before and rejected, here or at design?
- Did people call it an idea, a maybe or a later thing?
- Is this answer, note or comment a choice, or a question back?
- Would it change an earlier requirement's sentence, or a board row?

## Act
`scripts/` is this SKILL.md's folder's; `check-design.py` is `<this SKILL.md's folder>/../design-app/scripts/check-design.py`.

1. Check each input against `## In`, `stands.md` included; if one is missing, write nothing and return its `Missing:` line, naming `design-app` as the maker of the design's files. Take the highest `round-<N>/`. It is approved only when `python3 check-design.py --approved <design folder>/round-<N>/` prints `Approved: yes`; else return the not-approved line. If its `decisions.md` has any `Status: open`, return the open line naming each. Both hold when revising too.
2. First time: copy `<design folder>/said.md` to `data/said.md` as given. Revising: add one line per call, note and comment to `data/said.md` in `## Out`'s forms; for a newer design round, first add each line of `<design folder>/said.md` it lacks, as given.
3. Revising, calls: run `python3 scripts/decisions.py apply data/decisions.md calls.md "<date>"`. Then:
   - Each accepted or changed proposal: a requirement whose sentence is the proposal as accepted, `Said: "<that sentence>" (accepted P<n>, <its Decided date>)`, and a `From:` line for each screen row it is built in.
   - Each answered question: write what it settles into the requirements, never as a `Said:` line.
   - An answer that is a question back (asking for options): set `Status:` back to `open`, delete `Decided:`, rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer.
   - An answer that would change an earlier requirement's sentence: keep the sentence; add a `### Q<n>` asking which stands, with a pick.
4. Revising, notes: a note is the owner's words on that card. Where it asks for what its call doesn't do, treat it as a comment on that card (step 5).
5. Revising, comments: for each `### A<n>`:
   - Says what A<n> should be: rewrite A<n>'s sentence to that, keep its id, and add `Said:` quoting the comment as `data/said.md` gives it.
   - Asks rather than says: change nothing; settle it as a question (step 8).
   - Would change a board row: keep A<n>; return a `Design note:`.
   - Drops A<n>: remove it; its id is never used again.
6. Revising, a newer design round: run `python3 scripts/check-requirements.py <folder> <round-N> --since <round-k>`. Each `new:` want it prints is a requirement, written as step 7 writes one; one note given on two calls is one requirement. A new want whose words clash with an earlier requirement's sentence: write it, keep the earlier sentence, and add a `### Q<n>` asking which stands, its `Pick:` what the later words say.
   Revising: keep every other requirement's id and sentence; new ones take the next ids. Each answer, note or comment that changes the design is a `Design note:`.
7. Write `data/requirements.md` in `## Out`'s form, only its three kinds, built only from `stands.md`'s `## Wants`, never from `said.md` read as a log:
   - What a person said: each `## Wants` line, quoted with its where; the sentence says what the quote says, looks included. Never quote a `## Replaced` line or the words it lists, even inside a longer quote.
   - What a screen row needs to work: read every `### <n>.` row in `board.md` with a `Phone:` line; give each one a `From:` line naming its `Phone:` file and row. A row with no `Phone:` line (an older round's System row) needs no requirement and no `From:` line.
   - An accepted proposal: here, as in step 3; at design, each `accepted P<n>` or `changed P<n>` line under `## Wants`, its sentence quoted with that line's where. One under `## Replaced` is no requirement.
   Leave out anything a `## Ruled out` entry names, and never use one of its `Terms:` in a sentence or quote, not even to say it is left out. No default, no line marked as added by AI, no sweep of lifecycles or limits; every number and limit from what stands or the design. Group under `##` areas named in people's words; ideas, maybes and later things under `## Not requirements yet` with their quote.
8. Proposals: for what no one said and people would be surprised not to have, add `### P<n>` to `data/decisions.md`: `Proposal:` one plain sentence written as the requirement, `Why:` one line, `Pick: accept` or `reject`, `Status: open`. Skip what they'd ask "why is this here?" about, anything proposed and rejected before, here or at design, and anything `## Ruled out` names. Keep them few.
   Questions: list each choice the requirements can't be written without, and each comment that asks; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "requirements for <app>", `data/said.md`, `stands.md` and `board.md`. Write in a choice that comes back `settled`. One that comes back `default` becomes a `### P<n>`, its answer as the sentence, `Pick: accept`. The rest are `### Q<n>`: `Question:`, `Blocks:`, `Pick:` (one named answer), `Why:`, `Status: open`. Settle each `New question:` line the same way. Revising: keep every earlier P and Q with its id and status; new ones take the next ids.
9. Revising: write `data/changes.md`, one line per call, note, comment and new want in `## Out`'s form.
10. Run `python3 scripts/finish.py <folder> <round>`, adding `--since <round-k>` for a newer design round: it runs `trace.py requirements`, `decisions.py check`, builds `data/decide.html` with `decisions.py page`, runs `check-requirements.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - `trace.py requirements`: give each unnamed screen row a `From:` line, on the requirement built in it or as its own `From:` requirement.
    - `decisions.py check`: put `data/decisions.md` in its form.
    - `check-requirements.py`: a `Said:` not on a `## Wants` line, or holding `## Replaced` words, is rewritten from what stands or removed; a requirement quoting words `## For the tech design` keeps is removed; a `## Ruled out` term is taken out; a `new:` want is written in (step 6).
    It is the last thing run: after any change to `data/requirements.md`, `data/decisions.md` or `data/said.md`, run it again, every time.
11. Return what `## Out` says, not the requirements file: its fixed lines copied from finish.py's last run as printed, never written by hand, and a `Design note:` line for each answer, note or comment that changes the design.
