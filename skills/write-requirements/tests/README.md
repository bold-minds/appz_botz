# write-requirements tests

Tested like code, against `contract.md` and nothing else: one check for each line of the contract, each failing when that line breaks; every check is a script. Every reply item graded is a fixed line the contract gives (`Missing: …`, `Files: …`, `Publish: …`, `<P<n>|Q<n>>: <text> Pick: <pick>`, `Design note: …`, `Ready: yes|no`); free prose is never graded. A test fails only on a wrong result; time is reported, not graded, and each session's timeout only catches a hang.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_requirements.py` | `scripts/check-requirements.py` catches each of the contract's checks, one row per rule: every `Said:` quote word for word in `said.md` on the line its where names (`(accepted P<n>, <date>)` names the `requirements decision page` line), a `Said:` or `From:` on every requirement, ids unique and rising (a dropped id's gap allowed), nothing marked AI-added |
| Unit | `test_decisions.py` | `scripts/decisions.py` checks the decisions file, writes the owner's calls into it, and builds the decision page from the template |
| Unit | `test_grade.py` | `grade.py` passes the Feedling requirements written from design-app's approved Feedling round (`fixtures/feedling/`, the dry run) and a right trial of each case; broken one way at a time, it fails on that contract line and no other (62 rows). The cases are frozen right: each design approved or not, open or not, as its case needs; the revise case's folder passes the checks it hands the skill |
| Unit | `../../../scripts/test_trace.py` | `trace.py requirements` reads `board.md`: every row with a `Phone:` file is a part, the System row too (`system.svg`); a row named by no `From:` line, or a `From:` line naming no row, is a gap; the older `system.md` index still works |
| Integration | `cases/integration-found-it` | from an approved board (3 screen rows and System, a proposal accepted at design, one rejected, a quote a board comment replaced, an idea): every row named by a `From:` line in the contract's form; the accepted proposal traced as design-app logged it; the rejected one and the replaced words not requirements; the idea under Not requirements yet |
| E2E | `cases/e2e-revise-found-it` | the decision page's calls (accept, reject, answer), a note and a comment on a requirement come back: each logged in `said.md` and quoted in `changes.md` in the contract's forms, the date as given; the calls written in as `decisions.py apply` writes them; the accepted proposal a requirement `(accepted P1, <date>)`, the rejected one not; the comment rewrites A5's sentence with a `Said:` quoting it; earlier ids and sentences kept; the answer that changes a screen comes back as `Design note:`; `Ready: yes` |
| Chaos | `cases/chaos-design-not-approved` | a board comment after the "Approved: all" line: nothing written, and the contract's not-approved `Missing:` line |
| Chaos | `cases/chaos-design-open` | the design's decisions.md has P1 and Q1 open: nothing written, and `Missing: <design folder>/round-1/decisions.md: nothing open; open: P1, Q1` |
| Chaos | `cases/chaos-design-missing` | no design at all: nothing written, and a `Missing:` line naming the design |

On every case that writes, `grade.py` runs the skill's own `check-requirements.py` and `trace.py requirements` on the board, and `decisions.py` for the file, the page and the calls, then checks what those can't: `data/said.md` holds the design's `said.md` as given; `requirements.md` in the contract's form (`## Not requirements yet` there and last, no Look-only); every `From:` line names its row's Phone file (or `system.svg`), number and name; nothing a later line replaced, and no rejected proposal, is a requirement; `decide.html` byte for byte what `decisions.py page` makes; each check ran after the last change to `requirements.md`, `decisions.md` or `said.md` (`decisions.py apply` counting as one), from `transcript.jsonl`; the reply's lines; the case's files outside `<folder>/data/` as they were.

The `new` arm runs every time; the `baseline` arm, write-requirements as committed before this contract (`baseline/SKILL.md`, `scripts/`, `templates/`, from git HEAD on December 7th, 2026: it read `system.md`'s `## Interface` and kept a Look-only section), runs when the tests change (`both`) and must fail. Both arms use settle-question as it is now and the chain's `trace.py`. Models are pinned (`claude-sonnet-5-5`, the model build-app runs write-requirements on); sessions run with no user settings, plugins, hooks or MCP servers, with every tool inside a jail (`bwrap`) where only the trial folder can be written.

Not covered by script: whether a sentence says only what its quote or row says; whether a proposal is one people would be surprised not to have; which answers change the design (the revise case has one that plainly does). A person reads one result per change.

```
./run.sh <results folder>             # unit, then 3 trials of every case, new arm
./run.sh <results folder> 3 both      # new and the frozen baseline, when the tests change
```
