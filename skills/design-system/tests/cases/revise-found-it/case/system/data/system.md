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
- `routes`: answers the board's requests. Interface: `GET /items`, `POST /items`, `GET /items/{id}/photo`, `POST /items/{id}/claimed`.
  - `GET /items`: what's in the box, for In the box (A1, A2).
    - Request: none.
    - Response:
      - `box` (list, required): every item in the box.
      - `box[].id` (string, required): the item's id.
      - `box[].what` (string, required): what it is.
      - `box[].where` (string, required): where it was found.
      - `box[].added` (date, required): the day it was added, as YYYY-MM-DD.
      - `box[].photo` (boolean, required): whether it has a photo.
    - Fails: none.
    - Example request: `{}`
    - Example response: `{"box": [{"id": "it-12", "what": "A blue umbrella", "where": "Meeting room 2", "added": "2026-12-03", "photo": true}, {"id": "it-13", "what": "Car keys on a red ring", "where": "The kitchen counter", "added": "2026-12-07", "photo": false}]}`
  - `POST /items`: adds a found item, with its photo if there is one (A3).
    - Request:
      - `what` (string, required): what it is.
      - `where` (string, required): where it was found.
      - `photo` (JPEG image, optional): the photo from the phone's camera.
    - Response:
      - `id` (string, required): the new item's id.
    - Fails:
      - 400: what it is or where it was found is empty; the board says so and keeps what was typed.
      - 500: the photo couldn't be written, so the item isn't saved; the board says so and keeps what was typed.
    - Example request: `{"what": "A blue umbrella", "where": "Meeting room 2", "photo": "<the photo's JPEG bytes>"}`
    - Example response: `{"id": "it-12"}`
  - `GET /items/{id}/photo`: one item's photo, for One item (A4).
    - Request:
      - `id` (string, required): the item's id.
    - Response:
      - `photo` (JPEG image, required): the photo.
    - Fails:
      - 404: no item of that id, or it has no photo; One item shows no photo.
    - Example request: `{"id": "it-12"}`
    - Example response: `{"photo": "<the photo's JPEG bytes>"}`
  - `POST /items/{id}/claimed`: marks an item claimed when its owner picks it up (A4).
    - Request:
      - `id` (string, required): the item's id.
    - Response:
      - `id` (string, required): the claimed item's id.
      - `claimed` (boolean, required): true.
    - Fails:
      - 404: no item of that id; the board says it is no longer in the box.
    - Example request: `{"id": "it-12"}`
    - Example response: `{"id": "it-12", "claimed": true}`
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
- part, attach and flow tests: part tests run items on its own with go test on a temporary folder, and the board's scripts in a headless browser; attach tests run the board against items on a temporary folder; flows run the app as people use it (Playwright on a phone-sized browser)
