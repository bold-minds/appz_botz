# Pantry

[![checks](https://github.com/acme/pantry/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/acme/pantry/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Pantry keeps track of what is in your kitchen, on your own computer, so you know what to buy before you go shopping.

## Why

In the shop you can't remember whether there is rice at home. A paper list is never with you, and a shared note app
wants an account. Pantry keeps the list on your computer and opens in your browser.

## What it does

You can add what you have, change how much is left, and see the list sorted by shelf.

- Milestone 1, Keep a list: done ([milestone](https://github.com/acme/pantry/milestone/1))
- Milestone 2, Plan the shopping: next ([milestone](https://github.com/acme/pantry/milestone/2))

The work is planned on the [project board](https://github.com/orgs/acme/projects/1).

## Requirements

- [Go](https://go.dev) 1.25 or later (see `go.mod`)
- [Node.js](https://nodejs.org) 22
- [Task](https://taskfile.dev) 3

## Quick start

```bash
git clone https://github.com/acme/pantry.git
cd pantry
task setup
task run
```

Open http://127.0.0.1:4421 in your browser. The first time, Pantry shows an empty list with an Add button.

## How it works

| Program | Address | What it does |
|---|---|---|
| The Pantry program (Go) | http://127.0.0.1:4480 | keeps the list in `pantry.json` beside it and answers the site's calls |
| The Pantry site (Astro) | http://127.0.0.1:4421 | makes each page your browser asks for |

Your browser loads each page from the site, then calls the program for the list.

## Development

| Command | What it runs |
|---|---|
| `task setup` | installs the Go modules, the site's packages and a browser for the tests |
| `task run` | starts both programs |
| `task validate` | every check below, in order, as CI runs it |
| `task lint` | gofmt, golangci-lint, prettier and eslint |
| `task build` | builds the program and the site |
| `task unit` | the unit tests: go test and Vitest |
| `task behavior` | the behavior tests |
| `task e2e` | the end-to-end tests |
| `task coverage` | unit-test coverage, at least 80% |

Unit tests sit beside the code: `_test.go` files for the program, `*.test.ts` files for the site. Behavior tests are
the stories' scenarios in Gherkin, in `web/features/`, run by playwright-bdd. End-to-end tests are in `web/e2e/`, run
by Playwright.

## Non-goals

- **No phone app.** The site already fits a phone's screen.
- **No accounts or sync.** The list stays on your computer.

## License

MIT. See [LICENSE](LICENSE).
