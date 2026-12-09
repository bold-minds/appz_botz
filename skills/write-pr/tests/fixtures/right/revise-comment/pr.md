M1 T2: add a thing and show the counts

tally add counts one more of a thing, and tally show lists each thing with its count, the most counted first.

## What it does
- `tally add cup` makes cup's count one more than before.
- `tally show` lists each thing with its count, the most counted first: with cup counted three times and tea once, it lists cup 3, then tea 1.

## What's new
- **counts** (`counts/counts.go`): keeps each thing's count; `Add` counts one more, `List` gives them most first.
- **commands** (`commands/commands.go`, `cmd/tally/main.go`): `add` and `show` call `counts`; the program opens the counts file in the home folder.
- **Component map** (`components.md`): gains `counts`.

## Tests
2 behavior tests, 3 units.
- `TestAddCountsOneMore` proves 01-1: after cup is added twice, show says cup 2; red, then green.
- `TestShowListsMostFirst` proves 01-2: cup counted three times is listed before tea counted once; red, then green.
- `counts/`: `Add` and `List` on a temporary file; red, then green.
- `commands/`: `add` and `show` through `Run`; red, then green.
- `cmd/tally/`: `run` opens the counts file in the home folder and hands the arguments to `commands.Run`; red, then green.

## Size
{lines} changed lines, estimate about {estimate}, limit 400.
Left out of the count: nothing.

## Checks
`task validate` passed in {took}s; CI runs the same checks on every pull request.

## Not in this PR
- Counts kept between runs (01-3) has its own task: its behavior test is not part of this PR.
