# design-system contract (draft)

What design-system reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. design-system is the technical design of the whole app, written once, after write-requirements and before plan-milestones (owner, December 7th, 2026: "a tech design for the system as a whole should have come after write-requirements"). It is built like the other rebuilt skills: only from what stands, no fixed lists, every reply item a fixed line printed by `scripts/finish.py`.

## Reads

- `<design folder>/said.md` and its approved round (`check-design.py --approved`): `stands.md`, `board.md`, `screens/`. Not the design's own drawing of how the app runs: since December 8th, 2026 the design draws none (owner: "Design is a UX concern, not a arch concern. ... Its when we get to the tech/system design that we ask these questions."). `stands.md`'s `## For the tech design` holds the owner's words on how or where the app is built or runs, which design-app and write-requirements leave to this skill: every line there is honoured, by a line of `system.md` resting on `said: "<its words>"` or by a question quoting it whose pick follows it (`check-system.py`'s `tech:` check).
- `<requirements folder>/data/requirements.md`, ready (nothing open in its `decisions.md`).
- The app's code, when there is any, and its recorded decisions.
- A folder to write in.
- The `skillz:settle-question` skill, and the `design-api` skill beside it in appz.
- When revising: its own folder as it left it, and `calls.md` / `notes.md` / `comments.md` (`### <section, box or picture>` then the words as given), or newer requirements: the ids `write-requirements` added or changed since the system was written, as the caller names them (a requirement added after the system was written needs a way in). Each named id rests some line of `system.md` (`check-system.py --ids`, through `finish.py --ids`); a question it bears on is rewritten so its pick follows the requirement's words and its Why names each other way with what it costs.

## Writes, in `<folder>/data/`

