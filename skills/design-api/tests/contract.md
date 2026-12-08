# design-api contract (draft)

What design-api reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. design-api writes the API of one service other parts call, when design-system calls it, once per service a Level 1 arrow brings calls into (owner, December 8th, 2026, on the system page's Routes: "that API doesn't look restful at all. I think we are starting to get into the need for a separate sub-skill specifically for api design", and "yes" to the proposal that set out this skill). design-api owns the shape of each endpoint; design-system owns the levels, the components, the data and how it runs, and shows the API on its page. It is built like the other rebuilt skills: only from what stands, no fixed list of concerns, every reply item a fixed line printed by `scripts/finish.py`.

## Reads

- `<system folder>/data/system.md`, from design-system: Level 1 (a numbered arrow ending at the service) and the service's Level 2 (its components, `Owns:` rules with requirement ids, the numbered arrow carried to the component that takes the calls).
- The service's name, as Level 1 names it.
- `<system folder>/data/decisions.md`: the owner's questions on how the app is built, answered and open.
- `<requirements folder>/data/requirements.md`, from write-requirements.
- `<design folder>/round-<N>/`, the approved round, from design-app: `board.md`, `screens/` (where each field comes from), `stands.md` (its `## Ruled out` terms).
- The `skillz:settle-question` skill.
- When revising: the API as it left it, the date, and the owner's comments, `<system folder>/comments.md`: `### <section, box or endpoint>` then the words as given.

## Writes, in `<system folder>/data/`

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
  Each line sits as shown less the two spaces the block adds: the endpoint blocks are design-system's form of December 8th, 2026 (a component at the margin, its endpoints two spaces in, their parts four, their fields and failures six), so design-system's page shows each endpoint as a tab, with three additions: the Response gives its status, `Response (<status>):`; a failure gives its code, `<status> `<code>`:`; an example is `none.` exactly when its part is. An endpoint is an HTTP route, `<METHOD> <path>`, its query parameters after `?`, or a command or a function; a request field `{<name>}` in the path goes in the path and is required, one after `?` in the query, any other in the body.
  The shared rules the owner approved (December 8th, 2026), each checked by `check-api.py` on every HTTP route: paths name things, never actions (`paths:`: a segment whose last word is an action word, or whose first is and whose last isn't plural, fails; the action words are the checker's own list); collections plural (`paths:`: a path some route continues with `/{<id>}`, or that a POST creates in, ends in a plural word); methods by meaning (`methods:`: a GET with a body field; PUT, PATCH or DELETE on a collection rather than one thing; POST to one thing; a PATCH field required; a PUT field optional; one method and path twice); statuses as they apply (`statuses:`: GET, PUT and PATCH answer 200, POST 201, DELETE 204; a 204 has no body and only a 204; a failure 400 or above; 404 only with an `{<id>}` in the path; 422 only where something is sent; 409 never on a GET); one error shape for every failure (`errors:`: one `Shape:`, a JSON object of its declared fields holding a declared code; each failure's code declared with its status; each declared code used); query parameters for choosing and ordering (a GET's fields are in its path or query: `methods:`; each query parameter a declared field: `examples:`). Examples use only declared fields and every required one (`examples:`). Each endpoint rests on requirement ids, each rule on ids, a question, the owner's words or a default with its reason (`rests:`, real ids and questions only). The API joins system.md (`service:`): its title the service, a Level 1 service a numbered arrow ends at; each component line a component of its Level 2 that a numbered arrow comes into, and each such component with a line and an endpoint; each endpoint once. No `## Ruled out` term (`term:`). Every field, shape field, example key, path `{<name>}` and query name is snake_case (`names:`; the owner, November 19th, 2026: "snake_case for every JSON field, browser-facing APIs included"). `## Rules` holds a line only when the API needs it: no fixed list.
- `decisions.md`: a question for each choice about the API that is hard to undo and nothing settles, with a pick, the next free id, a rule resting on it as `Q<n> picked`; every other question kept as it was.
- `decide.html` (write-requirements' `decisions.py page`).
- When revising: `changes.md`, a line added per comment acted on, `- "<the comment's words, as given>": <what changed>`.

## Returns

When an input is missing: nothing written, one `Missing: <input>: <what it must contain>` line each. When no numbered arrow of Level 1 ends at the service: nothing written, `Missing: <system folder>/data/system.md: a Level 1 arrow bringing calls into <service>`.

Otherwise, the lines `scripts/finish.py` prints: `File: <system folder>/data/api-<service>.md`; each open question a rule rests on `Q<n>: <Question> Pick: <Pick>`; each component `<component>: <its endpoints, comma-separated>`; `check-api.py: <its last line>`; `Ready: yes|no`.

## How design-system uses it

design-system calls design-api for each service a Level 1 arrow brings calls into, after its Level 2 and before its finish. Its `check-system.py` runs `check-api.py` on each API (its FAILs under `endpoints:`, its `rests:` and `term:` FAILs under those kinds), fails a service called with no API, an API of a service not called, and any HTTP route in system.md; it reads the APIs' rests for its `decisions:` and `--ids` checks and their quotes for its `quote:` and `tech:` checks. Its `system_page.py` shows each API in the card of the component serving it: the rules, the error shape and codes, then one tab per endpoint.
