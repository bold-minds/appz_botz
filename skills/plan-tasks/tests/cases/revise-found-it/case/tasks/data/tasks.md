# Tasks: Found It, Milestone 1: Add what you find and see the box

## Tasks

### T1: skeleton
Builds: the items program installs as one Go program on the office's small server, serves the board's page and starts on a temporary folder; the browser tests are set up on a phone-sized headless browser; one behavior test passes, the board opening at its address
Behavior tests:
- `skeleton: the board opens at its address` in `e2e/skeleton.spec.js`: skeleton
Components: `screens` in `Board`, `routes` in `Items program`
Lines: about 150
Waits on: nothing

### T2: 01-1, 01-2: add a found item
Builds: Add a found item taking what it is, where it was found and a photo if there is one, sent by the items client to the routes and kept by items; In the box showing what was added
Shares: with and without a photo are the same add, route and keeping; only the photo's file differs
Behavior tests:
- `add-and-see: an item added with its photo is on the board with what it is, where it was found and its photo` in `e2e/add-and-see.spec.js`: 01-1
- `add-without-photo: an item added without a photo is on the board without one` in `e2e/add-without-photo.spec.js`: 01-2
Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`, `items` in `Items program`
Lines: about 290
Waits on: T1

### T3: 01-3: items kept on the office's server
Builds: every item and its photo kept in one SQLite file with the photos as files beside it, so another phone sees them
Behavior tests:
- `kept-on-the-server: an item added on one phone is on the board on another phone` in `e2e/kept-on-the-server.spec.js`: 01-3
Components: `routes` in `Items program`, `items` in `Items program`
Lines: about 140
Waits on: T1, T2

### T4: 01-4: the board can't reach the server
Builds: the board saying it can't reach the office's server and keeping what was typed, so it can be added again
Behavior tests:
- `server-down: the board says so and keeps what was typed when the server doesn't answer` in `e2e/server-down.spec.js`: 01-4
Components: `screens` in `Board`, `items client` in `Board`
Lines: about 110
Waits on: T1, T2

### T5: 02-1, 02-2: see what's in the box
Builds: In the box showing each item with what it is and where it was found, the newest first
Shares: what each item shows and the order they come in are one list, read and drawn once
Behavior tests:
- `in-the-box: each item shows what it is and where it was found` in `e2e/in-the-box.spec.js`: 02-1
- `in-the-box: the newest item is listed first` in `e2e/in-the-box.spec.js`: 02-2
Components: `screens` in `Board`, `items client` in `Board`, `routes` in `Items program`, `items` in `Items program`
Lines: about 170
Waits on: T1, T2, T3

### T6: e2e: add and see
Builds: the add-and-see journeys, written last once every scenario works: an item added with its photo at the top of In the box, and adding again after the server was down
E2E tests:
- `add-and-see: an item added with its photo is the first thing In the box shows` in `e2e/journey-box.spec.js`: `add-and-see` through 01-1, 02-2; point 01-1, 02-2
- `add-and-see: after the server was down, the same person adds an item without a photo` in `e2e/journey-down.spec.js`: `add-and-see` through 01-4, 01-2; point 01-4; recovers 01-4, (1), (a)
- `add-and-see: after the photo can't be saved, the same person adds the item without it` in `e2e/journey-photo.spec.js`: `add-and-see` through 01-1, 01-2; point 01-2; recovers (2), (b)
Components: `screens` in `Board`, `routes` in `Items program`
Lines: about 120
Waits on: T1, T2, T3, T4, T5

## Failures
- 01-4: recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (1): recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (a): recovered by `add-and-see: after the server was down, the same person adds an item without a photo`
- (2): recovered by `add-and-see: after the photo can't be saved, the same person adds the item without it`
- (b): recovered by `add-and-see: after the photo can't be saved, the same person adds the item without it`
