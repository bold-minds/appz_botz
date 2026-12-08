# Tasks: Found It, Milestone 1: Add what you find and see the box

## Scenario → test
- `01-1` flow `add-and-see: an item added with its photo is on the board with what it is, where it was found and its photo`: `add-and-see`
- `01-2` part `screens: an item added without a photo is sent without one`: `screens` in `Board`
- `01-3` part `TestItemsListsEachItemForEveryLaterList`: `items` in `Items program`
- `01-4` attach `items client to routes: when the items program doesn't answer, the board says so and keeps what was typed`: (1) `Board` -> `Items program`
- `02-1` part `screens: In the box shows each item with what it is and where it was found`: `screens` in `Board`
- `02-2` part `screens: In the box shows the newest item first`: `screens` in `Board`

## Tests
Part:
- `screens: an item added without a photo is sent without one` in `board/screens.test.js`: `screens` in `Board`; 01-2
- `screens: In the box shows each item with what it is and where it was found` in `board/screens.test.js`: `screens` in `Board`; 02-1
- `screens: In the box shows the newest item first` in `board/screens.test.js`: `screens` in `Board`; 02-2
- `TestItemsListsEachItemForEveryLaterList` in `items/items_test.go`: `items` in `Items program`; 01-3
Attach:
- `items client to routes: a new item with its photo and the list cross as the API sets out` in `board/attach/items-client-routes.test.js`: (1) `Board` -> `Items program`; what crosses
- `items client to routes: when the items program doesn't answer, the board says so and keeps what was typed` in `board/attach/items-client-routes.test.js`: (1) `Board` -> `Items program`; how it fails, 01-4
- `TestItemsSavesEachItemWithItsPhotoBesideIt` in `attach/items_files_test.go`: (2) `Items program` -> `Item files`; what crosses
- `TestAnItemWhosePhotoCantBeWrittenIsNotSaved` in `attach/items_files_test.go`: (2) `Items program` -> `Item files`; how it fails
- `screens to items client: Add a found item sends add(item, photo) and In the box asks list()` in `board/attach/screens-items-client.test.js`: (a) `screens` -> `items client`; what crosses
- `screens to items client: an error keeps what was typed and the screen says so` in `board/attach/screens-items-client.test.js`: (a) `screens` -> `items client`; how it fails
- `TestRoutesHandListAddAndPhotoToItems` in `attach/routes_items_test.go`: (b) `routes` -> `items`; what crosses
- `TestRoutesAnswerAnItemsErrorAsTheirErrorAnswer` in `attach/routes_items_test.go`: (b) `routes` -> `items`; how it fails
Flow:
- `add-and-see: an item added with its photo is on the board with what it is, where it was found and its photo` in `e2e/add-and-see.spec.js`: `add-and-see`; 01-1

## Tasks

### T1: frame
Builds: a stand-in behind each new interface: `screens` and `items client` in the board, `routes` and `items` in the items program; the items program installs as one Go program on the office's small server, gives the board's pages and starts on a temporary folder; the flow test written with Playwright, red
Tests: `add-and-see: an item added with its photo is on the board with what it is, where it was found and its photo`
Parts:
- stand-ins for `screens` and `items client` in the board: about 40
- stand-ins for `routes` and `items` in the items program: about 40
- the items program installing as one Go program and starting on a temporary folder: about 40
- the flow test written with Playwright, red: about 30
Lines: about 150
Waits on: nothing
Runs beside: nothing

### T2: part `screens` in `Board`
Builds: In the box, newest first, each item with what it is and where it was found; Add a found item taking what it is, where it was found and a photo if there is one
Tests: `screens: an item added without a photo is sent without one`, `screens: In the box shows each item with what it is and where it was found`, `screens: In the box shows the newest item first`
Lines: about 160
Waits on: T1
Runs beside: T3, T4, T5, T6, T7, T9

### T3: part `items client` in `Board`
Builds: list() and add(item, photo), each answer or the API's error
Tests: none
Lines: about 50
Waits on: T1
Runs beside: T2, T4, T5, T7, T9

### T4: part `routes` in `Items program`
Builds: the board's pages, and the items and their photos as the API sets out
Tests: none
Lines: about 90
Waits on: T1
Runs beside: T2, T3, T5, T7, T8

### T5: part `items` in `Items program`
Builds: List(), Add(item, photo) and Photo(id), every item and photo kept on the office's small server
Tests: `TestItemsListsEachItemForEveryLaterList`
Lines: about 120
Waits on: T1
Runs beside: T2, T3, T4, T6, T8

### T6: attach (1) `Board` -> `Items program`
Builds: the board's items client against the items program's routes, started on a temporary folder
Tests: `items client to routes: a new item with its photo and the list cross as the API sets out`, `items client to routes: when the items program doesn't answer, the board says so and keeps what was typed`
Lines: about 80
Waits on: T1, T3, T4
Runs beside: T2, T5, T7, T8, T9

### T7: attach (2) `Items program` -> `Item files`
Builds: items on a temporary folder: each item saved in the SQLite file, its photo beside it
Tests: `TestItemsSavesEachItemWithItsPhotoBesideIt`, `TestAnItemWhosePhotoCantBeWrittenIsNotSaved`
Lines: about 70
Waits on: T1, T5
Runs beside: T2, T3, T4, T6, T8, T9

### T8: attach (a) `screens` -> `items client`
Builds: screens calling list() and add(item, photo) on the items client
Tests: `screens to items client: Add a found item sends add(item, photo) and In the box asks list()`, `screens to items client: an error keeps what was typed and the screen says so`
Lines: about 60
Waits on: T1, T2, T3
Runs beside: T4, T5, T6, T7, T9

### T9: attach (b) `routes` -> `items`
Builds: routes handing List(), Add(item, photo) and Photo(id) to items
Tests: `TestRoutesHandListAddAndPhotoToItems`, `TestRoutesAnswerAnItemsErrorAsTheirErrorAnswer`
Lines: about 60
Waits on: T1, T4, T5
Runs beside: T2, T3, T6, T7, T8
