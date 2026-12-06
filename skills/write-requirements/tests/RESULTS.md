# write-requirements test results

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
