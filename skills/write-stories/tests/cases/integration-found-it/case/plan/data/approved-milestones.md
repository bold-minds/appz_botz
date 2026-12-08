# Milestones: Found It

## The whole app
Parts:
- `The board`: the web page on phones: In the box, Add a found item and One item
- `Office server`: the small server the office already has; keeps the items, their photos and which are claimed
Arrows:
- `The board` -> `Office server`: items, photos and claims, read and saved
Outside edges:

## Milestone 1: Add, see and claim what's in the box
After it, the office can: add a found item with what it is, where it was found and a photo, see everything in the box with its days waited, and mark an item claimed when its owner picks it up.
Requirements: A1, A2, A3, A4, A5, A6
Flows:
- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.
- `claim-an-item`: Open an item from In the box and tap Mark claimed when its owner picks it up.
Parts:
- adds `The board`: In the box, Add a found item and One item
- adds `Office server`: keeps the items, their photos and which are claimed
Arrows:
- adds `The board` -> `Office server`: items, photos and claims
Frame:
- get the board: open its web address, shared in the office's thread, on a phone (A1)
- update: a new version of the board and the server takes over the next time the board is opened; the items stay (A5)

## Milestone 2: Print shelf labels
After it, the office can: print an item's shelf label.
Requirements: A7
Flows:
- `print-a-label`: Open an item and tap Print label to print its shelf label.
Parts:
- changes `The board`: Print label on One item
Arrows:
- changes `The board` -> `Office server`: the label's items

## Not in any milestone yet

## Defaults taken
