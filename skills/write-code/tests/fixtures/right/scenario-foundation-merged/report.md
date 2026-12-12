# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `Adding a thing counts one more of it`: `go test -tags behavior -count=1 -run 'TestFeatures/^Adding_a_thing_counts_one_more_of_it$' -v ./features`
  Red: FAIL	tally/features [build failed]
  Green: --- PASS: TestFeatures/Adding_a_thing_counts_one_more_of_it (0.00s)
- `Show lists the most counted first`: `go test -tags behavior -count=1 -run 'TestFeatures/^Show_lists_the_most_counted_first$' -v ./features`
  Red: FAIL	tally/features [build failed]
  Green: --- PASS: TestFeatures/Show_lists_the_most_counted_first (0.00s)

## Unit tests
- `counts/`: `go test -count=1 ./counts`
  Red: FAIL	tally/counts [build failed]
  Green: ok  	tally/counts	0.003s
- `commands/`: `go test -count=1 ./commands`
  Red: FAIL	tally/commands [build failed]
  Green: ok  	tally/commands	0.003s
- `cmd/tally/`: `go test -count=1 ./cmd/tally`
  Red: FAIL	tally/cmd/tally [build failed]
  Green: ok  	tally/cmd/tally	0.003s
