# Changelog

## Unreleased

- Every pull request starts from the same description: Why, the issue it closes, What and How to check. `pull-request open` fills it in.
- appz starts again from an empty plugin, with the same checks as skillz 2: ruff with every rule on, unit tests for every script, and at least 80% coverage.
- `/design-app` draws every screen of an app on a phone and on a computer from what the owner wants, and redraws them from the owner's comments. `make-whiteboard` lays the screens out on the whiteboard the same way every time.
- `/write-requirements` writes the numbered list of requirements an app has to meet, based on the owner's words and the approved screens, and sets aside anything that belongs in the technical design or later.
- `/design-system` designs how an app is built from its requirements and approved screens: its services, their parts and what passes between them, with a drawing for each level and a page.
- `tools/checks.py` contains the code the skills' checks share: reading their inputs, and the rules that work the same way in every skill.
- `/design-api` writes the API of a service that others call over HTTP, as OpenAPI 3.1, with every response and failure and an example for each body, and adds it to the technical design's page.
- `/design-api` also writes the interface of a service that others use some other way, such as by commands, functions, events or files. Each entry only has to give its name, what it does, what it takes and what it returns, and `/design-system` marks the arrow that reaches it with `calls`, in whatever words fit.
- `/plan-milestones` splits an app into milestones in order, based on its requirements and technical design. Each milestone leaves an app that installs, starts and does more than before, and the page colours the design's drawings by milestone.
- `/write-stories` writes the stories for one milestone, based on its requirements, screens, APIs and plan. They are Given, When, Then scenarios with plain names that become the milestone's tests, and they cover every requirement in the milestone and each failure a person can cause.
- `tools/checks.py` now follows an API's `$ref`s for design-api and write-stories, and reads the technical design's folder for plan-milestones and write-stories.
- `/design-app` follows every button, link and promise to a drawn screen or email, keeps each want on both the phone and the computer, and draws every screen from one set of sample data. Its check flags swipe, tap or pinch on a computer screen, and a he, she or her on any screen.
- `/plan-tasks` cuts one milestone into tasks, each a pull request small enough to review, with every scenario in exactly one task. Milestone 0's only task is the foundation, and every other milestone ends with the journeys and chaos tests that finish it. The page shows a card for each task with its scenarios.
- `tools/checks.py` now has more of the code that two checks used to copy: the rule for plain names and the reading of the plan, which write-stories and plan-tasks share, and the design's names and which work is merged, which plan-milestones and plan-tasks share.
- `/write-code` builds one task of a milestone, test first, on its own branch, or makes the fixes a review, red checks or a conflict ask for. Its check runs the starter's `task validate` on the last commit, and runs the new tests on the code before them, to see each one fail first. In the foundation, the starter's files count only for the lines it changes in them.
- `/write-pr` writes the title and description of the pull request for a built task or a finished milestone: why, what it does in short plain lines, and how to check it. Its check turns down a title or issue that isn't the task's, links, home-folder paths, emails and the names of the people who made commits.
- `/design-app` also makes a features page and a flows page every round, from a map of everything the app does and how people go through it. It looks for each feature on the screens every round, so one a redraw dropped is drawn again before the round is done, and its check holds the map to the board and the owner's words.
- `/design-app` draws each part that shows on more than one screen once, lists it in board.json with the screen every other screen copies it from, and makes any change to it on every screen that has it. In a round that drew or changed screens, a fresh subagent looks at all the screens together before the round is done.
- `bot` works on GitHub as the bot, a GitHub App, so the owner can approve what it opens: it checks the bot can work on a repo, makes a clone's commits the bot's, and pushes a branch as the bot. The README says how to make the App.
- `task validate` runs the unit tests once, under coverage.
- `pull-request open`, `status` and `ask` open a pull request as the bot from the repo's template, wait for its checks, and ask the owner to review it.
- `pull-request read` keeps the owner's comments and approval word for word, and `reply` answers each comment where it was made and opens an issue for each one for later, never twice.
- `/staff-review` reads one built task's change with fresh eyes and lists what a staff engineer would find weird or wrong, each with why it matters and where it is. Its check makes sure each place is in the repo at the commit reviewed, and the findings stay in the task's folder, off the pull request.
