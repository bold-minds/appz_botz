# address-review tests

Tested like code, against `contract.md`: a check per fact the contract names, each failing when that fact breaks; every check is a script. The checks cover what would mislead the owner if wrong (a comment left unanswered or answered twice, a fix not in the pushed code, a skill change that doesn't cite the comment or isn't proven by a test, a rule asked with no pick, a later with no issue, checks not green, the log out of step); the wording of a reply is the writer's, and is not checked.

Every trial starts from write-pr's own right trial of its scenario case (write-code's T2 of the tiny app, built and committed, its report, its pr.md, T2's issue #12), its task branch pushed to the trial's bare origin. `setup.py case` adds: a stand-in skills repo (`fixtures/skills/`: write-code's SKILL.md and a Go guide with one rule and its use task, plan-tasks and design-system), feedback given in chat (`fixtures/chat.md`), and a fake `gh` on PATH (`fake_gh.py`; state in a file seeded from `fixtures/github.json`, each call recorded, the pull request's head read from the origin, no network): pull request #40 and the owner's review of it, frozen, one of each kind:

| Comment | Kind | Cause | Change |
|---|---|---|---|
| `line-101`, a line comment: errors to stderr | fix | missing: write-code's Go guide | R2 and its use task, committed; the fix test first (`commands/` red on the pushed commit) |
| `chat-…`, a chat item: the usage words in JSON, not a .go file | fix | missing: write-code's Go guide | R3 (content and data in data files, never Go literals) and its use task; the fix with no behaviour change (`Test: none`) |
| `line-102`, a line comment asking why | question | none | none |
| `review-201`, the review's body: two ways | owner's call | none | none, a pick |
| `talk-301`, a conversation comment: past the task | later | none | none, issue #503 |

and a bot's comment, left out. `setup.py right` does the round right by script: read-review.py, the two skill commits (`fixtures/right/skill-<k>/`), review.md filled (`fixtures/right/blocks.json`), write-code's revise (its `tests/setup.py` `revise`: fixes.md, the fixed tree `fixtures/repos/added-fixed/`, one commit, `## Fixes`), write-pr's revise (`fixtures/right/pr.md`, pr-changes.md) and its finish.py, push-as-app.py `--force`, open-pr.py, post-review.py, finish.py. Every hash is the same every run.

| Level | Test | What it proves |
|---|---|---|
| Unit | `test_check_review.py` | a right trial passes (`FAILS: 0`); broken one way at a time (34 rows), it fails on that fact's kind and no other but the log line the change also breaks: form (a comment with no block, a Kind not one of four, a later with no Issue, a missing rule not write-code's, a one-off slip with a skill commit), ask (an owner's call or an asked rule with no pick), change (not a commit, not quoting its comment, an upstream change touching nothing of that skill, a use task for a rule the commit doesn't add, a Test of neither form), slip (seen twice with no test case; seen once passing; a one-off slip passing, seen twice too), fixes (a fix not listed, fixes.md on another commit), head (not moved, the report or validate.txt on another commit), pr (not refreshed, a comment with no pr-changes line), replies (none, two, outside its thread), later (another milestone, gone), checks (failed, not finished, none), log (a line missing or not matching), inputs (the skills repo not clean); and a unit-test proof (`<file>::<Class>.<method>`) passing when it fails at the parent, failing when it passes there too |
| Unit | `test_read_review.py` | `--inputs` ready; the round read exactly (each comment's key, Where, the review's state, a multi-line comment on one line, the chat item), a bot's comment left out, only GET calls made; a second run goes on with the round, keeping a filled block and adding a new comment; a comment already answered left out; staff-review's findings, posted by the signed-in user, left out; Missing for no open pull request, a chat line out of form (nothing written), a chat item naming a thread that isn't a line comment, no pr.md, a skills repo not clean; a new round once the last is logged, the last round's files moved into its folder |
| Unit | `test_post_review.py` | refuses with no write to GitHub before the blocks are filled and the fix pushed; a second run posts nothing and changes no state; a line reply in its thread, a conversation reply quoting it and naming its issue, the issue in the task issue's milestone with its labels and on the Project, the chat reply quoting the owner's words; a chat item naming a line comment's thread answered in that thread, the check failing when its reply is on the pull request instead; with an App (write-pr's fake App API on localhost) every write on the App's token and the check passing, a reply by another failing |
| Unit | `test_finish.py` | the fixed lines exactly, the log's lines exactly, the same when run twice; a check waiting printed first with `Ready: no`; a missing input printing only its `Missing:` line and writing nothing |

The `--staff` round (staff-review's findings: read, sorted with no skill change, answered) is tested end to end in `skills/staff-review/tests/`, by its right trial and check-staff.py's `round:` rows.

There are no model trials yet (`run.sh`): the skill posts to GitHub, so its trials need the fake gh in the jail, and the rules are checked first by these unit tests.

Not covered by script: whether a comment is sorted right; whether a cause is the real root cause; whether a rule written without asking is truly the owner's words and not read into them; whether a reply says true things in plain words; whether an upstream document was fixed when the owner's words settled it; that `gh` against live GitHub answers as the fake does.

```
python3 -m unittest discover -s skills/address-review/tests -p 'test_*.py'
```
