# appz

Building apps from their designs. "App" means any software people or code use: an app, a service, a library.

**Needs `skillz` installed.** `skillz:settle-question` is called by `build-app`, `write-requirements`, `design-system`, `design-api`, `plan-milestones`, `write-stories`, `design-app`, `plan-tasks` and `ship-milestone`; `skillz:check-work` by `build-app` alone.

## Skills

In chain order. Nine skills are rebuilt and tested; four are old and not yet rebuilt.

**Rebuilt and tested:** `design-app`, `write-requirements`, `design-system`, `design-api`, `plan-milestones`, `write-stories`, `plan-tasks`, `write-code` and `write-pr`. Each has unit tests, model trials and a `tests/RESULTS.md`.

**Old, not yet rebuilt, no tests:** `build-app`, `build-story`, `design-tech` and `ship-milestone`. `build-app` still runs the old steps (`write-requirements`, `plan-milestones`, `write-stories`, `design-app`, `design-tech`, `build-story`, `write-pr`, `ship-milestone`); it does not run `design-system`, `design-api`, `plan-tasks` or `write-code`, so it does not run the rebuilt chain. Until it is rebuilt, call the rebuilt skills one at a time, in the order below. Per task: `write-code` → `write-pr` → open the pull request as a draft (`open-pr.py`) → `staff-review` (its findings stay in the task's folder; the pull request gets one line on them, then is marked ready) → the owner's review → `address-review` (a skill change goes to the owner as a pull request on the skills repo) → merge.

- `build-app` - (old, not yet rebuilt) take an app's design to shipped code by running its old steps in order, one subagent per step; it pushes, opens and merges the PRs and runs the releases itself, and writes a build report at each milestone's end.
- `write-requirements` - turn what people said the app should do, and its design, into a draft requirements file for the caller.
- `design-system` - write the technical design of the whole app, once, after its requirements are ready, drawn in levels: Level 1 its services and infrastructure with the numbered flows between them, then a Level 2 per service with its components, the rules each owns and the lettered calls or events between them; what it is built with, what is kept where, how it runs and how it is tested, with one hand-drawn drawing per level and a page the owner comments on; hard-to-undo choices go to the owner as questions with picks.
- `design-api` - called by `design-system` once per service other parts call: write that service's API, its shared rules (paths that name things, plural collections, each method by its meaning, each answer's status, one error shape, query parameters for choosing and ordering) and a block per endpoint with its request, response, failures and examples, checked by script and shown as tabs on the system page; only a hard-to-undo choice nothing settles goes to the owner, as a question with a pick.
- `plan-milestones` - cut the approved requirements into milestones that each leave the app working and able to do more, in an order.
- `write-stories` - turn requirements into one story per action someone or something takes through the interface, with a page the owner reads and comments on: each story's journey and scenarios, and which scenarios prove each requirement.
- `design-app` - design the interface people or code use, never how it is built or runs (the owner's words on that are kept for `design-system`), from what people said, as local files proposed for markup: per story with an interface, before its technical design, and once per app before its requirements when there is no design.
- `plan-tasks` - once per milestone, after its stories: cut it into build tasks, the foundation first (the app installs and starts, the behavior-test setup is ready, one behavior test passes), then one task per scenario, or a few that share new code, in story order, each writing the behavior tests (one scenario each) that prove its scenarios, naming the components of the tech design it touches and waiting on the tasks before it that its code builds on, about 300 source lines (400 at most, estimated from measured sizes; tests never counted), a bigger scenario split by the components it touches (its behavior test in the last part only, no test ever left red outside its own task); then, last, the e2e task(s) (journeys through the milestone's flows, several behaviors in the order a person does them: focused, not overlapping, a recovery journey for each failure, chaos tests only for named failures), waiting on every scenario task; every scenario in exactly one task, no task without a test, no unit test planned one by one; a page the owner comments on, built and checked by script; the owner's approval, in their own words, recorded with the tasks as approved; then `scripts/publish-issues.py` tracks the milestone on GitHub (needs `gh` with the repo and project scopes): a Milestone, a label per story, an Issue per task with GitHub's "blocked by" links, one Project, and `issues.md` for `write-pr`; a re-run updates and never duplicates.
- `write-code` - build one task of a milestone from its approved tasks (the foundation, one scenario's task, or one part of a split) in its own git worktree and branch from the milestone branch: the task's behavior tests first, each a Gherkin scenario with its story's Given/When/Then word for word (godog in Go, playwright-bdd on the site), each seen failing on its own check, then, bit by bit, a unit test first and seen failing, then only the code it needs, in the components the task names; `task unit` while building and the standard checks once at the end, one local commit, never pushed; the foundation installs the standard checks (a Taskfile of `setup`, `run`, `validate` and its steps, linters, CI: real code checks only) and the README, and maps each component to its paths in the task's folder, outside the repo; it never touches another task's behavior test or another component, nor adds a library the tech design doesn't name; every test green at the end of its own task; the last stage's e2e task writes its e2e and chaos tests after the code and changes app code only to fix a bug a journey found; a report in the task's folder, checked by script, each behavior test and each unit of code rerun red on the base and green on the commit, coverage at the standard's minimum on what it changed; the commit at most 400 changed source lines, tests, test data and mocks never counted and never cut to fit (a task's own `Limit:` line, the owner's words, lifts it).
- `write-pr` - write the title and description of the pull request for one built task, once per task after `write-code`, from the task, its scenarios in the stories' words, write-code's report and the diff: a title, a Why (one line on what the task gives the milestone, the milestone, and `Closes #<N>`, the task's issue from `plan-tasks`' `issues.md`; no list of tasks), a What (one plain bullet of twelve words at most per change, no file or function names) and a How to check, no session link or name; a reviewer's comments revise it; checked by script. Pushing and opening stay with the caller, whose tools are `scripts/push-as-app.py` (pushes the branch) and `scripts/open-pr.py`: it opens the pull request as a draft, or updates the open one, and sets its milestone, labels, project and assignee from the task's issue (it never pushes, and refuses unless the check passes and the branch is on origin); `--ready` marks it ready for review and asks the owner. Both act as a GitHub App when one is configured in `~/.config/appz/app.json` (`{id, slug, client_id, key, owner}`, `key` the path to the App's PEM), so pull requests and pushes show the bot as author and the signed-in `gh` user is the reviewer; with no config they use that user. To make commits show the bot too, run `scripts/app_identity.py <repo dir>` once in each repository: it sets the repo's local `user.name` to `<slug>[bot]` and `user.email` to `<bot user id>+<slug>[bot]@users.noreply.github.com`.
- `staff-review` - (new, unit tests only, no model trials yet) once per task pull request, while it is a draft and before the owner is asked: a fresh subagent that did not build the task gets the diff, the task, its scenarios and the tech design, and one question, "What would a Staff Software Engineer reviewing this PR find weird or wrong?", with no checklist; its findings stay in the task's folder and never go on the pull request; `address-review --staff` answers them, each reply recorded in its round, fixing the task but never changing a skill; `write-pr` adds one line on the round to the description (`Staff review: <k> findings, <f> fixed…`), with any question for the owner and its pick, which `finish.py` also prints for the caller to ask in chat; then `open-pr.py --ready` marks the pull request ready and asks the owner; checked by script.
- `address-review` - (new, unit tests only, no model trials yet) once per review round of a task's pull request, after `write-pr` (and `staff-review`'s findings, with `--staff`): read every comment, and any feedback given in chat (a chat item can name the line-comment thread it answers, and is answered there), sort each (a fix, a question, the owner's call, or later), find each fix's root cause (a rule missing or wrong in `write-code`, a gap in `plan-tasks` or `design-system`, or a slip; a one-off judgement, such as a name, is a slip with no rule), change the skill first, only when the owner's comment states a standing preference (at once when the rule is the owner's own words, quoted in the commit, with a test that fails without it, on a branch of the skills repo opened there as a pull request for the owner to review, never on its main; asked with a pick when it reads more into them; never for a staff-review finding), then fix the task with `write-code`'s and `write-pr`'s revise modes, push and refresh the pull request as the App, reply under each comment with what changed and which rule now prevents it, open an issue for each later, and log each comment's kind, cause, change and result in the tasks folder's `reviews.md`; checked by script.
- `ship-milestone` - check a milestone is ready to ship, write its release notes, return the release commands in order, and check each release with the milestone's E2E suite.

## Install

```
claude plugin marketplace add bold-minds/botz
claude plugin install appz@botz   # installs skillz too
```

Or add the two marketplaces one at a time:

```
claude plugin marketplace add bold-minds/skillz_botz
claude plugin install skillz@skillz
claude plugin marketplace add bold-minds/appz_botz
claude plugin install appz@appz
```

## Tests

Most files in this repository are test fixtures: about 1,000 of its 1,600 files sit under `tests/`, mostly frozen cases, chains and baselines the suites run against.

The nine rebuilt skills have unit tests and model trials. Unit tests run scripts on fake and saved trials: no model, no cost. Model trials (`skills/<skill>/tests/run.sh`) call a pinned model (`claude-sonnet-5-5`), cost money, and are not run in CI; each skill's results are in `skills/<skill>/tests/RESULTS.md`. `build-app`, `build-story`, `design-tech` and `ship-milestone` have neither.

### Run the tests

The tests reach `skillz` as a sibling checkout: clone this repo and `skillz_botz` side by side, as `appz` and `skillz`. From `appz`:

```
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 -m unittest discover -s skills/write-code/tests -p 'test_*.py'   # repeat for each skills/*/tests
```

All suites take about 10 minutes one after another. By suite: `scripts` 2 s, `design-api` 7 s, `write-requirements` 10 s, `plan-tasks` 12 s, `design-app` 18 s, `write-stories` 20 s, `design-system` 23 s, `plan-milestones` 28 s, `staff-review` 1 minute, `address-review` 2 minutes, `write-pr` 3 minutes, `write-code` 5 minutes. `write-code` installs a small web page with npm, so it needs Go, Node 22, `task` and the npm registry, and skips what it cannot find (`golangci-lint` too). CI (`.github/workflows/checks.yml`) runs `claude plugin validate --strict` and every suite, each suite in a job of its own side by side, on each pull request and each push to main.

## License

MIT
