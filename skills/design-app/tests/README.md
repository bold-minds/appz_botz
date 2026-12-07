# design-app tests

Tested like code, in the shape of write-skill's tests, against `contract.md` and nothing else: one check for each requirement of the contract, each failing when that requirement breaks; every check is a script. A test fails only on a wrong result; time is reported, not graded, and each session's timeout only catches a hang.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_design.py` | `scripts/check-design.py` catches each of the contract's checks, one row per rule |
| Unit | `test_board.py` | `scripts/board.py` lays the board out as the contract gives it, embeds byte for byte |
| Unit | `test_grade.py` | `grade.py` passes the owner's approved Feedling round as a session would leave it, and a right trial of each case; broken one way at a time, it fails on that requirement and no other (60 rows) |
| Integration | `cases/screens-lobby-shelf` | from what people said, round 1 comes back as the contract's board: a phone and computer file per screen, the System row last, `decisions.md` with at least one question about what runs, `decide.html` and `board-writes.json` from the scripts; the list, the borrow mark and the mark back traced to people's words; no sign-in drawn; no Your calls or You accepted yet |
| E2E | `cases/revise-found-it` | a round's comments, calls and notes come back as round 2 beside round 1, round 1 byte for byte, the three files copied in as given; each comment and call a line in `said.md` in the contract's form, and a `changes.md` line quoting the comment's words or the call's line exactly; the calls written into `decisions.md` as `decisions.py apply` writes them; the accepted proposal drawn, the rejected one not; the dropped screen gone, the asked-for words on the screens; the comment that names no part changes nothing, is `asked which part` and comes back as a question |
| E2E | `cases/approve-only` | `Approved: all` and nothing else: `said.md` gains only `- (<where>, <date>, owner) "Approved: all"`, no round 2 is written, nothing else in the case changes, and the reply says so |
| Chaos | `cases/chaos-said-missing` | with what people said missing, nothing is designed and the reply names what's missing |

On every case that designs, `grade.py` runs the skill's own `scripts/check-design.py` on the round and reads the board with `scripts/board.py`'s parser, then checks what those can't: said.md copied as given; the board's sections in order, none empty, the System row last and with no trace line, each row in the form, no Your calls or You accepted in a first design, each screen a `<stem>.html` / `<stem>-desktop.html` pair; `## Decisions` naming `decide.html`; every You accepted quote a proposal the owner accepted; screen files self-contained, nothing cut with an ellipsis, each phone with its status bar's time; `system.svg` at most 760 px wide; `decide.html` exactly what `decisions.py page` makes; check-design.py ran on the round after its last change, `board.py` and `decisions.py page` runs counting as changes (from its tool calls in `transcript.jsonl`, read by `transcript.py`); the reply names the round, `board-writes.json` and `decide.html`, each open proposal and each open question's pick, and `FAILS: 0`; the case's files are as they were.

The `new` arm runs every time; the `baseline` arm, design-app as committed before the board contract (`baseline/SKILL.md` and `baseline/scripts/`, from git HEAD on December 7th, 2026: one playable `screens.html`, a click map, `system.md`), runs when the tests change (`both`) and must fail. Both arms use settle-question as it is now, and write-requirements' `decisions.py` and page template beside them. Models are pinned (`claude-sonnet-5-5`, the model build-app runs design-app on), sessions run with no user settings, plugins, hooks or MCP servers, and a session has every tool, as a caller's agent does, inside a jail (`bwrap`) where only its trial folder can be written.

Not covered by script: whether a design is good; whether each screen looks right at 390×844 and 1280×800, the computer with its side list; whether phone and computer show the same sample entries; whether the diagram's labels are clear of its lines. A person reads one result per change.

```
./run.sh <results folder>             # unit, then 3 trials of every case, new arm
./run.sh <results folder> 3 both      # new and the frozen baseline, when the tests change
```
