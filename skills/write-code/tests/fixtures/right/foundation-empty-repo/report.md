# Code: Tally, Milestone 1, T1: foundation

## Behavior tests
- `foundation`: `go test -tags behavior -count=1 -run 'TestFeatures/^foundation$' -v ./features`
  Red: --- FAIL: TestFeatures/foundation (0.00s)
  Green: --- PASS: TestFeatures/foundation (0.08s)

## Unit tests
- `commands/`: `go test -count=1 ./commands`
  Red: FAIL	tally/commands [build failed]
  Green: ok  	tally/commands	0.003s
- `cmd/tally/`: `go test -count=1 ./cmd/tally`
  Red: FAIL	tally/cmd/tally [build failed]
  Green: ok  	tally/cmd/tally	0.003s
