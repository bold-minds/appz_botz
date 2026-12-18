# Changelog

## Unreleased

- appz starts again from an empty plugin, with the same checks as skillz 2: ruff with every rule on, unit tests for every script, and coverage of at least 80%.
- `/design-app` draws every screen of an app on a phone and on a computer from what the owner wants, and redraws from their comments. `make-whiteboard` lays them out on the whiteboard the same way every time.
- `/write-requirements` writes the numbered list an app is held to, from the owner's words and the approved screens, and sets aside what is for the technical design or for later.
- `/design-system` designs how an app is built, its services, their parts and what crosses between them, with a drawing for each level and a page, from its requirements and approved screens.
- `tools/checks.py` holds what the skills' checks share: reading their inputs, and the rules every skill holds the same way.
- `/design-api` writes the API of a service others call over HTTP, as OpenAPI 3.1, with every answer and failure and an example for each body, and puts it on the technical design's page.
- `/plan-milestones` cuts an app into milestones in order, each leaving an app that installs, starts and does more than before, from its requirements and technical design, with a page that colours the design's drawings by milestone.
- `/write-stories` writes one milestone's stories, Given, When, Then scenarios with plain names that become its tests, showing every requirement of the milestone and each failure a person can cause, from its requirements, screens, APIs and plan.
- `tools/checks.py` follows an API's `$ref`s for design-api and write-stories, and reads the technical design's folder for plan-milestones and write-stories.
