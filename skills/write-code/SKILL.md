---
name: write-code
description: Build one task of an app, test first, on its own branch, or make the fixes a review, a red check or a conflict asks for. Use when a milestone's tasks are approved and one is next, or when its pull request needs a change.
arguments: [words, stories, tasks, task, design, system, repo, base, notes, fix, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/write-code/scripts/check_report.py --hook'
          once: true
---

# Write code

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json`, the file of everything the owner has said |
| `stories` | The milestone's `stories.json`. Milestone 0 has no stories, so this isn't given for it |
| `tasks` | The milestone's `tasks.json`. The owner approved it together with the stories, as both are now |
| `task` | The task's id, such as `T3`. Every task it waits on is merged, which means a commit on `origin/<base>` has that task's `name` as its title |
| `design` | The design's folder, with the screens the task's scenarios happen on |
| `system` | The technical design's folder: `system.json`, each `api-<service>.json` and each `interface-<service>.json`. The owner approved it as it is now |
| `repo` | The app's own clone, next to the app's folder, with an `origin` on GitHub |
| `base` | The milestone's branch on `origin`, such as `milestone/m1` |
| `notes` | The owner's answers and remarks on this task, from `words notes <words.json> --step write-code-m1-t3`. Empty the first time |
| `fix` | What to fix: the task's `review.json` or its `checks.json`. Empty when building |
| `out` | The task's folder, such as `m1/t3/`. If it already has a `report.json`, that's the latest version |

Typed, from the app's folder: `/appz:write-code words=words.json stories=m1/stories.json tasks=m1/tasks.json task=T3 design=design system=system repo=../chores-repo base=milestone/m1 notes= fix= out=m1/t3`

## Out

The skill writes the task's code on a branch of `repo`, its report, and nothing else. The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/report.json`, followed by a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/report.json`, when nothing has to change, followed by `Took: <what already meets it>. Why: <how it meets it>`. The report is still checked as always.
- `Missing: <input>: <what it must hold>`, one line for each problem. Nothing is committed, and the worktree stays for the next run.
- `Q<n>: <question> Pick: <pick>`, one line for each question. They come alone, or under the lines of the first form.

The same questions go in `<out>/open-report.json`, each with why it was picked. Its form is in `${CLAUDE_SKILL_DIR}/open-report.schema.json`. It contains the reply's questions and no others, and it is deleted once all of them are answered. When the reply asks nothing, the file isn't there.

Everything the skill reads and writes is JSON, and nothing is read out of markdown. Each file's form is in its schema. Nothing the skill writes, in a file, a comment or a commit, mentions a dated ruling or an example from a real app.

`<out>/report.json` is JSON in the form of `${CLAUDE_SKILL_DIR}/report.schema.json`, and contains only what a later step reads: the task's id (`task`), the branch (`branch`), and these:

- `base`: the commit of the milestone's branch that the task is built on, or the one most recently merged in.
- `commits`: the branch's own commits, oldest first. The branch ends at the last of them.
- `libraries`: each library it added that `system.json`'s `built_with` doesn't list and the starter doesn't come with, with its `name`, what it's `for` and `why` it was chosen. For example, `github.com/google/uuid`, for an id for each record, because it's the widely used Go library for that.
- `not_new`: each test it added or changed that doesn't fail without the new code. `test` is its file or its scenario's name, and `why` says the test was wrong, only its form changed, or the app already did it. For example, `internal/people/people_test.go`, because it expected a phone number with spaces, which the page never sends.
- `fixes`: one entry for each review item it fixed.

The work itself comes out like this:

- The branch is `task/m<N>-t<n>`, made from `origin/<base>`, and its worktree is `<repo>-m<N>-t<n>` at the clone's real path, on that branch, with nothing uncommitted.
- On the branch, the task is one commit, and its message is the task's `name` and nothing else. Each round of fixes adds one more commit, whose message says in plain words what was fixed. A commit is never changed once it's made, so the owner can see what each fix did.
- Every commit is made as the repo's own git identity: never set or override the author or the committer, with `--author`, `-c user.name=…`, `GIT_AUTHOR_*`, `GIT_COMMITTER_*` or `git config user.*`.
- No commit message, file or comment mentions how the code was made: appz, skillz, Claude or one of their skills by name, or the plan with its milestones and tasks. A task's own words, such as "skill" in "Add a skill to a profile", are fine. A message has no session link, no owner's name and no attribution, whatever a caller's notes ask for, and no file is named after an id, such as `t3`, `m1` or `01-3`.
- Each scenario of the task, from the stories and of its own, is in exactly one `.feature` file in `tests/behavior/`, named for the story's action, as `Scenario: <its name>`, with its Given, When and Then steps copied word for word, in order, a line each. Each journey is in `tests/e2e/` and each chaos test in `tests/chaos/`, under its name.
- Every test the task writes is green at the last commit. Each scenario fails without the new code, or is in `not_new`.
- Each file of code the task adds or changes has unit tests of its own, in its own unit: a Go package's own folder, `cmd/` and `main` packages too, a script's own test file beside it or in `tests/` where it sits under `src/`, and a component's test beside it. The unit tests it adds or changes fail without the new code, or are in `not_new`. A behavior test that covers a file, or a test in another package of the same component, isn't the file's unit tests.
- A settings file is known by its name (`*.config.*`, `.*rc*`, `tsconfig*`), whatever its extension, and has no unit tests.
- A clean copy of the last commit passes `task setup` and `task validate`: lint, build, the unit, integration, behavior, e2e and chaos tests, and 80% coverage.
- The first commit changes 400 source lines or fewer. The only other limit is the `limit` that plan-tasks gave this task in `tasks.json`, when the owner's own words lift the size limit for it alone. Its `lines` is the number they allow, `word` is the entry in `words` where they said it, and `quote` is their exact words, with the number in them, such as "Let the import task go to 450 lines". The report never sets a limit of its own. Source lines are the lines added and removed in every file except these: tests (everything under `tests/`, and every `_test.go` and `*.test.ts` file) and what only tests use, test data and mocks (everything under a `testdata/` folder), lock files and sums, and `README.md`. In the foundation, a file copied from the starter counts only the lines that differ from the starter's file at its tag, even when the copy moved or renamed it.
- Every library it adds is in `built_with`, comes with the starter, or is in `libraries`.
- After the foundation, the repo has a license, and the workflow `.github/workflows/close-issues.yml` that closes a task's issues when its pull request merges, as `references/foundation.md` says.
- The repo has a Taskfile and never a Makefile. It has a README that says what the app is, what people can do with it at this commit, what to install first, and how to start it and check it. Every task keeps it true, and it never mentions a milestone or a plan. The README and the changelog say what the app does at this commit, and never what it will do: "People add a chore and see it on today's list", not "People will be able to mark a chore done" or "Reminders aren't there yet".
- Each Go test file, each part of the site and each fix follows the rules in the reference for its area.

## Think

- When a test passed before its code was written, is that code already there, or does the test check nothing?

## Act

1. Check each input against `## In`, running `words approved <words> --step plan-tasks-m<N> <stories> <tasks>`, where `<N>` is the milestone's number, then `words approved <words> --step design-system <system>`, then `git -C <repo> fetch origin`. In milestone 0, which has no stories, the first command lists only the tasks. If an input is missing or incomplete, don't commit anything, and reply with a `Missing:` line for each problem.
2. When something is missing or has changed, do what the table says, and reply with every line that applies. A task that's too big, or a design that lacks something, is a `Missing:` line, never a question.

   | What happens | What the skill does |
   | --- | --- |
   | The tasks aren't approved as they are now | `Missing: tasks: the owner's approval of them as they are now; changed since <id>: <path>` |
   | A task it waits on isn't merged | `Missing: base: <the task's id>, <its name>, merged into it` |
   | It comes out past its limit: 400 source lines, or the `lines` of the task's `limit` | `Missing: tasks: <the task's id> in smaller tasks; <what came to how many lines>, <what was not begun>` |
   | The design can't serve it, because a part, a call, an answer or a failure isn't there | `Missing: system: <what the design lacks>` |
   | The starter's tag that the technical design names lacks something the foundation needs, such as the workflow that closes issues or the test results that `task validate` writes in `.checks/` | `Missing: system: a starter tag that has <what the foundation needs>; <the tag> doesn't`. Never take it from another tag |
   | Two scenarios can't both be true | `Missing: stories: which holds, "<one scenario>" or "<the other>", when <the case>` |
   | A screen doesn't show what a scenario needs | `Missing: design: <what the screen lacks>` |
   | The stories, the tasks or the design changed after it was built | Look at what it built, and add a commit with whatever the change forces. If nothing has to change, reply `Nothing to change: <out>/report.json` and `Took: <what already meets it>. Why: <how it meets it>` |
   | The branch on GitHub has commits the worktree doesn't, such as after "Update branch" | Take them in before adding its own. When that brought in the milestone's branch, `base` becomes the commit of it that was merged in |
   | Docker or the network is down | `Missing: repo: a machine where task validate can run; <what isn't running>` |
   | The run was cut off partway | When typed again, read the branch and the worktree, and carry on from there |

3. Apart from `out`, write in one place only: a git worktree of `repo`, next to it at its absolute path followed by `-m<N>-t<n>`, on the branch `task/m<N>-t<n>` made from `origin/<base>`, with `git -C <repo> worktree add -b task/m<N>-t<n> <the repo's absolute path>-m<N>-t<n> origin/<base>`. Work only there, and never touch the clone itself.
4. Read the task, its scenarios, the screens they happen on, the parts and endpoints it touches, and the code that's already there. Build only from these, use the names the technical design uses, and decide anything below the design yourself.
5. If the task is the foundation, run `cat ${CLAUDE_SKILL_DIR}/references/foundation.md` and follow every rule it prints. Whenever a task adds a program, the foundation or a later one, make it the way the first one is made: its own folder in `cmd/`, its own Dockerfile, and its own service in `compose.yaml`.
6. If the task is of kind `journeys`, run `cat ${CLAUDE_SKILL_DIR}/references/journeys.md` and follow every rule it prints.
7. If the run has `fix`, run `cat ${CLAUDE_SKILL_DIR}/references/fixes.md` and follow every rule it prints.
8. Before writing Go code or its tests, run `cat ${CLAUDE_SKILL_DIR}/references/go.md` and follow every rule it prints. Everything that only Go needs is there.
9. Before writing the site, which is in Astro, Svelte, TypeScript and Tailwind, or its tests, run `cat ${CLAUDE_SKILL_DIR}/references/site.md` and follow every rule it prints. Everything that only the site needs is there.
10. Write the scenarios first. Copy each one word for word into a `.feature` file in `tests/behavior/`, with `Scenario: <its name>`, spelled exactly as in `tasks.json`, never an id or a part, and the story scenario's `Given …`, `When …` and `Then …`, each a line. The foundation's scenario, which isn't in any story, says that the app starts as its `builds` does. Name each file for the story's action, with its steps in `tests/behavior/steps/`. Write nothing else yet.
11. Write each step so it does one thing through the app the way a person or a caller would: through the browser for a person and through the API for code, using what `tests/programs.ts` provides, against the whole app running in Docker. The starter's `Taskfile.yml` says where each kind of test goes, and `tests/programs.ts` already provides each test with its own copy of the app, restarted on empty data, and the addresses of the site and the server. Each behavior test stays one scenario, as its story says it, and the unit test rules below aren't its. Set up each Given by the app's own interface (its command, an API call, its page), never by writing its data files or a database fixture.
12. Make each step definition one call that does what its words say, with no branching (`if`, `switch`, `?:`) in it.

    Good:

    ```ts
    When("I mark {string} as done", async ({ page }, task: string) => {
      await page.getByRole("checkbox", { name: task }).check();
    });
    ```

    Bad:

    ```ts
    When("I mark {string} as done", async ({ page }, task: string) => {
      const box = page.getByRole("checkbox", { name: task });
      if (!(await box.isChecked())) {
        await box.check();
      }
    });
    ```

13. Capture each name and value a step's words carry in its pattern, with playwright-bdd's `{string}` and `{int}`, rather than writing it into the definition. Then one definition serves every sentence of that shape, and the scenario's sentence stays word for word.
14. Check a JSON answer by decoding it and comparing its fields (`json.Unmarshal` into a typed value and `require.Equal`, `require.JSONEq` for a whole body, `await response.json()` and `toEqual`), never by searching its text, which breaks on field order and matches in the wrong place.

    Good:

    ```ts
    Then("the API shows {string} as paid", async ({ api }, bill: string) => {
      const reply = await api.get(`/api/bills/${encodeURIComponent(bill)}`);
      expect(await reply.json()).toEqual({ name: bill, paid: true });
    });
    ```

    Bad:

    ```ts
    Then("the API shows {string} as paid", async ({ api }, bill: string) => {
      const reply = await api.get(`/api/bills/${encodeURIComponent(bill)}`);
      expect(await reply.text()).toContain(`"name":"${bill}","paid":true`);
    });
    ```

15. Make a Then step check every claim its words make, and make its words claim nothing the step doesn't check.
16. Run each scenario with `task behavior NAME="<scenario name>"`, and see it fail on what it checks. The failing line has the scenario's name, and says what it wanted and what it got.
17. Fix whatever else stops a scenario before its assertion, so that it runs and fails there. A step that isn't defined, or an error in the test's own code, isn't the scenario's check: fix the test's code, and leave its assertion as it is. For any task but the foundation, an app that can't run for the test isn't its check either, such as a site that doesn't build, a package that doesn't install, or a program that doesn't build or come up healthy. Get ready what the test needs to run.
18. Then write the code a bit at a time, until the behavior tests pass. A bit is one thing in one package or file: a function, a route, a screen or a rule. For each bit, write its unit test first, in the package's own tests and through its exported surface, and run the unit's tests with one command (for Go, `go test -count=1 -v ./<package>`). See the test fail, write the least code that passes it, run it again and see it pass, and go on to the next bit. A Go test of code that isn't there yet fails to compile its package, and that failure, saying what's missing, is its red.
19. Write each unit test before its code, so the report's unit tests are the ones seen failing first. Each bit gets a new test, or a new case in a test's table, and every line of code has a unit test that failed for it. Run `task unit` in the worktree after each bit, and fix what it prints before the next one. When a test turns out to be missing once its code is written, write it in this task, before its next new code, because every line of code lands with its unit test. Make it red by what it checks, and never by deleting or emptying the code and putting it back.
20. Write only the code a behavior test needs, with the smallest change that does the job. Leave a later task's scenarios, parts and code to that task, with no stand-in for its parts beyond a mock its `fakes` plans, and leave code this task doesn't touch as it is. Leave other tasks' behavior tests alone, and make the code pass the test, never the test pass the code.
21. Write integration tests for each side the task changes. They go through that side's public entry points and cover every path the scenarios don't reach, including the technical ones, such as a request still in flight at shutdown getting its answer, or a bad setting. Each starts its side inside the test, with no Docker. The behavior and e2e tests are the ones that run the real programs under Docker Compose, not the unit tests.
22. Replace a service the app calls that belongs to someone else, in the tests, with mmock, the mock server that the starter's `compose.yaml` has ready as its `mocks` service, with its answers in files under `testdata/mocks/`, never a server written for the tests. Fake any service a behavior test mocks, internal or external, the same way, and always fake an outside web service so in behavior and e2e tests. The program reaches it through an ordinary setting, which `compose.yaml` sets to `http://mocks:8083`, and the behavior test drives the real program, never a component called in-process.
23. Mock a piece of ours only when the task's `fakes` plans it, as the only stand-in for a part a later task builds, and mock it through the mock server the same way. A Go component that is a package, not a service, is mocked through the mock server too. Its caller declares the small interface it uses, and the component's folder contains a thin client that asks the mock server for each answer, with one HTTP call per function, a time limit, and each answer a JSON file under `testdata/mocks/`. The client is code like any other, with its unit tests written first against `net/http/httptest`'s server.
24. In the task that the fake's `until` points to, put the real part in behind the same interface. Remove the client, its setting, its mock files and its lines in `compose.yaml`, with the `mocks` service once no other mock is left, but keep an outside web service's mocks. No scenario changes for it, and the earlier task's behavior tests pass on the real part as written.
25. Write few unit tests with many cases, and add a case to an existing table before writing a new test. A unit test checks one package or file through its exported surface, and checks what a caller gets back or sees, never how it is done inside (in Go, from the package's external test package). Its Act calls one function. It never tests the ways that function succeeds and the ways it fails together: every way it succeeds is a case of one table-driven test, and every way it fails is a case of another. It asserts everything the function does that a caller can see: what it returns, its error, and what it writes, logs and records (in Go, through a `slog` handler the test captures).
26. Name a Go unit test by its parts split by `_`: `Test_[<Type>_]<Function>_[With<Arrangement>_]<Succeeds|Fails>`, such as `Test_Add_Succeeds` or `Test_Store_Load_WithNoFile_Fails`. Spell `<Type>` and `<Function>` as in the code, and add `With<Arrangement>_` only when its Arrange code differs from the other tests of that function and outcome. Give each case in a test's table a name in plain words, such as "an empty list" or "two chores on one day", and pass that name to `t.Run`. Mark a unit test's parts with the comments `// Arrange`, `// Act` and `// Assert`, each a line of those words alone, in that order, with the table first and the three comments in the subtest's body. Use no `if` in a unit test to change a case's inputs or setup: a case that needs other Arrange code is a test of its own, named for it, and a check of what came back goes in an assertion.
27. For a common need (CORS, settings, validation, dates, retries, parsing, test fakes), use the feature a framework or library already in use has, such as Fiber's `cors` middleware or Astro's `astro:env` typed settings, declared once in the site config, then the widely used, maintained library for the job, such as testify for assertions and fakes in Go, and write our own code last, and never a hand-written check in place of either. A library the technical design doesn't name is allowed, with its reason in the report's `libraries`.
28. Keep a list the app ships, such as the categories a person picks from, or any other content, in a JSON file beside the code that the program reads (in Go, embedded with `go:embed` and decoded with `encoding/json`), never as literals in a source file, with each id unique across the whole file, and a unit test over what the program reads that fails on a repeated id.
29. Give the app no switch for tests. When something happens at a time of day, make that time an ordinary setting of the program, which `compose.yaml` sets for the tests, and reach a later day with entries dated in the past, never with a clock only tests can move.
30. Design every test suite to run side by side and fast, with its integrity kept. Isolate each test, with nothing shared that a test changes: no package-level variable a test writes, no shared folder or file, and no fixed port, and a scenario's state kept in a Playwright fixture, which each scenario gets new. A behavior or e2e test runs on the copy of the app that `tests/programs.ts` provides. Keep the race detector and `-shuffle=on`, and skip nothing. Wait on the condition itself, never with a sleep, using Playwright's `expect`, testify's `require.Eventually` or Compose's `up --wait` on a healthcheck, and use a temporary folder, `t.TempDir()`, only for the thin code that opens a real folder.
31. Get under the size limit and past every check by changing the code. Keep each test whole and each lint rule on, keep the starter's checks, thresholds and lint settings as they are, and handle an error a linter points out instead of dropping it. A threshold changes only on the owner's word, before the work. Rename, move or reshape a file only because the code needs it, and undo any such change made to get past a check.
32. When a test that the task's change makes wrong, or one found checking the wrong thing, turns up anywhere, fix it in this task, wherever it is, though code the task doesn't need stays as it is. Afterwards it checks what's right and never less: nothing it checked is dropped or loosened, no case is cut, and it isn't removed, renamed or skipped. Put it in `not_new` with why it was wrong.
33. When a scenario the app already passes turns up, break the app on purpose in a copy and watch the test fail, so it's known to check something. Then put it in `not_new`, saying what made it pass already, and never stop to ask.
34. Start a task of kind `change` from what's there. For a scenario that changed, change its steps in its `.feature` file first, and see it fail. Take out a scenario the task says is gone, along with the code only it needed, and build a screen that was drawn again the way it's drawn now.
35. Write the README from the real app (the technical design, the stories' names, the Taskfile and the code): the foundation writes it, and every later task keeps it true, above all what the app does at this commit.
36. Ask the owner about two things only. One is which library to use, when the design doesn't say one, nothing already in use does the job, and more than one library is widely used for it. The question lists each one, with a pick. The other is whether to write our own code for something a library could do, which needs their yes. A remark in `notes` that only asks something changes nothing, and goes straight to the owner as a question. Settle everything else yourself: fix a wrong test, and choose names, where files go and how things are built. Whether the task may be bigger, or anything the design should have settled, goes back to that step as a `Missing:` line.
37. Before asking any other question, run `/skillz:settle-question` on each of them, all at once, with one line each for `question=` (what must be chosen, and what the work can't do until it is), `work=` (the paths of `stories`, `tasks` and `system`, the worktree, and `<out>/report.json` when it's there) and `words=`. Then act on the result. For `settled`, use the answer. For `default`, use it and reply `Took: <the answer>. Why: <the why>`. For `question`, ask it with the pick it suggests. For `returned`, add what its `Lacks:` line asks for and run it once more. If it comes back with a `New question:` that the output depends on, run that once too, but not any new question that run raises. When it can't run, or returns a question twice, ask the question with a pick of your own.
38. Commit the task as one commit with the task's `name` as its whole message, as the repo's git identity, and write `<out>/report.json`. If there are questions, write `<out>/open-report.json` as well.
39. When the last commit is made, write the reply to a new file made with `mktemp`, and start the check on it in the background, with every input, the way the next step runs it. Its full run takes longer than one command may, so the check keeps a run that passed in `<out>/.runs/<commit>.json`. A run that failed, such as with Docker down or a flaky test, isn't kept, so the next check runs it again, and so does a change to the report or to an input.
40. Wait until that run has finished, because until it has kept a passing run, a direct run would start a second long run of its own. Then run `${CLAUDE_SKILL_DIR}/scripts/check_report.py <the file> <input>=<value> ...` directly, not through `python`, because its first line tells the shell how to run it. It reads what the first run kept. Quote each value so the shell passes it exactly as written, including any apostrophes, backticks and `$`. Fix whatever it prints until it prints `FAILS: 0`, and after a fix that adds a commit, go back to step 39. Then reply with exactly what the file contains, with no code fence around it and nothing else.
