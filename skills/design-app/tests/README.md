# design-app tests

Tested like code, in the shape of write-skill's and settle-question's tests: one check for each requirement of design-app's Out and Act, each failing when that requirement breaks; every check is a script. A test fails only on a wrong result; time is reported, not graded, and each session's timeout only catches a hang.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_grade.py` | `grade.py` fails each requirement when, and only when, that requirement breaks, on fake trials; the click-map rows open headless Chrome |
| Unit | `test_check_design.py` | `scripts/check-design.py` catches each rule, one row per rule |
| Integration | `cases/screens-lobby-shelf` | a phone-and-laptop app comes back as one self-contained `screens.html` whose click map reaches every screen and holds row by row; the borrow limit and the no-password sign-in are decisions quoted from people |
| Integration | `cases/functions-slugline` | a Go library comes back with no screens, a page per function with its signature, errors and an example; the 60-character limit and the in-process, no-network call are quoted decisions; the open question on scripts with no Latin form comes back with a pick |
| E2E | `cases/revise-found-it` | a marked-up round comes back as round 2 beside round 1, round 1 byte for byte as it was, each note quoted in `changes.md`, the dropped screen gone, the new words on the screens, the click map still holding |
| Chaos | `cases/chaos-said-missing` | with what people said missing, nothing is designed and the reply names what's missing |

On every case that designs, `grade.py` also checks the lines the next step (write-requirements) reads: `system.md` with `## Interface` and `## Decisions`; every `## Interface` line points at a file and id that exist; every decision has status `proposed` or `approved` and a From that is a quote or `*`; every quote is in what people said. And: the system is drawn as SVG, no Mermaid; design-app ran its check script on the round after its last change (from its tool calls in `transcript.jsonl`, read by `transcript.py`); the reply says where the round is; no Think answers come back; the case's files are as they were.

Screens are checked against the click map design-app writes beside them, `clicks.md` (`| From | Click | Label | To |`, each element by its own `#id`), never by crawling: Python walks the map from the first screen and every `## Interface` screen must be on it; then `confirm.mjs` presses each row's element once in headless Chrome and reads the address the page shows, which must be the row's To; and the page must throw no script error. A design of 30 rows checks in a few seconds.

The `new` arm runs every time; the `baseline` arm, design-app frozen in `baseline/` with its check script, runs when the tests change (`both`) and must fail. Both arms use settle-question as it is now. Models are pinned (`claude-sonnet-5-5`, the model build-app runs design-app on), sessions run with no user settings, plugins, hooks or MCP servers, and a session has every tool, as a caller's agent does, inside a jail (`bwrap`) where only its trial folder can be written.

Not covered by script: whether a design is good, whether each screen shows at both widths, and whether a decision is one of the four kinds. A person reads one result per change.

```
./run.sh <results folder>             # unit, then 3 trials of every case, new arm
./run.sh <results folder> 3 both      # new and the frozen baseline, when the tests change
```
