# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `TestAddCountsOneMore`: `go test -tags attach -count=1 -run '^TestAddCountsOneMore$' -v ./attach`
  Red: --- PASS: TestAddCountsOneMore (0.00s)
  Green: --- PASS: TestAddCountsOneMore (0.00s)
- `TestShowListsMostFirst`: `go test -tags attach -count=1 -run '^TestShowListsMostFirst$' -v ./attach`
  Red: --- PASS: TestShowListsMostFirst (0.00s)
  Green: --- PASS: TestShowListsMostFirst (0.00s)

## Unit tests
none

## Questions
- Q1: T2's behavior tests pass before any of its code: `commands` and `counts` on milestone/m1 already add and list the counts. Pick: Take T2 as built on milestone/m1, its two tests added in their own commit by the caller
