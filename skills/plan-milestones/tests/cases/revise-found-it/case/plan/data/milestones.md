# Milestones: Found It

## Milestone 1: Add what you find and see the box
After it, the office can: add a found item with what it is, where it was found and a photo, and see everything in the box on a phone.
Requirements: A1, A3, A5
Flows:
- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.
Parts:
- adds `screens` in `Board`: In the box and Add a found item
- adds `items client` in `Board`: asks for the list and sends each new item with its photo
- adds `routes` in `Items program`: answers the board's list and new items
- adds `items` in `Items program`: keeps the items and their photos
Arrows:
- adds (1) `Board` -> `Items program`: items and photos
- adds (2) `Items program` -> `Item files`: each item as it is saved, its photo beside it
- adds (a) `screens` -> `items client`: list() and add(item, photo)
- adds (b) `routes` -> `items`: List(), Add(item, photo) and Photo(id)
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
- changes `screens` in `Board`: One item with Mark claimed, and days in the box
- changes `items client` in `Board`: sends a claim
- changes `routes` in `Items program`: answers a claim
- changes `items` in `Items program`: keeps which items are claimed
Arrows:
- changes (1) `Board` -> `Items program`: claims too
- changes (a) `screens` -> `items client`: claim(id)
- changes (b) `routes` -> `items`: Claim(id)

## Not in any milestone yet

## Defaults taken
- Adding and seeing come before claiming: nobody gave an order; there is nothing to claim until items are added.
- Days in the box comes with claiming: nobody placed it; In the box works without it, so the first milestone stays small.
