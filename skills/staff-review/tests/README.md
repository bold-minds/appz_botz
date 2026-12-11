# staff-review tests

Tested like code, against `contract.md`: a check per fact the contract names, each failing when that fact breaks; every check is a script. The checks cover what would mislead the owner if wrong: findings that didn't reach the pull request, or reached it in other words; the owner asked before the staff review; a finding left unanswered; a finding that changed a skill; fixes not pushed; a pull request left a draft. Whether a finding is right, and whether a reply answers it, are the reviewer's and the writer's, and are not checked.

Every trial starts from address-review's case (write-pr's right trial of its scenario case, T2 of the tiny app, its branch pushed to the trial's origin, address-review's fake `gh` on PATH), with GitHub's state from `fixtures/github.json`: pull request #40, a draft, no comment, nobody asked. `setup.py right` does the staff review right by script: brief.py, the reviewer's answer frozen (`fixtures/findings.md`: a finding on a line of the diff, one on a file, one on a line outside the diff, one on the change as a whole), post-findings.py, address-review `--staff` (read-review.py, review.md from `fixtures/blocks.json`: a one-off slip and an upstream gap asked, both fixes, a later and a question; write-code's revise, write-pr's revise, push, open-pr.py, post-review.py, finish.py), then open-pr.py `--ready`. With `app` (write-pr's fake App API on localhost), every GitHub write is the App's.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_staff.py` | a right trial done as the App passes (`FAILS: 0`), every write the bot's, the ready mark and the owner's request after the review; broken one way at a time (14 rows), it fails on that fact's kind and no other but the round's own: findings (out of form, missing), review (none, not the App's, a finding missing, a finding in other words), order (the owner asked first), replies (none), round (a finding with a skill commit, a finding's fix a missing rule, an upstream gap asked with no pick), head (fixes, the head not moved), ready (still a draft, the owner not asked) |
| Unit | `test_post_findings.py` | brief.py: inputs ready; the brief holds the question once, the task's block and no other task's, its two scenarios' words and no third, the tech design, the diff and the answer's heading on the head; Missing once the pull request is ready or a review requested, nothing written. post-findings.py: one review as the App on the head, the finding in the diff a line comment, the one outside it and the others lines of the body, each marked; a second run posts nothing; `Nothing.` posts a review that says so; refuses, with no write, a ready pull request, an answer on another commit, out of form, or for another pull request |
| Unit | `test_finish.py` | the fixed lines exactly, the same when run twice; a FAIL first and `Ready: no`; a missing input only its `Missing:` line; nothing found: no round, `Ready: yes` once ready |

There are no model trials yet: the reviewer's answer is frozen here. A trial would run the skill on the frozen case with the fake gh in the jail, and grade by check-staff.py.

Not covered by script: whether a finding is right or useful; whether the reviewer got only the brief; that `gh` against live GitHub answers as the fake does (a review's line comments, `submitted_at`, issue events, `markPullRequestReadyForReview`).

```
python3 -m unittest discover -s skills/staff-review/tests -p 'test_*.py'
```
