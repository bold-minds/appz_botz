# How the code is written

What the standard checks can check, they do: `standard/.golangci.yml` (function length, line length, complexity, parameters, file length, wrapped errors, no error dropped, `_ =` included, contexts, closed bodies, test helpers, snake_case JSON tags, exported names that don't stutter, testify used the way testify says, every test and subtest calling `t.Parallel()`, no web framework but Fiber v3) and `standard/web/eslint.config.js` (nesting, file length, exhaustive switches, no enums, no barrels), with `task validate`'s tests, race detector and coverage; `check-code.py` holds a task's commit to 750 changed lines and the code it changed to the coverage minimum. A gate is never lowered to pass: a threshold changes only by the owner's word, before the work. What follows is what no tool checks, and the owner's rulings those tools hold.

## The change
- The smallest change that makes the task's behavior tests pass and nothing more: no abstraction for a case the tests don't have (an interface with one implementation is a guess, save the one a planned mock stands behind), no refactor of code the task doesn't own.
- Only the code a behavior test needs, bit by bit, each bit after a unit test that failed for it; no code for a scenario a later task owns, no stand-in for a component a later task builds but the mock tasks.md plans (`## Tests`).
- The tech design's names, as it gives them: a component's package, its interface's functions, commands or screens.
- At most 750 changed lines in the task's commit, tests included: the owner, December 10th, 2026, "size seems fine to me" of a 746-line task, then "go" to about 600 a task, 750 at most (it replaces November 19th, 2026's 400). `check-code.py` fails past it, a note or not.

## Libraries
- For a common need, the feature the framework or library already in use has comes first, then the widely used, maintained library for the job: the owner, December 10th, 2026, "it seems like we are not leaning into using popular libraries or all the features we should from libraries we are already using."
- A need that neither the tech design nor a library in use meets: search for the widely used, maintained libraries for it, then pick none and write none; ask (`## Questions`, nothing built), naming each candidate in a few words, with a pick. Our own code for a need a library could meet is the owner's call, never the builder's: the owner, December 11th, 2026, "a whole web server was created instead of finding libraries and asking which to use".
- Fiber's `cors` middleware, not a hand-written origin check; Astro's `astro:env` typed settings, declared once in the site config, not environment variables read deep in a module.
- The report's `## Libraries` lists each library the commit adds that the tech design doesn't name, with its reason (`check-code.py` fails a library added and not listed), and each need met by our own code, resting on the owner's words, `said: "<words>"` (`check-code.py` fails an `own code` line without them).

## Names
- A file is named for what it holds, never for a story, scenario, task or milestone id: a feature file's step definitions take its name (`steps/topic-feeds.ts` for `topic-feeds.feature`, never `steps/01-3-topic-feeds.ts`): the owner, reviewing a pull request, "We should not be naming files that reference point in time documentation."
- A Go package's exported names never repeat the package's name (`subscriptions.Subscriptions`, `store.Store`): a type is named for what it is to a caller, such as `subscriptions.List` or `store.Files`. The lint catches a prefix repeated (`subscriptions.SubscriptionsStore`), not an exact repeat: the owner, December 10th, 2026, "How is subscriptions.Subscriptions passing the linting?"

## Data
- Every JSON field is snake_case (`feed_name`, never `feedName`), browser-facing APIs included, in what is sent, what is read and every struct tag or type that names one: the owner, November 19th, 2026, "snake_case for every JSON field, browser-facing APIs included". The API files name them so, and a field is written as they name it; the Go lint checks a struct's JSON tags, nothing checks a page's own.

- A list of data the app ships (topics, feeds, any content) is a JSON file beside the code that the program reads (Go: embedded with `go:embed`), never Go literals in a `.go` file: the owner, December 11th, 2026, "feed list is fine but the feed list should not be going into a .go file in the code. should be json".
- Every id in that file is unique across the whole file, and a unit test over what the program reads fails on a repeated id: the owner, December 11th, 2026, "so each feed id is unique".

## Errors
- Each error is handled once: returned with what was being done, or logged and dropped, never both.
- Callers decide on what an error is (`errors.Is`, `errors.As`, a typed error), never on its text.
- Every call that leaves the program (a network call, a child process) has a time limit.

