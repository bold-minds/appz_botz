# Foundation

## The starter

- Copy bold-minds/starter at the tag in `start`'s `starter` field with `git archive <tag>`, and never retype its files. Then fit it to the app.
- Copy from that tag alone, and never take a file from another tag, because two versions of the starter don't fit together. When the tag lacks something the foundation needs, such as `.github/workflows/close-issues.yml` or the test results that `task validate` writes in `.checks/`, copy nothing and reply `Missing: system: a starter tag that has <what the foundation needs>; <the tag> doesn't`, so that design-system picks a newer tag.
- Rename the program in `cmd/server/` and the site in `site/` to the names in `start`'s `programs` and `site`, everywhere the starter uses them, including `compose.yaml` and the addresses in `tests/programs.ts`.
- Add only what `start`'s `lacks` lists when the repo already has code.
- Set the app's colours and type from the design's screens in the one place the starter keeps them, the `@theme` block of `site/src/styles/global.css`. Do this in every foundation, whether or not the task's `builds` mentions it.
- Build nothing else but what the task's `builds` says, such as the app's name and a first page that opens.

## The test

- Count the foundation's test as red when its command exits non-zero for any reason, including a program that doesn't build or come up, because the foundation has no app on its base. Its red line is any line of that output.

## Files of the starter

- Rewrite the starter's README so it says what this app is, because it describes the starter.
- Leave out the starter's CHANGELOG, because it's the starter's own, and start the app's changelog with its own first entry.
- Keep the starter's LICENSE, which is the MIT license held by Bold Minds, and change its year to the year it's added. If the repo already has a license, keep that one instead.
- Keep the starter's `.github/workflows/close-issues.yml` as it is. A task's pull request says `Closes #<n>` for its issue, and GitHub closes such an issue on its own only when the pull request merges into the default branch. A task's pull request merges into its milestone's branch instead, so this workflow closes the issue then.
