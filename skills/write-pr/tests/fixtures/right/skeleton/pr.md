M1 T1: skeleton

## Why
Milestone 1: count things and see them. This first task sets up the program every later task builds on.

- [x] T1: The tally program installs, starts by its name and answers show.
- [ ] T2: Adding a thing counts it, and showing lists the counts most first.
- [ ] T3: Counts are kept between runs.
- [ ] T4: One end-to-end check of adding and showing.

## What
- The tally program installs and starts by its name.
- Show runs and finishes without error.
- One test runs the installed program, as people do.
- Every check runs on a laptop and on each pull request.
- No features yet: nothing is counted.

## How to check
Run `task validate`, then `tally show`: the checks pass and the program finishes without error.
