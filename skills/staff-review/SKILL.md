---
name: staff-review
description: Review one task's pull request before the owner sees it, once per task after write-pr and open-pr have opened it as a draft - a fresh subagent that did not build the task reads the diff, the task, its stories' scenarios and the tech design, and answers one question, "What would a Staff Software Engineer reviewing this PR find weird or wrong?", with no checklist, rule list or past comments; its findings (each with its file and line when it has one, and a one-line why; nothing is a valid answer) are posted on the pull request as one review by the App, each marked; address-review then answers them as a round of its own, fixing the task but never changing a skill, since findings are not the owner's words; then the pull request is marked ready and the owner asked; checked by script. Use whenever a task's pull request is open as a draft and the owner has not been asked yet.
---

# Staff review

## In
- `<args>`, write-code's ten arguments for the task `T<n>`: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>`. The task built by `write-code` (`report.md` naming a commit), its `pr.md` from `write-pr`, `<tasks folder>/data/issues.md` from `plan-tasks` with the task's issue.
- `<owner>/<name>`: the app's GitHub repository; `gh` signed in as the owner, and the GitHub App configured as `write-pr`'s `## Out` says (without one, the signed-in user acts).
- The pull request from `task/m<N>-t<n>`, opened by write-pr's `open-pr.py` as a draft, its head the task branch's commit, nobody asked to review it yet.
- The skills `address-review` and `write-pr`.

## Out
- `<tasks folder>/T<n>/staff/brief.md`, written by `scripts/brief.py`: the question, the answer's form, the task, its scenarios, the tech design and the diff.
- `<tasks folder>/T<n>/staff/findings.md`, the reviewer's answer, in this form and no other:
  ```
  # Findings: M<N> T<n>, pull request #<pr>, on <the head's sha>

  - `<file>:<line>`: <what is weird or wrong, and why, one line>
  - `<file>`: <the same, for a whole file>
  - <the same, for the change as a whole>
  ```
  or, after the heading, the one line `Nothing.`.
- On GitHub, as the App: one review on the pull request's head, each finding a line comment where its line is in the diff and a line of the review's body otherwise, each carrying `<!-- staff-review: <k> -->`, the body `<!-- staff-review: review -->`; address-review's round of the findings (its `## Out`, run with `--staff`: the fixes pushed, a reply under each finding, an issue per later, the log); then the pull request marked ready for review and the owner asked.

Returned when an input is missing: nothing written or posted, the `Missing:` lines `brief.py --inputs` prints, as printed. Otherwise the lines `scripts/finish.py` prints, as printed by its last run: `PR:`, `Review:`, `Round:`, `Replies:`, `Head:`, `Draft:`, `Reviewer:`, `check-staff.py: <its last line>`, `Ready: yes|no`.

## Think
- Does the reviewer get only the brief: no rule, no checklist, nothing from past reviews, nothing from the session that built the task?
- Is each finding right? One that isn't is answered with why the code stays, not fixed.
- Would this fix change a skill? A finding never does: it is a slip, or an upstream gap asked of the owner.

## Act
`scripts/` is this SKILL.md's folder's; `<write-pr>` and `<address-review>` are those skills' folders. Arguments: `<args> <owner>/<name>` (call them `<staff args>`).

1. Check each input against `## In`: run `python3 scripts/brief.py --inputs <staff args>`. Unless it prints `Inputs: ready`, write and post nothing, and return its `Missing:` lines as printed.
2. Write the brief: `python3 scripts/brief.py <staff args>`. It prints the brief's path and the findings' path.
3. Start a fresh subagent (sonnet, high effort) that did not build the task, and give it only this: "Read `<the brief's path>`. Write your answer where it says, in its form." Nothing else: no rule, no checklist, no past comment. Don't change its findings; when post-findings.py refuses one for its form, send the refusal back to the same subagent.
4. Post them: `python3 scripts/post-findings.py <staff args>`. It posts one review and never posts twice.
5. With findings: follow `address-review` with `<staff args> --staff` as its arguments, in this session, until its finish.py prints `Ready: yes`. Its subagents for write-code's and write-pr's revise run as it says.
6. Ask the owner: `python3 <write-pr>/scripts/open-pr.py <args> <owner>/<name> task/m<N>-t<n> --ready`. It marks the draft ready and requests the owner's review.
7. Run `python3 scripts/finish.py <staff args>`: it runs check-staff.py and prints each FAIL, then the fixed lines. Fix each FAIL and run it again until `Ready: yes`:
   - `inputs:` return the `Missing:` lines step 1 gives;
   - `findings:` the reviewer's answer in its form (step 3);
   - `review:` run post-findings.py; a review posted twice, or not by the App, is the owner's to clear: return it;
   - `order:` the owner was asked before the staff review: return it;
   - `replies:`, `round:`, `head:` finish address-review's round (step 5);
   - `ready:` step 6.
   It is the last thing run.
8. Return what `## Out` says: finish.py's lines from its last run, as printed.
