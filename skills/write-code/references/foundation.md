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
- Leave out the starter's CHANGELOG and LICENSE, because they are the starter's own.
- Start the app's changelog with its own first entry, and give the repo a license when it's made public.
