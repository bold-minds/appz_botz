# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `01-1`: `go test -tags behavior -count=1 -run 'TestFeatures/^01-1$' -v ./features`
  Red: FAIL	tally/features [build failed]
  Green: --- PASS: TestFeatures/01-1 (0.00s)
- `01-2`: `go test -tags behavior -count=1 -run 'TestFeatures/^01-2$' -v ./features`
  Red: FAIL	tally/features [build failed]
  Green: --- PASS: TestFeatures/01-2 (0.00s)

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
