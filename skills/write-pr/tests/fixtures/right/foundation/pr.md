M1 T1: foundation

## Why
The tally program installs and starts, which every later task builds on.

Milestone: M1 — Count things and see them
Closes #11

## What
- The tally program installs and starts by its name.
- Show runs and finishes without error.
- One test runs the installed program, as people do.
- Every check runs on a laptop and on each pull request.
- No features yet: nothing is counted.

## How to check
Run `task validate`, then `tally show`: the checks pass and the program finishes without error.
