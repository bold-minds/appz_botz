# Fixes

## Commits

- Add one more commit for each round of fixes, whose message says in plain words what was fixed, and never change a commit that's already made.

## From a review

- Fix each `fix` item of `review.json` that isn't in `fixes` yet, the way its `change` says, and nothing more.
- Start a fix that changes what the app does with a test, which is a unit test, or the behavior test when the scenario's own steps show it. Run it and see it fail on the code as pushed, then write the code. Ask yourself whether the fix changes what the app does, and if it does, which test, written first, fails on the pushed commit and passes now.
- Keep every test green in a fix that changes no behavior, such as a rename, a refactor or a test's own form.
- Leave an item that a `change` task in `tasks.json` is `for` to that task. Only add it to `fixes`, with a `did` that says it gets a change task of its own.
- Fill in `fixes` as the report's form says: `for` is the item's `id` in `review.json`, and `did` is one plain line saying what was done, which is posted as the reply to that comment. For example, for `F1`: "The list is read once a page, not once a person."

## From red checks

- Find the cause in the `log` of `checks.json`, make it fail here, and fix it.
- Suspect a missing pin, a race or a path first when a check passes here and fails on GitHub.
- Make a new commit that comes after the commit the checks were about.

## From a conflict

- Merge `origin/<base>` into the branch when `checks.json` says `conflict`, keep what both sides meant, and run everything.
- Set the report's `base` to the commit that was merged in.

## Picking up

- Use the branch and the worktree that are already there. If the worktree is gone, run `git -C <repo> worktree add <the same path> task/m<N>-t<n>`.
