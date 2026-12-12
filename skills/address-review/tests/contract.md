# address-review contract

What address-review reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests check it. address-review answers the owner's review of one task's pull request, once per review round, after write-pr has opened it: it fixes what was asked and, first, the skills that let it through. The owner asked for a skill that is "not just fixing what was asked for but evaluating if the write-code skill needs to be adjusted and triggering the adjustment", and agreed the skill may change on its own ("sure, the skill can change automatically") when the rule is the owner's own comment; a rule read into the comment beyond its words is asked first. A change reaches the skills only through the owner's review ("what I do need to review is anything that is wanting to update the skills being used"): it is made on a branch of the skills repo and opened there as a pull request, never committed to its main. Review feedback given in chat is a review comment too, answered by one comment on the pull request quoting it. By hand, before this skill, each review round produced a skill commit, then the task's fix.

## Reads

- write-code's ten arguments for the task `T<n>`, and what they name: `<tasks folder>/T<n>/report.md` naming a commit in its `## Built`, `pr.md` (write-pr), `<tasks folder>/data/issues.md` with a line `- T<n>: #<number> <url>` and a `Project:` line (plan-tasks' publish-issues.py), write-code's own inputs (its `check-code.py --inputs`).
- `<owner>/<name>`, the app's GitHub repository, read and written through `gh`, as the GitHub App when write-pr's App config is there (a token for that one repository), else the signed-in user. The pull request is the open one from `task/m<N>-t<n>`.
- `<skills repo>`: a git repository holding `skills/write-code/SKILL.md` (and the other skills it changes), its worktree clean, its `origin` URL naming a GitHub repository (`github.com[:/]<owner>/<name>`), read and written through `gh` as the App when configured (a token for that repository).
- `--chat <file>`, optional: one item a line, `- <Month> <day>, <year>, <where>: <the owner's words>` (`<where>` a path, the PR, or `thread <comment id>` (or `line-<comment id>`) when the item answers a line comment's thread, which must be a line comment on the pull request); a `# ` heading and blank lines are skipped.
- Or `--staff`, in place of the skills repo and the chat: the round is staff-review's findings, read from `<tasks folder>/T<n>/staff/findings.md` (staff-review's form, for this task and its open pull request), never from the pull request (the owner: "findings stay off the PR"). A skill change only ever comes from the owner's words (the owner, on findings: "if we have to name every single thing specifically the list will grow forever"), so no skills repo is given; the skills beside these scripts are read.

## The round

