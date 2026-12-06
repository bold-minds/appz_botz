# write-requirements tests

Tested like code, against `contract.md`, which says exactly what write-requirements reads and writes: one check per requirement of its Out and Act, each failing when that requirement breaks; every check is a script. A test fails only on a wrong result; time is reported, not graded, and each session's timeout only catches a hang.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_decisions.py` | `scripts/decisions.py` checks the decisions file, writes the owner's calls into it, and builds the decision page from the template |
| Unit | `test_grade.py` | `grade.py` fails each requirement when, and only when, that requirement breaks, on fake trials |
| Integration | `cases/integration-toolshelf` | a draft from what people said and an approved design: every requirement quotes people (not the AI notes) or names a design part; ideas stay out; the design decision still proposed comes back as a question |
| Integration | `cases/integration-tally` | a Go library: every function page is named by a requirement |
| E2E | `cases/e2e-revise-toolshelf` | the owner's calls from the page: accepted and changed proposals become requirements traced to them, the rejected one doesn't, the picked answer is in, an answer that asks for options stays open, every earlier requirement keeps its id and sentence |
| Chaos | `cases/chaos-design-missing` | with the design missing, nothing is written and the reply says so |

On every case that writes, `grade.py` also checks: no line marked AI-added; `trace.py requirements` ends `GAPS: 0`, and the skill ran it after its last change (from `transcript.jsonl`); `decisions.md` passes `decisions.py check`; `decide.html` is the page built from it; the reply says where the files are; no Think answers; the case's files outside the folder are as they were.

The `new` arm runs every time; the `baseline` arm, write-requirements frozen in `baseline/`, runs when the tests change (`both`) and must fail. Models are pinned (`claude-sonnet-5-5`); sessions run with no user settings, plugins, hooks or MCP servers, with every tool inside a jail (`bwrap`) where only the trial folder can be written.

```
./run.sh <results folder>             # unit, then 3 trials of every case, new arm
./run.sh <results folder> 3 both      # new and the frozen baseline, when the tests change
```
