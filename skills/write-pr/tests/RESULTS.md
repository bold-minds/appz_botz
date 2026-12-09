# write-pr test results

## December 8th, 2026: rebuilt for one task, one pull request; checks trimmed to what would mislead a reviewer

The unit suites pass (`test_check_pr.py`, `test_finish.py`, `test_grade.py`). `run.sh` has not been run: the model trials of the six cases are still to do.

## 2026-12-08: first trial run

`2026-12-08-v1`, 1 try per case: 5 of 6 ($0.70). revise-comment missed one fact, the grader's: the comment asked What it does to say what `tally show` prints; the trial wrote "prints `cup 3`, then `tea 1`", the grader looked for the exact phrase "lists cup 3, then tea 1". It now looks for "cup 3" and "tea 1". Regraded on the saved trial: FAILS: 0.
