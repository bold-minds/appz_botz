# tally: system design, round 1

![System](system.svg)

## Parts
- The library: Go package `tally`, called in-process by the program that imports it. No server, no screens.

## Interface
- New: new.md#new (approved December 5th, 2026)
- Add: add.md#add (approved December 5th, 2026)
- Count: count.md#count (approved December 5th, 2026)
- Top: top.md#top (approved December 5th, 2026)
- Reset: reset.md#reset (approved December 5th, 2026)

## Decisions
| Decision | Kind | Status | From |
|---|---|---|---|
| A Go package called in-process | runs | approved | * |
| Safe to call from many goroutines at once | talks | approved | "It has to be safe to call from lots of goroutines at once." (Ravi, Nov 10, 1:30pm) |
| A key with no events for 2 windows is dropped | limit | approved | * |

## Questions
