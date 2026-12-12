# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `Adding a thing counts one more of it`: `go test -tags behavior -count=1 -run 'TestFeatures/^Adding_a_thing_counts_one_more_of_it$' -v ./features`
  Red: --- PASS: TestFeatures/Adding_a_thing_counts_one_more_of_it (0.00s)
  Green: --- PASS: TestFeatures/Adding_a_thing_counts_one_more_of_it (0.00s)
- `Show lists the most counted first`: `go test -tags behavior -count=1 -run 'TestFeatures/^Show_lists_the_most_counted_first$' -v ./features`
  Red: --- PASS: TestFeatures/Show_lists_the_most_counted_first (0.00s)
  Green: --- PASS: TestFeatures/Show_lists_the_most_counted_first (0.00s)

## Unit tests
none

## Questions
- Q1: T2's behavior tests pass before any of its code: `commands` and `counts` on milestone/m1 already add and list the counts. Pick: Take T2 as built on milestone/m1, its two tests added in their own commit by the caller
