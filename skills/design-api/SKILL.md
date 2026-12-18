---
name: design-api
description: Write the API of one service as OpenAPI - what can be asked of it, each answer and each failure, with examples - from the technical design, the requirements and the screens. Use for each service of a technical design that others call, and again when that service or a comment on its API changes.
arguments: [words, wants, design, requirements, system, service, notes, needs, out]
model: sonnet
effort: medium
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/design-api/scripts/check_api.py --hook'
          once: true
---

# Design API

It writes OpenAPI 3.1.
Only HTTP. Commands and functions as endpoints go.
It writes its own file and makes the page again.
It never changes the design, its questions or its drawings.
It is run by itself, not from inside design-system.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it says `through` the last of those words that isn't an answer or comment about the technical design or its APIs, and nothing in `asked` |
| `design` | The design's folder, approved as it is now: what each screen shows and sends is where the fields come from |
| `requirements` | `requirements.json` |
| `system` | `system.json`, the file, with no `open-system.json` beside it. A file and not its folder, since this skill writes in that folder |
| `service` | The service's name in lower case with hyphens, `chores-program`. A numbered arrow over HTTP ends at it: one whose `how` names HTTP or HTTPS as a word, such as `HTTP with JSON, on the laptop` |
| `notes` | The same notes design-system gets, `words notes <words.json> --step design-system`, because both are on one page |
| `needs` | The same `Missing: system:` lines design-system gets, in a file. Most often none |
| `out` | `system/`. An `api-<service>.json` there is the last version |

Typed: `/appz:design-api words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system/system.json service=chores-program notes= needs= out=system`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/api-<service>.json`, `Page: <out>/system.html`, and a `Took: <the answer>. Why: <the why>` line for each default taken.
- When nothing has to change: `Nothing to change: <out>/api-<service>.json`, the page is still made again, and what is there is checked as always.
- `Missing: <input>: <what it must hold>`, a line each, and nothing written; its maker is `design-system` for `system`, `write-requirements` for `requirements` and `design-app` for `design`.
- `Q<n>: <question> Pick: <pick>`, a line each, alone or under the lines of the first. A pick is one named answer, never two joined by `or` or a `/` between words, but for a path or an address.
- The same questions, with why each pick, go in `<out>/open-api-<service>.json`, in the form `{"title", "questions": [{"id", "question", "pick", "why"}]}`, holding exactly the reply's `Q<n>:` lines and every `question` in a `rests`, taken away once all are answered, and not there when there are none:

```json
{"title": "Chores program: the API", "questions": [
  {"id": "Q1", "question": "Will anyone else's app use this?", "pick": "No", "why": "Only the site calls it, and they are installed together"}]}
```

`<out>/api-<service>.json` is an OpenAPI 3.1 document in JSON, shortened here to one path:

```json
{
  "openapi": "3.1.0",
  "info": {"title": "Chores program", "version": "1"},
  "x-choices": [{"choice": "Paths carry no version", "rests": [{"default": "only the site calls it, and they are installed together"}]}],
  "paths": {
    "/chores/{chore_id}": {
      "patch": {
        "operationId": "change_chore", "summary": "Mark a chore done, or not done", "x-part": "Chore list", "x-requirements": ["A3"],
        "parameters": [{"name": "chore_id", "in": "path", "required": true, "description": "The chore", "schema": {"type": "string"}}],
        "requestBody": {"required": true, "content": {"application/json": {
          "schema": {"type": "object", "additionalProperties": false, "properties": {"done": {"type": "boolean", "description": "Whether it is done"}}},
          "example": {"done": false}}}},
        "responses": {
          "200": {"description": "The chore as it is now", "content": {"application/json": {
            "schema": {"$ref": "#/components/schemas/Chore"}, "example": {"id": "c1", "what": "Feed the cat", "done": false}}}},
          "500": {"description": "The change couldn't be kept", "content": {"application/json": {
            "schema": {"$ref": "#/components/schemas/Error"},
            "examples": {"not_saved": {"x-failure": "X2", "summary": "The page says nothing was saved", "value": {"error": {"code": "not_saved", "message": "Nothing was saved"}}}}}}}
        }
      }
    }
  },
  "components": {"schemas": {
    "Chore": {"type": "object", "required": ["id", "what", "done"], "additionalProperties": false, "properties": {
      "id": {"type": "string", "description": "Names the chore"}, "what": {"type": "string", "description": "What to do"}, "done": {"type": "boolean", "description": "Whether it is done"}}},
    "Error": {"type": "object", "required": ["error"], "additionalProperties": false, "properties": {"error": {
      "type": "object", "required": ["code", "message"], "additionalProperties": false, "properties": {
        "code": {"type": "string", "description": "Which failure it is"}, "message": {"type": "string", "description": "What happened, in plain words"}}}}}
  }}
}
```

- It is valid OpenAPI 3.1, and each operation has an `operationId`, a `summary`, an `x-part` (the part of the service that answers it) and at least one of `x-requirements` (what it is for).
- `info.title` is the service. Each `x-part` is one of its parts that a numbered HTTP arrow comes into, and each such part has an operation.
- Every requirement and every `x-failure` named is there, and every pair in a `rests` is good: one of `wants.json`'s `wants`, or a quote of a comment or answer about the technical design, exactly, and not listed as replaced.
- `x-choices`: a choice every endpoint shares that could have gone another way, with its `rests`, in design-system's form: `{"choice": "<the choice>", "rests": [{"word": "W1", "quote": "<their exact words>"}, {"requirement": "A1"}, {"stack": true}, {"default": "<why>"}, {"question": "Q1"}]}`.
- A path names a thing, not what is done to it, and a collection is plural.
- GET takes no body. POST is on a collection. PUT, PATCH and DELETE are on one thing. Each field of a PATCH is optional, each of a PUT required.
- GET, PUT and PATCH answer 200, POST 201, DELETE 204 with no body. 404 only where the path names something by its id, 409 only where something would change, 422 only where something is sent.
- Every failure answers in the `Error` shape, each example's `code` is its key in `examples` and its `summary` is what the person sees, and one code always has one status. An example has an `x-failure` exactly when its status is 500 or above: a failure that comes from one of the technical design's `X<n>`, which its example names.
- Every body has an example, and every example fits its schema. An object allows no field it doesn't list.
- Every field, parameter, code and `operationId` is snake_case.
- No ruled-out term is in it.
- `<out>/system.html` is no older than the files it is made from. The hook looks only at those beside it.

## Think

- What does this call change?
- Then which method means that change: making, changing part, replacing, taking away?
- What does the caller see when it fails, and which status and code says so?
- Which requirement does this endpoint serve, and which part's rule does it carry out?
- Is this comment a change to the API, or a question back?

## Act

1. Check each input against `## In`. Run `words approved <words> --step design-app <design>/board.json <design>/screens` first. Write nothing while one is missing or short or the design isn't approved, and reply a `Missing:` line for each that applies; this holds when revising too.
2. Reply every line that applies, as this table says when things are missing or change:

   | What happens | What the skill replies |
   | --- | --- |
   | The API needs something the design lacks: a thing nobody keeps, a part nobody has, a call between parts | `Missing: system: a part that keeps who did each chore; the Today's chores screen shows it`. Nothing is written. design-system runs with this line as its `needs`, then this skill runs again |
   | A later step lacks an endpoint, a field or a failure of this service | It is run with that step's lines as `needs`, and writes what they ask for and what that forces |
   | A later step finds that nothing can cause a failure | It is taken out |
   | A `needs` line this API already meets | `Took:` says which endpoint, and nothing changes |
   | A `needs` line about another service, or about a part or a box | Left alone |
   | `open-system.json` is there | `Missing: system: an answer to Q1` |
   | Nothing calls the service | `Missing: service: one that a numbered HTTP arrow ends at; chores-site has none`. Nothing is written |
   | The design isn't approved as it is now | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A screen shows something no requirement or part covers | `Missing: requirements: <what the screen shows>` |
   | A comment on an endpoint could mean two things | `Q1: "too much" on GET /chores: fewer fields, or fewer chores at once? Pick: Fewer chores at once` |
   | A comment on something that isn't an endpoint | Left alone: design-system answers it |
   | The design changed | Only what the change forces |

