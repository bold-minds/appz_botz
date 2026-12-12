M1 T4: a topic's feeds, and a feed you have already

## Why
Tapping a topic now opens its own screen listing its feeds, so you can see what to follow and which feeds you already have.

Milestone: M1 — Follow feeds and read them
Closes #6

## What
- Each topic opens on a screen of its own.
- The topic screen lists each feed with its name and Subscribe button.
- A feed's one line wraps onto several lines, not cut off.
- A feed you already follow shows "Subscribed" instead of Subscribe.
- An unknown topic address shows All items.
- Tests can start Feedling with throwaway feeds already saved.
- Subscribe does not do anything yet.

## How to check
Run `task validate`, which includes the 01-3 and 01-4 behavior tests. Open the Go programming topic to see its feeds, each with Subscribe.

Staff review: 14 findings, 14 fixed.
