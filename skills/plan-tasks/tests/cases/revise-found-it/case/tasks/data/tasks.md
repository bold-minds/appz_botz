# Tasks: Found It, Milestone 1: Add what you find and see the box

## Tasks

### T1: foundation
Builds: the items program installs as one Go program on the office's small server, serves the board's page and starts on a temporary folder; the browser tests are set up on a phone-sized headless browser; one behavior test passes, the board opening at its address
Behavior tests:
- `The board opens at its address` in `web/features/foundation.feature`: foundation
Components: `screens` in `Board`, `routes` in `Items program`
Lines: about 150
Waits on: nothing

### T2: 01-1, 01-2: add a found item
Builds: Add a found item taking what it is, where it was found and a photo if there is one, sent by the items client to the routes and kept by items; In the box showing what was added
Behavior tests:
- `An item added with a photo shows on the board` in `web/features/add-a-found-item.feature`: 01-1
- `An item added without a photo is still added` in `web/features/add-a-found-item.feature`: 01-2
Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`, `items` in `Items program`
Lines: about 290
Waits on: T1

### T3: 01-3: items kept on the office's server
Builds: every item and its photo kept in one SQLite file with the photos as files beside it, so another phone sees them
Behavior tests:
- `An item added on one phone shows on another` in `web/features/kept-on-the-server.feature`: 01-3
Components: `routes` in `Items program`, `items` in `Items program`
Lines: about 140
Waits on: T1, T2

### T4: 01-4: the board can't reach the server
Builds: the board saying it can't reach the office's server and keeping what was typed, so it can be added again
Behavior tests:
- `The board says so when it can't reach the server` in `web/features/server-down.feature`: 01-4
Components: `screens` in `Board`, `items client` in `Board`
Lines: about 110
Waits on: T1, T2

### T5: 02-1, 02-2: see what's in the box
Builds: In the box showing each item with what it is and where it was found, the newest first
Behavior tests:
- `In the box shows what each item is and where it was found` in `web/features/in-the-box.feature`: 02-1
- `The newest item is listed first` in `web/features/in-the-box.feature`: 02-2
Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`, `items` in `Items program`
Lines: about 170
Waits on: T1, T2, T3

### T6: e2e: add and see
Builds: the add-and-see journeys, written last once every scenario works: an item added with its photo at the top of In the box, and adding again after the server was down
E2E tests:
- `add-and-see: an item added with its photo is the first thing In the box shows` in `web/e2e/journey-box.spec.ts`: `add-and-see` through 01-1, 02-2; point 01-1, 02-2
- `add-and-see: after the server was down, the same person adds an item without a photo` in `web/e2e/journey-down.spec.ts`: `add-and-see` through 01-4, 01-2; point 01-4; recovers 01-4, (1), (a)
- `add-and-see: after the photo can't be saved, the same person adds the item without it` in `web/e2e/journey-photo.spec.ts`: `add-and-see` through 01-1, 01-2; point 01-2; recovers (2), (b)
Components: `screens` in `Board`, `routes` in `Items program`
Lines: about 120
Waits on: T1, T2, T3, T4, T5

## Failures
- 01-4: recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (1): recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (a): recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (2): recovered by `add-and-see: after the photo can't be saved, the same person adds the item without it`
- (b): recovered by `add-and-see: after the photo can't be saved, the same person adds the item without it`
