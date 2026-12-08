---
name: design-system
description: Write the technical design of one milestone before any of its code is built, as one short file with one diagram, kept beside the milestones file for approval: the parts it adds or changes, each with its interface and the rules it owns; what crosses each arrow between them; its flows as scripted end-to-end tests on the installed build, with chaos and perf only as flow variants a requirement asks for; one test per scenario; and the tasks that build it, a frame first, then one per part and one per attachment, each about 300 changed lines at most. Works for any interface: screens, endpoints, commands or library functions. Use once per milestone, after its stories are written and before any of it is built, and when revising a milestone's design from the caller's markup.
---

# Design milestone

## In
- The milestones: the whole app (its parts, the labelled arrows between them, and its outside edges, the things it calls but doesn't own), and this milestone: the parts it adds or changes (`Parts:` lines), the flows it makes work (`Flows:` lines), its requirement ids, and the cross-cutting rows it owns (such as install, start, release).
- The milestone's stories: each scenario with its id, `<story number>-<scenario number>` (for example `03-2`), and its requirement ids.
- The requirements: each with its id, written `**A7. <sentence>.**` or `- A7: <sentence>`, and any number it gives (a time, a count, a size).
- The interface the milestone touches, in whatever form people or code use it (screens, endpoints, commands, library functions), designed or already running.
- The app's code, and its approved decisions (for example ADRs).
- The `skillz:settle-question` skill.
- Optional, when revising: the earlier design, and the caller's markup or answers on it.

## Out
- The design at `<milestone>.design.md` beside the milestones file (for example `milestone-1.design.md`), in the form in step 9: about 800 words at most plus one diagram. Returned to the caller as a draft for approval, with where it is and the questions from `skillz:settle-question`, each with its pick.
- When revising, the change list: each line added or changed, with the quote from the markup or answers that asks for it.
- The Think answers, one line per question, each saying what it led the skill to do, kept apart from the work, returned to the caller.

## Think
- Does each part have one job, and does each rule sit in exactly one part?
- Does it reuse what the repo already has?
- Does each scenario have exactly one test, at the lowest level that proves it?
- Does any test assert a behaviour another test already proves, with nothing else of its own to check?
- Does each chaos or perf variant rest on a requirement, quoting it?
- Is each task about 300 lines or less, and can the parts and attachments be built side by side once the frame is in?
- Can the caller approve it from the diagram and the flows?

## Act
1. Check each input against `## In` before anything else. If one other than the optional ones is missing or falls short, return to the caller exactly what's missing and what it must contain.
2. When revising, apply the caller's markup and answers to the earlier design. Change only the lines they touch and the lines those changes force (for example a task's estimate or the scenario map), keep every other line as it is, and name a replaced part nowhere. Then go to step 10.
3. Read the repo for what the milestone can reuse, and its decisions. Take approved decisions as they are. Return a decision the repo marks proposed, and any choice that is hard to undo (a store, a protocol, a library the app is built around), as a question via `skillz:settle-question`, with its pick; where a line rests on the pick, say so on it. Settle the other questions the same way: write in what the sources settle, mark each default, and return only what's left.
4. Parts: take each part the milestone's `Parts:` lines add or change. Give each its interface (functions, types, routes, events, schema, commands) and the rules it owns. Put each rule in one part only, the part that decides it. A part that only passes things along owns only its own job (for example, mapping an error to a status). Each cross-cutting row this milestone owns (such as data upgrades or error states) becomes a rule of the part it falls in, or a frame task.
5. Arrows: for each arrow the milestone adds or changes, between two parts or to an outside edge, say what crosses it: the call, the data, and how errors cross.
6. Flows: one per `Flows:` line of the milestone, under its name. Each is a script that runs the installed build from the outside, as people or code use it (a browser for screens, HTTP for an API, the command for a tool, a small calling program for a library), with a stand-in only at an outside edge. Name the script's file, how the app is installed and started for it, and the stand-in. Add variants inside a flow only when a requirement asks:
   - chaos: the flow with its Given breaking a dependency a requirement names (the CLI down, signed out, a full disk), and what the person or caller gets;
   - perf: the flow with a time or load bound, only where a requirement gives the number, quoting it.
   No other chaos or perf test, and no bound the design makes up.
