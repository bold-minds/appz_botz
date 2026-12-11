# System: Tally

## Level 1: services and infrastructure
- `Tally` (service): the command people run in a terminal.
- `Tally file` (infrastructure): one text file holding the counts.
- (1) `Tally` -> `Tally file`, a file: each count as it is saved. Fails: when the file can't be written, the count isn't kept and the command says so.

## Level 2: Tally
- `commands`: runs tally add and tally show. Interface: the commands `tally add <thing>` and `tally show`.
- `counts`: keeps the counts. Owns: adding a thing counts one more of it (A1); the counts are listed most first (A2); the counts are kept in one file between runs (A3). Interface: Open(file), Add(thing), List().
- (a) `commands` -> `counts`, calls: Open(file), Add(thing), List(). Fails: an error comes back, and the command prints it and exits 1.
- (1) `counts` -> `Tally file`.

## Built with
- language: Go (Q1 picked)
- where counts are kept: one text file (A3)

## Data
- `count`: the thing and how many, kept in `counts`, for A1, A2, A3.

## How it runs
- get it: one Go program installed on the PATH with go install, run by its name (A1)
- update: install the new version; the counts file stays (A3)

## How it's tested
- unit, behavior and e2e tests: unit tests run each component with go test on a temporary folder; behavior and e2e tests run the built command, an app with no program that keeps running; behavior tests run each scenario's Given/When/Then word for word (godog, with go test -tags behavior, on real components together or the tally command built from the code); e2e tests run the app as people use it (go test -tags e2e, the tally command run by its name)
