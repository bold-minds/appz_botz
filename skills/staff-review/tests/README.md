# staff-review tests

Tested like code, against `contract.md`: a check per fact the contract names, each failing when that fact breaks; every check is a script. The checks cover what would mislead the owner if wrong: a finding or its reply on the pull request; a finding left unanswered; a finding that changed a skill; fixes not pushed; a description whose staff line doesn't match the round, or leaves out a question for the owner; the owner asked before the fixes; a pull request left a draft. Whether a finding is right, and whether a reply answers it, are the reviewer's and the writer's, and are not checked.

Every trial starts from address-review's case (write-pr's right trial of its scenario case, T2 of the tiny app, its branch pushed to the trial's origin, address-review's fake `gh` on PATH), with GitHub's state from `fixtures/github.json`: pull request #40, a draft, no comment, nobody asked. `setup.py right` does the staff review right by script: brief.py, the reviewer's answer frozen (`fixtures/findings.md`: a finding on a line of the diff, one on a file, one on a line outside the diff, one on the change as a whole), address-review `--staff` (read-review.py from findings.md, review.md from `fixtures/blocks.json`: a one-off slip and an upstream gap asked, both fixes, a later and a question; write-code's revise, write-pr's revise with the staff line and its question, push, open-pr.py, post-review.py, finish.py), then open-pr.py `--ready`. With `app` (write-pr's fake App API on localhost), every GitHub write is the App's.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_staff.py` | a right trial done as the App passes (`FAILS: 0`), with no review or comment on the pull request, its description ending with the staff line, the later's issue naming the task, not the pull request, and the ready mark then the owner's request; broken one way at a time (17 rows), it fails on that fact's kind and no other but the round's own: findings (out of form, missing, for another pull request), off (a finding posted, a staff review posted, a finding's reply posted, a comment by the App answering no comment of the owner's), replies (one not recorded), round (a finding with a skill commit, a finding's fix a missing rule, an upstream gap asked with no pick), head (fixes, the head not moved), summary (the counts wrong, the question missing), ready (still a draft, the owner not asked), order (the owner asked before the head's commit) |
| Unit | `test_brief.py` | brief.py: inputs ready; the brief holds the question once, the task's block and no other task's, its two scenarios' words and no third, the tech design, the diff and the answer's heading on the head; Missing once the pull request is ready or a review requested, nothing written. address-review `--staff` reads the round from findings.md (each finding's words and Where), with no call that writes; refuses findings out of form or for another pull request, writing no round |
| Unit | `test_finish.py` | the fixed lines exactly, the question for the owner on its `Ask:` line, the same when run twice; a FAIL first and `Ready: no`; a missing input only its `Missing:` line; nothing found: no round, `Staff review: nothing found.` in the description, `Ready: yes` once ready |

There are no model trials yet: the reviewer's answer is frozen here. A trial would run the skill on the frozen case with the fake gh in the jail, and grade by check-staff.py.

Not covered by script: whether a finding is right or useful; whether the reviewer got only the brief; that `gh` against live GitHub answers as the fake does (issue events' `created_at`, `markPullRequestReadyForReview`).

```
python3 -m unittest discover -s skills/staff-review/tests -p 'test_*.py'
```
