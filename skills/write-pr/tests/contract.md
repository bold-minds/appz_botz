# write-pr contract

What write-pr reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. write-pr writes the title and description of the pull request for one built task of a milestone, once per task, after write-code and before build-app pushes the branch and opens the pull request. Its input is write-code's output (its report, its branch), read as write-code's own contract (December 8th, 2026) writes it. It replaces the earlier write-pr, which wrote the PRs of a whole story from a design with stubs; one task is now one pull request.

The chain (the owner, December 8th, 2026): `main`, then `milestone/m<N>`, then `task/m<N>-t<n>`; one task, one pull request, into the milestone branch; write-code builds and commits locally and never pushes; the caller (build-app later; for now the main session) pushes and opens the pull request with write-pr's title and body. Commit messages and pull-request bodies in public repos carry no session links and no owner name.

The owner's rulings on descriptions (November 22nd, 2026): "we need to find a way better balance of summarizing. For example, in the CI gate I don't need every little check listed out and its timing. I just need a clear and accurate picture of what we are doing, what it includes and how long it will take. Same with dependencies, I don't need every tiny detail." So: sections by area, each a few bullets; CI is what triggers it, one line of what it checks, the total time; dependencies grouped, naming only what is notable; a new pattern explained once (what, why, how it works here, where to look); what a thing does not do, said when a reviewer would assume it does. And, November 19th, 2026: "Keep PRs under 400 lines of changes, tests included". The first real pull request written to this shape, by hand, is the model of the output, not of its wording.

## Reads

- `<tasks folder>/data/tasks.md`, from plan-tasks, and write-code's `<tasks folder>/T<n>/report.md` and `validate.txt` for the task `T<n>`: the task's heading and short name, `Builds:`, `Behavior tests:` (each test's name, file and the one scenario it proves; in an e2e task `E2E tests:` with each test's flow, and `Chaos tests:`), `Components:`, `Lines:`; the report's behavior tests and units with their red and green lines, `## Note` when there is one, and `## Built` (the branch and the base's sha, the commit, each changed file with its added and removed lines, the changed lines less the standard's own files against the estimate); validate.txt's `Took: <n>s`. Ready means write-code's own check passes (`check-code.py` at `FAILS: 0`, which holds the approved tasks), no question is open in the report, and the report names a commit.
- `<stories folder>/`: each scenario `<NN>-<n>` the task's tests prove, and its story's `Shows:`, the words the one line is written in.
- `<system folder>/data/system.md`: the tech design, read when the diff brings in a pattern the repo didn't have.
- `<plan folder>`, `<N>`, `<requirements folder>`, `<design folder>/round-<k>/`: what write-code's check reads.
- `<repo>` and `<base>`: the task's branch `task/m<N>-t<n>` and `git diff <the report's base sha>..<branch>`, with its stat; the commit's author names and emails.
- When revising: `pr.md` as it left, and `<tasks folder>/T<n>/comments.md`, the reviewer's comments on the pull-request text, one per non-blank line, as given.

## Writes

In `<tasks folder>/T<n>/`, nothing pushed or opened, nothing in the repository, nothing of write-code's changed:
- `pr.md`. Its first line is the title, `M<N> T<n>: <the task's name as tasks.md gives it>` (`, part <k> of <m>` for a part); the caller uses it as the pull request's title and the rest as its body. The body is guidance, not a template (the owner, December 8th, 2026: the checks only for what would mislead a reviewer if wrong): a clear and accurate picture of what the task does, what it includes and how long its checks take, in sections by area, each a few bullets. What it holds: one line of what the task makes work in the stories' words, and what a person sees or a caller gets; what is new, by component (each the task names) and by other area (a dependency group naming only what is notable; the checks setup as one line, never every check; a pattern new to the repo explained once: what, why, how it works here, where); the tests (each behavior test by name with its scenario, red then green; each e2e test by name with its flow and each chaos test with its scenario, passing; each unit one line by path; the counts); the size (changed lines, the estimate, the limit 400, what is left out of the count, why when past the estimate); the checks (passed, in validate.txt's time, what CI is to run, never that it has passed); what it does not do, only where a reviewer would assume it does.
- `pr-changes.md`, only when revising: one line for each comment, `- "<the comment, as given>": <what changed, or why nothing did>`.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-pr.py --inputs` prints, each path as the caller gave it:
- write-code's own `Missing:` lines, as its `check-code.py --inputs` prints them;
- `Missing: <tasks folder>/T<n>/report.md: write-code's report for T<n>`;
- `Missing: <tasks folder>/T<n>/report.md: write-code's check passing; check-code.py prints FAILS: <n>`;
- `Missing: <tasks folder>/T<n>/report.md: no open question; open: <Q<n>, …>`;
- `Missing: <tasks folder>/T<n>/report.md: a commit; its ## Built says none`.

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `File: <tasks folder>/T<n>/pr.md`; `Title: <the first line of pr.md>`; `Changes: <tasks folder>/T<n>/pr-changes.md` when `comments.md` is there; `check-pr.py: <its last line>`; `Ready: yes` only when every check passes, else `Ready: no`.

## Checks

- `scripts/check-pr.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>` (write-code's arguments), one check per rule, each FAIL starting with its kind; it checks what would mislead a reviewer if wrong, and nothing of layout or wording:
  - `inputs:` each `Missing:` line `--inputs` gives;
  - `report:` write-code's report is the branch as it stands: its commit is the branch's tip, and its files with their added and removed lines are what `git diff --numstat <its base sha>..<branch>` gives;
  - `title:` pr.md is there and its first line is exactly `M<N> T<n>: <the task's name>` (`, part <k> of <m>` for a part);
  - `numbers:` `<n> changed lines` and `estimate about <e>` are said and are the report's, 400 is said, and any `<k> behavior tests` or `<j> units` said are the report's counts;
  - `tests:` each behavior test of the report is named on one line with the scenario tasks.md gives it, each e2e test with its flow, each chaos test with its scenario; each unit of the report is named by its path;
  - `components:` each component the task names is mentioned, in bold or in backticks;
  - `claims:` each file or folder named in backticks, outside a section headed Not in this PR, is one the diff changes (a folder when the diff changes a file in it; a bare file name when the diff changes a file of that name); an identifier like `pkg.Func` is no file;
  - `private:` no session link, no attribution line (`Co-Authored-By`, `Generated with`), no home-folder path, no worktree path, no name or email of a commit's author;
  - `changes:` when `comments.md` is there, `pr-changes.md` has one line `- "<comment>": <what changed>` for each comment and no line for another.
- `check-pr.py --inputs <the same arguments>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `scripts/finish.py` with the same arguments: the `Missing:` lines when an input is missing; else it runs `check-pr.py` and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.

Not checked by script: the sections, their order and headings, their wording, the length of a bullet or a line; the one line in the stories' words; that Size, Tests and Checks are phrased any one way; that a new pattern is explained as asked, or is really new; that a statement is true and useful; that `Not in this PR` names what a reviewer would assume; that a comment's change is the one asked; a split part's title (no right split part has a case).
