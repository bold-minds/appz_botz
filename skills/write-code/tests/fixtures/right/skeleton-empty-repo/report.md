# Code: Tally, Milestone 1, T1: skeleton

## Behavior tests
- `skeleton`: `go test -tags behavior -count=1 -run 'TestFeatures/^skeleton$' -v ./features`
  Red: --- FAIL: TestFeatures/skeleton (0.00s)
  Green: --- PASS: TestFeatures/skeleton (0.08s)

## Unit tests
- `commands/`: `go test -count=1 ./commands`
  Red: FAIL	tally/commands [build failed]
  Green: ok  	tally/commands	0.003s
- `cmd/tally/`: `go test -count=1 ./cmd/tally`
  Red: FAIL	tally/cmd/tally [build failed]
  Green: ok  	tally/cmd/tally	0.003s
