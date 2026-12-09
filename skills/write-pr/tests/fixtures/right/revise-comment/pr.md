M1 T2: add a thing and show the counts

## Why
Milestone 1: count things and see them. This task makes adding a thing and showing the counts work.

- [x] T1: The tally program installs, starts by its name and answers show.
- [x] T2: Adding a thing counts it, and showing lists the counts most first.
- [ ] T3: Counts are kept between runs.
- [ ] T4: One end-to-end check of adding and showing.

## What
- Adding a thing counts one more of it.
- Showing lists each thing with its count, most counted first.
- Three cups and one tea show cup 3, then tea 1.
- The counts are not kept between runs yet.

## How to check
Run `tally add cup` twice, then `tally add tea` and `tally show`: you should see cup 2, then tea 1.
