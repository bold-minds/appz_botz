---
name: write-code
description: Build one task of a milestone from its approved tasks (the skeleton, or one scenario's task, or one part of a scenario's split task), once per task, after plan-tasks - in its own git worktree and branch from the milestone branch with every task it waits on merged in; the task's behavior tests, each a Gherkin scenario named by its story scenario with its Given/When/Then copied word for word, written first and seen failing on their own check, then, bit by bit, a unit test first and seen failing, then only the code it needs, in the components the task names; every test green at the end of its own task; the last stage's e2e task writes its e2e and chaos tests after the code exists and changes app code only to fix a bug a journey found; the unit tests while building and the standard checks once at the end; one local commit, never pushed; the skeleton installs the standard checks (real code checks only), makes the app set up and run, readies the behavior-test setup and writes the README; a map of each component to its paths kept in the task's folder, outside the repo; never another task's behavior test or another component touched, nor a library the tech design doesn't name; a report in the task's folder, checked by script, each behavior test and each unit of code rerun red on the base and green on the commit, coverage at the standard's minimum on what it changed; when the tech design can't serve the task, or a behavior test passes before its code, a question with a pick and nothing built on it. Use whenever a task of an approved milestone is built.
---

# Write code

## In
- `<tasks folder>/data/tasks.md`, from `plan-tasks`, ready and approved: its `check-tasks.py` passing, nothing open in its `decisions.md`, and the owner's approval standing for it: `check-tasks.py --approved <tasks folder>` printing `Approved: yes` (her words in `data/approved.md`, whatever they are, and `data/approved-tasks.md` byte for byte `tasks.md`). The task, `T<n>`: its heading, `Builds:`, `Behavior tests:` (each a Gherkin scenario in a `.feature` file, named by the scenario it proves, `<NN>-<n>` (`skeleton` for the skeleton's; `<NN>-<n>, part <k> of <m>` for a split task's part before the last); every task and every part lists at least one), `E2E tests:` (an e2e test travels a milestone flow: several behaviors in the order a person does them) and `Chaos tests:`, in the last stage's `### T<n>: e2e: …` tasks, `Components:`, `Lines:` and `Waits on:`.
- `<stories folder>/`: each scenario `<NN>-<n>` the task's tests prove, its Given, When and Then.
- `<system folder>/data/system.md` and its `api-<service>.md` files: each component the task names (its job, `Owns:`, `Interface:`) and the arrows it uses; `## Built with`, `## How it runs`, `## How it's tested` (how its unit, behavior and e2e tests are run, each with its tool).
- `<plan folder>`, the milestone's number `N`, `<requirements folder>`, `<design folder>/round-<k>/`: what plan-tasks' check reads.
- `<repo>`, the app's git repository, and `<base>`, the milestone branch to build on: each task this one waits on merged in (a commit `M<N> T<k>: …`); for any task but the skeleton, the skeleton's map, `<tasks folder>/T1/components.md`, and each waited-on task's `T<k>/components.md`.
- `standard/` beside this file: the standard checks (`install.sh`, `Taskfile.yml`, `scripts/checks.sh`, the lint configs, the CI workflow, the site's configs). The Taskfile's entry points: `setup`, `run`, `validate`, and validate's steps, each runnable alone: `lint` (formatting, the linters, a README), `build`, `unit`, `behavior`, `e2e`, `coverage` (at least `COVERAGE_MIN`, 80%, of the unit tests). Unit tests carry no build tag; a Go behavior test's runner file starts `//go:build behavior` (godog), a Go e2e test `//go:build e2e`; the site's behavior tests are `<web>/features/*.feature` with their steps in `<web>/features/steps/` (playwright-bdd), its e2e tests `<web>/e2e/*.spec.ts`, both run on what `playwright.config.ts`'s `webServer` list starts. The Go web framework is Fiber v3; the site is an Astro program of its own (Svelte for the interactive parts, Tailwind v4 by its Vite plugin, the Node adapter in standalone mode, Vitest for unit and component tests), never served or embedded by a Go program. `references/code.md`: how the code is written, past what the checks check.

## Out
In the repo, nothing on `<base>` and nothing pushed: the branches are `main`, then `<base>` (`milestone/m<N>`), then the task's, which one pull request later merges into `<base>` (build-app and write-pr push and open it).
- the branch `task/m<N>-t<n>` from `<base>`, in its own worktree `<repo>-m<N>-t<n>` beside the repo;
- one commit, subject `M<N> T<n>: <the task's heading as tasks.md gives it>`, holding the task's behavior, e2e and chaos tests (named and placed exactly as tasks.md names them, a behavior test's step definitions beside its `.feature` file), its unit tests and its code; its author and committer are the repo's git identity as configured (`git config user.name`, `user.email`). The skeleton's also holds what makes the app set up and run as the tech design says, the standard checks with each `FILL-ME` filled, the behavior-test setup, and the README. Every test the task writes is green at the commit.
- `README.md` saying what the app is and how to set it up and start it (`task setup`, `task run`), kept true by each task that changes either.

