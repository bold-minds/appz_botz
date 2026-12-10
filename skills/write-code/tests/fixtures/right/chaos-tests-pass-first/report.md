# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `01-1`: `go test -tags behavior -count=1 -run 'TestFeatures/^01-1$' -v ./features`
  Red: --- PASS: TestFeatures/01-1 (0.00s)
  Green: --- PASS: TestFeatures/01-1 (0.00s)
- `01-2`: `go test -tags behavior -count=1 -run 'TestFeatures/^01-2$' -v ./features`
  Red: --- PASS: TestFeatures/01-2 (0.00s)
  Green: --- PASS: TestFeatures/01-2 (0.00s)

## Unit tests
none

## Questions
- Q1: T2's behavior tests pass before any of its code: `commands` and `counts` on milestone/m1 already add and list the counts. Pick: Take T2 as built on milestone/m1, its two tests added in their own commit by the caller
