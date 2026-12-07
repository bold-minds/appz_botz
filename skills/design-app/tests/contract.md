# design-app contract

What design-app reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it. The board layout is the one the owner approved on December 7th, 2026 (Feedling design, round 1); the owner accepted this contract on the decision page the same day (P1, P2; Q1 no click-through file; Q3 the diagram as the last row and run choices as questions). Apps with no screens are left for later (Q2: "I don't want to worry about this yet").

## Reads

- What people said: their words, each with where it was said, apart from anything AI added.
- A folder to write the design in.
- The `skillz:settle-question` skill.
- Optional: the decision page's address, once the caller has published it; without one, `board.md`'s `## Decisions` names `decide.html`, and the caller puts the address in with `board.py --decisions-link` when it publishes.
- When revising: the latest round, `round-<N>/`, and what came back on it, with the date:
  - `comments.md`: one block per board comment, `### <row n>. <name> — <phone|computer>` then the owner's words as given; an answer to a question in the thread follows as `Answer: <words>`.
  - `calls.md`: the decision page's saved `lines` (`P1: accept`, `P2: change: <sentence>`, `P3: reject`, `Q1: pick`, `Q2: answer: <text>`), as `scripts/decisions.py apply` reads them.
  - `notes.md`: the decision page's saved `notes`, one per line, `P1: <note>`.
  - `Approved: all` when the owner approves the round as it stands.
  At least one of these comes back; any of them may be missing.

## Writes, in the folder

- `said.md`: what people said, copied as given; when revising, one line added per comment and per call, in the same form, with where it was said and `<date>` written word for word as the caller gives it (`December 7th, 2026`, never reformatted):
  - `- (design board comment on <name>, <phone|computer>, <date>, owner) "<words>"`, an answer in its thread added as ` / which part: "<answer>"`;
  - `- (decision page, <date>, owner, <accepted P<n>|changed P<n>|rejected P<n>|Q<n> picked|Q<n> answered>) "<the proposal as accepted, changed or rejected, the pick, or the answer>"`, a note on it added as `; note: "<note>"`;
  - `- (<where>, <date>, owner) "Approved: all"` when the owner approves the round.
- With `Approved: all` and no comments or calls, the approval line is the only thing written: no new round. If the approved round has leftovers (the "What stands" checks below fail), design-app does the `Clean` revision itself, then writes the approval line for the cleaned round; the owner's approval is never held up by leftovers, which are the skill's own misses.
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

  ## How it runs
  ### <n>. System
  Shows: <each part that runs and how they talk, one plain line>
  Diagram: system.svg

  ## Decisions
  <link to the decision page>
  ```

  Rows are numbered 1 up across the sections. The System row has no trace line. A row's trace lines name every quote it rests on, several joined by `, `. `## Your calls` and `## You accepted` are empty in a first design (round 1 written from what people said), and an empty section is left off the board. An accepted proposal is a `You accepted:` trace line on each row it changes, and its own row in `## You accepted` only when it needs a screen of its own.
