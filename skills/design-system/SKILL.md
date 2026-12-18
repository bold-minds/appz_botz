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

It makes the technical design and its drawings. A service's API is written by `/appz:design-api`, run on its own after this one. This skill never runs it.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json` |
| `wants` | `wants.json`. The `sorted.json` beside it shows every word of the owner's is sorted, except comments and answers on the technical design itself, and nothing is waiting on an answer |
| `design` | The screens' folder: `board.json`, its `screens/`, and no `open-board.json`. The owner approved it as it is now |
| `requirements` | `requirements.json`, with no `open-requirements.json` beside it. The owner's words on how the app is built are the wants it sets aside for `system` |
| `notes` | The owner's comments and answers on the technical design, from `words notes <words.json> --step design-system`. None the first time |
| `needs` | `Missing: system:` lines a later step gave, in a file. Usually none |
| `repo` | The app's repo, new or with code in it already. It is read, never changed |
| `out` | `system/`. Whatever is there is the last version |

Typed: `/appz:design-system words=words.json wants=wants.json design=design requirements=requirements/requirements.json notes= needs= repo=<the app's repo> out=system`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/system.json`, then a `Wrote:` line for each drawing, then `Page: <out>/system.html`. Then a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/system.json`, then the `Page:` line, when nothing has to change. The page is still made again, and the design is checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the `Page:` line.

The same questions go in `<out>/open-system.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-system.schema.json`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there.

`<out>/system.json` fits `${CLAUDE_SKILL_DIR}/system.schema.json`. It holds the app's name, its boxes, the arrows between boxes, what can fail, what it is built with, what it keeps, how it runs, and what the repo needs first.

- `boxes`: each has a name, a kind and what it is. The kind is `service` when we build it, `infrastructure` when we run on it or keep data in it, and `outside` when it is someone else's.
- A service also has its `parts` and the `arrows` between them. Each part has a name, its one job, what it offers others, and the rules it decides. Each rule names the requirements it is for.
- Boxes and parts share one set of names. No name is used twice.
- `arrows`: the arrows between boxes. Each has a number for its id, the box it comes from and the box it goes to, how it crosses, what crosses, and the failures it can have.
- `from_parts` and `to_parts` name the parts that carry a numbered arrow at each end. At an end that isn't a service, they are empty.
- An arrow inside a service has a letter for its id. Its `how` is `call` or `event`.
- No two arrows have the same id.
- `failures`: each has an id, `X1` and so on, when it happens, and what the other side sees then. Every arrow names at least one.
- A failure is listed once, where it starts. An arrow that fails only because something further out failed names that same failure.
- `built_with`: each job the app needs done, the service it is in, the library, the choice, and what the choice rests on. With no library, the choice is our own code.
- `kept`: each thing kept, its fields, the part that keeps it, and the requirements that need it.
- `runs`: each way people get, open or update the app, how, and what it rests on.
- `rests`: what a choice stands on. It can be the owner's words, as a word and its exact quote. Or a requirement, by its id. Or the stack every app has. Or a default, with why, when nobody said and it is easy to change. Or a question, by its id, while it is open.
- A quote is one of `wants.json`'s wants, or comes from a comment or answer on the technical design. It is never one `wants.json` lists as replaced.
- Our own code rests on a requirement, a question's pick or the owner's words, and says why no library or framework feature fits. A default alone isn't enough.
- `start`: what the repo needs before any feature, read from `repo`. `starter` is the newest tag of bold-minds/starter. `repo` is `new` when it has no code yet, else `existing`. The starter has a program and a site. `programs` and `site` name the services made from them, each by its folder name. A service the repo already has isn't named. `lacks` lists what an existing repo is missing of the start, such as its checks on GitHub.
- A service's folder name is its name in lower case, with one hyphen for each run of other characters: `Chores program` is `chores-program`.
- When an existing repo has all of the start, `start` is empty, and the plan has no milestone 0.
- Ids and names stay the same when the design is revised.

The drawings are SVG, drawn by hand:

- `<out>/level-1.svg` draws the boxes and the numbered arrows.
- `<out>/level-2-<service>.svg` draws one service, by its folder name: its parts, its lettered arrows, and, dashed, the box at the other end of each numbered arrow.
- Each box or part is a `<g data-part="<its name>">` holding a shape and its name as text. It has no colour of its own.
- Each arrow is a `<g data-arrow="<its id>">` holding a line, and its id in a small circle beside the line, never on it.
- A drawing draws every box, part and arrow of its level, and nothing else.

`<out>/system.html` is made after the last change to the files it shows.

## Think

- Could two parts each think a rule is theirs?
- Is this choice hard to undo? Would changing it later mean rewriting code or moving people's data?

## Act

