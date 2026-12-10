# How the code is written

What the standard checks can check, they do: `standard/.golangci.yml` (function length, line length, complexity, parameters, file length, wrapped errors, no error dropped, `_ =` included, contexts, closed bodies, test helpers, snake_case JSON tags, exported names that don't stutter, testify used the way testify says, no web framework but Fiber v3) and `standard/web/eslint.config.js` (nesting, file length, exhaustive switches, no enums, no barrels), with `task validate`'s tests, race detector and coverage; `check-code.py` holds a task's commit to 400 changed lines and the code it changed to the coverage minimum. A gate is never lowered to pass: a threshold changes only by the owner's word, before the work. What follows is what no tool checks, and the owner's rulings those tools hold.

## The change
- The smallest change that makes the task's behavior tests pass and nothing more: no abstraction for a case the tests don't have (an interface with one implementation is a guess), no refactor of code the task doesn't own.
- Only the code a behavior test needs, bit by bit, each bit after a unit test that failed for it; no code for a scenario a later task owns, no stand-in for a component a later task builds.
- The tech design's names, as it gives them: a component's package, its interface's functions, commands or screens.
- At most 400 changed lines in the task's commit, tests included: the owner, November 19th, 2026, "Keep PRs under 400 lines of changes, tests included". `check-code.py` fails past it, a note or not.

## Libraries
- For a common need, the feature the framework or library already in use has comes first, then the widely used, maintained library for the job, then our own code only when neither fits, with the reason in the report: the owner, December 10th, 2026, "it seems like we are not leaning into using popular libraries or all the features we should from libraries we are already using."
- Fiber's `cors` middleware, not a hand-written origin check; Astro's `astro:env` typed settings, declared once in the site config, not environment variables read deep in a module.
- The report's `## Libraries` lists each library the commit adds that the tech design doesn't name, with its reason (`check-code.py` fails a library added and not listed), and each need met by our own code where a library exists, with why neither the framework nor a library fits.

## Names
- A Go package's exported names never repeat the package's name (`subscriptions.Subscriptions`, `store.Store`): a type is named for what it is to a caller, such as `subscriptions.List` or `store.Files`. The lint catches a prefix repeated (`subscriptions.SubscriptionsStore`), not an exact repeat: the owner, December 10th, 2026, "How is subscriptions.Subscriptions passing the linting?"

## Data
- Every JSON field is snake_case (`feed_name`, never `feedName`), browser-facing APIs included, in what is sent, what is read and every struct tag or type that names one: the owner, November 19th, 2026, "snake_case for every JSON field, browser-facing APIs included". The API files name them so, and a field is written as they name it; the Go lint checks a struct's JSON tags, nothing checks a page's own.

## Errors
- Each error is handled once: returned with what was being done, or logged and dropped, never both.
- Callers decide on what an error is (`errors.Is`, `errors.As`, a typed error), never on its text.
- Every call that leaves the program (a network call, a child process) has a time limit.

## Tests
- A behavior test is its story scenario in Gherkin, its Given, When and Then copied word for word, its step definitions running the real app, or real components together, and checking what a person or a caller sees, never how it is done inside; it is never changed to pass, and never another task's.
- A unit test checks one package or file through its exported surface: what a caller gets back or sees, never how it is done inside. Every bit of code has one, written first and seen failing, in the code's own unit: a Go package's own folder (`cmd/` too), a TypeScript or JavaScript file's own test file, an `.astro` or `.svelte` component's test beside it. A behavior test covering a file, or a test in another package of its component, is not its unit test.
- A Go `main` package holds no logic: it keeps it in a tested function (`run(args, …) error`) and `main()` only calls it.
- A settings file is known by its name (`*.config.*`, `.*rc*`, `tsconfig*`), whatever its extension; never rename a file to get past a check.
- A real component over a fake of it; a fake of a dependency is testify's `mock` (Go), never a hand-written struct; assertions are testify's `assert` and `require` (Go), never `if got != want { t.Fatalf(...) }`: the widely used test library, not our own: the owner, December 10th, 2026.
- A temporary folder per test (`t.TempDir()` or its kind), no shared state between tests, no sleeps to wait for something: wait on the thing itself.

## Concurrency
- Every goroutine or background task has a known way to stop; the caller starts concurrency, a library doesn't.

## Pages
- A value that can be computed is derived, never set by an effect; a component never writes to its props.
