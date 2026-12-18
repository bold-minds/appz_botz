# appz

Skills that take an app from the owner's words to merged code: its screens, requirements, technical design, plan, stories, tasks and code, each checked by script. "App" means any software people or code use: an app, a service, a library.

It needs [skillz](https://github.com/bold-minds/skillz_botz) 2 installed: its skills are written with skillz's `write-skill`, and they use its `review-page`, `sort-words`, `settle-question`, `make-page` and `words`.

## Try a branch by hand

```
claude --plugin-dir <skillz> --plugin-dir <appz>
```

`<skillz>` is a copy of skillz at `v2.0.0` or later, `<appz>` a copy of this branch. The app's folder sits outside both.

## design-app

`/appz:design-app words=words.json wants=wants.json notes= needs= out=design` draws every screen of an app, finished-looking, on a phone and on a computer, from what the owner wants (`wants.json`, from skillz's `sort-words`), and redraws from their comments until they approve. It writes `design/board.json`, the screens in `design/screens/`, and, by running `make-whiteboard`, `design/whiteboard.json`, which skillz's `review-page` puts up as a whiteboard. It draws nothing nobody asked for, and leaves how and where the app runs to the technical design.

`make-whiteboard <design folder> <words.json>` lays the screens out on the whiteboard, the same way every time: a section for each group of screens, a row for each screen with its name, what it shows and the owner's words beside it, then the phone and the computer, and the owner's answers on the design as "Your calls". A screen keeps its element from one version to the next, so a changed screen is updated where it is, and a screen taken off the board is deleted from the whiteboard.
## write-requirements

`/appz:write-requirements words=words.json wants=wants.json design=design notes= needs= out=requirements` writes `requirements/requirements.json`, the numbered list the app is held to, once its screens are approved. A requirement is what the owner said, what an approved screen needs to work, or a proposal they accepted, each with their exact words or its screens. A want that is no requirement is set aside: for the technical design, or for later. It asks only what nobody said and people would be surprised not to have, on the form of questions.

## design-system

`/appz:design-system words=words.json wants=wants.json design=design requirements=requirements/requirements.json notes= needs= repo=<the app's repo> out=system` designs how the app is built, once its requirements are ready: its services, the parts inside each, what passes between them and what the other side sees when that fails, each requirement given a home in one part. It writes `system/system.json`, a hand-drawn SVG for each level, and the page, `system/system.html`, made with skillz's `make-page`, and asks only what is hard to undo and nothing settles. Every app has the same stack, Go with Fiber, TypeScript with Astro and Svelte, Tailwind, unless the owner's words say otherwise. It replies; the workflow shows the page.

## design-api

`/appz:design-api words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system/system.json service=chores-program notes= needs= out=system` writes the API of one service that others call over HTTP, as OpenAPI 3.1 in `system/api-<service>.json`: what can be asked of it, each answer and each failure with what the person sees, every body with an example, from the technical design, the requirements and the screens. It makes the technical design's page again with every API on it, and never changes the design itself. It is run on its own, once for each service a numbered HTTP arrow ends at.

## plan-milestones

`/appz:plan-milestones words=words.json wants=wants.json requirements=requirements/requirements.json system=system notes= needs= out=plan` cuts the app into milestones in order, once its technical design is approved, each leaving an app that installs, starts and does more than before. It writes `plan/milestones.json`: each milestone's requirements, what people do in it, and the boxes, parts and arrows of the technical design it adds, with milestone 0 for the start when the design has one. It makes the page, `plan/milestones.html`, with skillz's `make-page`: the technical design's drawings coloured by milestone, and a card for each. The order and where to cut are picked, never asked; the owner talks the plan through in the session until they approve it.

## write-stories

`/appz:write-stories words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 earlier= notes= needs= out=m1` writes one milestone's stories, once its plan is approved: what people do in it, as Given, When, Then scenarios with plain names that become its tests. It writes `m1/stories.json`. Every requirement of the milestone is shown by a scenario, and so is each failure a person can cause on an endpoint the milestone builds. A part breaking, such as a service that is down, is left to a later task. It asks only about a gap that changes what people get, and takes a default for anything easy to change later. It makes no page: the owner reads the scenarios with the milestone's tasks.

The checks share `tools/checks.py`: reading the files they are given, and the rules every skill holds the same way. Each loads it by its path in the plugin.

## Checks

`task validate` runs the same checks as CI. You need [Task](https://taskfile.dev) and [uv](https://docs.astral.sh/uv/); uv fetches the pinned Python, ruff and coverage. Each step also runs alone:

- `task lint`: ruff with every rule on, preview rules included (`ruff.toml`). The only rules off clash with another rule or with unittest, or cost more than they give, each with its reason beside it.
- `task unit`: the unit tests of the tools, `tools/tests/test_*.py`, then each skill: `tests/check_<output>.json`, the cases of a check that runs on skillz's `skill_check`, or `tests/test_check_<output>.py`, beside the tests of its other scripts. A check script with neither fails.
- `task coverage`: the tools and the skills' scripts covered by their unit tests, lines and branches, at least 80%.

A package a script needs is pinned in the script's own header, and in the Taskfile's one line for tests.

CI also runs `claude plugin validate --strict .`.