1. Check each input against `## In`. First run `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the screens aren't approved as they are now, write nothing. Reply a `Missing:` line for every problem. This holds when revising too.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The screens changed since the owner approved them | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A question on the requirements is still open | `Missing: requirements: an answer to Q2` |
   | A screen has no requirement | `Missing: requirements: what the People screen is for` |
   | A screen can't work as drawn | `Missing: design: <what it would have to show, and why>` |
   | design-api or a later step lacks something | That step's lines come in as `needs`. Change what they ask for, and what that forces, and reply as always. Then the APIs of the services that changed are written again |
   | Anything changes after the owner approved | Make it fit. The old approval is gone: the owner approves again once the APIs fit too |
   | A `needs` line the design already meets | `Nothing to change: <out>/system.json`, `Page: <out>/system.html` and `Took: <where it is>. Why: <how it meets it>` |
   | A comment could mean two things | `Q1: "too many boxes" on Level 2, Chores program: fewer parts, or a simpler drawing? Pick: A simpler drawing` |
   | A comment or a `needs` line on an endpoint | Leave it. design-api gets the same notes and lines, and answers it |
   | A new or changed requirement | Give it a home. Take away a part nothing needs any more |
   | The run was cut off partway | When typed again, read the answers to `open-system.json` from `words.json`, and go on |

3. The stack is every app's: Go with Fiber on the back end, TypeScript with Astro on the front, Svelte where a page needs it, and Tailwind for the look. A want that says otherwise wins. A choice of the stack rests on the stack. One a want changes rests on that want.
4. Never ask the language, the framework, a library that is easy to swap, how it is tested, or how many parts a service has.
5. Draw two levels. Level 1 says what runs where and what crosses between. Level 2 says what is inside each service.
6. Level 1 holds every service we build, what they run on or keep data in, and each outside thing they use. Number its arrows 1, 2, 3 as they come.
7. Name a box for what it is to the owner, in plain words, never by a product's own term. The technology goes in what it is.
8. Give each pair of boxes that talk one numbered arrow. Say how it crosses, what crosses, and what happens when it fails. Say what crosses in words, and name no endpoint.
9. A failure says what the other side sees.
10. In Level 2, give each service one part per job. A part lists the rules it decides, each with the requirements it is for. A screen belongs to the part that shows it. Each rule is decided in one part only.
11. Say what each part offers others: functions, commands or screens.
12. A service has an API only when a numbered arrow whose `how` names HTTP or HTTPS ends at it. The part that arrow comes into answers it, and its `offers` says in plain words what the API offers. The endpoints are design-api's. A site people open has no API.
13. Give each pair of parts that talk one lettered arrow, with the calls or events that cross and what happens when it fails. In `from_parts` and `to_parts`, name the part where each numbered arrow starts or ends.
14. For each thing kept, give its fields, the one part that keeps it, and the requirements that need it.
15. Add nothing out of habit. There is no list of concerns to fill in. A thing is there because a requirement or the design needs it.
16. For each job the app needs done, use the framework's own feature first. Next, the widely used, maintained library. Last, our own code, and only when a requirement, a question's pick or the owner's words ask for it.
17. `runs` has a line for each way people get, open or update the app that a requirement needs.
18. Never assume where it runs, whether it needs a server, who else uses it, or how devices stay in step. Ask what the requirements and the owner's words don't say.
19. Each want set aside for `system` is the owner's word on how or where the app is built or runs. Rest a choice on it, word for word. A choice it settles is no question. A choice it leaves open is asked, with a pick that follows it.
20. Rest each choice on what it stands on. When a question is answered, write the answer into every line that rested on it.
21. Read `repo` for `start`. Never change it.
22. Ask only what is hard to undo and nothing settles. Say what the pick gives and what the other way costs. These go to the owner as questions, never as defaults:
    - where it runs, and whether it needs a server or sign-in;
    - where what it keeps lives;
    - an outside service that costs money or sees people's data.
23. Before asking any other question, settle it with `/skillz:settle-question`. A comment that only asks skips this: it goes straight to the owner. Start them all at once. Give each one a line for each of these:
    - `question=`: what must be chosen, and what the work can't do until it is.
    - `work=`: the paths of `requirements`, `design` and `wants`, and of `<out>/system.json` when it is there.
    - `words=`.

    What it returns:
    - `settled`: write the answer in, with the ids it rests on.
    - `default`: when it is easy to undo, write it in as a default with its why, and reply `Took: <the answer>. Why: <the why>`. When it is hard to undo, ask it.
    - `question`: ask it, with the pick it gives.
    - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the design depends on, settle that once too. Don't settle the new questions that one gives.
    - If it can't run, or hands the question back twice, ask the question with your own pick.
24. The owner talks the design through in the session until they approve it. A change here touches much else, so each is talked through first. What they agree to comes back in `notes` as an `answer`. Its `about` says everything it changes.
25. A comment on a box changes that box. A comment on a drawing changes it and the lines it draws. A comment that only asks changes nothing. Ask it back to the owner, with a pick.
26. When revising, keep every name, and everything no comment, need or new requirement touches, as it was. Change what they force elsewhere too. An open question keeps its id. New ones take the next ids.
27. Write `<out>/system.json`. While something is asked, write `<out>/open-system.json` too. Delete the `api-<service>.json` of a service no numbered HTTP arrow ends at any more.
28. Draw each level by hand as `## Out` says. Leave room around words. Draw outside things dashed. Put no word on a line. Cut nothing off.
29. Make the page, and name it in the line `Page: <out>/system.html`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/system.json <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-<service>.svg apis[]=<out>/api-<service>.json api_questions[]=<out>/open-api-<service>.json
    ```

    - Give `questions=<out>/open-system.json` while it is there.
    - Give the drawings Level 1 first, then one per service in `system.json`'s order.
    - Give each `api-*.json` there as `apis[]=`, and each `open-api-*.json` there as `api_questions[]=`, so a design made again keeps its APIs. design-api runs the same command.
30. Show the page to no one. The workflow shows it, and the owner talks it through there.
31. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_system.py <the file> <input>=<value> ...` as it is, never through `python`: its first line starts it. Quote each value so the shell keeps it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Run it again after any change to `system.json`, a drawing or `open-system.json`. Then reply with what the file holds, word for word, with no code fence and nothing else.
