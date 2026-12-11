# staff-review contract

What staff-review reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests check it. staff-review gives a task's pull request a review before the owner sees it. The owner: "if we have to name every single thing specifically the list will grow forever. One thing that kinda seemed to work in other places is a 'weird or wrong' code review. After everything with the PR was ready then as a separate invocation I had AI have a subagent do a 'what would a Staff Software Engineer rewviewing this PR find weird or wrong?'" The reviewer gets one question and the work, never a checklist; its findings are not the owner's words, so they fix the task and never change a skill. And they stay in the task's folder: "findings stay off the PR.....what I do need to review is anything that is wanting to update the skills being used." The pull request carries one line on the round, and any question for the owner with its pick.

## Reads

- write-code's ten arguments for the task `T<n>` and what they name: `<tasks folder>/T<n>/report.md` naming a commit in its `## Built`, `pr.md` (write-pr), `<tasks folder>/data/issues.md` with a line `- T<n>: #<number> <url>`, `<tasks folder>/data/tasks.md`, the stories, `<system folder>/data/system.md` and its `api-*.md`, the local repo and `<base>`; write-code's own inputs (its `check-code.py --inputs`).
- `<owner>/<name>`, read and written through `gh`, as the GitHub App when write-pr's App config is there, else the signed-in user. The owner is the signed-in gh user, read without the App's token.
- The pull request: the open one from `task/m<N>-t<n>`, a draft (write-pr's `open-pr.py` opens it so), no review requested, its head the local task branch's commit.

## Writes

- `<tasks folder>/T<n>/staff/brief.md` (brief.py): `# Staff review: M<N> T<n>, pull request #<pr>`; the question, word for word, "What would a Staff Software Engineer reviewing this PR find weird or wrong?"; where to write the answer and its form; `## The task` (tasks.md's block for T<n>); `## Its scenarios` (each `<NN>-<n>` the block names, `- <NN>-<n> (<story>): <the scenario's words>`); `## The tech design` (system.md, then each api-*.md); `## The diff, <base>...<sha12>`, fenced. No rule, checklist or past comment.
- `<tasks folder>/T<n>/staff/findings.md` (the reviewer, a fresh subagent): `# Findings: M<N> T<n>, pull request #<pr>, on <the head's 40-hex sha>`, then one finding a line: ``- `<file>:<line>`: <why>``, ``- `<file>`: <why>`` or `- <why>`; or the one line `Nothing.`. Finding `k` is the k-th line.
- address-review's round of the findings, `<review args>` being `<args> <owner>/<name> --staff`: read from findings.md, keys `staff-<k>`; each fix's Cause a slip (`slip: <skill> <file> <rule>`, or `slip: write-code one-off` for a judgement) or `upstream: <skill> <file>`; Change never a commit (`none`, or `asked` with a `Pick:` for an upstream gap the owner hasn't ruled on); each reply in review.md's `Reply:`, never posted; its fixes pushed, an issue per later and the log as its contract says.
- write-pr's revise: pr.md's staff line from the round (`Staff review: <k> findings, <f> fixed[, <q> kept as is][, <c> your call][, <l> later].`, or `Staff review: nothing found.`) and a line `- <Reply>` per question for the owner.
- Then write-pr's `open-pr.py ... --ready`: the description refreshed, the pull request marked ready and, with an App, the owner's review requested. Nothing else of the staff review on GitHub: no review, no comment, no reply.

## Returns

When an input is missing: nothing written or posted, `brief.py --inputs`' lines: check-staff.py's inputs; `Missing: <owner>/<name>: pull request #<pr> as a draft: the staff review comes before the owner is asked`; `Missing: <owner>/<name>: pull request #<pr> with no review requested yet`; `Missing: <owner>/<name>: pull request #<pr>'s head at task/m<N>-t<n>'s commit <sha12>: push it first`.

Otherwise finish.py's lines, as printed: `PR: <url>`; `Findings: <tasks folder>/T<n>/staff/findings.md: <k> findings` (or `: nothing found`, or `Findings: none`); `Round: <tasks folder>/T<n>/review-<r>: <f> fix, <q> question, <c> owner's call, <l> later` (or `Round: none (nothing found)`); `Replies: <k> of <k> recorded`; `Summary: <the description's staff line>` (or none); `Ask: <key>: <the Reply, with its Pick:>` per question for the owner (or `Ask: none`), for the caller to ask in chat; `Head: <sha12> -> <sha12>` (or `Head: <sha12>, unchanged`); `Draft: yes|no`; `Reviewer: <login>|none`; `check-staff.py: <its last line>`; `Ready: yes|no`.

## Checks

`scripts/check-staff.py <args> <owner>/<name>`, one FAIL per broken fact, each starting with its kind:
- `inputs:` the Missing lines (but the draft and no-request ones, which hold only before the review);
- `findings:` findings.md there, in its form, for this task and its pull request;
- `off:` on the pull request, no review or comment carrying `<!-- staff-review: ` marks, no reply to a finding (`<!-- address-review: staff-<k> -->`), and, with an App, no comment by the App that answers none of the owner's comments;
- `replies:` a Reply recorded in the round's review.md for each finding;
- `round:` with findings, a round of address-review --staff, and each FAIL its `check-review.py --staff` prints;
- `head:` a finding sorted fix, and the pull request's head moved from findings.md's commit;
- `summary:` the round answered, and the description holding exactly its staff line and a line for each question for the owner (write-pr's check-pr.py `staff:` rule, against the pull request's body);
- `ready:` the pull request not a draft; with an App, the owner's review requested;
- `order:` the latest ready-for-review and the owner's latest review request no earlier than the pull request's head commit was made.
