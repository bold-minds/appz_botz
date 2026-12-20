---
name: design-system
description: Design how a whole app is built - its services, the parts inside each one, what passes between them and what happens when that fails - with a drawing for each level, working from its requirements and approved screens. Use when an app's requirements are ready and it has no technical design yet, or when a comment or a later step shows the design has to change.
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

This skill writes an app's technical design and draws its diagrams. Each service's API is written separately by `/appz:design-api`, which runs after this skill; this skill never runs it itself.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json`, the list of the owner's words |
| `wants` | `wants.json`. The `sorted.json` next to it must show that every one of the owner's words has been sorted and that nothing is waiting on an answer. Comments and answers on the technical design itself don't need to be sorted, and approvals are never sorted, so a `through` before the last approvals is up to date |
| `design` | The folder of screens: `board.json` and its `screens/` folder, with no `open-board.json`. The owner has approved the screens as they are now |
| `requirements` | `requirements.json`, with no `open-requirements.json` next to it. The entries in its `set_aside` list marked for `system` are the owner's words on how the app is built |
| `notes` | The owner's comments and answers on the technical design, as printed by `words notes <words.json> --step design-system`. On the first run there are none |
| `needs` | A file of `Missing: system:` lines that a later step replied with. Usually there are none |
| `repo` | The app's repo, either new or already with code in it. The skill reads it and never changes it |
| `out` | The `system/` folder. Whatever is already in it is the previous version |

Run it like this: `/appz:design-system words=words.json wants=wants.json design=design requirements=requirements/requirements.json notes= needs= repo=<the app's repo> out=system`

## Out

The skill replies in one of these forms, and with nothing else:

- `Wrote: <out>/system.json`, then a `Wrote:` line for each drawing, then `Page: <out>/system.html`. After that, a `Took: <what it chose>. Why: <why>` line for each default it took.
- When nothing has to change: `Nothing to change: <out>/system.json`, then the `Page:` line. The page is still made again, and the design is still checked as usual.
- `Missing: <input>: <what it must hold>`, one line for each problem. In this case nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line per question. The questions come either on their own or under the `Page:` line.

The same questions also go in `<out>/open-system.json`, each with the reason for its pick. The file follows `${CLAUDE_SKILL_DIR}/open-system.schema.json` and contains exactly the questions in the reply, no others. Delete it once they are all answered. When nothing is asked, the file shouldn't exist.

`<out>/system.json` follows `${CLAUDE_SKILL_DIR}/system.schema.json`. It contains the app's name, its boxes, the arrows between the boxes, what can fail, what the app is built with, what data it keeps, how it runs, and what the repo needs before the first feature.

- `boxes`: each box has a name, a kind and a description of what it is. The kind is `service` for something we build, `infrastructure` for something we run on or keep data in, and `outside` for something that belongs to someone else.
- A service also lists its `parts` and the `arrows` between them. Each part has a name, its one job, what it offers to others, and the rules it decides. Each rule lists the requirements it serves.
- Boxes and parts share one set of names, so no name is used twice.
- `arrows`: the arrows between boxes. Each one has a number as its id, the box it starts from and the box it goes to, how the two connect, what passes between them, and the failures it can have.
- `from_parts` and `to_parts` list the parts where a numbered arrow starts and ends. When that end of the arrow isn't a service, its list is empty.
- A numbered arrow that ends at a service we build, and reaches it some other way than over HTTP, says how in `calls`, in a word or two such as `commands`, `functions`, `events` or `files`. Every other arrow leaves `calls` out.
- An arrow inside a service has a letter as its id, and its `how` is either `call` or `event`.
- No two arrows share an id.
- `failures`: each failure has an id (`X1`, `X2` and so on), when it happens, and what the other side sees when it does. Every arrow lists at least one failure.
- Each failure is listed once, where it starts. An arrow that fails only because something further out failed lists that same failure.
- `built_with`: for each job the app needs done, the service it happens in, the library, the choice made, and what the choice is based on. When there's no library, the choice is to write our own code.
- `kept`: each kind of data the app keeps, its fields, the part that keeps it, and the requirements that need it.
- `runs`: each way people get, open or update the app, how that works, and what it is based on.
- `rests`: the list of things a choice is based on. Each entry is one of these: the owner's words, given as the id of the entry they come from and an exact quote; a requirement, given by its id; the stack every app uses; a default, with the reason for it, when nobody said anything and it is easy to change; or a question that is still open, given by its id.
- Each quote must be something the owner wants, as listed in `wants.json`, or words from one of their comments or answers on the technical design. It can never be words that `wants.json` lists as replaced.
- When the owner said one yes to something long, such as a whole page, several wants quote that same yes, and each says in `agreed` which part of the page it comes from. Copy a want's `agreed` along with its quote, because that's how later steps know which part a choice is based on, and a part the owner changes later doesn't take the rest of the page with it.
- A choice to write our own code must be based on a requirement, the pick for a question, or the owner's words, and it must say why no library or framework feature fits. A default on its own isn't enough.
- `start`: what the repo needs before any feature, worked out by reading `repo`. `starter` is the newest tag of bold-minds/starter. `repo` is `new` when the repo has no code yet, and `existing` otherwise. The starter comes with a program and a site, and `programs` and `site` list the services made from them, each by its folder name. A service the repo already has isn't listed. `lacks` lists what an existing repo is missing from the starting setup, such as its checks on GitHub.
- A service's folder name is its name in lower case, with each run of other characters replaced by one hyphen, so `Chores program` becomes `chores-program`.
- When an existing repo already has everything in the starting setup, `start` is empty and the plan has no milestone 0.
- When the design is revised, ids and names stay the same.

