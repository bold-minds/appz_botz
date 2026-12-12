# write-requirements contract

What write-requirements reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. The owner accepted it on the decision page on December 7th, 2026 (P1 read the approved board, P2 wait for "Approved: all", P3 revisions from calls, notes and comments; Q1 nothing until the design is done; Q2 the requirements are read and commented on as a doc, picks on the decision page). Q2 replaced the same day by the owner: "having me go through and explicitly confirm what is already completely confirmed by the design is wasteful. This sort of review is good only for anything that is unclear or in question" — the requirements are not put to them; only the decision page, when it holds something. It reads what design-app writes under its contract of December 7th, 2026 (the design board). Later the same day the owner found "residual" errors in the design, requirements and milestones: every step had read `said.md` as a log in which every line still stood. Since then the requirements are built only from what stands, design-app's `round-<N>/stands.md`. On December 8th, 2026 the owner ruled that design, business requirements and tech design each keep to their own role: "The requirements shouldn't need it either. Those are business requirements. Its when we get to the tech/system design that we ask these questions." So nothing about how or where the app is built or runs is a requirement: `stands.md`'s `## For the tech design` is never read here, and design-app no longer draws a System row (an older round's, a row with no `Phone:` file, needs no requirement).

## Reads

- `<design folder>/said.md`: what people said, from design-app, each with where it was said, including the board comments and decision-page calls design-app logged there. AI notes are not people.
- `<design folder>/round-<N>/`, the highest round, approved by the owner: `<design folder>/said.md` holds a line `- (<where>, <date>, owner) "Approved: all"`, and after it no board comment and no decision-page line but calls whose design revisions changed nothing drawn (design-app's rule, December 7th, 2026: answers to questions on what stands keep the approval): design-app's `check-design.py --approved <round>` prints `Approved: yes`. Without it nothing is written and the reply says the owner approves the design first.
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, trace lines, `Phone: screens/<stem>.html`, `Computer: screens/<stem>-desktop.html`); the screen files they point to. An older round may also have a System row: it is read as no screen row.
  - `decisions.md`: the design's proposals and questions with their status. The design is done only when none is `open`; with any open, nothing is written and the reply names them (owner, December 7th, 2026: "We don't move to requirements until design is done.").
  - `stands.md`, what stands, in design-app's form: `## Wants` (each want with its shortest exact quote and where, as `said.md` gives it; accepted proposals among them), `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them). The only source the requirements are built from; without it nothing is written and the reply has its `Missing:` line.
- A folder to write in.
- The `skillz:settle-question` skill.
- When revising: its own folder as it left it, and what came back, with the date, which every `Decided:` and `(accepted P<n>, <date>)` writes word for word as given (`December 7th, 2026`):
  - `calls.md`: the decision page's saved `lines` (`P1: accept` · `P2: change: <sentence>` · `P3: reject` · `Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `P1: <note>`, one per line;
  - `comments.md`: anything the owner says about a requirement, wherever they say it, `### A<n>` then the words as given;
  - a newer design round: the highest `round-<N>/` past `round-<k>/`, the round the requirements were last written from, as the caller names it (a want can reach `stands.md` only in a later design round, a Clean that sorts a note in, and the requirements need a way to take it in; words that round places under `## For the tech design` are no want and need nothing here). Each want new in what stands since `round-<k>/` becomes a requirement; one that clashes with an earlier requirement's sentence keeps that sentence and is asked as a `Q<n>`, its pick what the later words say.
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
  A requirement is one of: what a person said (`Said:` the shortest exact quote, with where); what a screen row needs to work (`From:` only, the sentence saying only what that row shows); a proposal the owner accepted, here (`Said: "<the sentence as accepted>" (accepted P<n>, <date>)`) or at design (`Said:` the whole sentence exactly as `said.md` quotes it, its closing period included, with its `(decision page, <date>, owner, accepted P<n>)` from `said.md`). A `Said:` quoting a line of the design's `said.md` quotes a `## Wants` line of `stands.md` (an accepted proposal included), never a `## Replaced` line or the words `## Replaced` lists; no requirement sentence or `Said:` uses a `## Ruled out` term. Every requirement has a `Said:` or `From:` line; every screen row is named by a `From:` line; nothing comes from `stands.md`'s `## For the tech design`, and no `Said:` quotes its words; ids run `A1`, `A2`, … in file order, never change, and a revision's new requirements take the next ids after all earlier ones; nothing no one said or accepted, and nothing a later `said.md` line replaced, removed or dropped (what `stands.md` lists under `## Replaced` or `## Ruled out`). `## Not requirements yet` holds what people called an idea, a maybe or later, and is there even when empty.
  When revising: a comment that says what A<n> should be rewrites its sentence (same id, a `Said:` quoting the comment); one that asks a question becomes a `Q<n>`; one that would change a board row keeps A<n> and is returned as a `Design note:`; one that drops A<n> removes it, and its id is never reused. An answer that clashes with an earlier sentence keeps the sentence and becomes a `Q<n>` with a pick.
