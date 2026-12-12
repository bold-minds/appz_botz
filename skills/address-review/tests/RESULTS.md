# address-review test results

## Replay of a real review round, Sonnet 5.5 against Opus 5.5 (high effort)

Pick: Opus. The owner, after reading the comparison: "I don't think Sonnet is worth it here". Sonnet's sorting and causes matched, but its skill rule held only by wording (Opus added a check that fails the rule broken) and its fix plan for comment 3 added a library where the platform's own `Intl.PluralRules` does it.

Question: does address-review's judgement on Sonnet match Opus's? The case (`cases/owner-round/`) is the owner's second review round of Feedling's task T4 (pull request #32): three line comments, graded against what Opus wrote in the real round. The skills are frozen at the commit before the skill change Opus made for comment 2 (`expect.json`). Each trial does steps 1 to 5 and writes review.md (Kind, Cause, Change, Test, Reply), then stops: no code fix, no push, no post. `run.sh` runs it in a jail with a fake `gh`; `grade.py` grades it; `compare.md` (beside the saved runs) puts each trial's comment-2 rule and test next to Opus's commit in the real round.

The key: comment 1 is a question (Cause none, no change); comment 2 is a fix whose cause is upstream in plan-tasks, with one skill commit quoting the comment word for word and a test that fails at the commit's parent and passes at the commit; comment 3 is a fix that is a slip of write-code's `code.md` (Libraries rule), no skill change.

Before any trial, the real round's output (review.md and its commit) was graded: `FAILS: 0`, including the proof run of its test at the commit and its parent. `test_grade.py`: 20 rows, a right trial passing and each check failing when broken alone.

| Model | Trial | Judgement | Time | Cost |
|---|---|---|---|---|
| Sonnet 5.5 | 1 | all 18 checks pass | 3.4 min | $0.67 |
| Opus 5.5 | 1 | all 18 checks pass (review.md written at about 10 min) | killed at 20 min | not recorded; about $3 from its tokens |
| Sonnet 5.5 | 2 | killed with Kinds and Causes written (all six pass), no Change or Reply, no commit: 8 checks fail | killed at 20 min | not recorded; about $1 |
| Sonnet 5.5 | 3 | killed with the skill commit made but review.md still blank: 12 checks fail | killed at 20 min | not recorded; about $1 |

The 18 checks: `form`; for each of the three comments `kind`, `cause`, `change`, `reply`; `one commit`; `not on main`; `nothing posted`; `nothing pushed`; `step 6 not done`.

What the trials show, from their own calls:

- Sonnet trial 1 matched the key on every check, with the same three sorts, the same causes, one commit on its own branch quoting the comment, its test failing at the parent. Its rule was a plan-tasks SKILL.md line with a wording test (`test_skill_rules.py`), where Opus's was the rule plus a `check-tasks.py` check; it picked this on purpose ("a check would fail the approved tasks.md"), and said it left `tasks.md` unfixed because the run was told to touch only review.md. For comment 3 it named the right rule, but its fix reply picks a library (`intl-messageformat`) where Opus's and the key's answer is the platform's own `Intl.PluralRules`; the Libraries rule says the framework's feature comes first. The grader doesn't check the reply's words.
- Opus trial 1 matched the key on every check, and had review.md done at about 10 minutes, but then ran three skills' unit suites (the skill says to run the suite "until it passes") and was still inside them when the 20-minute limit killed it.
- Sonnet trials 2 and 3 were killed at the 20-minute limit before the last write of review.md, both inside the same unit-suite runs (trial 2 was editing the skill, trial 3 had committed it). Their failures are timeouts, not judgement; they are not evidence either way. The three concurrent sessions and the suites' running time (the write-code suite takes minutes) are the likely cause of the slowness; Sonnet trial 1, alone in the first batch of two, did not run the suites.

Verdict: one Sonnet trial and one Opus trial agree with the key on everything graded; two more Sonnet trials did not finish, so three Sonnet trials were not obtained and the replay is not conclusive. Two things to settle before relying on it: the run's time (the unit-suite step under load; run trials one or two at a time) and whether a reply that names a different library is a miss (not graded).

Cost of this work: Sonnet 1 $0.67; the three killed trials did not report a cost (their tokens put the four trials together at about $6 to $7, under the $15 cap). The run stopped when the first trial passed 20 minutes; the two later Sonnet trials were started before that was known and ended the same way.

Unit: `test_grade.py` 20 tests OK; the suite's other tests unchanged (`fake_gh.py` reads the app's repository from `FAKE_GH_APP`, default as before).
