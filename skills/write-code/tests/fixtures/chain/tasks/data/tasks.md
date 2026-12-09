# Tasks: Tally, Milestone 1: Count things and see them

## Tasks

### T1: skeleton
Builds: the tally command installs with go install and starts by its name; the behavior tests run the installed command; one behavior test passes, tally show running
Behavior tests:
- `TestTallyOpens` in `flows/skeleton_test.go`: skeleton
Components: `commands` in `Tally`
Lines: about 70
Waits on: nothing

### T2: 01-1, 01-2: add a thing and show the counts
Builds: tally add counting one more of a thing, tally show listing each thing with its count, the most counted first
Shares: both read and write the one counts file through the same two calls
Behavior tests:
- `TestAddCountsOneMore` in `attach/add_and_show_test.go`: 01-1
- `TestShowListsMostFirst` in `attach/add_and_show_test.go`: 01-2
Components: `commands` in `Tally`, `counts` in `Tally`
Lines: about 250
Waits on: T1

### T3: 01-3: counts kept between runs
Builds: the counts kept in one file, so tally show still lists them the next time it is run
Behavior tests:
- `TestAddAndShow` in `flows/add_and_show_test.go`: 01-3
Components: `counts` in `Tally`
Lines: about 90
Waits on: T1, T2

### T4: e2e: add and show
Builds: the add-and-show journey, written last once every scenario works
E2E tests:
- `TestAddTwiceThenShow` in `flows/journey_test.go`: `add-and-show` through 01-1, 01-2; point 01-1, 01-2; recovers (1), (a)
Components: `commands` in `Tally`
Lines: about 60
Waits on: T1, T2, T3

## Failures
- (1): recovered by `TestAddTwiceThenShow`
- (a): recovered by `TestAddTwiceThenShow`
