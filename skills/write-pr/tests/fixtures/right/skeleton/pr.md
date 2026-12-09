M1 T1: skeleton

The tally command installs with go install and starts by its name, and one behavior test passes: tally show running.

## What it does
- `tally` installs on the PATH and starts by its name.
- `tally show` runs and exits 0; nothing is counted yet.

## What's new
- **commands** (`commands/`, `cmd/tally/`): the program starts and hands its arguments to `commands.Run`.
- **Behavior-test setup** (`flows/skeleton_test.go`): runs the installed `tally` command, as people run it.
- **Standard checks** (`Taskfile.yml`, `scripts/checks.sh`, `.golangci.yml`, `.github/workflows/checks.yml`): one `task validate` for laptop and CI.
- **Component map** (`components.md`): each component to its paths.

## Tests
1 behavior test, 2 units.
- `TestTallyOpens` proves skeleton: the installed tally command runs; red, then green.
- `commands/`: `Run` returns 0 for `show`; red, then green.
- `cmd/tally/`: `run` hands the arguments to `commands.Run`; red, then green.

## Size
{lines} changed lines, estimate about {estimate}, limit 400.
Left out of the count: {left} lines of the standard checks' own files.

## Checks
`task validate` passed in {took}s; CI runs the same checks on every pull request.
