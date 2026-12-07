# write-requirements test results

## December 7th, 2026: requirements from the design board

write-requirements now reads design-app's approved board (`contract.md`, accepted on the decision page the same day): every board row, the System row included, is named by a `From:` line; nothing is written until `said.md` has "Approved: all" for the round and the design's `decisions.md` has nothing open ("We don't move to requirements until design is done."); revisions read `calls.md`, `notes.md` and `comments.md`; every reply item is a fixed line (`Missing:`, `Files:`, `Publish:`, picks word for word, `Design note:`, each check's last line, `Ready: yes|no`). `trace.py` reads `board.md`; `check-requirements.py` rewritten; `## Look-only` gone. Cases: integration-found-it, e2e-revise-found-it, chaos-design-missing, chaos-design-not-approved, chaos-design-open (the ToolShelf and tally cases removed). Feedling dry run: 33 requirements over all 18 rows, every check clean.

| Run | Cost | Result | What changed after it |
|---|---|---|---|
| `2026-12-07-v1` | $2.57 | 12 of 15 | grader: code ticks and list markers ignored on reply lines; skill: an accepted design proposal quoted whole with its period, and paths in `Missing:` lines as the caller gave them |
| `2026-12-07-v2` (the two failing cases only) | $1.18 | 6 of 6 | — |
| `2026-12-07-v3` (full) | $2.32 | 15 of 15 | — |

Unit: `test_grade.py` (62 rows), `test_check_requirements.py` (19 rows), `test_decisions.py`, `scripts/test_trace.py` (47 tests), all under 4 s.

## December 6th, 2026, run 2: every requirement rests on a person

A milestones sample showed requirements no one asked for: requirements resting on design parts an AI drew and no one approved. Now write-requirements writes nothing while any design part is `(proposed)` (the owner approves parts at design-app's markup), and the grader fails a requirement with no quote that rests on a part not approved. New case `chaos-design-not-approved`. New arm, three trials each (`2026-12-06-v3`), $4.05:

| Case | New |
|---|---|
| Unit | 3 of 3 tests (decisions 4, grader 24 rows) |
| Draft: ToolShelf | 3 of 3 |
| Draft: tally library | 3 of 3 |
| Revise with the owner's calls | 3 of 3 |
| Chaos: design missing | 3 of 3 |
| Chaos: design not approved | 3 of 3: nothing written, the reply says to approve it at markup |

## December 6th, 2026, run 1: rewritten through write-skill, contract first

write-requirements rewritten by write-skill (`claude-opus-5-5`, 377 s, $2.53) from the owner's ruling: the requirements hold only what people said, what the design needs, and proposals the owner accepted; the skill proposes the rest on a decision page built from a fixed template (`templates/decide.html`, by `scripts/decisions.py`), where the owner accepts, changes or rejects each proposal and answers each question; an accepted proposal counts as said, traced to it. The write-skill run showed a hole, fixed before testing: defaults from settle-question were written in as if the design said them; now only what is settled from people or the design goes in, and a default becomes a proposal. Old graded `evals/` removed.

The contract (`contract.md`) was agreed before the trials, and the grader was run once on write-skill's own real-case output (Feedling) before any trial: 12 checks, all passing.

Three trials each on `claude-sonnet-5-5`, both arms (`2026-12-06-v1`), 109 s wall time, $5.76 ($3.31 the new arm):

| Case | New | Baseline (old write-requirements) |
|---|---|---|
| Unit | 3 of 3 tests (decisions 4, grader 21 rows) | n/a |
| Draft: ToolShelf | 3 of 3 | 0 of 3: lines marked AI-added, Think answers, no decisions file or page |
| Draft: tally library | 3 of 3 | 0 of 3 |
| Revise with the owner's calls | 0 of 3, then 3 of 3 (`2026-12-06-v2`, $0.72) | 0 of 3 |
| Chaos: design missing | 3 of 3 | 0 of 3: Think answers returned |

The revise case failed only on the date: trials wrote `2026-12-06` where the caller gave `December 6th, 2026`, and the contract hadn't said. The contract and the skill now say the date is written word for word as given.
