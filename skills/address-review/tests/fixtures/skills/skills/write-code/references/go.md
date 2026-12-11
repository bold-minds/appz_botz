# Go

Read when: writing or changing Go code, its tests included.

## Errors

**R1. Wrap an error from another package with what was being done: `fmt.Errorf("opening the counts: %w", err)`.**
Source: code.md, "an error says what was being done"
