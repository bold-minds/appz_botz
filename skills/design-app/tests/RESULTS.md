# design-app test results

## December 7th, 2026: the design board

design-app rewritten to the board layout the owner approved for Feedling (`contract.md`, accepted on the decision page the same day): every screen a finished-looking phone file and computer file, `board.md` (Your calls; What you asked for, Needed for those to work, You accepted; How it runs with the hand-drawn diagram last), proposals and open questions on the decision page (`decisions.md`, `decide.html`), and `board-writes.json` for the caller to publish. Revisions read board comments, decision-page calls and notes, or `Approved: all`. No click-through file or click map; apps with no screens are left for later. New `scripts/board.py`; `scripts/check-design.py` rewritten; `scripts/confirm-clicks.mjs` gone. Cases: functions-slugline removed; revise-found-it rebuilt; approve-only added.

| Run | Cost | Result | What changed after it |
|---|---|---|---|
| `2026-12-07-v1` | $6.86 | 4 of 12 | three grader bugs fixed; skill: dates word for word, the check runs last, picks word for word in the reply |
| `2026-12-07-v2` | $5.95 | 11 of 12 | reply names `changes.md`; an accepted proposal is traced on the rows it changes, a row of its own only when it needs a screen; revise case's round 1 redrawn to the design bar |
| `2026-12-07-v3` | $5.79 | 10 of 12 | the "which part" question and a missing input are fixed reply lines (`Which part: …?`, `Missing: …`), graded exactly |
| `2026-12-07-v4` | $5.98 | 12 of 12 | lobby case cut from 9 messages (~10 screens) to 6 (~3 screens and a wait) |
| `2026-12-07-v5` | $2.58 | lobby 3 of 3 | — |
| `2026-12-07-v6` (what stands: `stands.md`, Clean, new case clean-residuals) | $6.29 | 14 of 15 | grader: a `# ` title in changes.md is not a change line (2 clean trials re-graded clean). The one miss is the skill's: a clean trial restyled a screen after its last check, the same slip as v1's lobby trial (its design passes the check when run afterwards). Skill: after any change run the check again, and run it once more before returning, its last line in the reply |
| `2026-12-07-v7` (clean-residuals and lobby only) | $3.76 | 6 of 6 | — |
| `2026-12-07-v11` (a revision sorts only what is new and never re-asks a settled line; the approval carries over a revision that draws nothing new; new case revise-answer-carries), 1 try per case | $3.00 | 6 of 6 | — |
| `2026-12-07-v10` (open questions change nothing; Replaced only when a later line decides the same thing differently; a Clean never removes on its own, it asks; a Term in a standing want's words is a conflict asked, not an exclusion; Ruled out compared thing by thing; sorters at sonnet medium), 1 try per case | $2.73 | 4 of 5, then 5 of 5 re-graded | grader: "no cleanup or new round was needed" now reads as no new round |
| `2026-12-07-v9` (two independent sorts compared by compare-stands.py; a line may be a want and back a Ruled out entry), 1 try per case | $2.67 | 4 of 5, then 5 of 5 re-graded | grader: a Clean re-sort that finds one more thing a want rules out hasn't moved that line; only a change in the Wants / Replaced partition or a dropped term counts |
| `2026-12-07-v8` (finish.py: one run of every check prints the reply's fixed lines), 1 try per case | $2.17 | 5 of 5 | v6's clean miss re-read: the grader took a `>` inside a quoted grep for a write; with the grader fixed that trial passes |

Unit: `test_check_design.py` (33 rows), `test_board.py`, `test_grade.py` (60 rows), all under 3 s. A full run now costs about $4.50; most of it is the lobby case at about $0.86 a trial.

## December 6th, 2026, run 3: approval recorded per part

A milestones sample showed requirements no one asked for: the chain had treated an AI-made design no one reviewed as agreed. Now every `## Interface` line ends `(proposed)`, or `(approved <date>)` once the owner approves that part at markup (`Approved: all` or `Approved: <file>#<id>`); a part a note changes stays proposed; `check-design.py` fails a line with neither. `contract.md` written. New arm, three trials each (`2026-12-06-v8`), $3.62:

| Case | New |
|---|---|
| Unit | 2 of 2 tests (check-design 15 rows, grader 38 rows) |
| Screens: lobby bookshelf | 3 of 3 |
| Functions: Go slug library | 3 of 3 |
| Revise: marked-up round, `Approved: all` | 3 of 3: the untouched part approved with the markup's date, the parts notes changed still proposed |
| Chaos: what people said missing | 3 of 3 |

## December 6th, 2026, run 2: the click map

Screens are now checked against a click map design-app writes beside them (the owner's idea), not by crawling. design-app writes `clicks.md`, `| From | Click | Label | To |`, every clickable element named by its own `#id`, a `wait` row for each wait screen and `bar` for the review controls above the frames; every field holds a sample entry; the page shows `#<screen>` in its address after every change; and design-app opens `screens.html` in a headless browser and fixes each script error before checking the round (1,355 words now). The test walks the map from the first screen in Python, presses each row's element once in headless Chrome (`confirm.mjs`) and reads the address, and fails a page that throws. The crawler this replaces (`reach.mjs`) took up to 4 minutes a design and needed a patch for each new way a design was built; the click map checks a design in seconds.

New arm, three trials each (`2026-12-06-v7`), $2.49, 13 to 210 s a trial:

| Case | New |
|---|---|
| Unit | 2 of 2 tests (check-design 14 rows, grader 36 rows) |
| Screens: lobby bookshelf | 3 of 3 |
| Functions: Go slug library | 3 of 3 |
| Revise: marked-up round | 3 of 3 |
| Chaos: what people said missing | 2 of 3: one trial took the README's one line as what people said and designed anyway |

The baseline, design-app frozen in `baseline/`, failed every case of run 1 and every trial of the screens and markup cases in `2026-12-06-v4`: Think answers returned, no SVG diagram, no click map.

Along the way (`2026-12-06-v4` to `-v6`), the map's format was tightened as trials showed what it left open: `bar` for the review controls; each element by its id, not its label (labels as written didn't match the page); ids kept on the elements shown in both frames; an element on a wait screen pressed as soon as it shows. All design-app test runs on December 6th cost $16.88.

## December 6th, 2026, run 1: rewritten through write-skill

design-app rewritten by write-skill (`claude-opus-5-5`, 269 s, $1.31) from the owner's rulings: once per app; a system diagram drawn by hand as SVG, never Mermaid; a decisions table of four kinds only (what runs, how the parts talk, limits people stated, hard-to-undo picks); a check script of three checks (every `## Interface` line points at a file and id that exist; every decision has status `proposed` or `approved` and a From that is a quote or `*`; every quote is in what people said). 2,353 words down to 1,162. Put back by hand after the write-skill run, which had cut them: the fold mark, the phone status bar and waits played out in real time (the owner's standing rules for drawn screens), and an optional look to fit. Old graded `evals/` removed.

| Case | New | Baseline (old design-app) |
|---|---|---|
| Screens: lobby bookshelf | 2 of 3: one `screens.html` throws on load (`Identifier 'top' has already been declared`), so no screen shows | 0 of 3: Think answers returned; no SVG diagram in 2; one page throws the same error |
| Functions: Go slug library | 3 of 3 | 0 of 3: Think answers returned, no SVG diagram |
| Revise: marked-up round | 3 of 3 | 0 of 3: Think answers returned |
| Chaos: what people said missing | 3 of 3 | 0 of 3: Think answers returned |

Grader fixes during the run: the markup case's round 1 rewritten in the new form; the library case asks for the in-process decision, not the `-2, -3` rule, which is none of the four kinds; a `>` inside `<script>` in a read-only command no longer counts as a write.

## 2026-12-08: re-run after UX, requirements and tech were kept apart

`2026-12-08-v1`, new arm, 1 try per case: 5 of 6 ($2.38). revise-answer-carries failed one fact: round 3's `## Decisions` named `decide.html` where round 2's named the published page's address. The skill said to use an address only "if the caller gave one"; the page is updated in place, so a revision now keeps round N's address (SKILL step 7, step 10, contract). `2026-12-08-v2`, that case alone: PASS ($0.24).
