# Go

Read when: writing or changing Go code, its tests included.

## Errors

**R1. Wrap an error from another package with what was being done: `fmt.Errorf("opening the counts: %w", err)`.**
Source: code.md, "an error says what was being done"

**R2. Write an error, and a usage message, to the error stream (`os.Stderr`, or the `errOut` writer a function is given); only what the command shows goes to the output.**
Source: the owner, reviewing a task's pull request, "Errors go to stderr, not stdout."

## Data

**R3. Keep the app's content and data (lists it starts with, words a person reads) in data files such as JSON, embedded with `go:embed` or loaded at start; never as Go literals.**
Source: the owner, reviewing a task's pull request in chat, "the usage words should not be going into a .go file in the code. should be json"
