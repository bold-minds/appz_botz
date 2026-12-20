---
name: design-api
description: Design the interface of one service, working from the technical design, the requirements and the screens. A service called over HTTP gets an OpenAPI document with every call it accepts, what each returns, how each can fail and an example. A service used some other way, such as by commands, functions, events or files, gets a list of each of those with what it takes and what it returns. Use it for each service in the technical design that something else calls, and again when that service changes or someone comments on its interface.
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
| `wants` | `wants.json`. The `sorted.json` next to it must show that everything the owner has said has been sorted, apart from comments and answers on the technical design and its APIs, and that nothing is waiting on an answer. Approvals are never sorted, so a `through` before the last approvals is up to date |
| `design` | The design folder, approved by the owner in its current state. The API's fields come from what each screen shows and sends |
| `requirements` | `requirements.json`, with no `open-requirements.json` next to it |
| `system` | `system.json`, with no `open-system.json` next to it. Give the file rather than its folder, because this skill writes into that folder |
| `service` | The service's folder name, such as `chores-program`. A numbered arrow must point to it, either over HTTP, which means the arrow's `how` mentions HTTP or HTTPS, or some other way, which means the arrow has `calls` |
| `notes` | The same notes design-system gets, from `words notes <words.json> --step design-system`, because both skills share one page |
| `needs` | A file with the same `Missing: system:` lines design-system gets. Usually there are none |
| `out` | `system/`. If an `api-<service>.json` is already there, it is the latest version |

Typed: `/appz:design-api words=words.json wants=wants.json design=design requirements=requirements/requirements.json system=system/system.json service=chores-program notes= needs= out=system`

## Out

The skill replies in one of these ways and says nothing else:

- `Wrote: <out>/api-<service>.json`, or `Wrote: <out>/interface-<service>.json` for a service reached some other way, then `Page: <out>/system.html`, then a `Took: <what it chose>. Why: <why>` line for each default it chose.
- `Nothing to change: <out>/api-<service>.json`, or the interface's file, then the `Page:` line, when nothing needs to change. The page is still rebuilt, and the API or interface is still checked as usual.
- `Missing: <input>: <what it must hold>`, one line per problem. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line per question. Questions come either on their own or after the `Page:` line.

The same questions also go in `<out>/open-api-<service>.json`, each with the reason for its pick. The file must match `${CLAUDE_SKILL_DIR}/open-api.schema.json`, and its title is the service's name followed by `: the API`. It contains exactly the questions in the reply. Delete it once they are all answered; when nothing is being asked, the file shouldn't exist.

An interface is the way a numbered arrow reaches a service, and it can be anything: HTTP routes, commands, functions, events, files or something else. A service a numbered arrow reaches over HTTP gets `<out>/api-<service>.json`. A service that a numbered arrow with `calls` reaches, such as a command-line tool, a library or a worker that listens for events, gets `<out>/interface-<service>.json`, which follows `${CLAUDE_SKILL_DIR}/interface.schema.json`. Not everything we build has a screen or an HTTP API, so the file only asks for what every interface has:

- `title` is the service's name, spelled exactly as it is on the service's box in `system.json`.
- `choices` are the choices that apply to the whole interface, each with what it's based on, in the same form as the API's `x-choices`. The list can be empty.
- `calls` has an entry for each way the service is used, such as a command, a function, an event or a file. Each entry gives its `name` as it's typed, called or written, a `summary` of what it does, its `inputs`, and what it `returns`.
- An entry can also give its `kind` in a word or two, such as `command`, `function`, `event` or `file`, the `part` that handles it, the `requirements` it serves, its `failures`, and an `example` with what comes back. Give its requirements whenever it serves one, so that plan-tasks and write-code can trace the entry back to what it's for.
- Each input has its name and what it contains. It can also say what kind of value it is, and whether it's always given.
- Each failure has a `code`, and can say what the caller `sees`. A failure that comes from one of the technical design's failures gives its id as `failure`.
- When an entry gives its part, a numbered arrow with `calls` points to that part.
- The interface never uses a term that `wants.json` rules out.

