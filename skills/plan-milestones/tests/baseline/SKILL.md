---
name: plan-milestones
description: Cut approved requirements into milestones that each leave the software a whole working app, able to do more, in an order, around a picture of the whole app as it ends up; returned to the caller as a milestones file with one diagram and the flows each milestone makes work. "App" means any software people or code use, such as an app, a service or a library. Use when asked to plan or revise how a build is cut and ordered, once per app after the requirements are approved, whether the ask says milestones, phases, releases or a build order.
---

# Plan milestones

## In
- The approved requirements: each with its id, in the terms people used, with lines added by AI marked ` *`, and `From:` lines naming the parts of the design each is built in.
- What people said the app should do, in their own wording, in the order it was said, with the date and time of each thing. What people said is marked apart from anything AI added.
- The design of what's being built: its interface, in whatever form people or code use it (screens, endpoints, commands, functions), with a `## Interface` list naming each part at a link or path a story can point to; the parts that run and how they talk; its decisions, each approved or proposed; and the rules, numbers and limits behind it. An interface that already runs, live or in code, counts.
- A folder it can write the milestones in.
- The `skillz:settle-question` skill.
- Optional, when revising: the current milestones, and the caller's answers.

## Out
- The milestones file at `data/milestones.md` in that folder, returned to the caller with where it is, its diagram and every milestone's flows (what the caller reads), the defaults taken, the questions from `skillz:settle-question`, each with its pick, and the trace's last line. Not the whole file.
- The Think answers, one line per question, each saying what it led the skill to do, kept apart from the work, returned to the caller.

## Think
- What is the whole app at the end: its parts, the arrows between them and what crosses each, and what it calls but doesn't own?
- After this milestone, what can people do that they couldn't before?
- Can the app be installed, started and used, and does it help, with only the milestones up to this one?
- Which parts and arrows does this milestone add or change?
- What must already be there for this milestone to work?
- Did people say this comes later, or is only a thought?
- Is every requirement in a milestone, or named as left out, and is every part of the design reached?
- Does a requirement name several parts, or hold everywhere?
- Does each cross-cutting need have a milestone, or a reason it doesn't apply?
- Did an order or a cut come from no one?

## Act
1. Check each input against `## In` before anything else. If one is missing or falls short, return to the caller exactly what's missing and what it must contain.
2. Read what people said for anything on order, what comes first, or what comes later. Take what they said as it is.
3. Draw the whole app as it ends up, from the design's parts that run and its approved decisions. A proposed decision that changes it goes to `skillz:settle-question`. Name each part, each arrow between parts with what crosses it, and each outside edge: a thing the app calls but doesn't own.
   - Take the parts the design says run, by the design's names. A screen, endpoint, command, function or type belongs to the part that serves it, not a part of its own.
4. Cut the requirements into milestones. Each leaves the app whole: it installs, starts and can be used, and people can do more than after the milestone before.
5. Put the part everything else is made or reached through first, and a part after the parts it needs. Where nothing forces the order, pick one and write it as a default with its reason.
6. Put the frame in Milestone 1: how the app is installed, started, stopped, updated and released to test.
7. Place each requirement in one milestone. An id that names several parts sits in the milestone that makes it true for all of them; earlier milestones build the part they need. A standing rule sits where it first applies, and every later milestone keeps it.
8. Leave out what people called later or only a thought. List each under `Not in any milestone yet` with its id and what they said.
9. When revising, apply the caller's answers to the current milestones and keep each milestone's number, requirement ids, flows and parts that the answers don't touch: stories point to them. When an answer moves a milestone, say so.
10. Settle questions with `skillz:settle-question`. Write in what the sources settle. Mark each default. Return only what's left, each with its pick.
11. Write `## The whole app` first:
    - `Parts:`, one line each: ``- `<part>`: <what it does>``.
    - `Arrows:`, one line each: ``- `<part>` -> `<part or outside edge>`: <what crosses it>``.
    - `Outside edges:`, one line each: ``- `<name>`: <what the app calls it for>``.
    - One Mermaid diagram of these, each part and arrow labelled with the milestone that adds it (`store (M2)`), so each stage reads off one picture.
12. Write each milestone as `## Milestone N: <name in the terms people used>`, then:
    - `After it, <who> can: <what they can do now>`, using the interface's own words.
    - `Requirements: <ids>`.
    - `Flows:`, one line each: ``- `<flow-name>`: <one sentence in the interface's words>``. A flow is one path people or code take through the app from the outside, end to end, that works after this milestone. Each flow name is used once in the file.
    - `Parts:`, one line each: ``- adds `<part>`: <what>`` or ``- changes `<part>`: <what>``, using the whole app's part names.
    - `Arrows:`, one line each it adds or changes: ``- adds `<part>` -> `<part>`: <what crosses it>`` or ``- changes ...``.
    - In Milestone 1 only, `Frame:`, one line each: `- install:`, `- start:`, `- stop:`, `- update:`, `- release to test:`, each saying how.
13. Write `## Cross-cutting` as a table: Concern, Owner, How or why. One row for each of `install`, `start`, `background running`, `first run`, `config`, `data upgrades`, `error states`, `sign-in and sign-out`, `docs` (how to run it), `release` and `update`. Owner is the `Milestone N` that makes it work, or `N/A` with the reason it doesn't apply.
14. End the file with `Not in any milestone yet` and `Defaults taken`, each with its reasons.
15. Run `python3 <the folder holding this SKILL.md>/../../scripts/trace.py milestones --design <the design's file holding ## Interface> --requirements <the requirements> --milestones data/milestones.md`. Fix each GAP: place the requirement, add the flow or requirement that reaches the part, add the missing line, or give the cross-cutting row its owner. Run it again until it prints `GAPS: 0`.
16. Return to the caller where the file is, the diagram and every milestone's flows, the defaults taken, the questions from step 10, each with its pick, and the trace's last line, and the Think answers apart from them. Not the whole file.
