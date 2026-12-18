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

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it shows every word of the owner's is sorted, except comments and answers on the technical design and its APIs, and nothing is waiting on an answer |
| `design` | The design's folder, approved as it is now. What each screen shows and sends is where the fields come from |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it |
| `system` | `system.json`, with no `open-system.json` beside it. It is the file, not its folder, because this skill writes in that folder |
| `service` | The service's folder name, such as `chores-program`. A numbered arrow over HTTP ends at it: its `how` names HTTP or HTTPS |
| `notes` | The same notes design-system gets, from `words notes <words.json> --step design-system`, because both skills are on one page |
| `needs` | The same `Missing: system:` lines design-system gets, in a file. Usually none |
| `out` | `system/`. An `api-<service>.json` there is the last version |

Typed: `/appz:design-api words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system/system.json service=chores-program notes= needs= out=system`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/api-<service>.json`, then `Page: <out>/system.html`. Then a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/api-<service>.json`, then the `Page:` line, when nothing has to change. The page is still made again, and the API is checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the `Page:` line.

The same questions go in `<out>/open-api-<service>.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-api.schema.json`. Its title is the service's name, then `: the API`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there.

`<out>/api-<service>.json` is an OpenAPI 3.1 document in JSON. The fields of our own, those that start with `x-`, fit `${CLAUDE_SKILL_DIR}/api.schema.json`.

- `info.title` is the service's name, as its box in `system.json` has it.
- Each operation has an `operationId`, a `summary` and the two fields below.
- `x-part`: the part of the service that answers the call. It is a part that a numbered HTTP arrow comes into. Each such part has an operation.
- `x-requirements`: the requirements the call is for, by id. At least one.
- `x-choices`: each choice all the endpoints share that could have gone another way, such as paths that carry no version. Each has the choice, and `rests`: what it stands on.
- What a choice stands on is one of these:
  - the owner's words, as a `word` and its exact `quote`. It is one of `wants.json`'s wants, or from a comment or answer on the technical design. Never one `wants.json` lists as replaced.
  - a `requirement`, by id.
  - `stack`: a part of every app's stack.
  - a `default`, with why, when nobody said and it is easy to change.
  - a `question`, while it is asked. That question is in the reply.
- A failure answers with the `Error` shape, `#/components/schemas/Error`: an `error` with a `code` and a `message`.
- A failure's examples go under `examples`. Each is keyed by its code, and its `summary` says what the person sees.
- `x-failure`: in a failure's example, the technical design's failure it comes from, such as `X2`. An example of 500 or more has one. No other example does.
- A path names a thing, never what is done to it. A collection's name is plural.
- GET sends no body. POST goes to a collection. PUT, PATCH and DELETE go to one thing.
- Every field of a PATCH body is optional. Every field of a PUT body is required.
- GET, PUT and PATCH answer 200. POST answers 201. DELETE answers 204, with no body.
- Each failure has its own status number, 400 or more. Never `default`, and never a range like `4XX`.
- 404 is only where the path names something by its id. 409 is only where something would change. 422 is only where something is sent.
- One code always has the same status.
- Every body has an example, and every example fits its schema.
- Every object schema has `additionalProperties` false, so it allows no field it doesn't list.
- Every field, parameter, code and `operationId` is snake_case.
- No key is written twice in one object.
- The API never uses a term `wants.json` rules out.
- `<out>/system.html` is made after the last change to the files it shows.

## Think

- What does this call change?
- Which method means that change: making, changing part, replacing, or taking away?
- What does the caller see when it fails? Which status and code say so?
- Which requirement does this endpoint serve? Which part's rule does it carry out?
- Is this comment a change to the API, or a question back?

## Act

1. Check each input against `## In`. First run `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the design isn't approved as it is now, write nothing. Reply a `Missing:` line for every problem. This holds when revising too.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The API needs something the design lacks: a thing nobody keeps, a part nobody has, or a call between parts | `Missing: system: a part that keeps who did each chore; the Today's chores screen shows it`. Nothing is written. design-system runs with this line as its `needs`, then this skill runs again |
   | A later step lacks an endpoint, a field or a failure of this service | That step's lines come in as `needs`. Write what they ask for, and what that forces |
   | A later step finds that nothing can cause a failure | Take the failure out |
   | A `needs` line this API already meets | `Nothing to change: <out>/api-<service>.json`, `Page: <out>/system.html` and `Took: <the endpoint that meets it>. Why: <how it meets it>` |
   | A `needs` line about another service, or about a part or a box | Leave it alone |
   | A question is still open in the technical design | `Missing: system: an answer to Q1` |
   | Nothing calls the service | `Missing: service: one that a numbered HTTP arrow ends at; chores-site has none` |
   | The design isn't approved as it is now | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A screen shows something no requirement or part covers | `Missing: requirements: <what the screen shows>` |
   | A comment on an endpoint could mean two things | `Q1: "too much" on GET /chores: fewer fields, or fewer chores at once? Pick: Fewer chores at once` |
   | A comment on something that isn't an endpoint | Leave it alone. design-system answers it |

3. Start from the screens. What does each show and send that this service holds? Those are the fields.
4. Name the things first. Each is a collection, one of a collection, or one thing of its own. The path names the thing. The method says what is done to it.
5. An action on many things that has to be undone makes a thing, such as a batch. A DELETE takes it away.
6. Choosing and ordering a list are query parameters on it.
7. Each failure says what the person sees, not what went wrong inside.
8. List a failure only when something people or the app can do causes it, or when a part breaks. An app where nothing takes a chore away has no "that chore is gone".
9. Fill the examples with believable made-up data.
10. Ask only about a choice that is hard to undo, that nothing settles, and that the owner would care about. It is hard to undo when changing it later means changing every caller, or moving people's data. Ask too about a comment that asks something. For example: `Q1: Will anyone else's app use this? Then its paths need a version from the start. Pick: No`.
11. Never ask the shape of a path, a status, a field's name, or how choosing and ordering a list works.
12. Before asking anything, settle each question with `/skillz:settle-question`. Start them all at once. Give each one a line for each of these:
    - `question=`: what must be chosen, and what the work can't do until it is.
    - `work=`: the paths of `requirements`, `design`, `system` and `wants`, and of `<out>/api-<service>.json` when it is there.
    - `words=`.

    What it returns:
    - `settled`: write the answer in, resting on what it names.
    - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick it gives.
    - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the API depends on, settle that once too. Don't settle the new questions that one gives.
    - If it can't run, or hands the question back twice, ask the question with your own pick.
13. When revising, change only what a comment or a change asks for, and what that forces. Every other endpoint, field and code stays as it was.
14. Write `<out>/api-<service>.json`. While something is asked, write `<out>/open-api-<service>.json` too.
15. Make the page again with design-system's `page.html`, and name it in the line `Page: <out>/system.html`. Give every service's drawing and every API in `<out>`, not only this service's: Level 1 first, then one drawing per service in `system.json`'s order, each `api-*.json` as `apis[]=`, and each `open-api-*.json` as `api_questions[]=`. For an app with two services, `site` and `program`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/../design-system/page.html <system> <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-site.svg drawings[]=<out>/level-2-program.svg apis[]=<out>/api-program.json
    ```

16. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_api.py <the file> <input>=<value> ...` as it is, never through `python`: its first line starts it. Quote each value so the shell keeps it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence and nothing else.