The rest of this section is about the API.

`<out>/api-<service>.json` is an OpenAPI 3.1 document in JSON. Our own fields, the ones that start with `x-`, must match `${CLAUDE_SKILL_DIR}/api.schema.json`.

- `info.title` is the service's name, spelled exactly as it is on the service's box in `system.json`.
- Each operation has an `operationId`, a `summary` and the two fields below.
- `x-part`: the part of the service that handles the call. It must be a part that a numbered HTTP arrow points to, and every part like that must handle at least one operation.
- `x-requirements`: the ids of the requirements the call serves. There must be at least one.
- `x-choices`: the choices that apply to every endpoint and could have gone another way, such as leaving the version out of the paths. Each entry has the `choice` and a `rests` field that lists what the choice is based on.
- Each entry in `rests` is one of these:
  - the owner's words, as a `word` id and an exact `quote`. The quote has to be one of the wants in `wants.json`, or come from a comment or answer on the technical design. It can never be words that `wants.json` lists as replaced. When the owner said one yes to something long, such as a whole page, several wants quote that same yes, and each says in `agreed` which part of the page it comes from. Copy a want's `agreed` along with its quote, so a part the owner changes later doesn't take the rest of the page with it.
  - a `requirement` id.
  - `stack`: the choice comes from a part of the stack every app uses.
  - a `default` with the reason for it, used when nobody has said anything about the choice and it is easy to change.
  - a `question` id, while that question is still being asked. The question must also be in the reply.
- Every failure responds with the `Error` schema, `#/components/schemas/Error`: an `error` object with a `code` and a `message`.
- A failure's examples go under `examples`. Each example's key is its code, and its `summary` says what the person sees.
- `x-failure`: in a failure's example, the id of the technical design's failure it comes from, such as `X2`. Every example with a status of 500 or above has one, and no other example does.
- A path names a thing, never an action on it. Collections have plural names.
- A GET has no request body. A POST goes to a collection. PUT, PATCH and DELETE go to a single thing.
- Every field of a PATCH body is optional. Every field of a PUT body is required.
- GET, PUT and PATCH return 200. POST returns 201. DELETE returns 204 with no body.
- Each failure has its own specific status of 400 or above, never `default` and never a range like `4XX`.
- Use 404 only when the path identifies something by its id, 409 only on a call that changes something, and 422 only when the call sends something.
- An error code always goes with the same status.
- Every body has an example, and every example matches its schema.
- Every object schema sets `additionalProperties` to false, so it rejects any field it doesn't list.
- Every field, parameter, code and `operationId` is snake_case.
- No object has the same key twice.
- The API never uses a term that `wants.json` rules out.
- `<out>/system.html` is rebuilt after the last change to any file it shows.

## Think

- What does this call change?
- Which method fits that change: creating, changing part of something, replacing it, or deleting it?
- What does the caller see when the call fails, and which status and code tell them?
- Which requirement does this endpoint serve? Which part's rule does it carry out?
- Is this comment asking for a change to the API, or does it need a question back?

## Act

1. Check each input against `## In`, starting with `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the design hasn't been approved in its current state, don't write anything, and reply with a `Missing:` line for each problem. This applies when revising, too.
2. When something is missing or has changed, reply as the table below says, with every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The API needs something the technical design doesn't have: data that no part stores, a part that doesn't exist, or a call between parts | `Missing: system: a part that keeps who did each chore; the Today's chores screen shows it`. Nothing is written. design-system runs with this line as its `needs`, and then this skill runs again |
   | A later step needs an endpoint, a field or a failure that this service doesn't have yet | That step's lines arrive as `needs`. Add what they ask for, and anything else that change requires |
   | A later step finds a failure that nothing can cause | Remove the failure |
   | A `needs` line that the API already satisfies | `Nothing to change: <out>/api-<service>.json`, `Page: <out>/system.html` and `Took: <the endpoint that meets it>. Why: <how it meets it>` |
   | A `needs` line about another service, or about a part or a box | Leave it alone |
   | A question is still open in the technical design | `Missing: system: an answer to Q1` |
   | Nothing calls the service | `Missing: service: one that a numbered arrow ends at, over HTTP or marked with calls; chores-site has none` |
   | The design hasn't been approved in its current state | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A screen shows something that no requirement or part covers | `Missing: requirements: <what the screen shows>` |
   | A comment on an endpoint could mean two things | `Q1: "too much" on GET /chores: fewer fields, or fewer chores at once? Pick: Fewer chores at once` |
   | A comment on something that isn't an endpoint | Leave it alone, because design-system answers it |