- `decisions.md`: this skill's proposals and questions (`### P<n>`, `### Q<n>`), in the form `decisions.py check` passes.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`; published with the `db` capability, it saves the calls and notes to its store; no copy button.
- When revising: `changes.md`, `- "<the call's line, the note or the comment's words, as given>": <what changed>`, one per call, note and comment, and `- "<the want's quote>" (<its where>): <what changed>` for each want new since `round-<k>/`.

## Returns

When an input is missing, the design isn't approved, or the design's decision page has anything open: nothing written, and one line per missing thing, each path written exactly as the caller gave it (`case/design/round-1/`, never shortened):
- `Missing: <the input as ## Reads names it>: <what it must contain>`; for what stands, `Missing: <design folder>/round-<N>/stands.md: <what it must contain>`;
- not approved: `Missing: <design folder>/round-<N>/: an "Approved: all" line in said.md after this round; the owner approves the design first`;
- anything open: `Missing: <design folder>/round-<N>/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise, each on its own line:
- the reply's fixed lines, which are what `scripts/finish.py <folder> <round>` prints on the folder as the skill leaves it, copied as printed from its last run, never written by hand (owner, December 7th, 2026: the checks "have to run after any change"):
  - `Files: <folder>/data/`, then `Publish: decide.html with the db capability` when `decisions.md` holds any proposal or question, else `Publish: nothing to decide`. The requirements themselves are not put to the owner;
  - each open proposal and question, `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`, the pick word for word as `decisions.md` gives it;
  - the last line of each check, one line each: `trace.py requirements: <its last line>`, `decisions.py check: <its last line>`, `check-requirements.py: <its last line>`;
  - `Ready: yes` only when nothing in `decisions.md` is open, else `Ready: no`;
- each answer, note or comment that changes the design: `Design note: <what changes>`.

## Checks

`scripts/finish.py <folder> <round>` runs the three below in this order, building `decide.html` with `decisions.py page` between the second and third, and prints each FAIL, then the reply's fixed lines; it exits 1 when a check's last line isn't `GAPS: 0` or `FAILS: 0`. It is the last thing the skill runs: after any change to `data/requirements.md`, `data/decisions.md` or `data/said.md`, it runs again.

- `trace.py requirements --design <round>/board.md --requirements data/requirements.md`: every screen row is named by a `From:` line, every `From:` names a screen row; a row with no `Phone:` file (an older round's System row) is not one.
- `decisions.py check data/decisions.md`.
- `check-requirements.py <folder> <round>`: every `Said:` quote is in `said.md` word for word; every requirement has a `Said:` or `From:`; ids unique and in order; no requirement marked AI-added; `<round>/stands.md` there and in its form; every `Said:` naming a line of the design's `said.md` names a `## Wants` line, never `## Replaced` words (lines this skill adds after the design are not in `stands.md`); no `Said:` quotes words `## For the tech design` keeps; no `## Ruled out` term, as a whole word whatever its case, in a requirement's sentence or `Said:` quote. With `--since <round-k>` (and `finish.py ... --since <round-k>`), each `## Wants` line of `<round>/stands.md` that `<round-k>/stands.md` doesn't have under `## Wants` is quoted by a requirement's `Said:`, on its line or on a line of the same words. It reads `stands.md` with design-app's `check-design.py`.
