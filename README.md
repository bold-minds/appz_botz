# appz

Skills that take an app from the owner's words all the way to merged code: the screens, the requirements, the technical design, the plan, the stories, the tasks and the code. A script checks the output of each one. "App" here means any software that people or other code use, whether that's an app, a service or a library.

appz needs [skillz](https://github.com/bold-minds/skillz_botz) 2 installed. Its skills are written with skillz's `write-skill`, and they use skillz's `review-page`, `sort-words`, `settle-question`, `make-page` and `words`.

## Try a branch by hand

```
claude --plugin-dir <skillz> --plugin-dir <appz>
```

`<skillz>` is a copy of skillz at `v2.0.0` or later, and `<appz>` is a copy of this branch. Keep the app's own folder outside both.

## design-app

`/appz:design-app words=words.json wants=wants.json notes= needs= out=design` draws every screen of the app so it looks finished, on a phone and on a computer. It works from what the owner wants (`wants.json`, which skillz's `sort-words` writes), and redraws from their comments until they approve. It writes `design/board.json`, the screens in `design/screens/`, and `design/whiteboard.json` by running `make-whiteboard`; skillz's `review-page` then shows that file as a whiteboard. Every round it also checks `design/map.json`, which lists everything the app does and the flows people go through, and rewrites it only when something in it changed. Then it makes two pages from the map with skillz's `make-page`: `design/features.html`, every feature with the pages it's on, and `design/flows.html`, each flow step by step with a small picture of each page. A feature on no page is drawn before the round is done, unless the owner put it off for later. It doesn't draw anything nobody asked for, and it leaves how and where the app runs to the technical design.

`make-whiteboard <design folder> <words.json>` lays the screens out on the whiteboard the same way every time. There's a section for each group of screens and a row for each screen: its name, what it shows and the owner's words come first, then the phone, then the computer. At the top, "Your calls" lists each answer and each comment that decides something about the design: what was decided, then the owner's words in quotes. A note left on the questions form without agreeing or disagreeing isn't listed, because its question is still open. While the design has open questions, the board's last line links to the questions page, from the second time the board is shown, once that page has an address. Each screen keeps the same element from one version to the next, so a changed screen is updated in place, and a screen removed from the board is deleted from the whiteboard.

## write-requirements

`/appz:write-requirements words=words.json wants=wants.json design=design notes= needs= out=requirements` writes `requirements/requirements.json` once the screens are approved. It's the numbered list of requirements the app has to meet. Each requirement is either something the owner said, something an approved screen needs in order to work, or a proposal the owner accepted, and it comes with the owner's exact words or the screens it's based on. Anything the owner wants that isn't a requirement is set aside, either for the technical design or for later. On the questions form, it only asks about things nobody mentioned that people would be surprised not to have.

## design-system

`/appz:design-system words=words.json wants=wants.json design=design requirements=requirements/requirements.json notes= needs= repo=<the app's repo> out=system` designs how the app is built, once its requirements are ready. That covers its services, the parts inside each service, what passes between them, and what the other side sees when a call fails. Every requirement is given a home in one of the parts. It writes `system/system.json`, a hand-drawn SVG for each level, and the page `system/system.html`, made with skillz's `make-page`. It only asks about decisions that are hard to undo and that nothing already settles. Every app uses the same stack (Go with Fiber, TypeScript with Astro and Svelte, and Tailwind) unless the owner's words say otherwise. The skill doesn't show the page itself; it replies, and the workflow shows the page.

## design-api

`/appz:design-api words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system/system.json service=chores-program notes= needs= out=system` writes the interface of one service that something else calls. A service called over HTTP gets its API as OpenAPI 3.1 in `system/api-<service>.json`. The API covers every call the service accepts, what each returns, each failure along with what the person sees, and an example for every call. A service used some other way, such as by commands, functions, events or files, gets `system/interface-<service>.json` instead. It lists each of those with its name, what it does, what it takes and what it returns, and adds the part that handles it, the requirements it serves, its failures and an example only where they help. Both are based on the technical design, the requirements and the screens. It rebuilds the technical design's page with every interface on it, but it never changes the design itself. You run it on its own, once for each service that a numbered arrow in the technical design points to, over HTTP or marked with `calls`.

## plan-milestones

`/appz:plan-milestones words=words.json wants=wants.json requirements=requirements/requirements.json system=system notes= needs= out=plan` splits the app into milestones in order, once its technical design is approved. Each milestone leaves an app that installs, starts and does more than it did before. It writes `plan/milestones.json`, which lists each milestone's requirements, what people can do in it, and the boxes, parts and arrows of the technical design it adds. When the technical design lists things the repo needs before any feature can be built (its `start`), milestone 0 covers them. It also makes the page `plan/milestones.html` with skillz's `make-page`, showing the technical design's drawings coloured by milestone and a card for each milestone. The skill picks the order and where to split on its own and doesn't ask about them; the owner talks the plan through in the session until they approve it. Their approval carries over to a revision that only takes the technical design's new names or applies answers they already gave on it, and `check_milestones.py --approved` is how later skills find out whether it stands.

## write-stories

`/appz:write-stories words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 earlier= notes= needs= out=m1` writes the stories for one milestone, once its plan is approved. The stories describe what people do in the milestone as Given, When, Then scenarios with plain names, and those scenarios become its tests. It writes `m1/stories.json`. Every requirement in the milestone gets a scenario, and so does what people obviously hit: doing something twice, doing it with nothing to act on, and each failure a person can cause on an endpoint the milestone builds. A part of the app breaking, such as a service being down, is left to a later task. Any other behaviour that nothing covers goes to the owner as a proposal first. A number in a scenario comes only from a requirement, a screen, an API or the owner's words. It only asks about a gap that changes what people get, and takes a default for wording and anything else that's easy to change later. It doesn't make a page, because the owner reads the scenarios along with the milestone's tasks.

## plan-tasks

`/appz:plan-tasks words=words.json wants=wants.json requirements=requirements/requirements.json system=system milestones=plan/milestones.json milestone=M1 stories=m1/stories.json notes= needs= out=m1` cuts one milestone into tasks, once its stories are ready. Each task is one pull request of about 300 source lines and never more than 400, unless the owner's own words allow a bigger one, and every scenario is built in exactly one task. Milestone 0 has no stories, so it has one task, the foundation, which sets the app up from the starter. Every other milestone ends with a journeys task: journeys that walk its scenarios in the order a person does them, and a chaos test for each failure that a requirement or a proposal the owner accepted mentions, in the milestone that adds the failure's last arrow. A failure nobody asked for gets no chaos test. The tasks never use a word the owner ruled out. It writes `m1/tasks.json`, and makes the page `m1/tasks.html` with skillz's `make-page`, with a card for each task that shows its scenarios as Given, When, Then. A merged task is never reopened; anything in it that has to be different becomes a change task. The skill never asks about the order of the tasks, their size or their tests, and only asks the owner about a choice that's hard to undo or content only they can give.

## write-code

`/appz:write-code words=words.json stories=m1/stories.json tasks=m1/tasks.json task=T3 design=design system=system repo=../chores-repo base=milestone/m1 notes= fix= out=m1/t3` builds one task, test first, once the milestone's tasks are approved and every task it waits on is merged. It works in a worktree next to the app's clone, on the branch `task/m1-t3`, and the task is one commit whose message is the task's name. It copies each scenario word for word into a `.feature` file and sees it fail, then writes the code a bit at a time, each bit's unit test seen failing before the code. The foundation copies bold-minds/starter at the tag set in the technical design and fits it to the app. It writes `m1/t3/report.json`, with the branch's commits, any library the design doesn't list, and any test that passed before its code, with why. With `fix=`, it makes the fixes a review, red checks or a conflict ask for, each round as one more commit. Its check runs the starter's `task validate` on a clean copy of the last commit, runs the new tests without the new code to see them fail, and keeps the results for each commit in `m1/t3/.runs/`. The skill only asks which library to use when several would do, or whether to write code a library could do. A task that's too big, or a design that lacks something, comes back as a `Missing:` line.

## write-pr

`/appz:write-pr milestones=plan/milestones.json milestone=M1 stories=m1/stories.json tasks=m1/tasks.json task=T3 report=m1/t3/report.json issue=12 repo=../chores-repo out=m1/t3` writes the title and description of the pull request for one built task. With `task=`, `report=` and `issue=` left empty, it writes them for a milestone whose tasks are all merged. It writes `m1/t3/pr.json`, or `m1/pr.json` for a milestone, which contains the name as the title, why in one sentence, up to eight short lines of what it does, how to check it, and the issue it closes. A task's description comes from its diff, its scenarios and its report, and a milestone's comes from what people can do after it. It's written for someone who isn't an engineer, in short plain lines. Its check looks only at what would mislead a reviewer: a title or issue that isn't the task's, links, home-folder paths, emails, the names of the people who made commits, and any mention of Claude or a skill. The skill never asks, and it doesn't push or open the pull request, because a later step does that. When the fixes changed nothing people see, it replies `Nothing to change:` with a `Took:` line. An input that isn't ready comes back as a `Missing:` line, and nothing is written.

The skills' checks share `tools/checks.py`, which reads the files a check is given and applies the rules that work the same way in every skill. Each check loads it by its path in the plugin.

## bot

`bot` works on GitHub as the bot, a GitHub App you make once, rather than as you. GitHub doesn't let anyone approve their own pull request, so the bot pushes and opens what you approve. It needs [uv](https://docs.astral.sh/uv/) and the [GitHub CLI](https://cli.github.com), `gh`, signed in as you. It exits 0 when it's done, 1 when it can't, with one line saying why, and 2 when it's used wrongly. When `gh`, git or GitHub fails, it passes on what they said and tries nothing again, because running the same command again is safe. A `<clone>` is a local copy of a repo whose `origin` is on GitHub.

| Command | What it does |
|---|---|
| `bot check <owner>/<name>` | Makes sure the bot can work on that repo, and prints `Bot: <slug>[bot] can work on <owner>/<name>`. If it can't, it says why and which page fixes it: there's no config, the App isn't installed on the repo, or a permission is missing |
| `bot identity <clone>` | Sets the clone's own git name and email to the bot's, so commits made in it, and in its worktrees, are the bot's. Run it once for each clone |
| `bot push <clone> <branch>` | Pushes the branch to `origin` as the bot. A branch that's already there is fine. It never forces: if the branch can't go forward, git refuses and the command exits 1 |

The bot's token only ever goes into the environment of the one call that needs it. When git asks for a password, `gh` hands it over, so it's never on a command line, in a file or in a saved address, and nothing prints it.

### Making the bot

You do this once, and the same bot works on every repo you install it on.

1. On GitHub, open **Settings**, then **Developer settings**, then **GitHub Apps**, and click **New GitHub App**. To make it for an organization, start from the organization's settings instead.
2. Give it a name, such as `yourname-bot`. GitHub turns the name into the App's slug, which you'll see in its address, `https://github.com/apps/<slug>`.
3. For **Homepage URL**, any address will do, such as your repo's.
4. Under **Webhook**, clear **Active**. The bot doesn't listen for events.
5. Under **Repository permissions**, set **Contents**, **Issues**, **Pull requests** and **Workflows** to **Read and write**. Leave the rest as they are. Without **Workflows**, the bot can't push a branch that changes your app's GitHub checks.
6. Under **Where can this GitHub App be installed?**, pick **Only on this account**, and click **Create GitHub App**.
7. On the App's page, note its **App ID** and **Client ID**. Further down, under **Private keys**, click **Generate a private key**. Your browser downloads a `.pem` file.
8. Move the key to `~/.config/appz/`, and let only you read it: `chmod 600 ~/.config/appz/<the key>.pem`.
9. Make `~/.config/appz/app.json`, with your App's values: `{"id": 123456, "slug": "yourname-bot", "client_id": "Iv23li...", "key": "<the key>.pem"}`. The key's path can be relative to that folder. To keep the config somewhere else, set `APPZ_APP` to its path.
10. On the App's page, click **Install App**, pick your account, choose **Only select repositories**, and select the repos the bot works on. You can add more later in the same place.
11. Run `bot check <owner>/<name>` for one of them. It prints `Bot: <slug>[bot] can work on <owner>/<name>`, or tells you what's missing and where to fix it.

If you change the App's permissions later, GitHub asks you to accept them on the installation's page before they take effect. `bot check` gives that page's address.

## pull-request

`pull-request` does the GitHub side of a pull request as the bot. Each command exits 0 when it's done, 1 when it can't, with one line saying why, 2 when it's used wrongly, and 3 when it's not time yet, so you ask again later. When `gh` or GitHub fails, the command exits 1 with what they said, and tries nothing again: running it again is safe, and it finds what was already made. `pull.json` is the pull request as the other commands know it: its number, address, repo, branch, base, and the commit at the head of the branch on GitHub.

- `pull-request open <clone> <branch> <base> <pr.json> <pull.json> [--review <review.json>] [--issues <issues.json>]` opens the branch's pull request as the bot, with you as its assignee, or updates the one that's open. The description is the repo's `.github/pull_request_template.md` filled in from write-pr's `pr.json`, so the layout lives only in the template. A `--review` file that's there adds a last line saying what the fresh review found and how much of it was fixed. The pull request gets the milestone and labels of the issue it closes, or the milestone in `--issues` when it closes none. It writes `pull.json` and prints `Pull request: <url>`. The branch has to be on GitHub first.
- `pull-request status <pull.json> <checks.json> [--settled]` writes `checks.json`: the commit, whether the checks are `green`, `red`, `waiting` or in `conflict`, and the end of each failed check's log. It exits 0 when they're green, 1 when they're red or in conflict, and 3 while they're running. Right after a push, GitHub may not have started any check yet, or may still be working out whether there's a conflict; both count as waiting. With `--settled`, it waits up to an hour for the checks to finish and exits 0 whatever they say, or 3 if they're still running when the hour is up. If no check has started by then, the state is `red`.
- `pull-request ask <pull.json>` asks you to review the pull request, unless you've been asked already or have reviewed that commit.
- `pull-request read <pull.json> <words.json> --step <step> [--sorted <review.json>]` keeps your comments on the pull request word for word with skillz's `words`, and counts other people's without keeping them. Your approval stands only when GitHub's review decision is `APPROVED` or empty, your last review that approves or asks for changes is an approval of the commit in `pull.json`, everything you said for that step is in `--sorted`, and it came after the bot's answer to the last question that was yours to decide. GitHub leaves the decision empty when no rule on the branch asks for a review, and then your own review decides. A decision that a review is still needed, or that changes are asked for, never stands. Nothing takes back an approval when the branch moves, which is why it has to be of the commit in `pull.json`. A question that was yours to decide asked in chat is answered in chat, so there's no time on GitHub to compare with, and that last rule only applies to questions asked on GitHub. Then the approval is kept with `words approve`. If you merged the pull request yourself, that counts as your approval, and `pull.json` gets the commit it became. It exits 0 when there's something to act on and 3 when there isn't yet.
- `pull-request reply <pull.json> <words.json> <review.json> <made>...` answers each of your comments in `review.json` where you wrote it, as the bot: a comment on a line in its thread, and anything else in the conversation, quoted. A fix is answered with what was done and its commit, from a task's `report.json`, or with the task of its own in `tasks.json`. Something for later gets an issue first, with the pull request's milestone and labels. What you said in chat never goes on GitHub: the command prints its answer for the session to say. The fresh review's findings are never posted.

Every answer and every issue carries a hidden mark, so if a command is cut off partway, running it again doesn't post anything twice. GitHub's list of issues can take a few seconds to show one just opened, so `reply` writes each issue to `tracked.json`, next to `pull.json`, as soon as it's opened, and looks there before it looks for the mark among the bot's issues. A pull request closed without being merged makes every command stop with `Closed on GitHub: <url>`, since you may have closed it on purpose. If the branch moved since `pull.json` was written, `ask` says so, and `open` writes `pull.json` again.

`reply` doesn't put issues on the project board. The bot can't reach a board that belongs to a person, so the board's own Auto-add workflow brings in the repo's new issues instead.

## Checks

`task validate` runs the same checks as CI: `task lint`, then `task coverage`, which runs the unit tests once and measures them as they run. You need [Task](https://taskfile.dev) and [uv](https://docs.astral.sh/uv/); uv fetches the pinned versions of Python, ruff and coverage. You can also run each step on its own:

- `task lint`: ruff with every rule on, preview rules included (`ruff.toml`). The only rules turned off are ones that clash with another rule or with unittest, or that cost more than they're worth, and each has its reason written beside it.
- `task unit`: the unit tests for the tools in `tools/tests/test_*.py`, then each skill's tests. In the tests of the commands that work on GitHub, each call to `gh`, git or GitHub gets the answer its case recorded, in the JSON they really give, so nothing runs and nothing reaches the network. A check that runs on skillz's `skill_check` has its cases in `tests/check_<output>.json`; otherwise it has `tests/test_check_<output>.py`, next to the tests for the skill's other scripts. A check script with neither fails.
- `task coverage`: the same tests as `task unit`, measuring line and branch coverage of the tools and the skills' scripts, which has to be at least 80%.

When a script needs a package, the version is pinned in the script's own header, and again in the Taskfile's single line of test packages.

CI also runs `claude plugin validate --strict .`.
