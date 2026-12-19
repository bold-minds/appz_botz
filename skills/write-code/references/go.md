# Go

## Tests

- Put a program's integration tests next to it in `cmd/<program>/`, start each of their files with `//go:build integration`, and start the program through its `run` function on a free port, as the starter's own integration tests do.
- Give each unit test a name that no other test in its folder has.
