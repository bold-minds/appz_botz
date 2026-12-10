# Pantry: notes

Pantry keeps the list of what is in your kitchen on your own computer, and opens in your browser.

The trouble it fixes: in the shop you can't remember whether there is rice at home. A paper list is never with you, and a shared note app wants an account.

Milestones:
- Milestone 1, Keep a list: built. You can add what you have, change how much is left, and see the list by shelf. https://github.com/acme/pantry/milestone/1
- Milestone 2, Plan the shopping: the next one. https://github.com/acme/pantry/milestone/2
- The project board: https://github.com/orgs/acme/projects/1

Programs:
- the Pantry program (Go, cmd/pantry), at 127.0.0.1:4480: keeps the list in pantry.json beside it and answers the site's calls
- the Pantry site (Astro, web/), at 127.0.0.1:4421: makes each page; the browser loads pages from it and calls the program for the list
- the first time, the site shows an empty list with an Add button

Tests: unit tests beside the code (Go `_test.go`, the site's `*.test.ts`, Vitest); behavior tests are the stories' scenarios in Gherkin in web/features/, run by playwright-bdd; e2e tests in web/e2e/, Playwright.

Left out on purpose: a phone app (the site already fits a phone's screen); accounts and sync (the list stays on your computer).
