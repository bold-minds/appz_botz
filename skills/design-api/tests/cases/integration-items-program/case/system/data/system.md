# System: Found It

## Level 1: services and infrastructure
- `Board` (service): the web page on your phones: In the box, Add a found item and One item.
- `Items program` (service): the program on the office's small server that keeps the items and their photos.
- `Item files` (infrastructure): one SQLite file on the office's small server, with the photos as files beside it.
- (1) `Board` -> `Items program`, HTTP on the office network: a new item with its photo, the list of what's in the box, a claim. Fails: when the server doesn't answer, the board says so and keeps what was typed.
- (2) `Items program` -> `Item files`, SQLite and photo files: each item as it is saved, its photo beside it. Fails: an item whose photo can't be written isn't saved, and the board is told.

## Level 2: Board
- `screens`: the web page's screens, which show the box and take what people add. Owns: In the box shows what's in the box (A1); each item shows how many days it has been in the box, counted from the day it was added (A2); Add a found item takes what it is, where it was found and a photo if there is one (A3); One item shows its photo and Mark claimed (A4). Interface: the screens In the box, Add a found item and One item.
- `items client`: asks the items program for the list and sends what people add and claim. Interface: list(), add(item, photo), claim(id).
- (a) `screens` -> `items client`, calls: list(), add(item, photo), claim(id). Fails: an error comes back, and the screen says so and keeps what was typed.
- (1) `items client` -> `Items program`.

## Level 2: Items program
- `routes`: answers the board's requests. Interface: the items and their photos, as its API sets out.
- `items`: keeps the items and their photos. Owns: every item and photo is kept on the office's small server (A5). Interface: List(), Add(item, photo), Photo(id), Claim(id).
- (1) `Board` -> `routes`.
- (b) `routes` -> `items`, calls: List(), Add(item, photo), Photo(id), Claim(id). Fails: an error comes back as the route's error answer.
- (2) `items` -> `Item files`.

## Built with
- language: Go for the items program, the board's pages in plain HTML, CSS and JavaScript (Q1 picked)
- where items and photos are kept: on the small server the office already has, in one SQLite file with the photos as files beside it (A5, Q2 picked)
- photos from a phone: the page's own file input with the camera allowed (default: every phone browser has it, nothing to install)

## Data
- `item`: what it is, where it was found, its photo, the day it was added, claimed or not, kept in `items`, for A1, A2, A3, A4, A5.

## How it runs
- get the board: open its web address on a phone (A1)
- update: a new items program is put on the office server; the items and photos stay (A5)

## How it's tested
- unit, behavior and e2e tests: unit tests run items on its own with go test on a temporary folder, and the board's scripts in a headless browser; behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data before each scenario; behavior tests run each scenario's Given/When/Then word for word (playwright-bdd on the board against items, godog for scenarios items alone serves); e2e tests run the app as people use it (Playwright on a phone-sized browser)
