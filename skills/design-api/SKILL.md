---
name: design-api
description: Write the API of one service other parts call, when design-system calls it, once per service a Level 1 arrow brings calls into - from that service's Level 2 (its components and the rules they own), the requirements it serves, the design's screens (where each field comes from) and the owner's answered tech questions; the API's shared rules (paths that name things, collections plural; each method by its meaning; each answer's status; one error shape for every failure; query parameters for choosing and ordering), then one block per endpoint with its request, response, failures and examples, in design-system's endpoint form so its page shows each endpoint as a tab; checked by script; only a choice that is hard to undo and nothing settles goes to the owner as a question with a pick; revise it from the owner's comments on the API. Use whenever design-system writes or revises a system whose services take calls.
---

# Design API

## In
- `<system folder>/data/system.md`, from `design-system`: Level 1, where a numbered arrow brings calls into the service, and the service's `## Level 2: <service>`, with its components, the rules each owns (`Owns: <rule> (A<n>)`) and the numbered arrow carried to the component that takes the calls.
- The service's name, as Level 1 names it.
- `<system folder>/data/decisions.md`: the owner's questions on how the app is built, answered and open, in the form `decisions.py check` passes.
- `<requirements folder>/data/requirements.md`, from `write-requirements`: each requirement `**A<n>. <sentence>.**`.
- `<design folder>/round-<N>/`, the approved round, from `design-app`: `board.md`, `screens/` (what each screen shows and sends: where each field comes from) and `stands.md` (its `## Ruled out` terms).
- When revising: the API as this skill left it, the date, and the owner's comments on it, from `<system folder>/comments.md`: `### <section, box or endpoint>` then the words as given, as the caller hands them on.

## Out
Written in `<system folder>/data/`:
- `api-<the service's name in lower case, each run of other characters one hyphen>.md`, in this form and no other:
  ```
  # API: <service>

  ## Rules
  - <what it covers>: <the rule, as this API follows it> (<A<n>, …> | <Q<n> picked> | said: "<words>" | default: <why, one line>)

  ## Errors
  - Shape: `<one line of JSON: one failure, as every endpoint answers it>`
    - `<field>` (<type>, required | optional): <what it is>.
  - `<code>` (<status or error>): <when it is answered>.

  ## Endpoints
  - `<component>`: <what it serves>.
    - `<endpoint>`: <what it's for> (A<n>, A<n>).
      - Request: none.
      - Response (<status>):
        - `<field>` (<type>, required | optional): <what it is>.
      - Fails:
        - <status or error> `<code>`: <what the caller sees>.
      - Example request: none.
      - Example response: `<one line of JSON>`
  ```
  Each line sits as shown, less the two spaces the block adds: a component at the margin, its endpoints two spaces in, their parts four, their fields and failures six. `Request:`, `Response (<status>):` and `Fails:` each hold their lines under them or end ` none.`; an example is `none.` exactly when its part is. An endpoint is an HTTP route, `<METHOD> <path>`, its query parameters after `?` (`?<name>=&<name>=`), or a command or a function. A request field named `{<name>}` in the path goes in the path and is required, one named after `?` goes in the query, any other in the body. A field in an object is `<parent>.<field>`, in a list `<list>[].<field>`. Each example is one JSON object holding only the fields its part declares and every required one wherever its parent is; the shape is one failure, holding one of the codes.
  The rules: each path names a thing, never what is done to it, and a collection is plural, one of it by its `{<id>}`; GET reads and changes nothing, POST makes a new thing in a collection, PATCH changes part of one thing (each field it takes optional), PUT replaces one thing whole (each field required), DELETE takes one thing away; GET, PUT and PATCH answer 200, POST 201, DELETE 204 with nothing; a failure is 400 or above, 404 only where the path names something by its id, 409 only where something would change, 422 only where something is sent; every failure answers its status in the one shape, with a code `## Errors` declares for that status, and every code declared is used; choosing and ordering a list is query parameters on the collection; every field, example key, path `{<name>}` and query name is snake_case (lower case, words joined by `_`), browser-facing APIs included. `## Rules` says how this API follows them, and anything else every endpoint shares, each line resting on requirement ids, a question, the owner's words or a default with its reason; a rule exists only when the API needs it.
- `decisions.md`: each choice about the API that is hard to undo and that nothing settles, a `### Q<n>` with a pick, the next free id, which a rule rests on as `Q<n> picked`.
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`.
- When revising: `changes.md`, a line added for each comment acted on, `- "<the comment's words, as given>": <what changed>`.

Returned when an input is missing or the service takes no calls: nothing written, and one line each, each path written exactly as the caller gave it:
- `Missing: <the input as ## In names it>: <what it must contain>`;
- the service takes no calls: `Missing: <system folder>/data/system.md: a Level 1 arrow bringing calls into <service>`.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `File: <system folder>/data/api-<service>.md`; each open question a rule rests on `Q<n>: <Question> Pick: <Pick>`; each component `<component>: <its endpoints, comma-separated>`; `check-api.py: <its last line>`; `Ready: yes` only when the check passes and no question it rests on is open, else `Ready: no`.

## Think
- What does each screen show and send that this service holds? Those are the fields.
- What thing is this endpoint about? Is that thing a collection, one of it, or one thing of its own?
- Does this path say what is done? Then the method says it, and the path names what it is done to.
- What does this call change? Then which method means that change: making, changing part, replacing, taking away?
- Is this an action that makes something, such as undoing a batch of changes? Then what thing does it make, and what takes it away?
- What does the caller see when it fails, and which status and code says so?
- Which requirement does this endpoint serve, and which component's rule does it carry out?
- Is this choice hard to undo: would changing it later mean changing every caller or moving people's data? Does anything already settle it: a requirement, an answered question, how the callers are shipped?
- Is this comment a change to the API, or a question back?
- Does any word here name something `## Ruled out` names?

## Act
`scripts/` is this SKILL.md's folder's; `decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`.

1. Check each input against `## In`; if one is missing, write nothing and return its `Missing:` line, naming `design-system`, `write-requirements` or `design-app` as its maker. If no numbered arrow of Level 1 ends at the service, write nothing and return the no-calls line. Return every line that applies.
2. Read the service's Level 2, the requirements its components' rules name, the board's rows and the screens that show or send what the service holds, `stands.md`'s `## Ruled out`, and every answered question in `decisions.md`. Revising: read the API as it is and each comment handed on.
3. Name the things the callers ask for from what the screens show and send: each a collection, one of it, or one thing of its own. An action on many things at once that must be undone is a thing it makes (a batch), which a DELETE takes away. A list's choosing and ordering are query parameters on its collection. Something reached through a thing sits under it.
4. Write `## Endpoints`: for each component a numbered arrow carries calls into, its line, then one block per endpoint in `## Out`'s form, built from the screens' fields: what it's for with the ids it serves; each request field with where it goes, its type and whether it is required; the response with its status and fields; each failure with its status, its code and what the caller sees; one example request and response with realistic made-up data.
5. Write `## Errors`: the one shape every failure answers in, its fields, and each code the endpoints use with its status. Write `## Rules`: how this API follows the rules in `## Out`, and each other thing every endpoint shares, each resting on what it rests on.
6. Questions: each choice about the API that is hard to undo and nothing settles (such as whether its paths carry a version, when callers ship apart from it), and each comment that asks; merge those about one choice. Settle each with `skillz:settle-question`, in its own subagent (sonnet, low effort), given only the question, what it blocks, "the API of <service>", `stands.md`, `board.md` and `requirements.md`. Write in one that comes back `settled`, resting on the ids it names. The rest are `### Q<n>` in `data/decisions.md` with the next free ids: `Question:` in the owner's words, `Blocks:`, `Pick:` (one named answer), `Why:` (what the pick gives, and the other ways), `Status: open`; the rule that needs it rests on `Q<n> picked`, written with the pick. Keep every other question as it is.
7. Revising: change what each comment asks for; keep every endpoint, field and code no comment touches as it was, and change what it forces elsewhere. Add a line per comment acted on to `data/changes.md`, in `## Out`'s form.
8. Run `python3 scripts/finish.py <system folder> "<service>" <design folder>/round-<N>/ <requirements folder>`: it builds `data/decide.html`, runs `check-api.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - form: put the API in `## Out`'s form;
    - service: name the service as Level 1 does; give each component a numbered arrow carries calls into its line and its endpoints, and no other component;
    - paths: name the thing the call acts on, not the action; name each collection in the plural;
    - methods: put what a GET needs in its path or query; act with PUT, PATCH or DELETE on one thing by its `{<id>}`; POST to a collection; make each field a PATCH takes optional and each a PUT takes required;
    - statuses: answer with the status the method takes; give a 204 no body; use 404, 409 and 422 only where they apply;
    - errors: one shape, its fields declared, holding a code; each failure with a declared code of its status; each code declared used;
    - examples: build each example from its declared fields, every required one in; declare each `{<name>}` as a required request field and each query parameter as a request field;
    - rests: end each endpoint with its ids and each rule with what it rests on; name only real ids and questions;
    - term: take out the `## Ruled out` word.
    It is the last thing run: after any change to the API or `data/decisions.md`, run it again.
9. Return what `## Out` says, not the API: its fixed lines copied from finish.py's last run as printed, never written by hand.
