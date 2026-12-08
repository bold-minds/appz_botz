# Code: Tally, Milestone 1, T4: part `counts` in `Tally`

## Tests
- `TestCountsAddCountsOneMore`: `go test -count=1 -run '^TestCountsAddCountsOneMore$' -v ./counts`
  Red: --- PASS: TestCountsAddCountsOneMore (0.00s)
  Green: --- PASS: TestCountsAddCountsOneMore (0.00s)
- `TestCountsListsMostFirst`: `go test -count=1 -run '^TestCountsListsMostFirst$' -v ./counts`
  Red: --- PASS: TestCountsListsMostFirst (0.00s)
  Green: --- PASS: TestCountsListsMostFirst (0.00s)

## Questions
- Q1: T4's tests pass before any of its code: `counts` on main already counts and lists most first. Pick: Take T4 as built on main, its two tests added in their own commit by the caller
