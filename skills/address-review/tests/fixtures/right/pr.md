M1 T2: add a thing and show the counts

## Why
Adding a thing and showing the counts work, which the later tasks build on.

Milestone: M1 — Count things and see them
Closes #12

## What
- Adding a thing counts one more of it.
- Showing lists each thing with its count, most counted first.
- Errors and the usage go to the error stream.
- The usage words live in a data file, not the code.
- The counts are not kept between runs yet.

## How to check
Run `tally add cup` twice, then `tally add tea` and `tally show`: you should see cup 2, then tea 1.
