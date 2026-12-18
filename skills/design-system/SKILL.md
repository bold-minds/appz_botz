---
name: design-system
description: Design how a whole app is built - its services, the parts inside each, what passes between them and what happens when that fails - with a drawing for each level, from its requirements and approved screens. Use when an app's requirements are ready and it has no technical design, or when a comment or a later step shows the design has to change.
arguments: [words, wants, design, requirements, notes, needs, repo, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/design-system/scripts/check_system.py --hook'
          once: true
---

# Design system

It makes the design and its drawings. It reads the owner's words on how the app is built from what `requirements.json` sets aside for `system`. A service's API is another skill's, run on its own after this one. This one never runs it.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it says `through` the last of those words that isn't an answer or comment about the technical design, and nothing in `asked` |
| `design` | The design's folder, approved as it is now |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it |
| `notes` | Comments and answers on the technical design, from `words notes <words.json> --step design-system`. None the first time |
| `needs` | `Missing: system:` lines a later step gave, in a file. Most often none |
| `repo` | The app's repo, new or with code in it already. It is read, never changed |
| `out` | `system/`. What is there already is the last version |

Typed: `/appz:design-system words=words.json wants=wants.json design=design requirements=requirements/requirements.json notes= needs= repo=<the app's repo> out=system`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/system.json`, a `Wrote:` line for each drawing, `Page: <out>/system.html`, and a `Took: <the answer>. Why: <the why>` line for each `default` that `/skillz:settle-question` gave and the design took.
- When nothing has to change: `Nothing to change: <out>/system.json`, the page is still made again, and what is there is checked as always.
- `Missing: <input>: <what it must hold>`, a line each, and nothing written.
- `Q<n>: <question> Pick: <pick>`, a line each, alone or under the lines of the first. A pick is one named answer, never two joined by `or` or a `/` between words, but for a path or an address.
- The same questions, with why each pick, go in `<out>/open-system.json`, taken away once all are answered:

```json
{"title": "Chores: the technical design", "questions": [
  {"id": "Q1", "question": "Where does the app run: on the home computer, or on a server you rent?", "pick": "On the home computer", "why": "The owner said it runs at home only; a server costs money each month"}]}
```

`<out>/system.json`, shortened:

```json
{
  "app": "<the app's name>",
  "boxes": [
    {"name": "<name>", "kind": "service", "what": "<what it is>",
     "parts": [
       {"name": "<name>", "job": "<its one job>", "offers": "<what it gives others>",
        "rules": [{"rule": "<what it decides>", "requirements": ["A1"]}]}],
     "arrows": [{"id": "a", "from": "<part>", "to": "<part>", "how": "call", "what": "<what crosses>", "failures": ["X1"]}]},
    {"name": "<name>", "kind": "infrastructure", "what": "<what it is>"},
    {"name": "<name>", "kind": "outside", "what": "<what it is>"}
  ],
  "arrows": [
    {"id": "1", "from": "<box>", "from_parts": ["<part>"], "to": "<box>", "to_parts": [], "how": "<protocol or file>", "what": "<what crosses>", "failures": ["X1"]}
  ],
  "failures": [{"id": "X1", "when": "<what goes wrong>", "then": "<what the other side sees>"}],
  "built_with": [
    {"job": "<what the app needs done>", "service": "<box>", "library": "<library, or null>", "choice": "<what is chosen>", "rests": [{"word": "W1", "quote": "<their exact words>"}]}
  ],
  "kept": [{"what": "<thing kept>", "fields": ["<field>"], "part": "<part>", "requirements": ["A1"]}],
  "runs": [{"what": "<what people do>", "how": "<how>", "rests": [{"requirement": "A1"}]}],
  "start": {"starter": "<tag>", "repo": "new", "programs": ["<service>"], "site": "<service>", "lacks": []}
}
```

- `kind`: `service`, we build it; `infrastructure`, we run on it or keep data in it; `outside`, someone else's.
- Only a service has `parts` and `arrows`.
- Boxes and parts share one set of names, each used once.
- Arrows between boxes have numbers, arrows inside a service have letters, and no id is there twice.
- Ids and names are kept when it is revised.
- `from_parts` and `to_parts` say which parts carry a numbered arrow, empty exactly when that end isn't a service.
- `how` is the protocol or the file between boxes, `call` or `event` inside a service.
- Every arrow names at least one failure.
- The same failure may be named by several arrows: what goes wrong is listed once, where it starts, and an inner call that fails only because something further out failed names that failure, not a new one.
- `rests` holds what a choice stands on: `{"word", "quote"}`, the owner's exact words; `{"requirement": "A1"}`; `{"stack": true}`, a part of every app's stack below; `{"default": "<why>"}`, when nobody said and it is easy to change; `{"question": "Q1"}`, written by the pick while that question is open.
- Name only requirements and questions that are there.
- A pair is good when it is one of `wants.json`'s `wants`, or quotes a comment or answer about the technical design, and isn't listed as replaced.
- `library` is `null` when it is our own code, and then it rests on a requirement, a question's pick or the owner's words, with why no library or framework feature fits; a `default` alone isn't enough, and "nothing to add" is no reason to write it ourselves.
- `start` is what the repo needs before any feature, from reading it: `starter` is the tag of bold-minds/starter the app starts from, its newest; `repo` is `new` when it has no code yet, else `existing`; `programs` and `site` are the services made from the starter's, each by its folder name, the name its drawing has (`Chores program` is `chores-program`), and none that the repo has already; `lacks` lists, for an existing repo, each thing of the start it doesn't have, such as its checks on GitHub.
- When an existing repo has all of it, `start` is empty, and the plan has no milestone 0.

**The drawings**, SVG drawn by hand: `<out>/level-1.svg`, the boxes and numbered arrows; `<out>/level-2-<service>.svg` for each service (its name in lower case, each run of other characters one hyphen), its parts, its lettered arrows, and the box at the other end of each numbered one.

- Each draws every box and arrow its level names and no other; a service's drawing holds its parts inside its boundary and, dashed, each box its numbered arrows reach, with each arrow's id beside its line, never on it.
- Each box or part is `<g data-part="<its name>">` holding a shape and its name as text, with no colour of its own.
- Each arrow is `<g data-arrow="<its id>">` holding a line and its id in a small circle beside it.

`<out>/system.html`, made again after the last change to `system.json`, a drawing, an API or a file of open questions, so that no file it is made from is newer than it. No API is there for a service no numbered arrow over HTTP ends at.

## Think

- Could two parts each think a rule is theirs?
- Is this choice hard to undo: would changing it later mean rewriting code or moving people's data?

## Act

1. Check each input against `## In`. Run `words approved <words> --step design-app <design>/board.json <design>/screens` first. Write nothing while one is missing or short, the design isn't approved or the requirements aren't ready, and reply a `Missing:` line for each that applies; this holds when revising too.
2. Reply as this table says when things are missing or change:

   | What happens | What the skill replies |
   | --- | --- |
   | The design isn't approved as it is now | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A question of the requirements is open | `Missing: requirements: an answer to Q2` |
   | A screen has no requirement, so the list is behind the design | `Missing: requirements: what the People screen is for` |
   | A screen can't work as drawn | `Missing: design: <what it would have to show, and why>` |
   | design-api or a later step lacks something | It is run with that step's lines as `needs`, changes what that asks for and what it forces, and replies as always. The APIs of the services it changed are then run again |
   | Anything changes after the owner approved | It is made to fit. The approval no longer holds, and the owner approves again once the APIs fit too |
   | A `needs` line the design already meets | `Took: <where it is>. Why: <why nothing changes for it>`, and nothing changes |
   | A comment could mean two things | `Q1: "too many boxes" on Level 2, Chores program: fewer parts, or a simpler drawing? Pick: A simpler drawing` |
   | A comment or a `needs` line on an endpoint | Left alone: design-api takes the same notes and the same lines, and answers it |
   | A new or changed requirement | It gets a home. A part it no longer needs is taken away |
   | Cut off partway | Typed again, it reads the answers to `open-system.json` from `words.json` and goes on |

3. Data is JSON. Nothing is read out of markdown.
4. The stack is every app's: Go with Fiber on the back end; TypeScript with Astro on the front, and Svelte where a page needs it; Tailwind for the look. A want that says otherwise wins. A choice of the stack rests on `{"stack": true}`, and one a want changes on that want.
5. **Never asked**: the language, the framework (the stack above is taken, not asked), a library that is easy to swap, how it is tested, how many parts a service has.
6. Two levels. The first says what runs where and what crosses between. The second says what is inside each service.
7. Level 1 holds every service we build, the infrastructure they run on or keep data in, and each outside thing they use, each with what it is and, for a service, what it is built with; its arrows are numbered 1, 2, 3, … as they come.
8. A box's name is what it is to the owner, in plain words, never a product's own term for it; the technology goes in what it is.
9. For each pair that talk, one numbered arrow: how it crosses (the protocol, or the files), what crosses, and what happens when it fails. A failure says what the other side sees. What crosses is said in words, and no endpoint is named here.
10. Level 2, for each service: one part per job, each with the rules it decides, each rule with the requirement ids it serves; a screen belongs to the part that serves it. One job a part, and each rule decided in one part only.
11. Give each part what it offers others: functions, commands or screens. Only a service a numbered arrow over HTTP ends at, one whose `how` names HTTP or HTTPS as a word (`HTTP with JSON, on the laptop`), has an API: the part that arrow comes into serves it, its `offers` says in plain words what the API offers, and each endpoint is `design-api`'s, in that service's API file. A site people open has none.
12. For each pair of parts that talk, one lettered arrow: the calls or events that cross, and what happens when it fails. Carry each numbered arrow of the service from or to the part it starts or ends at, by `from_parts` and `to_parts`.
13. For each thing kept, its fields, the one part that keeps it and the ids that need it.
14. A thing is there because a requirement or the design needs it, never from habit; there is no list of concerns to fill in.
15. For each job the app needs done (sending mail, keeping settings, a date, a cache), use the framework's own feature first, then the widely used, maintained library, then our own code, and that only when a requirement, a question's pick or the owner's words ask for it; never a reader, parser or helper of our own as a default.
16. A job in `built_with` that needs a tool names the widely used one.
17. `runs` holds one line for each way people get, open or update the app that a requirement needs.
18. Where it runs, whether it needs a server, who else uses it and keeping devices in step are never assumed: what the requirements and the owner's words don't say is asked.
19. Each want set aside for `system` is the owner's word on how or where the app is built or runs: the design holds it word for word and rests on it as `## Out` says; a choice it settles is no question, and one it leaves open is asked with a pick that follows it.
20. Rest each choice on the requirement ids, the question, the owner's words or the default it stands on, and rest a new or changed requirement on the lines it changes. Write each answer into every line that rested on its question.
21. Read `repo`, never changing it, for `start`.
22. Ask only questions that are hard to undo and nothing settles, with what the pick gives and what the other way costs, and settle them all at once first with `/skillz:settle-question`, started together, with a line each for `question=`, what must be chosen and what the work can't do until it is, `work=`, the paths of `requirements`, `design` and `wants`, and of `<out>/system.json` when it is there, and `words=`. Only the hard-to-undo choices go to the owner, never as a default, always as a question with a pick:
    - where it runs, and whether it needs a server or sign-in;
    - where what it keeps lives;
    - an outside service that costs money or sees people's data.
23. What `/skillz:settle-question` returns: `settled`: use the answer. `default`: use it, and reply `Took: <the answer>. Why: <the why>`. `question`: ask it, with the pick given. `returned`: add what its `Lacks:` line names, and run it once more. Run a `New question:` it gives once too, when the output depends on it, and none that those give. When it can't run, or returns a question twice, ask the question with a pick of your own.
    - Write in a choice that comes back `settled` with the ids it rests on.
    - One that comes back `default` and is easy to undo is written in as `default: <why>`; one that is hard to undo stays a question.
24. Revising works in `notes` and `needs`, and any new requirement. What they agree to comes back in `notes` as an `answer` whose `about` says all it changes. A comment on a box changes that box, and one on a drawing changes it and the lines it draws; one that asks rather than says changes nothing and is settled as a question.
    - Keep every box's name, and everything no comment, need or new requirement touches, as it was; change what they force elsewhere too.
    - Keep each question still open with its id; new ones take the next ids.
25. Write `system.json` and, while something is asked, `open-system.json`, then draw each level by hand as `## Out` says. On a drawing: room around words, outside things dashed, no word on a line, nothing cut off.
26. Make the page, `<out>/system.html`, with `make-page`, and name it `Page: <out>/system.html`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/system.json <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-<service>.svg apis[]=<out>/api-<service>.json api_questions[]=<out>/open-api-<service>.json
    ```

    - Give `questions=<out>/open-system.json` while it is there, each `api-*.json` there as `apis[]=`, and each `open-api-*.json` there as `api_questions[]=`, so a design made again keeps its APIs. `design-api` runs the same command.
    - The drawings come Level 1 first, then each service in order.
    - Open questions, the design's and each API's, each with its words and pick.
    - Level 1: the drawing, its boxes coloured by service; each arrow with how it crosses, what crosses and what happens when it fails; each box with what it is.
    - Each service: its drawing, its arrows the same way, then a card for each part: its job, its rules with the requirement each is for in words, what it offers and what it keeps.
    - For each API of the service: one card of what every call shares, its `x-choices` with what each rests on and the `Error` shape as a table; and, after the card of the part its `x-part` names, a card for each operation, titled `<service> API: <METHOD> <path>` so a comment says which skill it is for, with its summary, its requirements in words, what is sent and what comes back as field tables each with its example, and a table of its failures: status, code, what the person sees, and for an `x-failure` what went wrong and what the other side sees.
    - What it is built with and what each choice rests on, the owner's words shown as theirs.
    - What is kept where, and how it is started, opened and updated.
27. The skill writes the design, the page and the questions, and replies; it shows the page to no one. The workflow shows it, and the owner talks it through in the session the workflow runs.
28. Reply with what `## Out` says, never the design itself. The hook holds the rules that need no input; `scripts/check_system.py` with inputs holds the rest. Run it last, and again after any change to `system.json`, a drawing or `open-system.json`.
29. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_system.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
