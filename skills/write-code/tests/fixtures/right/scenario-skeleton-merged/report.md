# Code: Tally, Milestone 1, T2: 01-1, 01-2: add a thing and show the counts

## Behavior tests
- `TestAddCountsOneMore`: `go test -tags attach -count=1 -run '^TestAddCountsOneMore$' -v ./attach`
  Red: FAIL	tally/attach [build failed]
  Green: --- PASS: TestAddCountsOneMore (0.00s)
- `TestShowListsMostFirst`: `go test -tags attach -count=1 -run '^TestShowListsMostFirst$' -v ./attach`
  Red: FAIL	tally/attach [build failed]
  Green: --- PASS: TestShowListsMostFirst (0.00s)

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
