---
name: design-app
description: Design an app's screens once, before requirements, stories or code, from what people said it should do - every screen finished-looking on a phone and a computer, laid out as a board for the owner's comments, with proposed additions and open questions on a decision page - then revise it round by round from the board's comments and the page's calls. How the app is built or runs is never designed here: the owner's words about it are kept for the tech design. Use whenever an app with screens has no design, and whenever a design round comes back with comments, calls or an approval.
---

# Design app

## In
- What people said: their words, each with where it was said, apart from anything AI added.
- A folder to write the design in.
- The `skillz:settle-question` skill.
- Optional: the decision page's address, once the caller has published it; without one, `board.md`'s `## Decisions` names `decide.html`, and the caller puts the address in with `board.py --decisions-link` when it publishes.
- When revising: the latest round, `round-<N>/`, and what came back on it, with the date:
  - `comments.md`: one block per board comment, `### <row n>. <name> — <phone|computer>` then the owner's words as given; an answer to a question in the thread follows as `Answer: <words>`.
  - `calls.md`: the decision page's saved `lines` (`P1: accept`, `P2: change: <sentence>`, `P3: reject`, `Q1: pick`, `Q2: answer: <text>`), as write-requirements' `scripts/decisions.py apply` reads them.
  - `notes.md`: the decision page's saved `notes`, one per line, `P1: <note>`.
  - `Approved: all` when the owner approves the round as it stands.
  - `Clean` when the caller asks to bring the round in line with what stands; with it, no comments or calls.
  At least one of these comes back; any of them may be missing.

## Out
Written in the folder; the caller publishes `board-writes.json` and `decide.html`.
- `said.md`: what people said, copied as given; when revising, one line added per comment and per call, in the same form, with where it was said and `<date>` written word for word as the caller gives it (`December 7th, 2026`, never reformatted):
  - `- (design board comment on <name>, <phone|computer>, <date>, owner) "<words>"`, an answer in its thread added as ` / which part: "<answer>"`;
  - `- (decision page, <date>, owner, <accepted P<n>|changed P<n>|rejected P<n>|Q<n> picked|Q<n> answered>) "<the proposal as accepted, changed or rejected, the pick, or the answer>"`, a note on it added as `; note: "<note>"`;
  - `- (<where>, <date>, owner) "Approved: all"` when the owner approves the round.
- With `Approved: all` and no comments or calls, the approval line is the only thing written: no new round. If the approved round has leftovers (the "What stands" checks, `scripts/check-design.py --stands`, fail), do the `Clean` revision first, then write the approval line for the cleaned round; the owner's approval is never held up by leftovers, which are this skill's own misses.
- `round-<N>/screens/<stem>.html` and `round-<N>/screens/<stem>-desktop.html`, one pair per screen: self-contained (styles and drawings inline, no network), under 14,000 characters. Phone 390×844 with a status bar (time, signal, wifi, battery); computer 1280×800 with the app's side list. Text wraps; nothing is cut with "…". Both show the same sample entries.
- `round-<N>/board.md`, the board in this form and no other:

  ```
  # Board: <app>

  ## Your calls
  - <what was decided, one plain line>: "<the owner's words>"

  ## What you asked for
  ### <n>. <screen name>
  Shows: <what it shows, one plain line>
  <You kept|You said|You accepted|Needed for>: "<shortest exact quote>"
  Phone: screens/<stem>.html
  Computer: screens/<stem>-desktop.html

  ## Needed for those to work
  ### <n>. ...

  ## You accepted
  ### <n>. ...

  ## Decisions
  <link to the decision page>
  ```

  Rows are numbered 1 up across the sections. A row's trace lines name every quote it rests on, several joined by `, `. `## Your calls` and `## You accepted` are empty in a first design (round 1 written from what people said), and an empty section is left off the board. An accepted proposal is a `You accepted:` trace line on each row it changes, and its own row in `## You accepted` only when it needs a screen of its own.