3. The service is a `service` box of `system.json`, and a numbered arrow over HTTP that ends at it, one whose `how` names HTTP or HTTPS as a word, brings calls in; without one it has no API.
4. Start from the screens: what does each show and send that this service holds? Those are the fields.
5. Name the things first: what each endpoint is about, and whether each is a collection, one of it, or one thing of its own; something reached through a thing sits under it. The path names the thing, the method says what is done.
   - An action on many things that has to be undone is a thing it makes, such as a batch, which a DELETE takes away.
   - Choosing and ordering a list are query parameters on it.
6. Each failure says what the person sees, not what went wrong inside.
   - A failure is listed only when something people or the app can do causes it, or a part that breaks.
   - An app where nothing takes a chore away has no "that chore is gone".
   - Examples hold believable made-up data.
7. Ask only a choice that is hard to undo (changing it later would mean changing every caller, or moving people's data), that nothing settles (no requirement, answered question or way the callers are shipped does) and that the owner would care about, and each comment that asks, merging those about one choice, after `/skillz:settle-question`: `Q1: Will anyone else's app use this? Then its paths need a version from the start. Pick: No`.
   - **Never asked**: the shape of a path, a status, a field's name, or how choosing and ordering a list works.
8. Settle every question together, each in its own subagent (sonnet, low effort) that runs `/skillz:settle-question` with a line each for `question=`, what must be chosen and what the work can't do until it is, `work=` the API of the service, the paths of `requirements`, `design`, `system` and `wants`, and `words=`. What it returns:
   - `settled`: write the answer in, resting on the ids it names.
   - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
   - `question`: ask it, with the pick given.
   - `returned`: add what its `Lacks:` line names, and run it once more. Run a `New question:` it gives once too, when the output depends on it, and none that those give.
   - When it can't run, or returns a question twice, ask the question with a pick of your own.
9. Revising changes what each comment or change asks for and what it forces elsewhere, and keeps every endpoint, field and code no comment or change touches.
10. Write `<out>/api-<service>.json` and, while something is asked, `<out>/open-api-<service>.json`.
11. Make the page again with design-system's `page.html`, and name it `Page: <out>/system.html`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/../design-system/page.html <system> <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-<service>.svg apis[]=<out>/api-<service>.json
    ```

    - Give each drawing and each API that is there, Level 1 first, then each service in order, and `questions=<out>/open-api-<service>.json` while it is there.
    - design-system's `page.html` shows, in the card of each part that answers calls:
    - what every call shares: the choices and the one failure shape;
    - a card for each endpoint: its method and path, what it is for, what is sent and what comes back as tables, each with its example, then each failure, its code and what the person sees.
    - On a phone nothing scrolls sideways.
    - Each endpoint's card is titled `<service> API: <METHOD> <path>`, so a comment says which skill it is for.
12. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_api.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