7. Scenario → test: give every scenario of the milestone's stories exactly one test, at the lowest level that proves it:
   - part test: a rule a part owns, at that part's interface, the part a black box. A scenario about a rule maps here, the words the rule gives back included, even when the person sees them through other parts: those parts only carry the words, and a flow shows they arrive. Write one only where the part's logic branches; one table test per function is enough.
   - attach test: two real parts across one arrow: the main case and how an error crosses. Map a scenario here only when it is about the meeting itself (a hand-off, or a failure between the two parts), never to prove a rule one of them owns.
   - flow (or a flow's variant): what a person or caller does start to end, and what they get when a dependency breaks.
   Assert a behaviour at a second level only when that test checks something else (a flow that cancels a message on screen proves the screen and the route; the rule that a finished message can't be cancelled stays in the one part that owns it). Name each test as it will appear in the repo.
8. Tasks: cut the work into tasks, each about 300 changed lines at most, tests included, with its estimate.
   - Frame, first, when the milestone adds parts or arrows or has flow scripts to write: a stand-in behind each new interface, wired so the app installs and starts; the flow scripts, written red; and the install, start, stop, update and release tasks of the cross-cutting rows this milestone owns.
   - One task per part, writing that part's tests and replacing its stand-in; one per attachment, writing its attach tests.
   - A part over about 300 lines becomes smaller parts, each with its own interface, rules and task: change `## Parts`, `## Arrows` and the scenario map to match.
   - Give each task the tests it writes, by their names in the scenario map, what it waits on, and what it runs beside. Parts and attachments wait only on the frame and on the parts they attach.
9. Write the design under these headings, in this order:
   - `## Diagram`: one mermaid diagram of the whole app at this stage, the parts this milestone adds or changes marked, its outside edges, and every arrow labelled with what crosses it.
   - `## Parts`: one line per part: ``- adds|changes `<part>`. Interface: `<name>`, ... Rules: <each rule it owns, with its scenario ids>.`` (`Rules: none, it passes <what> along.` when it owns none).
   - `## Arrows`: ``- adds|changes `<from>` → `<to>`. Call: <...>. Data: <...>. Errors: <...>.``
   - `## Flows`: ``- `<flow>` (`<its test's name in the repo>`): <script file>; installed with <...>, started with <...>; stand-in: <...>. <the steps, in the interface's words>.`` Each variant on its own line, indented under its flow: ``  - chaos `<name>` (`<test name>`, <requirement id>): <...>.`` or ``  - perf `<name>` (`<test name>`, <requirement id>: <its number>): <...>.`` A flow or variant runs as its own test, not a subtest.
   - `## Scenario → test`: one line per scenario, nothing else: ``- `03-2` part `TestStoreCancel` `` (kind `part`, `attach` or `flow`; for a flow, its test's name from `## Flows`).
   - `## Tasks`: ``- `T1` frame: <what>. Tests: `<name>`, ... About <n> lines. After: none.``, ``- `T2` part `<part>`: <what>. Tests: `...`. About <n> lines. After: T1. Beside: T3.``, ``- `T4` attach `<from>` → `<to>`: ...``.
   - `Defaults taken:`, if any, and the questions, each with its pick.
   Keep the whole within about 800 words, the diagram and the scenario map left out: say each thing once, in the interface's words.
10. Evaluate the design against each `## Think` question, and change any part that fails one. Answer each question in one line that starts with what it led you to change, or with "Nothing changed", then says why. When revising, evaluate only the lines the markup changed and those it forced.
11. Write the design to its file and run `python3 <the folder holding this SKILL.md>/scripts/check-design.py <design> <requirements file>` for its form, sizes and variants, and `python3 <the folder holding this SKILL.md>/../../scripts/trace.py tests --map <design> --stories <the milestone's story files>` for one test per scenario. Fix each FAIL and GAP they print, and run both again until they print `FAILS: 0` and `GAPS: 0`.
12. Return where the design is, as a draft for approval, each question with its pick, the change list when revising, and the Think answers apart from it.