- Nothing about how or where the app is built or runs: no system diagram, no row for it, no question on it. That is the tech design's (`design-system`), after the requirements; it comes back here only when it finds a screen can't work as drawn.
- `round-<N>/decisions.md`: the proposed additions and open questions, in the form write-requirements' `scripts/decisions.py check` passes (`### P<n>`, `### Q<n>`). Nothing no one asked for is drawn; it is a `P<n>` here. A question is about what people do and see: who uses the app, whether what one device saves shows on another, what a screen shows; never how or where it is built or runs (a website or an installed app, a server, the language, how data is stored, how it is installed). Each disagreement or conflict `scripts/compare-stands.py` prints with no `Asked:` line is a `Q<n>`: its `Question:`, `Pick:` and `Why:` as printed, and `Blocks: what stands`. Each removal what stands would force is a `Q<n>` too, with `Blocks: what stands`: `Question: Remove "<row name>"? It rests on "<words>", which "<later words>" replaced.` (or `... rules out.` when a Ruled out entry quoting those later words is what takes it away), `Pick: No, keep it` when an approval of a round comes after the later words in `said.md`, else `Pick: Yes, remove it`, and a `Why:` ending `Nothing changes until you answer.` Every pick is a suggestion: nothing moves on it until the owner answers.
- `round-<N>/decide.html`: the decision page, built from `decisions.md` by write-requirements' `scripts/decisions.py page`.
- `round-<N>/board-writes.json`: the whiteboard documents for `board.md`, made by `scripts/board.py`: title, the intro line, Your calls, one white section per `##`, one row per `###` (caption at x 0 wrap 300, phone embed at x 340 390×870, computer embed at x 780 1280×826), the decisions link last; each embed's html is its file, byte for byte.
- `round-<N>/stands-a.md` and `round-<N>/stands-b.md`: two sorts of `said.md`, each made apart from the other, in `stands.md`'s form. When revising, they sort only the lines `scripts/compare-stands.py --new` prints, those new since round N's `stands.md`; at `NEW: 0` there are none.
- `round-<N>/stands.md`, what stands now, the only source later steps build from, written by `scripts/compare-stands.py` from the two sorts. When revising, every entry round N's `stands.md` settled stands as it was, never sorted again: only an answer to one of its questions, or a new line the sorts agree replaces it, moves a line. In this form and no other:

  ```
  # What stands: <app>

  ## Wants
  - <what the owner wants, one plain line>: "<shortest exact quote>" (<where, as said.md gives it>)

  ## Ruled out
  - <what is not part of the app>: "<the words that rule it out>" (<where>)
    Terms: <word or phrase>, <word or phrase>, …

  ## Replaced
  - "<the earlier words>" (<where>): by "<the later words>" (<where>)

  ## For the tech design
  - "<the owner's words>" (<where>)
  ```

  `## For the tech design` is there only when it has a line.

  How a sort places each line of `said.md` the owner said or picked:
  - Words about how or where the app is built or runs (a website or an installed app, a server, the language, how data is stored, how it is installed) are placed under `## For the tech design`, quoted with their where, and that places their line. They are never a want, never under `## Replaced`, and back no `## Ruled out` entry. A line that also says what people do or see is a want for those words, quoted apart. Who uses the app, and whether what one device saves shows on another, are about what people do and see: wants.
  - The rest: `## Wants` and `## Replaced` share them out, each in exactly one. A want that still stands is under `## Wants`. A want is under `## Replaced` only when a later line decides the same thing differently: the same feature or choice, with a different outcome (an answer that picks another way, a rename of its label, a removal), for all of it or a part; it names that later line, which carries what still stands. An accepted proposal whose feature was later removed counts. A later line on a nearby topic, a point of style or layout, or a detail added to the same feature replaces nothing: both stay under `## Wants`. For example:
    - replaced: "Show prices in dollars", by a later "Show prices in euros instead"; "Email a receipt", by a later "No receipts"; a button "Save draft", by a later "Call it Keep for later".
    - not replaced: "Each order shows its total", by a later "Put the total on the right" (layout); "A list of recipes", by a later "Let long recipe names wrap" (style); "Search orders by name", by a later "Group orders by month" (a nearby topic, decided on its own).
  - A line that only says no (a dropped item, a feature removed) is in neither: it is under `## Ruled out` alone. `## Dropped` items are quoted with the where `dropped`.
  - `## Ruled out` is drawn from `## Wants` and `## Replaced`: each entry names one thing that is not part of the app, quotes the `## Wants` line, or the line that only says no, that excludes it, and gives the `Terms:` a later file must never use for it (its names, singular and plural, and the parts it would need). One line may back several entries. A line rules out only what it says no to, or what lies outside a limit it states: an answer that limits who uses the app, where it runs, where its data lives or what is shared rules out what lies outside that limit, and stays under `## Wants` too. What lies inside the limit, or next to it, is not ruled out. For example:
    - "Only on this laptop" rules out syncing, a server and other devices; not saving a file or printing.
    - "Only I use it" rules out other people's accounts and sign-in; not sending something out of the app by email or a link.
    - "No photos" rules out taking, attaching or showing photos; not the icons the app draws.

    A Term is never a word a `## Wants` quote uses for what it asks for: that is a conflict, not an exclusion, and `scripts/compare-stands.py` takes the Term off and asks.
  - Each quote is the line's shortest exact words, with its where exactly as `said.md` gives it. An `"Approved: all"` line isn't sorted.
  - A line's `; note: "<note>"` is the owner's words too, a line of its own with that line's where: a sort places it like any line, quoting the note's own words; placing the call before it never places its note.
  - Given new lines, a sort places each of them, and an earlier line only under `## Replaced`, by a new line that decides the same thing differently; nothing else about an earlier line.

  Everything on the board rests only on `## Wants`; no row, Your calls line or question rests on words `## For the tech design` quotes.
