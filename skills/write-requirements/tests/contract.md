# write-requirements contract

What write-requirements reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. The owner accepted it on the decision page on December 7th, 2026 (P1 read the approved board, P2 wait for "Approved: all", P3 revisions from calls, notes and comments; Q1 nothing until the design is done; Q2 the requirements are read and commented on as a doc, picks on the decision page). Q2 replaced the same day by the owner: "having me go through and explicitly confirm what is already completely confirmed by the design is wasteful. This sort of review is good only for anything that is unclear or in question" — the requirements are not put to her; only the decision page, when it holds something. It reads what design-app writes under its contract of December 7th, 2026 (the design board).

## Reads

- `<design folder>/said.md`: what people said, from design-app, each with where it was said, including the board comments and decision-page calls design-app logged there. AI notes are not people.
- `<design folder>/round-<N>/`, the highest round, approved by the owner: `<design folder>/said.md` holds a line `- (<where>, <date>, owner) "Approved: all"` with no board comment or decision-page line after it. Without it nothing is written and the reply says the owner approves the design first.
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, trace lines, `Phone: screens/<stem>.html`, `Computer: screens/<stem>-desktop.html`) and its System row; the screen files they point to.
  - `decisions.md`: the design's proposals and questions with their status. The design is done only when none is `open`; with any open, nothing is written and the reply names them (owner, December 7th, 2026: "We don't move to requirements until design is done.").
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, and what came back, with the date, which every `Decided:` and `(accepted P<n>, <date>)` writes word for word as given (`December 7th, 2026`):
  - `calls.md`: the decision page's saved `lines` (`P1: accept` · `P2: change: <sentence>` · `P3: reject` · `Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `P1: <note>`, one per line;
  - `comments.md`: anything the owner says about a requirement, wherever she says it, `### A<n>` then the words as given.
  At least one of these comes back.

## Writes, in `<folder>/data/`

- `said.md`: what people said, copied as given; when revising, one line added per call, note and comment:
  - `- (requirements decision page, <date>, owner, <accepted P<n>|changed P<n>|rejected P<n>|Q<n> picked|Q<n> answered>) "<the proposal as accepted, changed or rejected, the pick, or the answer>"`, its note added as `; note: "<note>"`; a note on a card with no call: `- (requirements decision page, <date>, owner, note on <P<n>|Q<n>>) "<note>"` (`requirements decision page` keeps these apart from the design's `decision page` lines, whose ids repeat);
  - `- (requirements comment on A<n>, <date>, owner) "<words>"`.
- `requirements.md`:
  ```
  # Requirements: <app>

  ## <area, in people's words>

  **A1. <one plain sentence in people's terms>.**
  Said: "<shortest exact quote>" (<where it was said, as said.md gives it>)
  From: screens/<stem>.html (<n>. <row name>)

  ## Not requirements yet
  - <what>: Said: "<quote>" (<where>)
  ```
  A requirement is one of: what a person said (`Said:` the shortest exact quote, with where); what a board row needs to work (`From:` only, the sentence saying only what that row shows; the System row as `From: system.svg (<n>. System)`); a proposal the owner accepted, here (`Said: "<the sentence as accepted>" (accepted P<n>, <date>)`) or at design (`Said:` the whole sentence exactly as `said.md` quotes it, its closing period included, with its `(decision page, <date>, owner, accepted P<n>)` from `said.md`). Every requirement has a `Said:` or `From:` line; every board row, the System row included, is named by a `From:` line; ids run `A1`, `A2`, … in file order, never change, and a revision's new requirements take the next ids after all earlier ones; nothing no one said or accepted, and nothing a later `said.md` line replaced, removed or dropped. `## Not requirements yet` holds what people called an idea, a maybe or later, and is there even when empty.
  When revising: a comment that says what A<n> should be rewrites its sentence (same id, a `Said:` quoting the comment); one that asks a question becomes a `Q<n>`; one that would change a board row keeps A<n> and is returned as a `Design note:`; one that drops A<n> removes it, and its id is never reused. An answer that clashes with an earlier sentence keeps the sentence and becomes a `Q<n>` with a pick.
- `decisions.md`: this skill's proposals and questions (`### P<n>`, `### Q<n>`), in the form `decisions.py check` passes.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`; published with the `db` capability, it saves the calls and notes to its store; no copy button.
- When revising: `changes.md`, `- "<the call's line, the note or the comment's words, as given>": <what changed>`, one per call, note and comment.

## Returns

When an input is missing, the design isn't approved, or the design's decision page has anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it (`case/design/round-1/`, never shortened):
- `Missing: <the input as ## Reads names it>: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <design folder>/round-<N>/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise, each on its own line:
- `Files: <folder>/data/`, then `Publish: decide.html with the db capability` when `decisions.md` holds any proposal or question, else `Publish: nothing to decide`. The requirements themselves are not put to the owner;
- each open proposal and question, `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`, the pick word for word as `decisions.md` gives it;
- each answer, note or comment that changes the design: `Design note: <what changes>`;
- the last line of each check, one line each: `trace.py requirements: <its last line>`, `decisions.py check: <its last line>`, `check-requirements.py: <its last line>`;
- `Ready: yes` only when nothing in `decisions.md` is open, else `Ready: no`.

## Checks

- `trace.py requirements --design <round>/board.md --requirements data/requirements.md`: every board row is named by a `From:` line, every `From:` names a row; the System row's path is `system.svg`. (trace.py learns to read `board.md`.)
- `decisions.py check data/decisions.md`.
- `check-requirements.py <folder>`: every `Said:` quote is in `said.md` word for word; every requirement has a `Said:` or `From:`; ids unique and in order; no requirement marked AI-added.
