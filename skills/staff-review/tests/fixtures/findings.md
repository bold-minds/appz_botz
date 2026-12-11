# Findings: M1 T2, pull request #40, on {sha}

- `commands/commands.go:16`: Errors go to the same stream as what tally shows, so a script reading the counts reads errors as counts.
- `commands/commands.go`: The usage words are a string in the code, where the app's other words would be content it reads.
- `go.mod:1`: The module path has no host, so go install can't fetch the command from anywhere but a clone.
- The behavior tests and the unit tests both check the same printed lines, so a change to the format breaks both for one reason.