The drawings are SVG, drawn by hand:

- `<out>/level-1.svg` shows the boxes and the numbered arrows.
- `<out>/level-2-<service>.svg`, named with the service's folder name, shows one service: its parts, its lettered arrows, and, with a dashed outline, the box at the other end of each numbered arrow.
- Each box or part is a `<g data-part="<its name>">` element containing a shape and its name as text. It has no colour of its own.
- Each arrow is a `<g data-arrow="<its id>">` element containing a line, plus its id in a small circle beside the line, never on top of it.
- Each drawing shows every box, part and arrow of its level, and nothing else.

`<out>/system.html` must be made after the last change to any of the files it shows.

## Think

- Could two parts each think a rule is theirs?
- Is this choice hard to undo? Would changing it later mean rewriting code or moving people's data?

## Act

1. Check each input against `## In`, starting with `words approved <words> --step design-app <design>/board.json <design>/screens`. If an input is missing or not ready, or the owner hasn't approved the screens as they are now, don't write anything. Reply with a `Missing:` line for every problem. This applies when revising, too.
2. When something is missing or has changed, reply as this table says, with every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | The screens changed since the owner approved them | `Missing: design: the owner's approval of it as it is now; changed since W7: design/board.json` |
   | A question on the requirements is still open | `Missing: requirements: an answer to Q2` |
   | A screen has no requirement | `Missing: requirements: what the People screen is for` |
   | A screen can't work as drawn | `Missing: design: <what it would have to show, and why>` |
   | design-api or a later step needs something the design doesn't have | That step's `Missing:` lines arrive as `needs`. Change what they ask for, plus anything else that change forces, and reply as usual. Then the APIs of the services that changed are written again |
   | Anything changes after the owner approved the design | Update the design to fit. The old approval no longer counts, so the owner approves again once the APIs fit too |
   | A `needs` line the design already meets | `Nothing to change: <out>/system.json`, `Page: <out>/system.html` and `Took: <where it is>. Why: <how it meets it>` |
   | A comment could mean two things | `Q1: "too many boxes" on Level 2, Chores program: fewer parts, or a simpler drawing? Pick: A simpler drawing` |
   | A comment or a `needs` line about an endpoint | Leave it. design-api gets the same notes and lines, and deals with it |
   | A new or changed requirement | Give it a home in a part's rules or in `runs`. Remove any part that nothing needs any more |
   | The run was cut off partway | When it is run again, read the answers to the questions in `open-system.json` from `words.json`, and carry on |

