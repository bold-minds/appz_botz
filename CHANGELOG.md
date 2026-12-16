# Changelog

## Unreleased

- appz starts again from an empty plugin, with the same checks as skillz 2: ruff with every rule on, unit tests for every script, and coverage of at least 80%.
- `start-app` puts the same start into every app's repo: its commands, linters, tests in Docker Compose and GitHub checks, with a Go program that answers `/health` and an Astro site with a first page, both green under `task validate` as they come.
