# Models per step

## Rebuilt skills

Every rebuilt skill's model trials run on `claude-sonnet-5-5`, set as `MODEL` in its `tests/run.sh` (a session is pinned to it, with no user settings, plugins, hooks or MCP servers). Each skill's results, run by run with cost and what changed after each, are in its `tests/RESULTS.md`.

| Skill | Model for trials | Set in | Results |
|---|---|---|---|
| design-app | claude-sonnet-5-5 | `skills/design-app/tests/run.sh` | `skills/design-app/tests/RESULTS.md` |
| write-requirements | claude-sonnet-5-5 | `skills/write-requirements/tests/run.sh` | `skills/write-requirements/tests/RESULTS.md` |
| design-system | claude-sonnet-5-5 | `skills/design-system/tests/run.sh` | `skills/design-system/tests/RESULTS.md` |
| design-api | claude-sonnet-5-5 | `skills/design-api/tests/run.sh` | `skills/design-api/tests/RESULTS.md` |
| plan-milestones | claude-sonnet-5-5 | `skills/plan-milestones/tests/run.sh` | `skills/plan-milestones/tests/RESULTS.md` |
| write-stories | claude-sonnet-5-5 | `skills/write-stories/tests/run.sh` | `skills/write-stories/tests/RESULTS.md` |
| plan-tasks | claude-sonnet-5-5 | `skills/plan-tasks/tests/run.sh` | `skills/plan-tasks/tests/RESULTS.md` |
| write-code | claude-sonnet-5-5 | `skills/write-code/tests/run.sh` | `skills/write-code/tests/RESULTS.md` |
| write-pr | claude-sonnet-5-5 | `skills/write-pr/tests/run.sh` | `skills/write-pr/tests/RESULTS.md` |

Override a run with `MODEL=<id> ./run.sh <results folder>`. A model is changed only after case runs show the smaller one passing every assertion; the results files hold those runs.

## Old skills, not yet rebuilt

`build-app`, `build-story`, `design-tech` and `ship-milestone` have no `tests/` folder. Their model picks come from an earlier round, kept in each skill's `evals/`.

| Step | Pick | Smaller candidate tried | Result |
|---|---|---|---|
| design-tech | Sonnet, high | none | proof: 9 of 9 runs pass every assertion on claude-sonnet-5-5 |
| build-story | Sonnet, high | Haiku, high (6 runs) | ruled out: one-pr-small-fix run-2 scores 13/14 |
| ship-milestone | Sonnet, medium | Haiku, medium (1 run) | ruled out: 8/9, three answers carry no quote of a line and where it is |
| build-app | Sonnet | none | final round 125/126 with the old eight steps; one miss left |

Haiku is claude-haiku-5-5. A candidate is ruled out by one failed assertion in any run.

## Review skills

`address-review` and `staff-review` have no `run.sh`. Their pick comes from one replay of a real review round, in each skill's `tests/RESULTS.md`; a skill can't switch its own model, so each names it in `## In` for whoever starts it.

| Step | Pick | Smaller candidate tried | Result |
|---|---|---|---|
| address-review | Opus | Sonnet, high (3 runs) | ruled out on judgement, not checks: one run passed every check but picked a library over the platform's; two timed out |
| staff-review | Opus; its reviewer subagent Opus, high | none of its own | address-review's replay |
