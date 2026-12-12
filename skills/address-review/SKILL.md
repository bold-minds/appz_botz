---
name: address-review
description: Address the owner's review of one task's pull request, and any review feedback they gave in chat, once per review round after write-pr - or, with --staff, staff-review's findings on it - read every comment with its file, line, thread and the review's state; sort each (a fix, a question, the owner's call, or later); find each fix's root cause (a rule missing or wrong in write-code, a gap upstream in plan-tasks or design-system, or a slip, a one-off judgement being a slip with no rule); change the skill first only when the owner's comment states a standing preference, at once when the rule is the owner's own words (quoted, with a test that fails without it, committed on a branch of the skills repo and opened as a pull request there for the owner to review, never on its main) and as a question with a pick when it reads more into them, and never for a finding, which is not the owner's words; then fix the task with write-code's and write-pr's revise modes, push and refresh the pull request as the App, reply under each comment (in its thread, a chat item's in the thread it names; a finding's reply recorded in the round, never posted) with what changed and which rule now prevents it, open an issue for each later, and log comment, kind, cause, change and result; checked by script. Use whenever the owner has reviewed a task's pull request, or given feedback on one in chat, and on staff-review's findings.
---

# Address review

## In
- `<args>`, write-code's ten arguments for the task `T<n>`: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>`. The task built by `write-code` (`report.md` naming a commit), its `pr.md` from `write-pr`, `<tasks folder>/data/issues.md` from `plan-tasks` with the task's issue, and its pull request open from `task/m<N>-t<n>`.
- `<owner>/<name>`: the app's GitHub repository; `gh` signed in, and the GitHub App configured as `write-pr`'s `## Out` says (without one, the signed-in user acts).
- `<skills repo>`: the git repository holding `skills/write-code/`, `skills/plan-tasks/` and `skills/design-system/`, its worktree clean, its `origin` the skills' GitHub repository, where the App is installed.
- Optional, `--chat <file>`: feedback the owner gave in chat, one item a line, `- <Month> <day>, <year>, <where it applies: a path, the PR, or `thread <comment id>` when it answers a line comment's thread>: <the owner's words, as given>`.
- Or, in place of `<skills repo>` and `--chat`, `--staff`: the round is `staff-review`'s findings, `<tasks folder>/T<n>/staff/findings.md`, which never go on the pull request. No skill is changed, so no skills repo is given.
- The skills `write-code`, `write-pr`, `write-reference`, `plan-tasks` and `design-system`.

## Out
The round, `<tasks folder>/T<n>/review-<r>/`:
- `review.json`, written by `scripts/read-review.py`;
- `review.md`, a block per comment, its heading the comment's key, in this form (read-review.py writes `Comment:` and `Where:`):
  ```
  ## <key>
  Comment: "<the comment, as given, on one line>"
  Where: <`<file>:<line>`, thread <key> | the review, <its state> | the conversation | `<where>`, in chat, <date>>
  Kind: fix | question | owner's call | later
  Cause: missing: write-code <file> | wrong: write-code <file> | upstream: <skill> <file> | slip: <skill> <file> <rule> | slip: <skill> one-off | none
  Change: <the skills repo's commit> | asked | none
  Test: <the use task folder, or <test file>::<Class>.<method>, that fails without the change>
  Issue: <the issue's title>
  Reply: <one line, posted under the comment; a finding's recorded here, never posted>
  ```
  `Test:` only with a commit; `Issue:` only for a later. A skill change's Reply links its skills pull request.

In `<tasks folder>/T<n>/`: `fixes.md`, when there is a fix (`# Fixes: M<N> T<n>, on <review.md's Head>`, then ``- `<key>`: <what to change>`` per fix: write-code's revise input); `comments.md` (read-review.py's) and `pr-changes.md` (write-pr's revise).

`<tasks folder>/reviews.md`, the log, written by `scripts/finish.py`: a line per comment, `- T<n> #<pr> r<r> <key>: "<comment>" → <kind> → <cause> → <change> → <result>`.

In the skills repo, the skill changes are the owner's to review: on the branch `skills/<the app's repository name>-t<n>-r<round>`, from `main`, a commit per skill change, its message quoting its comment word for word, pushed as the App; and one pull request from it into `main` on the skills' GitHub repository, its title the rule, its body each comment quoted, the rule, the test that proves it and the task it came from, the owner assigned and asked to review it. Never a commit on the skills repo's `main`; none in a `--staff` round. On GitHub, as the App: the task branch pushed with the fixes, the pull request refreshed, one reply per comment (in its thread for a line comment, and for a chat item naming a thread; else one comment on the pull request quoting it; in a `--staff` round none), and an issue per later in the task's milestone and Project.

Returned when an input is missing: nothing written, the `Missing:` lines `read-review.py --inputs` prints, as printed. When nothing needs an answer: read-review.py's lines. Otherwise the lines `scripts/finish.py` prints, as printed by its last run: `Round:`, `PR:`, `Head:`, `Comments:`, `Skill changes:`, `Skills PR:`, `Asked:`, `Issues:`, `Replies:`, `Checks:`, `Log:`, `check-review.py: <its last line>`, `Ready: yes|no`.

## Think
- Does this comment ask for a change, ask a question, leave two reasonable ways, or ask for what lies past this task?
- Which rule, had it been there, would have made the code right the first time? Was it there already (a slip)?
- Does the comment state a standing preference, a way things should always be done, or judge this one case (a name, where a file lives)?
- Is the rule I would write the owner's own words, or am I reading more into them?
- Has the log seen this slip before?
- Does each reply say what changed in the code and which rule now prevents it, so the owner needn't open the diff?

## Act
`scripts/` is this SKILL.md's folder's; `<write-pr>` is the write-pr skill's folder. Arguments: `<args> <owner>/<name> <skills repo>`, then `--chat <file>` when given; or `<args> <owner>/<name> --staff` (call them `<review args>`).

Run on Sonnet at high effort: whoever starts this skill names that model, or the run takes the caller's own, often Opus, at about twice the cost. Write review.md a whole file at a time, never a block per edit, keeping read-review.py's lines as they are: one write once step 4 is done (every `Kind:`, `Cause:` and `Issue:`), one at step 8 (every `Change:`, `Test:` and `Reply:`).

1. Check each input against `## In`: run `python3 scripts/read-review.py --inputs <review args>`. Unless it prints `Inputs: ready`, write nothing and return its `Missing:` lines as printed.
2. Read the review: `python3 scripts/read-review.py <review args>`. It reads GitHub (with `--staff`, findings.md) and writes the round, posting nothing. With `Comments: 0`, return its lines.
3. Sort each comment, in review.md's `Kind:`: `fix` (the code or its tests change), `question` (answered only), `owner's call` (two reasonable ways), `later` (past this task: give it `Issue: <title>`). A question, an owner's call and a later take `Cause: none` and `Change: none`.
4. Root cause of each fix. Read the task's report and diff, write-code's SKILL.md, what `scripts/guides.sh <area>` of write-code prints, its `standard/` and `scripts/check-code.py`, and plan-tasks' tasks.md and the tech design for the task. `Cause:` is `missing: write-code <file>` or `wrong: write-code <file>` (the file to change: its SKILL.md, a `references/` guide, `standard/…`, `scripts/check-code.py`); `upstream: plan-tasks <file>` or `upstream: design-system <file>` (the tasks or the tech design should have settled it); `slip: <skill> <file> <rule>` (the rule was there and wasn't followed); or `slip: write-code one-off` (a judgement about this one case, such as a name or where a file lives: no rule to write). A rule is missing or wrong only when the owner's comment states a standing preference, a way things should always be done (a format, a library, a practice); a comment judging this one case is a one-off slip, however firmly put.
   A `--staff` round: findings are not the owner's words, so a fix's Cause is a slip (`slip: <skill> <file> <rule>` or `slip: write-code one-off`) or `upstream: <skill> <file>`, never missing or wrong. A finding judged not a problem is a `question`, its reply saying why the code stays.
5. Change the skill first, in the skills repo, a commit per rule on the round's branch, never on `main`: before the first, `git -C <skills repo> switch -c skills/<the app's repository name>-t<n>-r<round> main`. Never in a `--staff` round, where a slip takes `Change: none` and an upstream gap the owner hasn't ruled on takes `Change: asked`, its reply a question for the owner with `Pick:` (`Change: none` when they have):
   - The rule is the comment's own words: make the change without asking. A guide rule follows `write-reference`: the rule, its `Source:` quoting the comment, and a use task whose `grade.py` prints `FAILS: 0` on `good/` and more on `bad/`. A rule a script or the standard holds gets a unit test row that fails without it. Run the skill's unit suite (`python3 -m unittest discover -s skills/<skill>/tests -p 'test_*.py'`) until it passes, then commit: subject `feat(<skill>): <the rule, short>`, body `The owner, reviewing pull request #<pr>: "<the comment, word for word>"` (`… #<pr> in chat: "…"` for a chat item). Write `Change: <the commit>` and `Test: <the use task folder, or <test file>::<Class>.<method>>`.
   - A rule that reads more into the words than they say: change nothing; `Change: asked`, and its reply asks for the rule with `Pick:`.
   - Upstream: change plan-tasks or design-system the same way; when the owner's words settle it, fix its document too (`tasks.md`, `system.md`) and run that skill's `finish.py` until `Ready: yes`.
   - A slip: `Change: none`. When the log already holds the same `slip:` cause of a rule, this is the second: commit a test case that fails on it (a use task, or a test row) and write `Change:` and `Test:`. A one-off slip never takes one.
   With a commit: push the branch, `python3 <write-pr>/scripts/push-as-app.py <skills repo> <its owner>/<name> <the branch>`, then `python3 scripts/open-skills-pr.py <review args>`, which opens its pull request for the owner and prints `Skills PR: <url>`. The task's fix goes ahead with the branch checked out; switch the skills repo back to `main` once finish.py says `Ready: yes`.
6. Fix the task: when there is a fix, write `<tasks folder>/T<n>/fixes.md` in `## Out`'s form, one line per fix saying what to change. Hand `<args>` to `write-code` in a fresh subagent (sonnet), for its revise mode on the same branch, then to `write-pr` (sonnet), for its revise mode from comments.md; each until it returns `Ready: yes`.
7. Push and refresh, when a fix changed the code: `python3 <write-pr>/scripts/push-as-app.py <repo> <owner>/<name> task/m<N>-t<n> --force`, then `python3 <write-pr>/scripts/open-pr.py <args> <owner>/<name> task/m<N>-t<n>`.
8. Write every `Reply:`, one line each, in one write of review.md: a fix says what changed in the code and which rule now prevents it (skill, file, rule, short commit, and the skills pull request's link), or, for a slip, the rule it broke; a question, the answer; an owner's call or an asked rule, both ways and `Pick:` one; a later, why it waits. Then run `python3 scripts/post-review.py <review args>`: it posts each reply (a chat item naming a thread, in that thread), opens each later's issue, and never posts twice; with `--staff` it posts no reply, each staying in review.md, and opens each later's issue.
9. Run `python3 scripts/finish.py <review args>`: it writes the log, runs `scripts/check-review.py`, and prints each FAIL, then the fixed lines. Fix each FAIL and run it again until `Ready: yes`:
   - `inputs:` return the `Missing:` lines step 1 gives;
   - `form:`, `ask:` fill the block in `## Out`'s form; a pick in each owner's call and asked rule;
   - `change:` the commit quotes its comment word for word and changes the skill its Cause names; its Test passes with it and fails without it; a finding has no commit: take it out and write the Cause as a slip or upstream; a commit on `main`, or not on the skills pull request, or a pull request not quoting the comment or not asking the owner: redo step 5's branch, push and open-skills-pr.py; a Reply not linking it: step 8;
   - `slip:` a slip seen twice gets its test case (step 5);
   - `fixes:`, `head:`, `pr:` redo steps 6 and 7 for what they name;
   - `replies:`, `later:` run post-review.py again; with `--staff`, a reply on the pull request is the owner's to clear: return it;
   - `checks:` waiting: run finish.py again once they finish; failing: fix the task (step 6) and push again;
   - `log:` run finish.py again.
   It is the last thing run.
10. Return what `## Out` says: finish.py's lines from its last run, as printed.
