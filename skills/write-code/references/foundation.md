# Foundation

## The starter

- Copy bold-minds/starter at the tag in `start`'s `starter` field with `git archive <tag>`, and never retype its files. Then fit it to the app.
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

## Closing issues

- Add `.github/workflows/close-issues.yml`, exactly as below. When a task has an issue on GitHub, its pull request's description says `Closes #<n>`. GitHub closes such an issue on its own only when the pull request merges into the default branch, but a task's pull request merges into its milestone's branch, so this workflow closes them then. The project board then moves each card to Done.

  ```yaml
  # GitHub closes the issues a pull request's description names (`Closes #N`) only when it merges into the default
  # branch. A task's pull request merges into its milestone's branch, so this closes them when it does, and the project
  # board then moves each card to Done.
  name: close-issues

  "on":
    pull_request:
      types: [closed]

  permissions:
    issues: write

  jobs:
    close:
      if: github.event.pull_request.merged && github.event.pull_request.base.ref != github.event.repository.default_branch
      runs-on: ubuntu-24.04
      timeout-minutes: 5
      steps:
        - name: Close the issues the description closes
          env:
            GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
            GH_REPO: ${{ github.repository }}
            BODY: ${{ github.event.pull_request.body }}
            PR: ${{ github.event.pull_request.number }}
            BASE: ${{ github.event.pull_request.base.ref }}
          run: |
            nums="$(printf '%s\n' "$BODY" | grep -ioE '\b(close[sd]?|fix(e[sd])?|resolve[sd]?) #[0-9]+' | grep -oE '[0-9]+' | sort -un || true)"
            for n in $nums; do
              gh issue close "$n" --reason completed --comment "Closed by #$PR, merged into $BASE."
            done
  ```