- With `Clean` as the revise input, a revision with no comments or calls: round N+1 fixes every row, trace, screen and decisions line that rests on something Replaced or uses a Ruled out term, each change in `changes.md` as `- forced by what stands: <what changed>`. `stands.md` holds, for each line a `Blocks: what stands` question still asks about, the reading round N rests on: nothing the owner approved changes on an open question, whatever its pick; only the answer moves it. A Clean may retrace a row, reword a name, caption or `Shows:` line, and take a Ruled out word off a screen; it never removes a row, screen or feature round N has on its own: each such removal is asked as `decisions.md` above says, and the round keeps it, as it was, until the owner answers. A removal answered remove is made in the next revision; one answered keep stands, as `stands.md` then says.
- When revising: `round-<N+1>/` beside `round-<N>/` (left byte for byte), holding `comments.md`, `calls.md` and `notes.md` copied as given (those that came back), `decisions.md` with the calls written in by `decisions.py apply`, and `changes.md` (`- "<the comment's words, or the call's line as given, e.g. P1: reject>": <what changed>`, one per comment or call, then `- forced by <change>: <what changed>`). A comment whose words don't name the part it means changes nothing: its line is `- "<comment>": asked which part`, and the question goes back in the return.
- A round drawn before this skill left how the app runs to `design-system` may have a System row (`Diagram: system.svg`) and a `system.svg`: any revision of it takes both off, each a `changes.md` line `- forced by the tech design's scope: <what was taken off>`.
- A revision whose calls change nothing drawn (no screen row, `Shows:`, trace or screen; only `stands.md`, `decisions.md`, `## Your calls` lines, the decision page, or an older round's System row and `system.svg` taken off) keeps the owner's approval of round N: no approval line is written, and `scripts/check-design.py --approved` says it carries over. A revision that redraws anything, or a board comment, needs the owner's approval again.
- Returned: the lines `scripts/finish.py` prints on the round, as printed by its last run: `Round: <round>/`, `Board: <round>/board-writes.json` and `Decision page: <round>/decide.html` for the caller to publish (the board's db and a page with the `db` capability), `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>` for each open proposal and question, `Approved: <yes|no>: <why>`, and `check-design.py: <its last line>`. Then the change list when revising (naming `changes.md`), and each "which part" question as its own line `Which part: "<the comment's words>" (<n>. <name> — <phone|computer>)?`.

## Think
- Does every row rest on words in `said.md`, or on a screen those words can't work without? Is anything drawn that no one asked for?
- Is each trace quote the shortest exact words that say it, or a reading of them?
- Does any screen show accounts, sign-in or an outside service no one named?
- Is this line about what people do and see, or about how or where the app is built or runs?
- Does each screen look finished at its size, with nothing cut, overlapping or left as a box, and do phone and computer show the same entries?
- Does any row, screen or proposal rest on words a later line replaced, or name something ruled out, in any of its words?
- When revising: does each change trace to a comment or call, or to a change one forced? Does each comment's wording name the part it means?

## Act
`decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`; `scripts/` is this SKILL.md's folder's.

1. Check each input against `## In`. If what people said, the folder or `skillz:settle-question` is missing, or when revising the round is, or all of `comments.md`, `calls.md`, `notes.md`, `Approved: all` and `Clean` are, write nothing; return one line per missing input, `Missing: <the input as ## In names it>: <what it must contain>`. Copy what people said to `said.md` unless it is there. When revising, go to step 8.
2. Write `<round>/stands.md` before the board, from two sorts. Start two subagents together (sonnet, medium effort), each given only `said.md` and `## Out`'s `stands.md` form and sorting rules, as written; one writes its sort to `<round>/stands-a.md`, the other to `<round>/stands-b.md`. Run `python3 scripts/compare-stands.py <round>/stands-a.md <round>/stands-b.md --write <round>/stands.md`, adding `--keep <round-N>/stands.md` when revising (even when round N has none: the script reads its board and screens beside it). A sort it FAILs is made again by a fresh subagent. Each `DISAGREE` and `CONFLICT` it prints with no `Asked:` line goes in `decisions.md` as `## Out` says. Until the owner answers, `stands.md` holds the approved reading of that line, as the script writes it (a line one sort keeps as a want stays a want; a Ruled out entry stays only when both sorts give it), never the pick; once answered, the answer, which the script reads from `decisions.md`. Never write `stands.md` by hand.
3. List the screens: each thing people said they'd do or see, then each screen those can't work without (a wait, what a list opens to, an empty state the words force). Give each a name, a stem (lowercase, hyphens), its section and its trace quotes, from `## Wants` only. The first screen is the first thing people said they'd do. Anything else that would help is a `P<n>`, never a screen. Nothing drawn or proposed names a Ruled out term.
4. Take each choice the screens can't be drawn without to `skillz:settle-question`, with what people said; start independent ones together, and take each `New question:` it returns back to it as a question of its own. Draw `settled` answers as their quote says; put each `default`'s Answer and each `question`'s Pick in `decisions.md` as a `Q<n>` with that pick, and draw by the pick. Who uses the app, and whether what one device saves shows on another, are asked when no words settle them: never draw accounts or sign-in no one asked for. Never ask how or where the app is built or runs.
5. Draw the first screen's pair yourself, as `## Out` gives: the app's name and one brand colour, a real type scale, cards, icons drawn inline; sample entries of the kind people said they'd make. Render each file headless, outside the round folder (`google-chrome --headless=new --hide-scrollbars --window-size=390,844 --screenshot=<png> file://<file>`; `1280,800` for the computer), read the image, and fix until it looks finished. Never open a browser window.
6. Draw the rest at once, a subagent per screen (sonnet, medium effort), each given `said.md`, `stands.md`, the screen list with stems, its screen, the first pair as the style reference, and step 5's render-and-look. Meanwhile write `decisions.md`: `# Decisions: <app>`, then `## Proposals` (`Proposal:`, `Why:`, `Pick: accept|reject`, `Status: open`) and `## Questions` (`Question:`, `Blocks:`, `Pick:` one named answer, `Why:`, `Status: open`), step 2's questions among them. Run `python3 decisions.py check <decisions.md>` until `FAILS: 0`.
7. Write `board.md` in `## Out`'s form. Under `## Decisions` put the decision page's address if the caller gave one; when revising, else the address under `## Decisions` in round N's `board.md` (the page is updated in place); else `decide.html`. Go to step 10.
8. Revising: with `Approved: all` and no comments or calls, run `python3 scripts/check-design.py --stands <round-N>`. At `FAILS: 0`, add the approval line to `said.md`, write nothing else, and return. Otherwise add the approval line to `said.md`, then make round N+1 as `Clean` below, through step 11. For comments, calls or `Clean`: record a checksum of each file in `round-<N>/`; copy it, less its three stands files and what came back on it (`comments.md`, `calls.md`, `notes.md`, `changes.md`), to `round-<N+1>/`; save `comments.md`, `calls.md` and `notes.md` there as given.
   - Add one line per comment and per call to `said.md`, in `## Out`'s forms, with its thread answer or its note from `notes.md`. When there is a `calls.md`, run `python3 decisions.py apply <round-N+1>/decisions.md <round-N+1>/calls.md <date>`.
   - Run `python3 scripts/compare-stands.py --new <round-N+1> --keep <round-N>/stands.md`. At `NEW: 0`, sort nothing: run `python3 scripts/compare-stands.py --keep <round-N>/stands.md --write <round-N+1>/stands.md`. Otherwise write `round-<N+1>/stands.md` as step 2 does, each sort also given the lines `--new` printed. Add the questions it prints to `round-<N+1>/decisions.md`, each a `changes.md` line `- forced by what stands: asked Q<n>`, and ask nothing else about what stands. In a `Clean`, each line `--new` printed is a `changes.md` line too, `- forced by what stands: sorted in "<its words>" (<where>)`.
   - A round with a System row (`Diagram:`) or a `system.svg`: take both off, as `## Out` says.
   - `Clean`: run `python3 scripts/check-design.py --stands <round-N+1>` and fix every row, trace, Your calls line, screen and `decisions.md` line it flags, by rewording only: retrace a row to the `## Wants` line that replaced its quote, requote a Your calls line resting on words for the tech design to the call's own words, reword a name, caption or `Shows:` line, take a Ruled out word off a screen or out of a proposal. When nothing stands for a row, or a fix would take away a row, screen or feature (a button, a setting, an icon), don't: add its removal question to `decisions.md` as `## Out` says, keep it as it was, and run the same `compare-stands.py --write` again. Each fix and each removal asked is a `changes.md` line `- forced by what stands: <what changed, or asked Q<n>>`. Fix only what the check flags: a row, screen or setting the round has stays, as it is, for every line an open `Blocks: what stands` question asks about. Never change `stands.md` to quiet the check.
   - A comment whose words don't name the part it means ("move this" on a whole screen): don't guess; change nothing for it, write its `changes.md` line as `asked which part`, and return the question.
   - Each accepted proposal (a changed one as its new sentence) is drawn and traced `You accepted: "<proposal>"`: on each existing row it changes, as a trace line there; only when it needs a screen of its own, as a new row in `## You accepted`. Each answer, and each comment that decides something, gets a `## Your calls` line.
   - Change only what a comment or call asks for, what that forces and what stands forces, which is never a removal: what stands would remove is asked, as in `Clean`. Keep names, look and code where none touches them. Draw new or changed screens as steps 5 and 6 do, with an unchanged screen as the style reference.
   - Write no approval line: finish.py's `Approved:` line says whether the owner's approval of round N carries over.
9. Write `changes.md`. Diff each file but the three stands files against `round-<N>/` and undo any hunk `changes.md` doesn't account for. Check the checksums of `round-<N>/` again.
10. Run `python3 scripts/finish.py <round>`, with `--decisions-link <address>` when `## Decisions` holds an address: it builds `decide.html` and `board-writes.json`, runs `check-design.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL in the round, never in `stands.md` for a What stands FAIL, and run it again until it exits 0. It is the last thing run on the round: after any change to a file in it or to `said.md` (a screen, `decisions.md`, `board.md`, a style touched up after looking at a render), run it again, every time.
11. Return what `## Out` says, its fixed lines copied from finish.py's last run as printed, never written by hand; return nothing that run hasn't seen.