- `round-<N>/system.svg`: the system diagram drawn by hand as SVG, never Mermaid: each part that runs and the calls between them, at most 760 px wide, every label clear of lines.
- `round-<N>/decisions.md`: the proposed additions and open questions, in the form `scripts/decisions.py check` passes (`### P<n>`, `### Q<n>`). Nothing no one asked for is drawn; it is a `P<n>` here. Each choice about what runs (storage, hosting, outside services, a sign-in method) that no one's words settle is a `Q<n>` with a pick. Each disagreement `scripts/compare-stands.py` prints with no `Asked:` line is a `Q<n>`: its `Question:`, `Pick:` and `Why:` as printed, and `Blocks: what stands` (owner, December 7th, 2026: "sure" to sorting twice and asking where the sorts disagree). Its pick is a suggestion, the reading the evidence supports best, and nothing moves on it (owner, December 7th, 2026, after a Clean applied the stricter picks before any answer and took approved screens off the board: nothing the owner approved changes on an open question). Until it is answered, `stands.md` holds the approved reading of that line (a line one sort keeps as a want stays a want; a Ruled out entry stays only when both sorts give it), and write-requirements waits, as it does for any open design decision; once it is answered, `stands.md`, and every later round, follows the answer. Each conflict `compare-stands.py` prints (a Ruled out Term in a standing want's own words) is a `Q<n>` the same way. Each removal what stands would force is a `Q<n>` too, with `Blocks: what stands` (December 7th, 2026: a Clean must never remove an approved row, screen or feature on its own): `Question: Remove "<row name>"? It rests on "<words>", which "<later words>" replaced.` (or `... rules out.`), `Pick:` a suggestion, `Yes, remove it` or `No, keep it` (keep when an approval of a round comes after the later words in `said.md`), and a `Why:` ending `Nothing changes until you answer.`; the round keeps what it asks about, as it was, until the owner answers.
- `round-<N>/decide.html`: the decision page, built from `decisions.md` by `scripts/decisions.py page`.
- `round-<N>/board-writes.json`: the whiteboard documents for `board.md`, made by `scripts/board.py`: title, the intro line, Your calls, one white section per `##`, one row per `###` (caption at x 0 wrap 300, phone embed at x 340 390×870, computer embed at x 780 1280×826; the System row's diagram as one embed at x 340), the decisions link last; each embed's html is its file, byte for byte.
- `round-<N>/stands-a.md` and `round-<N>/stands-b.md`: two sorts of `said.md`, in `stands.md`'s form, each made by its own subagent (sonnet, medium effort; low effort read layout comments and nearby topics as replacing wants, December 7th, 2026) given only `said.md` and the form and sorting rules below. One sort varied between runs (December 7th, 2026: one run put the answers that kept the app to one person on one device under Ruled out, another under Wants, so nothing later excluded sign-in, accounts, servers or syncing; and it kept a want a later pick had changed); two sorts compared line by line catch what one misses.
- `round-<N>/stands.md`, what stands now, the only source later steps build from (owner, December 7th, 2026: "there's the design, requirements and now milestones that all seem to have \"residual\" errors"), written by `scripts/compare-stands.py <round>/stands-a.md <round>/stands-b.md --write <round>/stands.md` (with `--keep <round-N>/stands.md` when revising, even when round N has no stands.md), never by hand. In this form and no other:

  ```
  # What stands: <app>

  ## Wants
  - <what the owner wants, one plain line>: "<shortest exact quote>" (<where, as said.md gives it>)

  ## Ruled out
  - <what is not part of the app>: "<the words that rule it out>" (<where>)
    Terms: <word or phrase>, <word or phrase>, …

  ## Replaced
  - "<the earlier words>" (<where>): by "<the later words>" (<where>)
  ```

  A line can be both a want and an exclusion (owner, December 7th, 2026). `## Wants` and `## Replaced` share out every line of `said.md` the owner said or picked, each in exactly one: a want that still stands under `## Wants`; a want a later line decides differently (the same feature or choice, a different outcome: an answer that picks another way, a rename, a removal; for all of it or a part; an accepted proposal whose feature was later removed counts), under `## Replaced`, naming the line that replaced it. A later line on a nearby topic, a point of style or layout, or a detail added to the same feature replaces nothing (owner, December 7th, 2026: a low-effort sort had a read/starred comment replace "starred items", and a wrap-don't-cut comment replace a headlines-only list); the sorting rules give the sorts two or three neutral examples of each. A line that only says no (a dropped item, a feature removed) is in neither, only under `## Ruled out`; `## Dropped` items from said.md are quoted with the where `dropped`. `## Ruled out` is drawn from the other two: each entry names what is excluded, quotes the `## Wants` line or the line that only says no that excludes it, and gives the `Terms:` a later file must never use for it; one line may back several entries. A line rules out only what it says no to, or what lies outside a limit it states: an answer that limits who uses the app, where it runs, where its data lives or what is shared rules out what lies outside that limit, and nothing inside it or next to it. An `"Approved: all"` line isn't sorted, nor is an answer to a question on what stands (`Blocks: what stands`), which settles the sorting, not the app. Everything on the board rests only on `## Wants`.

  `scripts/compare-stands.py <a.md> <b.md> [--said <said.md>] [--decisions <decisions.md>] [--keep <stands.md>] [--write <stands.md>]` (said.md by default beside the round, decisions.md by default in it) compares the two sorts line by line, each line matched by an entry's quote and where: the same place for every line (`## Wants`, `## Replaced`, or `## Ruled out` alone), and, on a line both put in one place, the same things ruled out, compared thing by thing (December 7th, 2026: one sort's "app, apps", from its own entry about phone apps, had joined the other sort's sharing entry): an entry of one sort is the same thing as an entry of the other on that line when they share a Term or a word of their names (less a plural s), and on a line both read as only saying no, one entry each is one thing. `--write` unions the Terms of the same thing only, never into a different thing's entry (and, with `--keep`, the earlier round's: into the same thing's entry, or as its own entry when none here is that thing, while the line still rules something out). A thing only one sort rules out is a disagreement, `Does "<words>" rule out <thing>?`, asked by its line and its name; until answered it isn't written (on a line that only says no, at least one sort's entries are), answered yes it is written as its own entry. A sort not in the form, or not placing every line, is a `FAIL <draft>: <what>` line, then `FAILS: <n>`, and nothing is compared. Each disagreement is printed as `DISAGREE (<where>) <words>: a <place>; b <place>`, then `Question: Does "<earlier words>" still stand after "<later words>"?` (or `Does "<words>" rule out <thing>?`, or `Does "<words>" ask for anything besides ruling out <thing>?`), `Pick:` one of the question's two readings (`Yes, it still stands` or `No, the later words replace it`; `No, it doesn't rule that out` or `Yes, it rules that out`; `Yes, it's a want too` or `No, it only rules that out`), `Why:` the evidence and `Nothing changes until you answer.`, and `Asked: Q<n>` when decisions.md already asks it, still open; then `DISAGREEMENTS: <n>` last. The pick is the reading the evidence supports best, not the stricter one by rule: replaced when the later line's where says it replaces the line; else the approved reading when the round `--keep` names rests on it (a row of its board traces the line; for a rule-out question, a Term of the thing is on a row or screen); else still stands when the later line is a dropped item; else the reading of the sort that found something. `--write` writes the agreements, and each disagreement at its approved reading while its question is open, whatever the pick (a line one sort keeps as a want stays a want; a Ruled out entry stays only when both sorts give it, so a line Replaced in one sort and under Ruled out alone in the other is Replaced); once decisions.md has answered it, as the answer says (the reading it names; an answer in other words takes the pick's reading when it is the pick, the other when it isn't); an answered disagreement isn't printed. Then, on what that writes: a Ruled out Term found in a standing `## Wants` quote (on another line than the entry's) is a conflict, not an exclusion (December 7th, 2026): printed as `CONFLICT (<want's where>) <want's words>: Ruled out <thing> (<where>) uses <terms>`, `Question: Does "<limiting words>" rule out <thing>, which "<want words>" asks for?`, `Pick:` `No, it doesn't rule that out` when the earlier round's board traces the want or the want comes after the limit in said.md, else `Yes, it rules that out`, `Why:` the evidence and `Nothing changes until you answer.`, and `Asked: Q<n>` when already asked; open or answered no, `--write` takes the term off the entry (an entry left with none goes, and a line that only said no is then Replaced by the want); answered yes, the term stays and the want is Replaced by the limit. A conflict counts in `DISAGREEMENTS: <n>`. And a removal question answered `No, keep it`: the words it rests on stand under `## Wants`, named for the row, and each Term in the row's name leaves the Ruled out entries the later words back (a Term in the words themselves is then a conflict, asked: the words may name more than the row); open, or answered remove, it changes nothing in `stands.md`.