3. Every app uses the same stack: Go with Fiber on the back end, TypeScript with Astro on the front end, Svelte where a page needs it, and Tailwind for styling. If something the owner wants says otherwise, that wins. A choice that follows the stack is based on the stack. A choice that one of the owner's wants changes is based on that want.
4. Don't ask about the language, the framework, a library that is easy to swap out, how the app is tested, or how many parts a service has.
5. Draw two levels. Level 1 shows what runs where and what passes between those pieces. Level 2 shows what is inside each service.
6. Level 1 includes every service we build, everything they run on or keep data in, and everything outside that they use. Number its arrows 1, 2, 3 and so on, in order.
7. Name each box for what it is to the owner, in plain words, never with a product's own term for it. Put the technology in the description of what it is.
8. Give each pair of boxes that talk to each other one numbered arrow. Say how they connect, what passes between them, and what happens when it fails. Describe what passes in words, without naming any endpoint.
9. Each failure says what the other side sees.
10. In Level 2, give each service one part per job. Each part lists the rules it decides, each with the requirements it serves. A screen belongs to the part that shows it. Each rule is decided in one part only.
11. Say what each part offers to others: functions, commands or screens.
12. Every way in that a numbered arrow ends at gets an interface, whatever it is: HTTP routes, commands, functions, events, files or something else. A service has an API when a numbered arrow ends at it whose `how` mentions HTTP or HTTPS. When a numbered arrow reaches a service some other way, such as by commands someone types, functions another program calls, events it listens for or files it reads, set the arrow's `calls` to say how, such as `commands`, `functions`, `events` or `files`. The part the arrow arrives at handles what comes in, and its `offers` says in plain words what it offers. Designing the routes, commands, functions and the rest is design-api's job. A site that people open has no API.
13. Give each pair of parts that talk to each other one lettered arrow, with the calls or events that pass between them and what happens when it fails. In `from_parts` and `to_parts`, list the part where each numbered arrow starts or ends.
14. For each kind of data the app keeps, give its fields, the one part that keeps it, and the requirements that need it.
15. Don't add anything out of habit. There is no checklist of concerns to fill in: something is in the design only because a requirement or the design needs it.
16. For each job the app needs done, use the framework's own feature first. Failing that, use a widely used, maintained library. Write our own code only as a last resort, and only when a requirement, the pick for a question, or the owner's words call for it.
17. `runs` has an entry for each way of getting, opening or updating the app that a requirement needs.
18. Don't assume where the app runs, whether it needs a server, who else uses it, or how devices stay in sync. Ask about whatever the requirements and the owner's words don't say.
19. Each of the owner's wants that the requirements set aside for `system` is something they said about how or where the app is built or runs. Base a choice on it, and quote it word for word. If it settles a choice, don't ask about that choice. If it leaves a choice open, ask about it, with a pick that follows what the owner said.
20. Record what each choice is based on. When a question is answered, write the answer into every entry that was based on it.
21. Read `repo` to fill in `start`. Never change the repo.
22. Only ask about things that are hard to undo and that nothing already settles. Ask in the owner's terms and in plain words, with an example from their app, never in a platform's or a library's terms: "Should a chore you tick off on your phone show as done on your computer?", not "Do we need a sync server?". Name the other ways, and say what the pick gets you and what each other way costs. These always go to the owner as questions, never as defaults:
    - where the app runs, and whether it needs a server or sign-in;
    - where the data it keeps is stored;
    - an outside service that costs money or sees people's data.
23. Before asking the owner a question, run `/skillz:settle-question` on it, starting them all at the same time. The exception is a comment that only asks something: that goes straight to the owner without being settled. Give each run these lines:
    - `question=`: what has to be chosen, and what the work can't do until it is.
    - `work=`: the paths of `requirements`, `design` and `wants`, and of `<out>/system.json` if it exists.
    - `words=`.

    What to do with each result:
    - `settled`: write the answer in, with the ids it is based on.
    - `default`: if it is easy to undo, write it in as a default with its reason, and reply `Took: <the answer>. Why: <the why>`. If it is hard to undo, ask it.
    - `question`: ask it, with the pick it suggests.
    - `returned`: add what its `Lacks:` line asks for, and run it once more. If it comes back with a `New question:` that the design depends on, settle that one too, once. Don't settle the new questions that come back from that one.
    - If it can't run, or hands the question back twice, ask the question yourself with your own pick.
24. The owner talks the design through in the session until they approve it. A change to the design affects a lot else, so each change is talked through first. What they agree to comes back in `notes` as an `answer`, and its `about` says everything it changes.
25. A comment on a box changes that box. A comment on a drawing changes the drawing and what it draws. A comment that only asks something changes nothing: ask it back to the owner, with your pick.
26. When revising, keep every name as it was. Leave alone everything that no comment, `needs` line or new requirement touches, but do change whatever those force elsewhere. An open question keeps its id, and new questions take the next ids.
27. Write `<out>/system.json`. While any question is open, write `<out>/open-system.json` as well. If no numbered HTTP arrow ends at a service any more, delete that service's `api-<service>.json`, and if no numbered arrow with `calls` ends at it, delete its `interface-<service>.json`.
28. Draw each level by hand as `## Out` describes. Leave space around text, draw outside things with dashed outlines, keep words off the lines, and make sure nothing is cut off.
29. Make the page, and give its path in the line `Page: <out>/system.html`:

    ```
    make-page ${CLAUDE_SKILL_DIR}/page.html <out>/system.json <out>/system.html requirements=<requirements> drawings[]=<out>/level-1.svg drawings[]=<out>/level-2-<service>.svg apis[]=<out>/api-<service>.json interfaces[]=<out>/interface-<service>.json api_questions[]=<out>/open-api-<service>.json
    ```

    - Add `questions=<out>/open-system.json` while that file exists.
    - List the drawings with Level 1 first, then one per service, in the order the services appear in `system.json`.
    - Pass each `api-*.json` in the folder as `apis[]=`, each `interface-*.json` as `interfaces[]=`, and each `open-api-*.json` as `api_questions[]=`, so the APIs and interfaces stay on the page when the design is made again. design-api runs the same command.
30. Don't show the page to anyone. The workflow shows it, and the owner talks it through there.
31. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_system.py <the file> <input>=<value> ...` directly, never through `python`, because its first line says how to run it. Quote each value so the shell passes it on exactly as written, apostrophes, backticks and `$` included. Fix whatever it reports until it prints `FAILS: 0`, and run it again after any change to `system.json`, a drawing or `open-system.json`. Then reply with exactly what the file contains, with no code fence and nothing else.
