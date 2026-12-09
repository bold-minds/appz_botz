# write-code contract

What write-code reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. write-code builds one task of a milestone, once per task, after plan-tasks and before build-app opens its pull request. It reads what plan-tasks, write-stories, design-system and design-api write under their contracts of December 8th, 2026, and is rebuilt the same way: built only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`. It replaces build-task and the coding plugin's write-code (owner, December 8th, 2026: "we are going to call the new one `write-code` because then it won't be confusing"); what it keeps of their standards is in `standard/` and `references/code.md`.

The owner's standing rulings this step keeps (November 19th to December 8th, 2026): tests are code, never an AI walking the app; behavior tests prove scenarios, running the real app or real components together; unit tests are written for all code (the owner, December 8th, 2026: "I assumed that behavioral/integrations tests are what map to the scenarios and regardless of that, a testing level down, that unit tests are being written for all pieces of code"); tasks are the skeleton, then one per scenario or a few that share new code, about 300 changed lines each, tests included, one pull request each (December 5th, 2026), and no pull request past 400 changed lines, tests included (November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"; "Let's have the 400 include tests to start with and see how it goes"); a JSON field is snake_case, browser-facing APIs included (November 19th, 2026: "snake_case for every JSON field, browser-facing APIs included"); tests first, each seen failing on its own check before the code, a unit test never added after its code (the report's unit tests are those written, and run red, before their code; a test found missing afterwards is written before new code of the task or left for a later task, never made red by deleting or emptying the code and putting it back: `grade.py` reads the order from the session's transcript); a task never edits another task's behavior test; the standard checks run in every repo (linters per repo gate; Taskfile, never Makefile); nothing pushed or merged by the task (build-app does that later); browsers headless only. The branches (December 8th, 2026): `main`, then `milestone/m<N>`, then `task/m<N>-t<n>`; one task, one pull request into the milestone branch.

## Reads

- `<tasks folder>/data/tasks.md`, from plan-tasks, ready and approved: plan-tasks' `check-tasks.py` passes on it (`FAILS: 0`, which holds the plan approved, the stories and the tech design ready), nothing is open in its `decisions.md`, and the owner's approval stands for it: plan-tasks' `check-tasks.py --approved <tasks folder>` prints `Approved: yes` (`data/approved.md` holds a line `- (<where>, <date>, owner) "<her words, as given>"`, whatever her words, December 8th, 2026: "milestone 1 lgtm", and `data/approved-tasks.md` is byte for byte `tasks.md` as it is now). The task: `### T<n>:` of the file, with its `Builds:`, `Behavior tests:` (each test's name, file and the one scenario it proves), in the last stage's `### T<n>: e2e: …` tasks `E2E tests:` (each travels a milestone flow: several behaviors in the order a person does them) and `Chaos tests:`, `Components:`, `Lines:` and `Waits on:`.
- `<stories folder>/`, the milestone's stories: each scenario the task's tests prove, `<NN>-<n>`.
- `<system folder>/data/system.md` and its `api-<service>.md` files: each component the task names (its job, `Owns:`, `Interface:`) and the arrows it uses; `## Built with`, `## How it runs`, `## How it's tested` (how its part, attach and flow tests are run: the part tests are the unit tests, the attach and flow tests the behavior tests, each with its tool; design-system's `tested:` check holds that wording).
- `<plan folder>`, `<requirements folder>`, `<design folder>/round-<k>/`: as plan-tasks' check reads them.
- `<repo>`, a git repository, and `<base>`, the milestone branch: every task this one waits on merged in (a commit whose subject starts `M<N> T<k>: ` in its history); for any task but the skeleton, `components.md` at its root (the skeleton's map, added to by each task); the skeleton builds on a base with no standard checks.
- The standard checks, `standard/` beside this skill: `install.sh`, the `Taskfile.yml`, `scripts/checks.sh`, the lint configs and the CI workflow; and `references/code.md`. Their defaults: coverage at least `COVERAGE_MIN` (80%), failing below it always (`test_standard.py`); every test must pass, none is excused as pending (December 9th, 2026, owner: "I don't agree with ever having a test stay red outside of its own task"; the pending file and `FLOWS_PENDING` are gone, `test_standard.py`); an e2e test runs on the installed app, in the flows step; the Go lint fails a JSON field's tag that isn't snake_case (`tagliatelle`, `test_standard.py`); the web page is an Astro project (`standard/web/`: the Svelte integration for the interactive parts, the Node adapter in standalone mode so Astro runs its own program, Vitest for the TypeScript unit tests and the `.astro` and `.svelte` component tests beside their components, with `@testing-library/svelte` installed, an `astro sync` before ESLint so a test can import an `.astro` file, Playwright for behavior tests, ESLint and Prettier with the Astro and Svelte plugins, `astro check` for types; the owner, December 8th, 2026: "I want to use Astro (and Svelte as needed) for the front-end and ... I don't want the front-end hosted via the golang backend service"), installed, built (`task web-build`), started (`task web-start`), linted, tested and covered as a program apart from any Go program, with nothing embedding it in a Go binary (`test_standard.py`: the pins, the adapter's mode, the Taskfile's web tasks, no embedding, and a tiny page's steps run, passing and each broken one way). Unit tests carry no build tag; a behavior test of real components together starts with `//go:build attach`, one of the installed app with `//go:build flow`.

## Writes

In the repo, nothing on `<base>` and nothing pushed:
- one branch, `task/m<N>-t<n>`, from `<base>`, in its own git worktree, `<repo>-m<N>-t<n>` beside the repo;
- one commit on it, subject `M<N> T<n>: <the task's heading as tasks.md gives it>`, holding:
  - the task's behavior tests, each named exactly as tasks.md names it, in the file it names;
  - for each file of code it adds or changes, unit tests of its own, in its own unit, beside it, and the code: a Go file's package (its folder: a `main` package and `cmd/` included; December 8th, 2026, from the first real run: the only test of `cmd/<app>/main.go` was the behavior test), a TypeScript or JavaScript file's own test file, an `.astro` or `.svelte` component's test in the same folder (Vitest with Astro's container API for `.astro`, `@testing-library/svelte` or Svelte's `mount` for `.svelte`), each red before its code and green after; a Go `main` package keeps its logic in a tested function (`run(args, …) error`) and `main()` only calls it; a settings file is known by its name (`*.config.*`, `.*rc*`, `tsconfig*`, whatever the extension) and is not code, while `.mts`, `.cts`, `.mjs`, `.cjs`, `.astro` and `.svelte` files are (the same run: a settings file was renamed `.ts` to `.mts` to be left out; a file is never renamed to get past a check);
  - the skeleton, in addition: when `<base>` has no standard checks, the standard checks (`standard/install.sh`, each spot it lists filled), the app installing and starting as `## How it runs` says, the behavior-test setup the tech design's tools need, and `components.md`;
  - `components.md`, written by the skeleton and added to by each task, one line per component:
    ```
    # Components: <app>

    - `<component>` in `<service>`: `<path>`, `<path>`
    - shared: `<path>`, `<path>`
    ```
    a task adds the lines of the components it names that aren't mapped yet and paths to the lines of those it names; it never changes the line of a component it doesn't name, never drops a path or a line; `shared:` is the paths every task may change (a module file, its sums);
  - no pending file: every test the task writes is green at the commit, none is left red or pending;
  - in an e2e task (the last stage), app code only to fix a bug a journey found, said in `## Note`, with its own unit test red first like any code;
  - nothing else: a task changes only the paths of the components it names (as `components.md` maps them at the commit), its tests' files, `shared:` paths, `components.md` and, for the skeleton, the standard's files; no task changes another task's behavior tests' file.

In `<tasks folder>/T<n>/`:
- `validate.txt`, written by `scripts/validate.sh <worktree> <file>`, the standard checks run once on the commit: `HEAD: <sha>`, `Clean: yes|no`, what `task validate` printed, one `Covered: <path> <covered> <statements>` line for each source file the standard's coverage run counted, `Took: <n>s`, `Exit: <code>`.
- `report.md`, in this form and no other:
  ```
  # Code: <app>, Milestone <N>, T<n>: <the task's heading>

  ## Behavior tests
  - `<test>`: `<command>`
    Red: <a line of its output, as printed, showing it fail>
    Green: <a line of its output, as printed, showing it pass>

  ## E2E tests
  - `<test>`: `<command>`
    Green: <a line of its output, as printed, showing it pass>

  ## Chaos tests
  - `<test>`: `<command>`
    Green: <a line of its output, as printed, showing it pass>

  ## Unit tests
  - `<path of a package or file of code>`: `<command that runs its unit tests>`
    Red: <a line of its output, as printed, showing a unit test fail>
    Green: <a line of its output, as printed, showing its unit tests pass>

  ## Note
  <why the change is past 1.5 times its estimate>

  ## Questions
  - Q<n>: <question> Pick: <pick>

  ## Built
  ...
  ```
  `## Behavior tests`: each behavior test the task names, once (`none` in an e2e task or a split part before the last), with the one command that runs it alone from the repo's root (it prints the test's name and its result; one that runs the installed app installs it first with `;`, so it runs whatever the install said), the line it printed before any of the task's code (Red) and after (Green). `## E2E tests` and `## Chaos tests`, only in an e2e task (owner, December 9th, 2026: e2e and chaos tests are "written as the last step before considering a milestone complete", after the code exists, so they are exempt from red before the code): each with its command and a Green line only. `## Unit tests`: each file of code the task adds or changes, by its own unit (a Go file's package, its folder; any other file itself), once, with the command that runs its unit tests, a line a failing run printed with the tests written and the code not (Red) and a line the passing run printed (Green); the single line `none` only when the task changes no code. `## Note` only when the changed lines are past 1.5 times the estimate; past 400 a note doesn't do. `## Questions` only when the design can't serve the task (an interface the task needs that the tech design doesn't give), a behavior test passed before any of its code, or the task can't be built in 400 changed lines (its pick, the split): each with one named answer as its pick; nothing is then committed. `## Built` and below are `finish.py`'s, from git and `validate.txt`: the branch and its base, the worktree, the commit or `none`, whether it is pushed, each changed file with its lines added and removed, the changed lines less the standard's own files against the estimate, and the standard checks' result.

## Returns

When an input is missing or isn't ready: nothing written, and the lines `check-code.py --inputs` prints, each path as the caller gave it:
- plan-tasks' own `Missing:` lines, as its `check-tasks.py --inputs` prints them; `Missing: <tasks folder>/data/tasks.md: plan-tasks' check passing; check-tasks.py prints FAILS: <n>`; `Missing: <tasks folder>/data/decisions.md: nothing open; open: <Q<n>, …>`;
- `Missing: <tasks folder>/data/approved.md: Approved: yes from check-tasks.py --approved; it prints <its Approved: no: line>; the owner approves the tasks first`;
- `Missing: <tasks folder>/data/tasks.md: a ### T<n>: task`;
- `Missing: <repo>: a git repository with the branch <base>`;
- `Missing: <repo> <base>: T<k> merged in, a commit "M<N> T<k>: …"; T<k> is built first`;
- `Missing: <repo> <base>: components.md, the skeleton's map of each component to its paths` (for any task but the skeleton).

Otherwise, each on its own line, the lines `scripts/finish.py` prints, copied as printed from its last run: `Report: <tasks folder>/T<n>/report.md`; `Branch: task/m<N>-t<n> in <worktree>, from <base> at <short sha>` (or `Branch: none`); `Commit: <short sha> <subject>` (or `Commit: none`); `Pushed: no` (or `yes`); `Tests: <k>: <test>, <test>`; `Units: <k>: <path>, <path>` (or `Units: none`); `Lines: <n> changed, estimate about <e>` with `; noted` when the report has a note; `Standard checks: passed on <short sha>` (or `failed on <short sha>`, or `not run`); each question `Q<n>: <question> Pick: <pick>`; `check-code.py: <its last line>`; `Ready: yes` only when every check passes and no question is asked, else `Ready: no`.

## Checks

- `scripts/check-code.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>`, one check per rule, each FAIL starting with its kind:
  - `inputs:` each `Missing:` line `--inputs` gives;
  - `form:` report.md in the form above, its title the task's;
  - `branch:` the branch there, one commit past `<base>`'s tip at most, its worktree at `<repo>-m<N>-t<n>` on it, clean;
  - `commit:` exactly one commit, its subject `M<N> T<n>: <heading>`, its message holding no session link (a `Claude-Session:` line, a claude.ai URL) and no name of its author, the owner's; its author and its committer, name and email, the repo's own `git config user.name` and `user.email` as configured, never set or overridden (December 8th, 2026, from the first real run: a commit was made as an invented `<name> <build@….invalid>`); none when a question is asked;
  - `pushed:` the branch with no upstream, and no remote branch holding its commit;
  - `tests:` each behavior, e2e and chaos test the task names in the report once, under its own heading, and no other, and in its file at the commit by its exact name (a Go test as `func <name>(`, any other as a quoted string);
  - `red:` each behavior test seen failing on its own check: its Red line holds a failure with its name, or with the folder or file that holds it (a test of code that isn't there yet fails to build, naming no test); run again by its command in a fresh checkout of `<base>` with the task's test files and the shared paths added, it exits non-zero with such a line; an e2e or chaos test has no Red line; a Red line, or a run, that is a build, compile or install error (an npm or astro build failing, a missing module, a web server that didn't start) rather than the test's own assertion is a FAIL, Go's `[build failed]` and `[setup failed]` (a package of code not written yet, a unit's or a behavior test's red) aside;
  - `green:` each behavior, e2e and chaos test the task writes: its Green line holds its name and a pass; run again in a fresh checkout of the commit, it exits 0 with a line holding its name and a pass and none holding it and a failure; no test is left red or `pending`;
  - `units:` each changed file of code (not a test, not the standard's, not a settings file known by its name: `*.config.*`, `.*rc*`, `tsconfig*`, whatever the extension; `.mts`, `.cts`, `.mjs`, `.cjs`, `.astro` and `.svelte` are code, `cmd/` and `main` packages too) has its own unit in the report (a Go file's package, its folder, never its component's; any other file itself) and a unit test file of its own at the commit (a Go package's `_test.go`; a script's or a component's `<name>.test.<ext>` beside it, in its `tests/` or `__tests__/`, or under `tests/` where it sits under `src/`); a Go `main` package's unit tests leave untested only the call in `main()` (at most 3 lines of its body); each unit holding changed code and there at the commit; each unit's Red line a failure and Green line a pass; its command, run in a fresh checkout of `<base>` with the commit's test files and the shared paths added, fails, and on the commit, passes;
  - `coverage:` the statements the task changed (`validate.txt`'s `Covered:` lines for the changed files) covered at `COVERAGE_MIN` at least;
  - `others:` no file changed that holds another task's tests (tasks.md's files, less the task's own); no pending file (`flows-pending.txt`) at the commit;
  - `scope:` an e2e task that changes app code has a `## Note` saying which bug a journey found; a task changes only the paths of the components it names (`components.md` at the commit), its tests' files, `shared:` paths, `components.md` and, when `<base>` has no Taskfile (it installs the standard checks), the standard's files; each component it names mapped at the commit; `components.md` in its form, keeping each line, path and shared path `<base>`'s has, changing the line of no component the task doesn't name, adding a line for none it doesn't name, naming only paths the commit holds;
  - `lines:` the changed lines (`git diff --numstat`, added and removed, less the standard's own files and what `install.sh` writes), tests included, at most 400, a note or not (the owner, November 19th, 2026: "Keep PRs under 400 lines of changes, tests included"); and at most 1.5 times the estimate, else a `## Note`;
  - `standard:` the standard's Taskfile and `scripts/checks.sh` at the commit, no `FILL-ME` left, no Makefile; `validate.txt` run on the commit (`HEAD:`), clean, and passing (`Exit: 0`, nothing failed).
  With a question asked, only `inputs:`, `form:`, `commit:` (none) and `pushed:` run.
- `check-code.py --inputs <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <round> <repo> <base>`: the `Missing:` lines, or `Inputs: ready`; exits 1 while anything is missing.
- `scripts/finish.py` with the same arguments: the `Missing:` lines when an input is, and nothing written; else it writes report.md's `## Built`, runs `check-code.py`, and prints each FAIL, then the reply's fixed lines; the reply's lines are its output, so they can only come from a run after the last change.