- With `Clean` as the revise input (the caller asks to bring the round in line with what stands), a revision with no comments or calls: round N+1 fixes every row, trace, screen and decisions line that rests on something Replaced or uses a Ruled out term, each change in `changes.md` as `- forced by what stands: <what changed>`, and nothing else. A Clean may retrace a row, reword a name, caption or Shows line, and take a Ruled out word off a screen; it never removes a row, screen or feature round N has on its own: each removal is asked as `decisions.md` above says (its `changes.md` line `- forced by what stands: asked Q<n>`), and the round keeps it until answered. The same holds for what stands forces in any revision.
- When revising: `round-<N+1>/` beside `round-<N>/` (left byte for byte), holding `comments.md`, `calls.md` and `notes.md` copied as given (those that came back), `decisions.md` with the calls written in by `decisions.py apply`, and `changes.md` (`- "<the comment's words, or the call's line as given, e.g. P1: reject>": <what changed>`, one per comment or call, then `- forced by <change>: <what changed>`). A comment whose words don't name the part it means changes nothing: its line is `- "<comment>": asked which part`, and the question goes back in the return. Every revision, `Clean` included, sorts `said.md` twice again after the calls are written into `decisions.md`; each question on what stands it adds is a `changes.md` line `- forced by what stands: asked Q<n>`.

