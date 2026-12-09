# Code: Tally, Milestone 1, T1: skeleton

## Behavior tests
- `TestTallyOpens`: `task install PREFIX=$PWD/.checks/run ; PATH=$PWD/.checks/run/bin:$PATH go test -tags flow -count=1 -run '^TestTallyOpens$' -v ./flows`
  Red: --- FAIL: TestTallyOpens (0.00s)
  Green: --- PASS: TestTallyOpens (0.00s)

## Unit tests
- `commands/`: `go test -count=1 ./commands`
  Red: FAIL	tally/commands [build failed]
  Green: ok  	tally/commands	0.003s
- `cmd/tally/`: `go test -count=1 ./cmd/tally`
  Red: FAIL	tally/cmd/tally [build failed]
  Green: ok  	tally/cmd/tally	0.003s
