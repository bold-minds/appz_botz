# Code: Tally, Milestone 1, T1: foundation

## Behavior tests
- `Tally runs show without an error`: `go test -tags behavior -count=1 -run 'TestFeatures/^Tally_runs_show_without_an_error$' -v ./features`
  Red: --- FAIL: TestFeatures/Tally_runs_show_without_an_error (0.00s)
  Green: --- PASS: TestFeatures/Tally_runs_show_without_an_error (0.08s)

## Unit tests
- `commands/`: `go test -count=1 ./commands`
  Red: FAIL	tally/commands [build failed]
  Green: ok  	tally/commands	0.003s
- `cmd/tally/`: `go test -count=1 ./cmd/tally`
  Red: FAIL	tally/cmd/tally [build failed]
  Green: ok  	tally/cmd/tally	0.003s