## Returns

When an input is missing: nothing written, and one line per missing input, `Missing: <the input as ## Reads names it>: <what it must contain>`.

Otherwise:

The reply's fixed lines, which are what `scripts/finish.py <round>` (with `--decisions-link <address>` when the caller gave one) prints on the round as the skill leaves it, copied as printed from its last run, never written by hand (owner, December 7th, 2026: the checks "have to run after any change"), each its own line:
- `Round: <round>/`, `Board: <round>/board-writes.json` and `Decision page: <round>/decide.html`, for the caller to publish (the board's db and a page with the `db` capability);
- each open proposal and question, `<P<n>|Q<n>>: <Proposal or Question> Pick: <Pick>`, the pick word for word as `decisions.md` gives it;
- `check-design.py: <its last line>`.

Then the change list when revising (naming `changes.md`), and each "which part" question as its own line `Which part: "<the comment's words>" (<n>. <name> — <phone|computer>)?`.

## Checks (`scripts/check-design.py <round>`)

`scripts/finish.py <round>` builds `decide.html` with `decisions.py page` and `board-writes.json` with `board.py`, runs `check-design.py`, and prints each FAIL, then the reply's fixed lines; it exits 1 when check-design.py's last line isn't `FAILS: 0`. It is the last thing the skill runs on a round: after any change to a file in it or to `said.md`, it runs again.

Every screen row's two files exist and are under 14,000 characters; the System row's `system.svg` exists, is SVG and holds no Mermaid; every screen file is in a row; every Your calls line ends with the owner's words in quotes and every trace line holds a quote; every quote is in `said.md`; rows are numbered 1 up with no gaps; `decisions.md` passes `decisions.py check`; `board-writes.json` matches `board.md` and each embed matches its file by hash.

What stands (same script): `stands.md` is in its form; every owner line of `said.md` (matched by its quote and where) is under exactly one of `## Wants` and `## Replaced`, or, when it only says no, quoted under `## Ruled out` alone; no `## Ruled out` entry quotes a `## Replaced` line; a dropped item is under `## Ruled out` alone; an `"Approved: all"` line and an answer to a question decisions.md asks with `Blocks: what stands` need no section; every trace quote on the board and every Your calls quote is a `## Wants` quote, never a `## Replaced` one; no `## Ruled out` term appears in a board row (its name, `Shows:` or trace lines), in any screen's visible text, or in an open proposal, or an accepted one not listed under `## Replaced`, of `decisions.md` (`## Your calls` lines, answered questions and replaced proposals may name it, since they record the history); no accepted proposal is listed under `## Replaced` while still traced on the board; a removal question is in its form, its Pick `Yes, remove it` or `No, keep it`, its Why ending `Nothing changes until you answer.`, and while open it names a row on the board and words in said.md. While a removal is open its row stays as it was: its traces, name, Shows and screens aren't checked against what stands, and a Ruled out term in its name isn't flagged anywhere.

Sorted twice (graded by `grade.py`, from the session's tool calls and the round's files): `compare-stands.py` ran on the round's two sorts, every disagreement it prints on them is a `Q<n>` on the decision page with `Blocks: what stands`, and `stands.md` is what its `--write` makes of them (with `--keep` the earlier round's, when revising). A Clean revision keeps every row and screen file the earlier round had, unless the owner answered a removal question on that row `Yes, remove it`.
