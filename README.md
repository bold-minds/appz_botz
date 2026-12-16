# appz

Skills that take an app from the owner's words to merged code: its screens, requirements, technical design, plan, stories, tasks and code, each checked by script. "App" means any software people or code use: an app, a service, a library.

It needs [skillz](https://github.com/bold-minds/skillz_botz) 2 installed: its skills are written with skillz's `write-skill`, and they use its `review-page`, `sort-words`, `settle-question`, `make-page` and `words`.

## Try a branch by hand

```
claude --plugin-dir <skillz> --plugin-dir <appz>
```

`<skillz>` is a copy of skillz at `v2.0.0` or later, `<appz>` a copy of this branch. The app's folder sits outside both.

## Start an app

```
bin/start-app <folder> [--program <name>]... [--site <name>]
```

puts the same start into an app's git repo from `standard/`: `task setup`, `task run` and `task validate`, the linters, the tests in Docker Compose, and the GitHub checks that run the same `task validate`. A program is a Go server under `cmd/<name>/`, the site an Astro site in `<name>/`; names are lower case with hyphens, such as `chores-program`. A file already there is kept; run it again with another name to add that program. It installs nothing and calls nothing on the network: `task setup` in the app does that.

The site's packages are pinned in `standard/site/package.json`, and its lock file is shipped, since npm 10, which comes with Node 22, fails at writing it fresh. `@astrojs/vite-plugin-astro`, a package of astro's own, is held at 0.1.4 by `overrides`: 0.1.5 breaks astro 7.4.14's build (the server can't resolve a `client:load` component). Drop the override when astro is bumped. After changing a package, write the lock again in a site that `start-app` made, then put `__SITE__` back in its two `name` fields and copy it to `standard/site/`:

```
npx -y npm@11.21.3 install --package-lock-only
```

## Checks

`task validate` runs the same checks as CI. You need [Task](https://taskfile.dev) and [uv](https://docs.astral.sh/uv/); uv fetches the pinned Python, ruff and coverage. Each step also runs alone:

- `task lint`: ruff with every rule on, preview rules included (`ruff.toml`). The only rules off clash with another rule or with unittest, or cost more than they give, each with its reason beside it.
- `task unit`: the unit tests of the tools, `tools/tests/test_*.py`, then each skill: `tests/check_<output>.json`, the cases of a check that runs on skillz's `skill_check`, or `tests/test_check_<output>.py`, beside the tests of its other scripts. A check script with neither fails.
- `task coverage`: the tools and the skills' scripts covered by their unit tests, lines and branches, at least 80%.

A package a script needs is pinned in the script's own header, and in the Taskfile's one line for tests.

CI also runs `claude plugin validate --strict .`.
