# Milestones: Tally

## Milestone 1: Count things and see them
After it, anyone at a terminal can: run tally add with a thing's name to count one more of it, and run tally show to see each thing's count, the most counted first, still there the next time.
Requirements: A1, A2, A3
Flows:
- `add-and-show`: Add a thing twice and see its count, then see it again next time.
Parts:
- adds `commands` in `Tally`: tally add and tally show
- adds `counts` in `Tally`: keeps the counts, adds one more of a thing and lists them most first
Arrows:
- adds (1) `Tally` -> `Tally file`: each count as it is saved
- adds (a) `commands` -> `counts`: Open(file), Add(thing), List()
Frame:
- get it: one Go program installed on the PATH with go install, run by its name (A1)
- update: install the new version; the counts file stays (A3)

## Not in any milestone yet

## Defaults taken
