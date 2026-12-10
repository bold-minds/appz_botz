# README

Read when: writing or changing an app's README.md: the foundation writes it, and every later task keeps it true.

## Contents
- The top
- Sections
- Getting it running
- How it is built and checked

## The top

**R1. Under the title, put one row of badges: the checks workflow's status linked to its runs, and the license linked to LICENSE.**
Source: dig-README.md, "[![License: MIT](https://img.shields.io/github/license/bold-minds/dig)](LICENSE)"
Good:
```markdown
# Tally

[![checks](https://github.com/acme/tally/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/acme/tally/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Tally counts what you tell it to count, on your own computer.
```
Bad:
```markdown
# Tally

Tally counts what you tell it to count, on your own computer.
```

**R2. Follow the badges with one line saying what the app is and what a person gets from it, before any heading.**
Source: each-README.md, "Find, filter, group: the predicate and key-function slice operations Go's standard library skipped."
Good:
```markdown
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Tally counts what you tell it to count, on your own computer.

## Why
```
Bad:
```markdown
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Why
```

## Sections

**R3. Give these sections, in this order: `## Why`, `## What it does`, `## Requirements`, `## Quick start`, `## How it works`, `## Development`, `## Non-goals`, `## License`.**
Source: dig-README.md, "MIT. See [LICENSE](LICENSE)."
Good:
```markdown
## Why
## What it does
## Requirements
## Quick start
## How it works
## Development
## Non-goals
## License

MIT. See [LICENSE](LICENSE).
```
Bad:
```markdown
## Overview
## Getting started
## Architecture
## Testing
```

**R4. Under `## Why`, say the problem a person has without the app, then how the app answers it, in a person's words, never the code's.**
Source: each-README.md, "Go's `slices` package covers sorting, searching and in-place edits, but not"
Good:
```markdown
## Why

Counting by hand on paper loses the count the moment the page goes missing. Tally keeps every count on your computer
and adds one with a single tap.
```
Bad:
```markdown
## Why

Tally is a Go program with a Fiber API and an Astro site, storing its counts in JSON.
```

**R5. Under `## What it does`, say what a person can do at this commit, then each milestone with its state (done, in progress, next), linked to its GitHub milestone when it has one, and link the project board.**
Source: oss-README.md, "What the template provides"
Good:
```markdown
## What it does

You can add a counter and tap it to count.

- Milestone 1, Count things: done ([milestone](https://github.com/acme/tally/milestone/1))
- Milestone 2, Share a count: next ([milestone](https://github.com/acme/tally/milestone/2))

The work is planned on the [project board](https://github.com/orgs/acme/projects/3).
```
Bad:
```markdown
## What it does

Tally counts things, shares counts with friends and syncs them between your devices.
```

## Getting it running

**R6. Under `## Requirements`, name each tool a person installs first, with the version the repo pins.**
Source: dig-README.md, "Requires Go 1.26 or later (see `go.mod`)."
Good:
```markdown
## Requirements

- [Go](https://go.dev) 1.26 or later (see `go.mod`)
- [Node.js](https://nodejs.org) 22
- [Task](https://taskfile.dev) 3
```
Bad:
```markdown
## Requirements

You need Go, Node.js and Task.
```

**R7. Under `## Quick start`, give the commands from cloning the repo to the app running in one code block, then the address to open and what the person sees there.**
Source: dig-README.md, "Output:"
Good:
```markdown
## Quick start

~~~bash
git clone https://github.com/acme/tally.git
cd tally
task setup
task run
~~~

Open http://127.0.0.1:4321 in your browser. The first time, Tally shows one empty counter.
```
Bad:
```markdown
## Quick start

Run `task setup`, then `task run`.
```

## How it is built and checked

**R8. Under `## How it works`, name each program, its address and its job, and say in plain words what calls what.**
Source: oss-README.md, "| File | What it does |"
Good:
```markdown
## How it works

| Program | Address | What it does |
|---|---|---|
| The Tally site (Astro) | http://127.0.0.1:4321 | makes each page your browser asks for |
| The Tally program (Go) | http://127.0.0.1:4380 | keeps your counts and answers the site's calls |

Your browser loads each page from the site, then calls the program for your counts.
```
Bad:
```markdown
## How it works

A Go backend and an Astro frontend.
```

**R9. Under `## Development`, list each Taskfile entry point with what it runs, then where unit, behavior and e2e tests live and what runs each; behavior tests are the stories' scenarios in Gherkin.**
Source: oss-README.md, "Working on the template itself"
Good:
```markdown
## Development

| Command | What it runs |
|---|---|
| `task setup` | installs the Go modules, the site's packages and a browser |
| `task run` | starts both programs |
| `task validate` | every check below, in order, as CI runs it |
| `task lint` | gofmt, golangci-lint, prettier, eslint |

Unit tests sit beside the code (`_test.go`, `*.test.ts`). Behavior tests are each story scenario's Given/When/Then in
Gherkin, in `web/features/`, run by playwright-bdd. E2E tests are in `web/e2e/`, run by Playwright.
```
Bad:
```markdown
## Development

Run `task validate` before opening a pull request.
```

**R10. Under `## Non-goals`, list what the app deliberately does not do, each with its reason.**
Source: oss-README.md, "What it deliberately does not do"
Good:
```markdown
## Non-goals

- **No accounts.** Tally is for one person, on one computer.
- **No sync between devices.** Each computer keeps its own counts.
```
Bad:
```markdown
## Non-goals

- No accounts
- No sync
```