In `<tasks folder>/T<n>/`:
- `components.md`, the map of each component to its paths: the maps of the tasks it waits on, merged, with the lines for components it names that aren't mapped yet and the paths it adds to the lines of those it names, never changing a line of one it doesn't name, never dropping a path:
  ```
  # Components: <app>

  - `<component>` in `<service>`: `<path>`, `<path>`
  - shared: `<path>`, `<path>`
  ```
  `shared:` only for paths every task may change (a module file and its sums, the README, the site's package files).
- `validate.txt`, written by `scripts/validate.sh`.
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
  - `<a Go package's folder, or a file of code>`: `<command that runs its unit tests>`
    Red: <a line of its output, as printed, showing a unit test fail>
    Green: <a line of its output, as printed, showing its unit tests pass>

  ## Note
  <why the change is past 1.5 times its estimate>

  ## Questions
  - Q<n>: <question> Pick: <pick>
  ```
  `## Behavior tests` holds each behavior test the task names, a split part's own too, each red then green within the task (`none` in an e2e task); `## E2E tests` and `## Chaos tests` only in an e2e task, each with its Green line alone, since it is written after the code. `## Unit tests` holds each code file's own unit, once: a Go file's own package (its folder, `main` packages and `cmd/` included, never its component's), any other file of code itself (`.mts`, `.cts`, `.mjs`, `.cjs`, `.astro` and `.svelte` too), or the one line `none` when the task changes no code. A settings file is known by its name, whatever its extension (`*.config.*`, `.*rc*`, `tsconfig*`): it is not code and needs no unit test. `## Note` only when the changed lines are past 1.5 times the estimate; `## Questions` only when there is one. `finish.py` writes `## Built` below them.
- The commit changes at most 400 lines, tests included (less the standard's own files), note or not: the owner, November 19th, 2026, "Keep PRs under 400 lines of changes, tests included".

Returned when an input is missing or isn't ready: nothing written, no branch, and the `Missing:` lines `check-code.py --inputs` prints, as printed.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Report: …`; `Branch: …`; `Commit: …`; `Pushed: …`; `Tests: …`; `Units: …`; `Lines: …`; `Standard checks: …`; each question `Q<n>: <question> Pick: <pick>`; `check-code.py: <its last line>`; `Ready: yes|no`.

## Think
- Which scenario does this behavior test prove, are its steps that scenario's Given, When and Then word for word, and do its step definitions drive the real app or real components together, with the tool the tech design names?
- Did this behavior test fail on what it checks, with its own name on the failing line, and not on a build, compile or install error (of the test, or of the app it runs)?
- Is each unit test one I wrote and saw fail before its code, and not one added after the code?
- Did any behavior test pass before its code? Then the code it would drive is already there, or the test checks nothing. (An e2e test is written after the code, so it passes at once; if it fails, did a journey find a real bug, fixed with a unit test red first?)
- What is the next bit of code the behavior test needs, and which unit test says it first? Did that unit test fail before the bit was written?
- Does every file of code this change adds or changes have unit tests of its own, in its own unit, listed in the report and red without it? The behavior test covering it, or a test in another package of its component, is not its unit tests.
- Did I rename, move or reshape a file, or quiet a linter, to get past a check? Then undo it.
- Does every path this change touches belong to a component the task names, its own tests or a shared path, does it leave alone what the tasks before it built, and is every library it adds one the tech design names?
- Does the tech design give every interface, call and failure this task needs? If not, what one named answer would I pick?
- Is the change the smallest that makes the behavior tests pass, near its estimate and at most 400 lines, tests included?
- Does the README still say what the app is and how to start it?
- Did the standard checks run on the commit as it stands, the tree clean?

## Act
`scripts/`, `standard/` and `references/` are this SKILL.md's folder's. Arguments, in this order: `<tasks folder> T<n> <plan folder> <N> <stories folder> <system folder> <requirements folder> <design folder>/round-<k>/ <repo> <base>` (call them `<args>`).

1. Check each input against `## In`: run `python3 scripts/check-code.py --inputs <args>`. Unless it prints `Inputs: ready`, make no branch, write nothing, and return its `Missing:` lines as printed.
2. Read the task: its heading, `Builds:`, `Behavior tests:`, `Components:`, `Lines:` and `Waits on:`; each scenario its tests prove in the stories; each component's job, `Owns:` and `Interface:`, and the arrows it uses, in `system.md` and its APIs; `## Built with`, `## How it runs`, `## How it's tested`; the repo at `<base>`, with what the tasks before it built; the maps of the tasks it waits on (`<tasks folder>/T<k>/components.md`); `references/code.md`. Build only from these.
3. If the tech design can't serve the task (an interface, call or failure the task needs that `system.md` and its APIs don't give, a library it would need that `## Built with` doesn't name, or a test that can't be written where tasks.md places it), build nothing that rests on it: write the report with its `## Questions` (step 12), commit nothing, and go to step 13. Decide anything below the design yourself, in the tech design's names.
4. Make the worktree beside the repo, its path absolute: `git -C <repo> worktree add -b task/m<N>-t<n> <the repo's absolute path>-m<N>-t<n> <base>`. Work only there.
5. The skeleton only (when `<base>` has no standard checks): write the module file the tech design's language needs (and the site's `package.json` when it has a site), then install the standard checks: `bash standard/install.sh <worktree>`. Fill each `FILL-ME` it lists: the Taskfile's `run` starts the app as `## How it runs` says (a program and a site together); a program the site calls goes into `playwright.config.ts`'s `webServer` list beside the site, on a port of its own and a throwaway data folder (`$(mktemp -d)`), started by its command, never by a helper of the tests. A site's design tokens (its brand colour, its fonts) go in `@theme` in `src/styles/global.css`, which holds `@import "tailwindcss";` and which the layout imports. Write the README: what the app is and how to start it. Change no check, threshold or lint setting of the standard. Never write a Makefile. Write `<tasks folder>/T1/components.md`, `shared:` its module file and sums, the README and the site's package files.
6. Before writing code (a behavior test, a unit test or a bit of code), run `scripts/guides.sh <the areas the task touches>` and follow every rule it prints. Areas: go (Go code), typescript (TypeScript code, tests included), astro (the Astro site: pages, layouts and their Svelte islands, their styles and component tests), gherkin (behavior tests' step definitions).
7. Behavior tests first. Write each test the task names as a Gherkin scenario in the `.feature` file tasks.md gives: `Scenario: <its name>`, then its story scenario's `Given …`, `When …` and `Then …`, each a line, copied word for word (the skeleton's, which no story holds, says that the app starts as `Builds:` does). Write its step definitions beside it, with the tool `## How it's tested` names (godog for Go: a runner test file starting `//go:build behavior` in the folder, which the skeleton writes and each task adds its steps to; playwright-bdd for the site: `<web>/features/steps/`), running the real app, or the real components together, never one component alone, never a fake of one the task builds. Write nothing else yet.
8. Run each behavior test alone, by one command from the worktree's root that prints its name and its result (Go: `go test -tags behavior -count=1 -run 'TestFeatures/^<name>$' -v ./<folder>`; the site: `cd <web> && npx bddgen && npx playwright test --project behavior --grep '<name>$'`). See it fail on its own check: the line naming it says what it wanted and what it got (the skeleton's wants the app to start); a test of components that don't exist yet fails to build the package that holds it, and that failure, naming that package, is its red. An error in the test's own code, or a step not defined, is not its own check: fix that, never the assertion. Nor is a build, compile or install error of the app the test runs (a site that doesn't build, a package that doesn't install): ready what the test needs to run, so it runs and fails on its assertion; the one build failure that is a red is a Go test's package that holds code not written yet. Keep the command and that line for the report.
   An e2e task (`### T<n>: e2e: …`, the last stage) skips steps 7 and 8: its e2e and chaos tests travel code that already exists, so they are written after it, in the files tasks.md gives, each focused as tasks.md lists it (its steps, its point), running the real app as a person would. Run each by one command and keep the line that shows it pass. If one fails, a journey found a bug: fix it in step 9 (a unit test red first, then the smallest fix, in a component the task names) and say which bug in `## Note`; app code changes only so.
   If a behavior test passes before any of the task's code is written, don't change it to fail and don't write the code: write the report with a question (`## Questions`) naming the test and what already does its work, with one named answer as its pick, commit nothing, and go to step 13.
