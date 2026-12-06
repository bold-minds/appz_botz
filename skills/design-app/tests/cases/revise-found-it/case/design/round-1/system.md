# Found It: system design, round 1

![System](system.svg)

## Parts
- The board page: one web page, opened on a phone or on the front-desk screen. It reads and writes items through the server.
- The server: serves the page and keeps the items. Calls from the page: list items, add an item (with an optional photo), take an item off the board.
- The store: one table of items (what, where found, photo, added at) on the server's disk.

## Interface
- In the box: `screens.html#list` (proposed)
- One item: `screens.html#item` (proposed)
- Confirm taking it off: `screens.html#confirm-claim` (proposed)
- Add a found item: `screens.html#report` (proposed)

## Decisions
| Decision | Kind | Status | From |
|---|---|---|---|
| A web page people open on their phones | runs | proposed | "I want a board on our phones that shows what's in the box." (msg 1) |
| The same page fits the front-desk screen | runs | proposed | "Some of us will look at it on the big screen at the front desk too." (msg 4) |
| A small server keeps the items in one table on its disk, photos beside it | talks | proposed | * |
| Anyone with the page can add or take off an item; no sign-in | hard to undo | proposed | * |

## Questions
- Who may take an item off the board? Pick: anyone with the page, as with adding.