A comment is a line comment, a review's body (not empty) or a conversation comment by a person (not a bot, not the App), or a chat item, that no reply carrying its marker, `<!-- address-review: <key> -->`, answers yet; never one carrying staff-review's marks (`<!-- staff-review: <k> -->`, and `<!-- staff-review: review -->` in its review's body), whoever posted it. Its key: `line-<id>`, `review-<id>`, `talk-<id>`, `chat-<the first 7 hex of sha1("<date>|<where>|<words>")>`. Its text: the body with each run of whitespace made one space. A chat item naming a thread keeps that thread's first comment as its thread.

With `--staff`, the round's comments are the findings instead: each line of findings.md (kind finding), keyed `staff-<k>`, its text the line as given less its `- `, its Where `` `<file>:<line>`, in staff-review's findings `` (or `` `<file>` ``, or `the change`); a finding a staff round already holds is not read again; review.json holds `"staff": true`. Anything on the pull request carrying staff-review's marks is never a comment of the owner's round.

The round is `<tasks folder>/T<n>/review-<r>/`, numbered across both kinds. read-review.py starts round `r + 1` when every comment of round `r` has its line in the log, or round `r` is of the other kind, moving `comments.md`, `pr-changes.md` and `fixes.md` from `T<n>/` into round `r`'s folder; else it goes on with round `r`, adding any new comment and keeping each filled block. The other scripts read the latest round of their kind.

## Writes

- `review-<r>/review.json`: `{pr, url, branch, head, state, round, comments: [{key, kind, text, …}]}`; `head` the pull request's head when the round began.
- `review-<r>/review.md`: `# Review: M<N> T<n>, pull request #<pr>, round <r>`, then `PR:`, `Head:`, `State:` (the latest review's state and who, or none), then a block per comment:
  - `## <key>`, `Comment: "<text>"`, `Where:` (`` `<path>:<line>`, thread line-<root id> ``; `the review, <state>`; `the conversation`; `` `<where>`, in chat, <date> ``);
  - `Kind:` fix, question, owner's call or later;
  - `Cause:` for a fix, `missing: write-code <file>`, `wrong: write-code <file>` (only when the owner's comment states a standing preference, a way things should always be done; the owner's ruling), `upstream: <another skill> <file>`, `slip: <skill> <file> <rule>`, or `slip: <skill> one-off` (a judgement about this one case, no rule); else `none`. A finding's fix: a slip or upstream only;
  - `Change:` a commit of the skills repo, `asked` (missing, wrong, upstream), or `none` (a slip; every other kind). A finding's: never a commit; `asked` (upstream, the owner not having ruled) or `none`. A one-off slip's: `none`;
  - `Test:` with a commit: a use task folder `skills/<skill>/references/tests/<area>/<n>` or `<test file>::<Class>.<method>`;
  - `Issue:` a later's issue title;
  - `Reply:` one line; an owner's call's, and an asked rule's, hold `Pick:`; a skill change's links its skills pull request; a finding's is the reply, recorded here and never posted.
- `T<n>/comments.md`: `<key>: <text>`, a line per comment, in order (write-pr's revise reads it).
- `T<n>/fixes.md`, with a fix: `# Fixes: M<N> T<n>, on <the round's head>`, then ``- `<key>`: <what to change>`` per fix (write-code's revise reads it).
- `<tasks folder>/reviews.md`: `# Reviews: <app>, Milestone <N>`, then a line per comment of every round, `- T<n> #<pr> r<r> <key>: "<text>" → <kind> → <cause> → <change, 7 hex> → <result>`; result `head <7 hex>, reply <id>` (a fix), `issue #<n>, reply <id>` (a later), `reply <id>`; finish.py replaces a round's lines and keeps all others.
- The skills repo: the branch `skills/<the app's repository name>-t<n>-r<round>`, from `main`, a commit per skill change, its message holding `"<text>"` word for word, pushed (write-pr's `push-as-app.py`); never a commit on `main`. On its GitHub repository (`open-skills-pr.py`), one pull request from the branch into `main`: title the commit's subject (subjects joined by `; ` for several); body a line naming the round and the app's pull request, then per commit `## <subject>`, each comment it answers quoted (`> <text>`), `- Rule: `<Cause>`, commit <sha7>`, `- Test: `<Test>``, `- From: M<N> T<n>, <the app's pull request url>, `<key>``; the signed-in gh user assigned and, with an App, asked to review it. It refuses, writing nothing, a commit not on the branch or on `main`, or the branch not pushed at its commit.
- GitHub: the branch pushed (write-pr's `push-as-app.py --force`), the pull request's title and body pr.md's (write-pr's `open-pr.py`); with `--staff` nothing else on the pull request, a later's issue saying `From the staff review of M<N> T<n>.` in place of the pull request; else a reply per comment ending with its marker (a line comment's in its thread; a chat item naming a thread, in that thread, the owner's words quoted; any other a comment on the pull request starting with the comment quoted, `> `; a chat item's says it came in chat), a later's issue (its title the block's `Issue:`, its body the comment quoted and the marker, the task issue's milestone and labels, on the Project) named in the reply as `Tracked in #<n>.`. post-review.py posts nothing twice and writes nothing until the facts before posting hold.

## Returns

When an input is missing: nothing written, `read-review.py --inputs`' lines: write-code's own `Missing:` lines; `Missing: <tasks folder>/T<n>/report.md: write-code's report, its ## Built naming a commit`; `Missing: <tasks folder>/T<n>/pr.md: write-pr's pull request text`; `Missing: <tasks folder>/data/issues.md: a line `- T<n>: #<number> <url>` for T<n>`; `Missing: <skills repo>: a git repository holding skills/write-code/SKILL.md, its worktree clean`; `Missing: <skills repo>: an origin on GitHub, where its skill changes go as pull requests`; with `--staff`, `Missing: <tasks folder>/T<n>/staff/findings.md: staff-review's findings` (`…, in its form: <what>`, `findings for M<N> T<n>, not …`, `findings on pull request #<pr>, not #<other>`); `Missing: <chat file>: a line not `- <Month> <day>, <year>, <where>: <the owner's words>`: <the line>`; `Missing: <owner>/<name>: an open pull request from task/m<N>-t<n>`.

With nothing to answer: read-review.py's `Round: none`, `PR:`, `Head:`, `State:`, `Comments: 0`.

Otherwise finish.py's lines, as printed: `Round: <tasks folder>/T<n>/review-<r>`; `PR: <url>`; `Head: <sha12> -> <sha12>` (or `Head: <sha12>, unchanged`); `Comments: <k>: <f> fix, <q> question, <c> owner's call, <l> later`; `Skill changes: <k>: <7 hex> <subject>; …` (or none); `Skills PR: <url>` (or none); `Asked: <k>: <key>, …` (or none); `Issues: #<n>, …` (or none); `Replies: <k> of <k>`; `Checks: green on <sha12>` (or `waiting on`, `failing on <sha12>: <names>`, `none on`); `Log: <tasks folder>/reviews.md: <k> lines for round <r>`; `check-review.py: <its last line>`; `Ready: yes|no`.

## Checks

`scripts/check-review.py <review args>`, one FAIL per broken fact, each starting with its kind:
- `inputs:` the Missing lines; no round;
- `form:` a block per comment and none for another; Kind, Cause, Change, Test, Issue and Reply as above; the Cause's skill in the skills repo;
- `ask:` an owner's call, or an asked rule, with no `Pick:`;
- `change:` a finding has no commit; the commit is the skills repo's, changes `skills/<skill>/` of its Cause, and quotes its comment word for word; its Test proves it: a use task's grade.py prints `FAILS: 0` on good/ and more on bad/, and its rule's line in `references/<area>.md` is new or changed at the commit; a unit test passes at the commit and fails at its parent with the commit's test files added; the commit is one of the skills pull request's commits (from the round's branch), not on the skills repo's `main` while that pull request is unmerged; the pull request quotes the comment (`> <text>`), the signed-in gh user is its assignee and, with an App, asked to review it; the block's Reply links it;
- `slip:` a slip of a rule whose cause the log already holds, with no commit (not a one-off slip, not a finding);
- `fixes:` fixes.md on the round's head, a line per fix and none for another;
- `head:` with a fix, the pull request's head moved from the round's, the task branch's commit, and the one report.md's `## Built` and validate.txt name;
- `pr:` the pull request's title and body pr.md's; comments.md a line per comment; pr-changes.md a line for each;
- `replies:` exactly one marked reply per comment, a line comment's (and a chat item's naming a thread) in its thread, any other's a pull-request comment quoting it; with an App, the App's; with `--staff`, no reply to a finding on the pull request at all;
- `later:` the reply names an issue there, in the task issue's milestone, carrying the marker; with `--staff`, an issue carrying the finding's marker, in the task issue's milestone;
- `checks:` the pull request's head has checks, all finished, each success, neutral or skipped;
- `log:` a line per comment of the round, matching its block.

`scripts/post-review.py` refuses, with no write to GitHub, while form, ask, change, slip, fixes, head or pr fails.
