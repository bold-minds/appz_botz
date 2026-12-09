# Code: Tally, Milestone 1, T4: e2e: add and show

## Behavior tests
none

## E2E tests
- `TestAddTwiceThenShow`: `task install PREFIX=$PWD/.checks/run ; PATH=$PWD/.checks/run/bin:$PATH go test -tags flow -count=1 -run '^TestAddTwiceThenShow$' -v ./flows`
  Green: --- PASS: TestAddTwiceThenShow (0.00s)

## Unit tests
none
