# API: Items program

## Rules
- paths: each path names a thing, never what is done to it: the items are `/items`, one of them `/items/{id}`, its photo `/items/{id}/photo` (default: the method says what is done, so a path only names what it is done to)
- methods: GET reads and changes nothing; POST adds an item to the box; PATCH changes part of one item (default: one meaning per method, so each call reads as what it does)
- answers: 200 with what was read or changed; 201 with the item POST added (default: the status says what happened before the body is read)
- failures: every failure answers its status with the one error shape below, and the board shows its message (default: one shape, so the board handles every failure the same way)

## Errors
- Shape: `{"error": {"code": "not_found", "message": "No item has the id it-99."}}`
  - `error` (object, required): what went wrong.
  - `error.code` (string, required): one of the codes below.
  - `error.message` (string, required): what went wrong, in words a person reads.
- `not_found` (404): no item has that id, or it has no photo.
- `invalid` (422): what it is or where it was found is empty.
- `not_saved` (500): the item or its photo couldn't be written.

## Endpoints
- `routes`: the items in the box and their photos, for the board.
  - `GET /items`: what's in the box, newest first, for In the box (A1, A2).
    - Request: none.
    - Response (200):
      - `items` (list, required): every item in the box, newest first.
      - `items[].id` (string, required): the item's id.
      - `items[].what` (string, required): what it is.
      - `items[].where` (string, required): where it was found.
      - `items[].added` (date, required): the day it was added, as YYYY-MM-DD.
      - `items[].photo` (boolean, required): whether it has a photo.
    - Fails: none.
    - Example request: none.
    - Example response: `{"items": [{"id": "it-13", "what": "Car keys on a red ring", "where": "The kitchen counter", "added": "2026-12-07", "photo": false}, {"id": "it-12", "what": "A blue umbrella", "where": "Meeting room 2", "added": "2026-12-03", "photo": true}]}`
  - `POST /items`: adds a found item, with its photo if there is one (A3).
    - Request:
      - `what` (string, required): what it is.
      - `where` (string, required): where it was found.
      - `photo` (JPEG image, optional): the photo from the phone's camera.
    - Response (201):
      - `id` (string, required): the new item's id.
      - `added` (date, required): the day it was added, as YYYY-MM-DD.
    - Fails:
      - 422 `invalid`: what it is or where it was found is empty; the board says so and keeps what was typed.
      - 500 `not_saved`: the photo couldn't be written, so the item isn't saved; the board says so and keeps what was typed.
    - Example request: `{"what": "A blue umbrella", "where": "Meeting room 2", "photo": "<the photo's JPEG bytes>"}`
    - Example response: `{"id": "it-12", "added": "2026-12-03"}`
  - `GET /items/{id}/photo`: one item's photo, for One item (A4).
    - Request:
      - `id` (string, required): the item's id.
    - Response (200):
      - `photo` (JPEG image, required): the photo.
    - Fails:
      - 404 `not_found`: no item of that id, or it has no photo; One item shows no photo.
    - Example request: `{"id": "it-12"}`
    - Example response: `{"photo": "<the photo's JPEG bytes>"}`
  - `PATCH /items/{id}`: marks an item claimed when its owner picks it up, so it leaves In the box (A4).
    - Request:
      - `id` (string, required): the item's id.
      - `claimed` (boolean, optional): true once its owner has picked it up.
    - Response (200):
      - `id` (string, required): the item's id.
      - `claimed` (boolean, required): claimed or not, as it is now.
    - Fails:
      - 404 `not_found`: no item of that id; the board says it is no longer in the box.
      - 500 `not_saved`: the claim couldn't be written; One item keeps Mark claimed, with a short note.
    - Example request: `{"id": "it-12", "claimed": true}`
    - Example response: `{"id": "it-12", "claimed": true}`