9. The code, bit by bit, until the behavior tests pass: for each bit (a function, a route, a screen, a rule: one thing in one package or file of a component the task names), write its unit test first, in the package's own tests, through its exported surface; run the unit's tests by one command for the unit (for Go, `go test -count=1 -v ./<package>`); see a unit test fail; write the smallest code that passes it; run it again and see it pass. Keep, per package or file of code, its command and one Red and one Green line as printed. Every file of code the task adds or changes gets unit tests of its own, in its own unit, each red before its code and green after: for Go its own package (its folder: a `cmd/` or `main` package is one too, and its component's other packages' tests don't count); for TypeScript or JavaScript the file's own test file (`<name>.test.ts` beside it, or in its `tests/`); for an `.astro` or `.svelte` file a component test beside it (a page's under `tests/pages/`, since Astro makes a route of every file in `src/pages/`), a Vitest snapshot of what it renders plus role-based queries where behaviour matters (an `.astro` file's test starts with `// @vitest-environment node` and renders it with Astro's container API). A Go `main` package keeps its logic in a tested function (`run(args, …) error`) and `main()` only calls it: the check accepts a `main` package whose only untested lines are that call. A settings file is known by its name (`*.config.*`, `.*rc*`, `tsconfig*`), never by renaming it: never rename, move or reshape a file to get past a check. A new test and a new bit each time; code never written before a unit test failed for it. A unit test is never added after its code: the report's unit tests are those written, and seen failing, before their code. A test found missing once the code is written is written before the next new code of this task, or left for a later task; never make it red by deleting or emptying the code and putting it back. Touch only the paths of the components the task names (add the lines and paths its map lacks for them), its tests' files and the test files beside them, and the shared paths; never another task's behavior test, nor a component the task doesn't name; add no library the tech design doesn't name. No test is left red.
   Run `task unit` in the worktree after each bit of code and before step 11, an e2e task and the skeleton too (the skeleton once step 5 has installed the Taskfile), beside the unit's own command; fix what it prints before the next bit.
10. Run each behavior test again by the same command and keep the line that shows it pass; every test the task writes is green at the end of it. Update the README when the task changes what the app is or how it starts.
11. Commit once: `git -C <worktree> add -A && git -C <worktree> commit -m "M<N> T<n>: <heading>"`. The message is that subject alone: no session link, no owner name, whatever attribution a caller's notes ask for. Commit as the repo's git identity is configured: never set or override the author or committer (no `--author`, no `-c user.name=…`, no `GIT_AUTHOR_*` or `GIT_COMMITTER_*`, no `git config user.*`); if git has no identity, return it as a question. Never push. Then run the standard checks once, on the commit: `bash scripts/validate.sh <worktree> <tasks folder>/T<n>/validate.txt`. If they fail, fix the code, `git commit --amend --no-edit`, and run it again. Never lower a threshold, skip a check, or drop an error to quiet a linter.
12. Write `<tasks folder>/T<n>/report.md` in `## Out`'s form: each behavior test's and each unit's command, Red and Green lines as printed; `## Note` when the change is past 1.5 times its estimate, saying why; `## Questions` when there is one. Write `<tasks folder>/T<n>/components.md` in `## Out`'s form.
13. Run `python3 scripts/finish.py <args>`: it writes the report's `## Built`, runs `check-code.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0 or only a question keeps it at `Ready: no`:
    - `inputs:` return the `Missing:` lines step 1 gives;
    - `form:` put the report in `## Out`'s form, its title the task's;
    - `branch:`, `commit:` one branch from `<base>`, its worktree clean, one commit with its subject and no session link or owner name in its message (`git commit --amend -m "<subject>"`), its author and committer the repo's configured git identity (`git commit --amend --reset-author --no-edit`, with nothing overriding it); none while a question is asked;
    - `pushed:` nothing undoes a push: never push, never set an upstream;
    - `tests:` each behavior, e2e and chaos test the task names in the report, under its own heading, and in its file by its exact name (`Scenario: <name>` in a `.feature` file); a behavior test's steps its scenario's Given, When and Then, word for word, each a line;
    - `red:` a behavior test that doesn't fail on its own check without the task's code, or fails on a build or install error: write it so it checks what its scenario says, ready what it needs to run, and run it red again;
    - `green:` make the code pass the test, never the test pass the code; every test, e2e and chaos too, passes on the commit;
    - `units:` list each file of code the task changes by its own unit (its Go package, or the file itself) with its unit tests' command; write the unit tests that fail without the code and pass with it, beside the file; move a `main` package's logic into a tested function; never rename a file to be left out;
    - `coverage:` add unit tests for the statements the task changed that nothing covers;
    - `others:`, `scope:` put back what isn't the task's; map each component the task names in `<tasks folder>/T<n>/components.md`, keeping every line and path of the maps before it; take out a library the tech design doesn't name, or ask; in an e2e task, say in `## Note` which bug a journey found when app code changed;
    - `lines:` cut the change to what the task needs, or say why in `## Note`; past 400 lines a note doesn't do: cut it, or ask (`## Questions`) with the split as the pick;
    - `standard:` install the standard checks and fill each `FILL-ME` (the skeleton does), take out the Makefile, run `validate.sh` on the commit.
    It is the last thing run: after any change to the worktree, the report, the map or `validate.txt`, run it again, every time.
14. Return what `## Out` says: its fixed lines copied from finish.py's last run as printed, never written by hand: each whole line, every word and path in full (no `...` for a path, no shortened or reworded question, `Ready:` only `yes` or `no`).
