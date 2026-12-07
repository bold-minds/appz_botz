# Milestones: Found It

## The whole app
Parts:
- `The board`: the web page on phones: In the box, Add a found item and One item
- `Office server`: the small server the office already has; keeps the items and their photos
Arrows:
- `The board` -> `Office server`: items and photos, read and saved
Outside edges:

## Milestone 1: Add what you find and see the box
After it, the office can: add a found item with what it is, where it was found and a photo, and see everything in the box on a phone.
Requirements: A1, A3, A5
Flows:
- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.
Parts:
- adds `The board`: In the box and Add a found item
- adds `Office server`: keeps the items and their photos
Arrows:
- adds `The board` -> `Office server`: items and photos
Frame:
- get the board: open its web address, shared in the office's thread, on a phone (A1)
- update: a new version of the board and the server takes over the next time the board is opened; the items stay (A5)

## Milestone 2: Mark items claimed
After it, the office can: open one item to see its photo, tap Mark claimed when its owner picks it up, and see how many days each item has waited.
Requirements: A2, A4
Flows:
- `claim-an-item`: Open an item from In the box and tap Mark claimed when its owner picks it up.
- `days-in-the-box`: In the box shows how many days each item has waited.
Parts:
- changes `The board`: One item with Mark claimed, and days in the box
- changes `Office server`: keeps which items are claimed
Arrows:
- changes `The board` -> `Office server`: claims too

## Cross-cutting
| Concern | Owner | Serves | How or why |
|---|---|---|---|
| get the board | Milestone 1 | A1 | Its web address, opened on a phone (Q1's pick). |
| update | Milestone 1 | A5 | The items and photos stay on the office server across updates. |

## Not in any milestone yet

## Defaults taken
- Adding and seeing come before claiming: nobody gave an order; there is nothing to claim until items are added.
- Days in the box comes with claiming: nobody placed it; In the box works without it, so the first milestone stays small.