- `system.md`, in this form and no other:
  ```
  # System: <app>

  ## Level 1: services and infrastructure
  - `<box>` (service | infrastructure | outside): <what it is, in plain words>.
  - (<n>) `<box>` -> `<box>`, <how it crosses: a protocol or a file>: <what crosses>. Fails: <what happens when it fails>.

  ## Level 2: <service>
  - `<component>`: <its one job>. Owns: <each rule it decides, with requirement ids>. Interface: <functions, commands or screens it offers>.
  - (<letter>) `<component>` -> `<component>`, calls | events: <the calls or events that cross>. Fails: <what happens when it fails>.
  - (<n>) `<component>` -> `<Level 1 box>`.

  ## Built with
  - <what>: <the choice> (<A<n>, …> | <Q<n> picked> | said: "<the owner's words>" | default: <why, one line>)

  ## Data
  - `<what is kept>`: <its fields>, kept in `<component>`, for <requirement ids>.

  ## How it runs
  - <how people get, open or update it>: <how> (<requirement ids>)

  ## How it's tested
  - unit, behavior and e2e tests: <how unit tests run for this app>; behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data before each scenario; behavior tests run each scenario's Given/When/Then word for word (<the tools>); e2e tests run the app as people use it (<the tool>)
  ```
  Behavior and e2e tests run against the app's programs, started by Docker Compose (owner, December 10th, 2026, reviewing a pull request: "When it comes to behavior/integration tests I'm more accustom to running the services via a Docker compose and then running the test against the real web server", then "lgtm" to the pick): one `compose.yaml`, a program restarted on empty data before each scenario. An app with no program that keeps running (a command-line tool) says `behavior and e2e tests run the built command, an app with no program that keeps running` where the Compose clause goes (`check-system.py`'s `tested:` check holds both forms).
  The test layers are the owner's: unit, behavior and e2e (the earlier layer names are retired). Behavior tests are Gherkin: each story scenario's Given/When/Then copied word for word into `.feature` files, run by a Gherkin runner suited to what is built (playwright-bdd on a web site, godog in Go); chaos or performance only as an e2e variant a requirement asks for, naming its id (`check-system.py`'s `tested:` check).
  The levels are the owner's (December 8th, 2026: "The top level diagram should be at the level of services and infra, the next level should be components in each service. Every level has communication flows at the appropriate level to the diagram."). Level 1 holds every service we build, the infrastructure they run on or keep data in, and each outside thing they use; its arrows are numbered 1, 2, 3, … in turn, each naming how it crosses (a protocol or a file), what crosses and what happens when it fails. Each Level 1 service has exactly one `## Level 2: <service>`, holding its components; its arrows between components are lettered, each letter once in its level, each the calls or events that cross and what happens when it fails. An arrow that leaves a service keeps its Level 1 number in the service's Level 2, from or to the component that carries it, its other end the Level 1 arrow's (`check-system.py`'s `levels:` check). A component has `Owns:` only when it decides a rule.
  APIs (owner, December 8th, 2026, on the system page's Routes: "that API doesn't look restful at all. I think we are starting to get into the need for a separate sub-skill specifically for api design", then "yes" to the proposal): a component a Level 1 arrow comes into serves its service's API; its Interface says in plain words what the API offers, and the endpoints are `design-api`'s (its `tests/contract.md`), one file per service a numbered Level 1 arrow ends at, `data/api-<the service's name, lower case, each run of other characters one hyphen>.md`: the API's shared rules, its one error shape, and one block per endpoint under the component serving it. design-system calls design-api for each such service after its Level 2s, hands on the comments that are the API's, and keeps its Level 2 in step with the API (the lettered calls name what the endpoints ask of each component). design-api owns the shape of each endpoint; design-system owns the levels, the components, the data and how it runs. `check-system.py`'s `endpoints:` check: each service a numbered Level 1 arrow ends at has its API, passing design-api's `check-api.py` (its FAILs given under `endpoints:` with the file's name, its `rests:` and `term:` FAILs under those kinds); no API of a service no arrow ends at, or of no service; no HTTP route named in system.md, and no line indented under another (`form:`). The APIs' rests count for the `decisions:` check (a question only an API rule rests on is rested on) and for `--ids`; their quotes are held by `quote:` and `tech:`, their examples' and error shape's JSON never read as a quote. Endpoints as tabs (owner, December 8th, 2026, 6:23am, on the system page's Routes: "i actually want to see the routes section to have tabs in it with each tab being a separate endpoint and seeing the request/response structure and example"): on the page, the serving component's card shows the API's rules with what each rests on, its error shape laid out and its codes, then its endpoints as tabs, one per endpoint, its method and path on the tab, less its query (the ARIA tab pattern: `role=tablist`, `tab`, `tabpanel`, the arrow keys, Home and End), each panel its request (each field's place, the path or the query, beside its name) and its response with its status, as tables, each with its example laid out as code, then how it fails, each status with its code; one small script written in the page and nothing fetched; the tabs wrap on a computer and scroll sideways on a phone; light and dark.
  Every box is named in plain words for what it is to the owner (owner, December 8th, 2026, on a box named for a phone platform's own feature: "what the heck is 'share sheet'????"), the tech it is built with in what it is; the drawings draw exactly the names system.md gives (the `diagram:` check), so a box can't take a name system.md doesn't give it. Whether a name is plain is read by a person.
  plus one drawing per level, drawn by hand as SVG, never Mermaid: `level-1.svg`, and `level-2-<the service's name in lower case, each run of other characters one hyphen>.svg`. Each draws every box its level names and no other (a Level 2: its components, and each Level 1 box its numbered arrows reach), each box's name as `<text class="box">`, and marks every arrow its level has and no other, its number or letter as `<text class="arrow">`.
  Every line rests on requirement ids, an answered question, the owner's words kept for the tech design (`said: "<words>"`), or a default with its reason; a Built with line names, for each job, the widely used library (or the framework's own feature) as its default, and code of our own (`of our own`, `hand-written`) rests on a requirement, a question's pick or the owner's words, never on a `default:` (December 10th, 2026, the owner, reviewing a pull request: "it seems like we are not leaning into using popular libraries or all the features we should from libraries we are already using"; the `rests:` check fails a choice of our own code on a default, and reads no other wording, so "nothing to add" for a browser feature passes); nothing uses a `## Ruled out` term of stands.md or rests on a `## Replaced` line; no fixed list of concerns (a line exists only when the requirements or the design need it). Each rule sits in exactly one component. Data is kept in a component. A choice that is hard to undo (the language, where data is kept, an outside service, how it is installed) is a question with a pick, never a default.
- Each API, `api-<service>.md`, written by design-api.
- `decisions.md` and `decide.html` (write-requirements' `decisions.py`): only the hard-to-undo choices the requirements and design don't settle, each with a pick; design-api's questions join them.
- When revising: `changes.md`, `- "<the call's line, the note or the comment's words, as given>": <what changed>`, and `- "A<n>. <its sentence>": <what changed>` per newer requirement.

## Returns

When an input is missing, the design isn't approved or the requirements aren't ready: nothing written, one `Missing: <input>: <what it must contain>` line each.

Otherwise, the lines `scripts/finish.py` prints: `Files: <folder>/data/`; `Publish: …` (what the owner sees, per Q2 below); each open question `Q<n>: <Question> Pick: <Pick>`; each service `<service>: <its components, comma-separated>`; `check-system.py: <its last line>`; `Ready: yes|no`.

## Settled

- The owner sees the system design (December 7th, 2026: "I do want to see the tech design"): `system.html`, built by `scripts/system_page.py` from `system.md` and its drawings in the plan page's look: Level 1, then each Level 2, each picture followed by its flow table (each arrow's number or letter, its ends, how it crosses, what crosses, what happens when it fails), each Level 2's components with what each does and owns, then what it's built with, what data is kept where, how it runs and how it's tested; the drawings shown as `<img>` data URLs, where nothing inside them runs; she comments on it, and comments come back as `comments.md`. The hard-to-undo choices come to her as questions on the decision page. `Publish: system.html; decide.html with the db capability` when a question is open, else `Publish: system.html; nothing to decide`.
- Mapping each story scenario to its test and cutting a milestone into build tasks is a separate small step, once per milestone, after write-stories and before the build (a default: how the skills hand work to each other is not the owner's call).