## Tests
- A behavior test is its story scenario in Gherkin, its Given, When and Then copied word for word, its step definitions driving the app's real programs as Docker Compose runs them (real components together, for a command-line app), and checking what a person or a caller sees, never how it is done inside; it is never changed to pass, and never another task's.
- A unit test checks one package or file through its exported surface: what a caller gets back or sees, never how it is done inside. Every bit of code has one, written first and seen failing, in the code's own unit: a Go package's own folder (`cmd/` too), a TypeScript or JavaScript file's own test file, an `.astro` or `.svelte` component's test beside it. A behavior test covering a file, or a test in another package of its component, is not its unit test.
- A Go `main` package holds no logic: it keeps it in a tested function (`run(args, …) error`) and `main()` only calls it.
- A settings file is known by its name (`*.config.*`, `.*rc*`, `tsconfig*`), whatever its extension; never rename a file to get past a check.
- A unit test fakes what its component depends on, never builds the real thing to test one function: the component takes small interfaces declared where they are used, a fake of one is testify's `mock` (Go), never a hand-written struct; a Fiber handler is called in memory with `app.Test(req)`, no listener or port; code that reads files takes an `fs.FS`, its tests pass `fstest.MapFS`, no temp files, and the one place that opens the real folder stays thin; assertions are testify's `assert` and `require` (Go), never `if got != want { t.Fatalf(...) }`: the widely used test library, not our own: the owner, December 10th, 2026, "Why do we need to do all this?", "Can we use a mock?", "Can we use mocks?". The behavior and e2e tests are the ones that run the real programs (Docker Compose), not the unit tests.
- Any service a behavior test mocks, internal or external, is faked by a widely used mock server Docker Compose runs (mmock, `github.com/jmartin82/mmock`, unless the tech design names another, such as WireMock), its mocks as files under `testdata/mocks/`, never a server written for the tests; the program reaches it by a setting compose.yaml gives it, and the behavior test drives the real program, never a component called in-process: the owner, December 11th, 2026, the same leaning as `## Libraries`; December 12th, 2026, "The mmock ruling was strictly about what tool to use when we do need to mock any sort of service for behavior testing both internal and external". An outside web service is always faked so, in behavior and e2e tests.
- A piece of ours is mocked only when tasks.md plans it (build ahead on a mock: ``mocks `<component>` in `<service>` with <the mock server> until T<k>``). A Go component that is a package, not a service, is mocked through the mock server all the same: its caller declares the small interface it uses, the component's path holds a thin client that asks the mock server for its answers (JSON files mmock serves), and T<k> replaces the client with the real component behind that interface, deleting the client, its setting and its mocks; the behavior tests stay as written and pass on the real one.
- A behavior or e2e test starts from its copy of the programs restarted on empty data (`docker compose -p <copy> restart` and `up --wait`, compose.yaml's tmpfs), never from a reset hook, route or flag the app carries for tests: the owner, December 10th, 2026, "I'm more accustom to running the services via a Docker compose and then running the test against the real web server".

## Fast tests
- Every test suite is designed to run side by side and fast, its integrity kept: the owner, December 12th, 2026, "The skills which decided how to write the tests should always be designing test suites to run as concurrently and fast as possible while maintaining integrity."
- The tools run it side by side, never our own code: each Go test and subtest calls `t.Parallel()` (golangci-lint's `paralleltest` and `tparallel` fail one that doesn't); Vitest runs its files side by side as it does by default; Playwright runs every test side by side (`fullyParallel`), one worker per copy of the programs; godog runs `COPIES` scenarios at once (`Options.Concurrency`); `task validate` runs its checks side by side.
- Integrity: each test isolated, nothing shared that a test changes (no package-level variable a test writes, no shared folder or file, no fixed port; a scenario's state declared in godog's ScenarioInitializer); a behavior or e2e test takes a copy of the programs no other test is using (`<COMPOSE_PROJECT_NAME>-<n>`), restarts it, and asks for its address after (`docker compose -p <copy> port`); the race detector and `-shuffle=on` stay; nothing skipped.
- No sleep in a test: wait on the condition itself (Playwright's `expect`, testify's `require.Eventually`, Compose's `up --wait` on a healthcheck; a temporary folder, `t.TempDir()`, only for the thin code that opens a real folder).

## Concurrency
- Every goroutine or background task has a known way to stop; the caller starts concurrency, a library doesn't.

## Pages
- A value that can be computed is derived, never set by an effect; a component never writes to its props.
