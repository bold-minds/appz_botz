# tally: system design, round 1

![System](system.svg)

## Parts
- The library: Go package `tally`, called in-process by the program that imports it. No server, no screens.

## Interface
- New: new.md#new
- Add: add.md#add
- Count: count.md#count
- Top: top.md#top
- Reset: reset.md#reset

## Decisions
| Decision | Kind | Status | From |
|---|---|---|---|
| A Go package called in-process | runs | approved | * |
| Safe to call from many goroutines at once | talks | approved | "It has to be safe to call from lots of goroutines at once." (Ravi, Nov 10, 1:30pm) |
| A key with no events for 2 windows is dropped | limit | approved | * |

## Questions
