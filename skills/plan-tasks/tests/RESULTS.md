# plan-tasks test results

## December 8th, 2026: tasks from what stands, scripted tests

plan-tasks rebuilt to `contract.md`, the way design-system, design-api, plan-milestones and write-stories were. It used to write the whole technical design of one milestone (its parts, arrows, a Mermaid diagram) beside the milestones file; design-system and design-api now own that, once per app, so plan-tasks only maps the milestone's scenarios to tests and cuts its build into tasks. It reads plan-milestones' approved plan (`check-milestones.py --approved`), write-stories' stories (ready), and design-system's tech design (ready), all gated by `check-tasks.py --inputs`; it writes `data/tasks.md` (the scenario → test map, the tests per level, the tasks), `data/tasks.svg` (the task graph, drawn by hand) and `data/tasks.html` (`scripts/tasks_page.py`); `decisions.md` only when a hard-to-undo choice is left. `scripts/check-tasks.py` has one check per contract line; `scripts/finish.py` builds the page, runs it and prints the reply's lines. The old model-judged `evals/` and `check-design.py` are gone (the latter kept as `baseline/`); `tests/` replaces them.

Feedling dry run (run-4's approved plan, stories, tech design and round-4 design, Milestone 1, written by following the skill): 24 scenarios, part 12, attach 3, flow 9; 53 tests (12 part, 32 attach, 9 flow); 28 tasks: the frame (about 290 lines), 11 part tasks and 16 attach tasks, each 40 to 280 lines. `finish.py`: `check-tasks.py: FAILS: 0`, `Ready: yes`, nothing to decide. Page checked headless at 1280 and 400 px. It lives in the strategy repository, not here: its stories and what stands name the product Feedling rebuilds, which this repository never names.

Unit only: `test_check_tasks.py` (45 rows and 3 tests), `test_finish.py` (9 tests), `test_tasks_page.py` (6 tests), `test_grade.py` (50 rows and the frozen cases), 10.7 s together; `scripts/test_trace.py` (53 tests). No trials run yet. One try per case, new arm, is estimated at about $0.40: plan-milestones' four cases cost $0.56 at one try; the integration case writes a map, nine tasks, a drawing and a page, about $0.20; the revise case about $0.15; the chaos case writes nothing, about $0.05. `both` arms, about $0.80.

## 2026-12-08: first trial run, frames summed from their parts

`2026-12-08-v1`, new arm, 1 try per case: 3 of 3 ($0.64).