3. Start from the screens. Whatever each screen shows or sends that this service stores becomes a field. For an interface, start from the numbered arrows with `calls` that end at the service. Each thing that passes along them becomes an entry, named the way that kind of thing is usually named, and steps 4 to 6 don't apply. Add the part that handles an entry, its failures and an example only where they're useful.
4. Name the things first. Each one is a collection, a single item in a collection, or a thing that stands on its own. The path names the thing, and the method says what is done to it.
5. When an action on many things has to be undoable, make it a thing of its own, such as a batch, and let a DELETE remove it.
6. Filtering and sorting a list are done with query parameters on that list.
7. Each failure describes what the person sees, not what went wrong internally.
8. Only list a failure when something a person or the app does can cause it, or when a part breaks. For example, if nothing in the app can delete a chore, there is no "that chore is gone" failure.
9. Fill the examples with believable made-up data.
10. Only ask about a choice that is hard to undo, that nothing already settles, and that the owner would care about. A choice is hard to undo when changing it later means changing every caller or moving people's data. Also ask a question when a comment asks something. Ask in the owner's terms and in plain words, with an example from their app, never in the terms of HTTP, a library or a tool. For example: `Q1: Will anyone else's app use this? Then its paths need a version from the start. Pick: No`.
11. Never ask about the shape of a path, a status, a field's name, or how filtering and sorting a list work.
12. Before asking anything, try to settle each question with `/skillz:settle-question`, starting them all at the same time. Give each one these lines:
    - `question=`: what needs to be chosen, and what the work can't do until it is.
    - `work=`: the paths of `requirements`, `design`, `system` and `wants`, plus `<out>/api-<service>.json` if it exists.
    - `words=`.

    What to do with each result:
    - `settled`: write the answer in, with its `rests` pointing to what the result cites.
    - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
    - `question`: ask it, with the pick the result suggests.
    - `returned`: add what its `Lacks:` line lists, and run it once more. If it comes back with a `New question:` that the API depends on, settle that one too, but don't settle any further new questions it raises.
    - If it can't run, or returns the question twice, ask the question yourself with your own pick.
13. When revising, change only what a comment or a change asks for, plus anything that change requires. Leave every other endpoint, field and code as it was.
14. Write `<out>/api-<service>.json`, or `<out>/interface-<service>.json` for a service reached some other way. While any question is open, also write `<out>/open-api-<service>.json`.
15. Rebuild the page with design-system's `page.html`, and report it on the line `Page: <out>/system.html`. Pass in every service's drawing and every API and interface in `<out>`, not just this service's: the Level 1 drawing first, then one drawing per service in the order `system.json` lists them, each `api-*.json` as `apis[]=`, each `interface-*.json` as `interfaces[]=`, and each `open-api-*.json` as `api_questions[]=`. For an app with two services, `site` and `program`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/../design-system/page.html <system> <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-site.svg drawings[]=<out>/level-2-program.svg apis[]=<out>/api-program.json
    ```

16. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_api.py <the file> <input>=<value> ...` directly, never through `python`, because its first line tells the shell how to run it. Quote each value so the shell passes it through exactly as written, apostrophes, backticks and `$` included. Fix whatever it reports until it prints `FAILS: 0`. Then reply with the file's contents word for word, with no code fence and nothing else.
