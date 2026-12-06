---
name: design-app
description: Design an app once, before requirements, stories or code, from what people said it should do - its interface in the form people or code use it (a playable screens file, or one page per endpoint, command or function) and a system page with a hand-drawn diagram, the interface list stories point to, the decisions and the open questions - proposed for markup as round-1, then revised round by round from the markup. "App" means any software people or code use - an app, a service, a library, a tool. Use whenever one has no design and no interface already running, and whenever a design round comes back marked up.
---

# Design app

## In
- What people said the app should do, in their own words, each with where it was said, marked apart from anything AI added.
- A folder to write the design in.
- The `skillz:settle-question` skill.
- Optional: a look the design must fit, such as a brand or a design system.
- When revising: the folder's latest round, `round-<N>/`, and its markup, with the date it was made: each note, with the part it is on; any decision it approves; and `Approved: <file>#<id>` or `Approved: all` for the parts the owner approves as they stand.

## Out
Written in the folder; the caller publishes or shares it.
- `said.md`: what people said, copied as given.
- `round-<N>/`, starting at `round-1/`, holding the interface in the form people or code use it:
  - Screens: `screens.html`, one self-contained file that plays. Each screen shows at phone width (390 px) and desktop width (1280 px) side by side, the fold marked (844 px down on the phone, 800 px on the desktop) and a status bar on each phone (the time, signal, wifi, battery); every screen is reachable by clicking from the first; each wait (a save, a search, a send) plays out in real time, then its result; each screen has an `id="<id>"`, opening the file at `#<id>` shows it, and the address shows `#<id>` of the screen on view after every change.
  - With screens, `clicks.md`: the click map, a table `| From | Click | Label | To |`, one row for every clickable element on each screen and in the bar above the frames, and one for every wait: From is the screen's id, or `bar` for the bar above the frames; Click is `#<the element's own id>` (every clickable element has one, and keeps it where it shows in the frames, in both frames alike), or `wait` for a wait screen that moves on by itself; Label is what the element shows; To is the id of the screen it shows next (a wait screen, when there is one), or `- <what it does>` when the screen stays. Every field holds a sample entry, so each button works by a click alone.
  - Endpoints, commands or functions: one page per part, `<part>.md`, headed `# <part>` and then `## Signature`, `## Inputs`, `## Outputs`, `## Errors`, `## Example` (a call and its result).
- `round-<N>/system.svg`, the system diagram drawn by hand as SVG, never Mermaid: each part that runs and the calls between them.
- `round-<N>/system.md`, with these sections in this order:
  - `![System](system.svg)`, then `## Parts`: each part that runs and how they talk, a line each.
  - `## Interface`: one line per part, `- <part>: <file>#<id> (proposed)`, the file in the round and the id it holds (`screens.html#feed`, `add-feed.md#add-feed`); `(approved <date>)` in place of `(proposed)` once the owner approves that part at markup. Only an approved part counts as agreed: the next steps build nothing from a proposed one.
  - `## Decisions`: a table `| Decision | Kind | Status | From |`. Kind is one of `runs` (language, storage, hosting, outside services), `talks` (calls between parts, background jobs, what is stored where), `limit` (a limit people stated) or `hard to undo` (an id format, a sign-in method, data public or private). Status is `proposed` or `approved`. From is `"<shortest quote that says it>" (<where it was said>)`, several joined by `; `, or `*` alone for a default or a pick.
  - `## Questions`: `- <question> Pick: <pick>`, one per open question.
- When revising: `round-<N+1>/` beside `round-<N>/`, holding `markup.md` (the notes as given) and `changes.md` (`- "<note>": <what changed>`, one per note, then `- forced by <change>: <what changed>` for each change a note forced). `round-<N>/` stays byte for byte as it was.
- Returned: the round's folder, its `## Interface` lines, each question with its pick, the change list when revising, and the check's last line.

## Think
- Is each part in the form its user meets it: screens where people look and touch, endpoints where software calls over a network, commands where people or scripts run it, functions where code calls it?
- Does every action people asked for have a part, and every part an action someone asked for?
- Is each decision one of the four kinds, and is anything else (a message, a label, screen wording) kept out of the table?
- Does each From quote say the decision in its own words, or is it a reading that should be `*`?
- Can every screen, its empty and error states included, be reached by clicking from the first, at both widths?
- When revising: does each change trace to a note, or to a change a note forced?

## Act
1. Check each input against `## In`. If what people said, the folder or `skillz:settle-question` is missing, or when revising the round or its markup is, return what's missing and what it must contain, and write nothing. Copy what people said to `said.md` unless it is there. When revising, go to step 6.
2. List each action people or code take with the app and who or what takes it, and pick each part's form from that. When a look to fit is given, use its names and look.
3. Take each choice the design can't go on without to `skillz:settle-question`, with what people said; start independent ones together. Take each `New question:` it returns back to it as a question of its own. Use `settled` answers with their quote; put each `default`'s Answer and each `question`'s Pick in `## Questions` as its pick, and into the design.
4. Write the interface; when there are screens and other parts, write both at once (a subagent each: sonnet, medium effort, given `said.md` and the parts list with their ids).
   - Screens: one `screens.html` with styles and scripts inline, in the form `## Out` gives. A click in either frame moves both. Link every screen from the first by the clicks people make, including the empty and error states people said or would plainly hit; a state only typing, failure or time brings up gets a button in a bar above the frames, marked "not part of the app". Fill screens and fields with sample entries of the kind people said they'd make. Write `clicks.md` from the file as `## Out` gives it. Then open the file in a headless browser (`google-chrome --headless=new --enable-logging=stderr --v=0 --dump-dom file://<path>`) and fix each script error it logs, until it logs none.
   - Pages: one `<part>.md` each, in the form `## Out` gives.
5. Write `system.svg` by hand and `system.md` as `## Out` gives. Put in `## Decisions` only rows of the four kinds, each `proposed`. A row whose Decision goes past its quote's words, or rests on a pick, is From `*`.
   Then go to step 7.
6. Revising: record a checksum of each file in `round-<N>/`; copy it to `round-<N+1>/`; save the markup as `round-<N+1>/markup.md`.
   - Change only what a note asks for and what that forces (a link to a removed screen, say). Keep names, look and code where no note touches them.
   - Set a row `approved` where the markup approves it; add a row for a decision a note makes, with the note quoted in From.
   - Set each `## Interface` part the markup approves (`Approved: all`: every part no note changes) to `(approved <the markup's date, word for word>)`; a part a note changes, or a new one, is `(proposed)` until a later markup approves it.
   - Take a question to `skillz:settle-question` only when a change can't be written without its answer.
   - Bring `clicks.md` in line with every screen a change touches.
   - Write `changes.md`. Diff each file against `round-<N>/` and undo any hunk `changes.md` doesn't account for. Check the checksums of `round-<N>/` again.
7. Run `python3 <this SKILL.md's folder>/scripts/check-design.py <the round's folder>`; fix until `FAILS: 0`.
8. Return what `## Out` says.
