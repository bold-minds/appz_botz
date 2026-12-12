---
name: design-system
description: Write the technical design of a whole app, once, after its requirements are ready and before its milestones are planned - drawn in levels, Level 1 its services and infrastructure with the numbered flows between them (each its protocol or file, what crosses and what happens when it fails), then a Level 2 for each service with its components and the lettered calls or events between them, each component with its one job and the rules it owns, and, through design-api, the API of each service other parts call; what it is built with, what data is kept where, how it runs and how it is tested - built only from what still stands of what people said and the requirements, with no fixed list of concerns; written as a system file and one hand-drawn drawing per level the owner reads as a page and comments on, with each hard-to-undo choice nothing settles put to the owner as a question with a pick; revise it from the decision page's calls and notes and the owner's comments. Use whenever an app's architecture, tech stack or system design is written or revised.
---

# Design system

## In
- `<requirements folder>/data/requirements.md` and `<requirements folder>/data/decisions.md`, from `write-requirements`: each requirement `**A<n>. <sentence>.**` with its `Said:` and `From:` lines; `decisions.md` with no `Status: open`.
- `<design folder>/said.md` and `<design folder>/round-<N>/`, the highest round, from `design-app`, approved: `design-app`'s `check-design.py --approved` prints `Approved: yes` for it. In the round:
  - `board.md`: its rows (`### <n>. <name>`, `Shows:`, `Phone: screens/<stem>.html`);
  - `screens/`: the files the rows point to;
  - `stands.md`: what stands: `## Wants`, `## Ruled out` (each with its `Terms:` line), `## Replaced` (the earlier words, and the later words that replaced them), and, when there, `## For the tech design`: the owner's own words on how or where the app is built or runs (`- "<words>" (<where>)`), which the design and the requirements leave to this skill.
- The app's code, when there is any, and its recorded decisions.
- A folder to write in.
- The `skillz:settle-question` skill, and the `design-api` skill (`<this SKILL.md's folder>/../design-api/SKILL.md`).
- When revising: this skill's folder as it left it, the date, written word for word in every `Decided:` (`December 7th, 2026`), and at least one of, in the folder:
  - `calls.md`: the decision page's saved `lines` (`Q1: pick` · `Q2: answer: <text>`);
  - `notes.md`: its saved `notes`, `Q1: <note>`, one per line;
  - `comments.md`: the owner's comments on the system page, `### <section, box or picture>` then the words as given;
  - newer requirements: the ids `write-requirements` added or changed since the system was written, as the caller names them.

## Out
Written in `<folder>/data/`:
- `system.md`, in this form and no other:
  ```
  # System: <app>

  ## Level 1: services and infrastructure
  - `<box>` (service | infrastructure | outside): <what it is, in plain words>.
  - (<n>) `<box>` -> `<box>`, <how it crosses: a protocol or a file>: <what crosses>. Fails: <what happens when it fails>.

  ## Level 2: <service>
  - `<component>`: <its one job>. Owns: <rule> (A<n>, A<n>); <rule> (A<n>). Interface: <functions, commands or screens it offers>.
  - (<letter>) `<component>` -> `<component>`, calls | events: <the calls or events that cross>. Fails: <what happens when it fails>.
  - (<n>) `<component>` -> `<Level 1 box>`.

  ## Built with
  - <what>: <the choice> (<A<n>, …> | <Q<n> picked> | said: "<the owner's words>" | default: <why, one line>)

  ## Data
  - `<what is kept>`: <its fields>, kept in `<component>`, for A<n>, A<n>.

  ## How it runs
  - <how people get, open or update it>: <how> (A<n>, A<n>)

  ## How it's tested
  - unit, behavior and e2e tests: <how unit tests run for this app>; behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data before each scenario; behavior tests run each scenario's Given/When/Then word for word (<the tools>); e2e tests run the app as people use it (<the tool>)
  ```
  An app with no program that keeps running (a command-line tool) says `behavior and e2e tests run the built command, an app with no program that keeps running` where the Compose clause goes. After that clause, each outside web service a program calls takes ``; `<outside box>` faked by <the mock server>, its mocks as files``: a widely used mock server Docker Compose runs (mmock; WireMock is the other well-known one), reached by a setting the tests give the program, never a server we write (the owner, December 11th, 2026).
  Level 1 holds every service we build, the infrastructure they run on or keep data in, and each outside thing they use; its arrows are numbered 1, 2, 3, … in turn. Each service has one `## Level 2: <service>`, in Level 1's order, holding its components; its arrows between components are lettered, each letter once in its level. Every Level 1 arrow to or from a service is in that service's Level 2 under its number, from or to the component that carries it (`- (<n>) `<Level 1 box>` -> `<component>`.` when it comes in). A component has `Owns:` only when it decides a rule. A component a Level 1 arrow comes into serves its service's API: its Interface says in plain words what the API offers; each endpoint, its request, response and failures, are `design-api`'s, in that service's API file, and system.md names none and holds no line indented under another. Every box is named in plain words for what it is to the owner, never a platform's own term for it; the tech it is built with goes in what it is. A Built with or How it runs line may rest on ids, picks and the owner's words together, `(A2, Q1 picked, said: "<words>")`; an answered question is still cited `Q<n> picked`. Every line rests on requirement ids, a question, the owner's words, or a default with its reason. A Built with line names, for each job the app needs done (reading a feed, sending mail, keeping settings, a date, a cache), the widely used, maintained library for it, or the feature of a framework already chosen: that is the default. A job in Built with or How it's tested that needs a tool (a parser, a mock of an outside service) names the widely used one, or is a question with the candidates and a pick; never an unnamed "local copy" (the owner, December 11th, 2026: "a whole web server was created instead of finding libraries and asking which to use"). Our own code (`of our own`, `hand-written`) is a choice that rests on a requirement, a question's pick or the owner's words, with why no library or framework feature fits (the owner, December 10th, 2026: "it seems like we are not leaning into using popular libraries"); never on a `default:`, and "nothing to add" is no reason to write it ourselves. Every line of `stands.md`'s `## For the tech design` is honoured: a line resting on it as `said: "<its words>"`, or a question whose pick follows it and quotes it. Each rule sits in exactly one component. A line exists only when the requirements or the design need it: no fixed list of concerns. Nothing uses a `## Ruled out` term of `stands.md` or rests on a `## Replaced` line.
- One drawing per level, drawn by hand as SVG, never Mermaid: `level-1.svg`, and `level-2-<the service's name in lower case, each run of other characters one hyphen>.svg` for each Level 2. Each draws every box its level names and no other (a Level 2: its components inside the service's boundary, and, dashed, each Level 1 box its numbered arrows reach), each box's name as `<text class="box"><name></text>`; and every arrow, its number or letter as `<text class="arrow"><n></text>` beside the line, never on it.
- `api-<the service's name in lower case, each run of other characters one hyphen>.md`, written by `design-api`, one for each service a numbered Level 1 arrow ends at, and no other: the API's shared rules, its one error shape, and a block per endpoint under the component serving it, passing `design-api`'s `check-api.py`.
- `system.html`: the page the owner reads and comments on, built from `system.md`, the drawings and the APIs by `scripts/system_page.py`: Level 1, then each Level 2, each picture followed by its flow table and its components, the card of a component serving an API showing its rules and error shape, then its endpoints as tabs, one per endpoint, each showing its request and response as tables with their examples; then Built with, the data, how it runs and how it's tested.
- `decisions.md`: only the hard-to-undo choices the requirements and design don't settle, each a `### Q<n>` with a pick, in the form `decisions.py check` passes, and each one a `Q<n> picked` some line of `system.md` rests on; written even when it holds none (`# Decisions: <app>`, `## Proposals`, `## Questions`).
- `decide.html`: the decision page, built from `decisions.md` by `decisions.py page`.
- When revising: `changes.md`, one line per call, note and comment, `- "<the call's line, the note or the comment's words, as given>": <what changed>` (a comment `design-api` acted on keeps the line it added), and one per newer requirement, `- "A<n>. <its sentence>": <what changed>`.

Returned when an input is missing, the design isn't approved, or the requirements aren't ready: nothing written, and one line each, each path written exactly as the caller gave it:
- `Missing: <the input as ## In names it>: <what it must contain>`;
- the design without the owner's approval: `Missing: <design folder>/round-<N>/: the owner's approval in said.md, as check-design.py --approved finds it; the owner approves the design first`;
- not ready: `Missing: <requirements folder>/data/decisions.md: nothing open; open: <P<n>, Q<n>, …>`.

Otherwise returned: the lines `scripts/finish.py` prints, as printed by its last run, each on its own line: `Files: <folder>/data/`; `Publish: system.html; decide.html with the db capability` when `decisions.md` holds an open question, else `Publish: system.html; nothing to decide`; each open question `Q<n>: <Question> Pick: <Pick>`; each service `<service>: <its components, comma-separated>`; `check-system.py: <its last line>`; `Ready: yes` only when the check passes and no question is open, else `Ready: no`.

## Think
- Which requirement, answered question or stated reason does this line rest on?
- Is this choice hard to undo: would changing it later mean rewriting code or moving people's data? Then it is a question with a pick, never a default.
- Did anyone say where this runs, where its data lives, who uses it or what it talks to? If not, it is asked, never assumed.
- Does each line of `## For the tech design` hold in what this design builds, word for word?
- Is this box something we build, something we run on or keep data in, or someone else's?
- Would the owner know this box by its name, without knowing the platform?
- What crosses this arrow at this level: a protocol or a file between services, a call or an event between components? What does the other side see when it fails?
- Which services take calls over a Level 1 arrow? Each has an API, shaped by `design-api`; what crosses is its to name.
- Which one component decides this rule? Could two components each think they own it?
- Is this line here because a requirement or the design needs it, or from habit?
- For this job, which widely used library or framework feature does it? If I wrote "of our own" or "nothing to add", what requirement or word of the owner's asks for our own? Which mock server fakes each outside web service in tests?
- Does any word here name something `## Ruled out` names, or rest on words `## Replaced` lists?
- Is this question in the owner's terms, with the other ways named and what each costs?
- Is this answer, note or comment a choice, or a question back?

## Act
`scripts/` is this SKILL.md's folder's; `check-design.py` is `<this SKILL.md's folder>/../design-app/scripts/check-design.py`; `decisions.py` is `<this SKILL.md's folder>/../write-requirements/scripts/decisions.py`.

1. Check each input against `## In`; if one is missing, write nothing and return its `Missing:` line, naming `write-requirements` or `design-app` as its maker. Take the highest `round-<N>/`. It is approved only when `python3 check-design.py --approved <design folder>/round-<N>/` prints `Approved: yes`; else return the not-approved line. If the requirements' `decisions.md` has any `Status: open`, return the not-ready line naming each. Write nothing while any of these holds, and return every line that applies. They hold when revising too.
2. Read every requirement, `stands.md`, the board's rows, and the app's code and recorded decisions when there are any. Build only from `stands.md`'s `## Wants` and `## For the tech design`, the requirements, the code and its decisions. Each line of `## For the tech design` is the owner's word on how or where the app is built or runs: honour it as `## Out` says; a choice it settles is no question, and one it leaves open is asked with a pick that follows it. Never quote a `## Ruled out` or `## Replaced` line, or the words `## Replaced` lists; never use a `## Ruled out` `Terms:` word anywhere you write, not even to say it is left out, nor in a box's name.
3. Revising, calls: run `python3 decisions.py apply <folder>/data/decisions.md <folder>/calls.md "<date>"`. Write each answer into every line that rested on its question. An answer that is a question back (asking for options): set `Status:` back to `open`, delete `Decided:`, and rewrite `Why:` as `You asked: <their words>. Options: <a>; <b>; <c>. Pick <a>: <why>.`, with `Pick:` the one named answer.
4. Revising, notes, comments and newer requirements: a note is the owner's words on that card; where it asks for what its call doesn't do, treat it as a comment. A `### <box>` comment changes that box; a `### <section>` comment changes that section; a comment on the picture changes the drawings and the lines they draw. One that asks rather than says changes nothing and is settled as a question (step 9). A comment on an API's endpoints, rules or failures is `design-api`'s: hand it on when step 7 runs it for that service. Newer requirements: rest each named id on every line it changes; a question it bears on is rewritten so its `Pick:` follows the requirement's words and its `Why:` names each other way with what it costs, and an answered one it changes goes back to `open`. Keep every box's name, and every line no call, note, comment or newer requirement touches, as it was; change what they force elsewhere too. Write `data/changes.md`: one line per call, note, comment and newer requirement, in `## Out`'s form.
5. Level 1: one box per service we build, per piece of infrastructure a service runs on or keeps data in, and per outside thing a service uses; each named in plain words for what it is to the owner, with what it is and, for a service, what it is built with. For each pair that talk, one numbered arrow: how it crosses (the protocol, or the files), what crosses, and what the other side sees when it fails.
6. Level 2, for each service: one component per job, each owning the rules it decides, each rule ending with the ids it serves; a rule sits in one component only; a screen belongs to the component that serves it. Give each component what it offers others: functions, commands or screens; a component a Level 1 arrow comes into offers its service's API, said in plain words, its endpoints left to `design-api`. For each pair of components that talk, one lettered arrow: the calls or events that cross, and what happens when it fails. Carry each Level 1 arrow of the service by its number, from or to the component it starts or ends at. For each thing kept, its fields, the one component that keeps it and the ids that need it.
7. APIs: write `data/system.md` as far as its Level 2s, then for each service a numbered Level 1 arrow ends at, follow `design-api` for it, in turn, handing it this folder, the service's name, the round, the requirements folder and, revising, the comments that are its; its questions join `data/decisions.md` and its lines `data/changes.md`. Remove the API of a service no arrow ends at any more. When its endpoints show a call or a thing kept that Level 2 lacks, change Level 2 to match: the lettered calls name what the API's endpoints ask of each component.
8. Built with, how it runs, how it's tested: for each job the app needs done, name the widely used, maintained library (or the framework's own feature) that does it, never a reader, parser or helper of our own as a default; our own only when a requirement, a question's pick or the owner's words ask for it. Each line resting on ids, a question, the owner's words (`said: "<words>"`, only from `## For the tech design`), or a default with its one-line reason. How it runs holds one line for each way people get, open or update the app that a requirement needs. Tests are unit, behavior and e2e; behavior tests are Gherkin, each story scenario's Given/When/Then copied word for word into `.feature` files, run by a Gherkin runner suited to what is built (playwright-bdd on a web site, godog in Go); behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data before each scenario (an app with no program that keeps running, a command-line tool, runs its built command instead); each outside web service a program calls is faked there by a widely used mock server Compose runs, its mocks as files, the program pointed at it by a setting, and the line names it (mmock, unless a requirement, a pick or the owner's words name another); a tool a job needs is named, or asked with the candidates and a pick, never left unnamed; chaos or performance only as an e2e variant a requirement asks for, naming its id. Never assume where it runs, a server, accounts, who else uses it or keeping devices in step: what the requirements and stands don't say is asked.
9. Questions: each choice that is hard to undo (the language, where data is kept, an outside service, how it is installed, and any other a change would mean rewriting or moving data) that the requirements, the design and `## For the tech design` don't settle, and each comment or note that asks; merge those about the same choice. Settle them all at once with `skillz:settle-question`, each in its own subagent (sonnet, low effort), given only the question and what it blocks, "the system design of <app>", `stands.md`, `board.md` and `requirements.md`. Write in a choice that comes back `settled` with the ids it rests on. One that comes back `default` and is easy to undo is written in as `default: <why>`; one that is hard to undo stays a question. The rest are `### Q<n>` in `data/decisions.md`: `Question:` in the owner's words, `Blocks:`, `Pick:` (one named answer), `Why:` (what the pick gives, and the other ways), `Status: open`; the lines that need it rest on `Q<n> picked`, written with the pick. Revising: keep every earlier question with its id and status; new ones take the next ids.
10. Write `data/system.md` in `## Out`'s form, then draw each level by hand as `## Out` says: boxes with room around their words, outside things dashed, each arrow a clear line with its number or letter in a small circle beside it, no word on a line and nothing cut off.
11. Run `python3 scripts/finish.py <folder> <design folder>/round-<N>/ <requirements folder>`, adding `--app-colour <#hex>` when the caller gives the app's brand colour and `--ids <the newer requirements' ids, comma-separated>` when revising for them: it builds `data/decide.html` and `data/system.html`, runs `check-system.py`, and prints each FAIL, then the reply's fixed lines. Fix each FAIL and run it again until it exits 0:
    - form: put `system.md` in `## Out`'s form;
    - levels: number Level 1's arrows in turn; give each service its Level 2, and only services; carry each Level 1 arrow of a service in its Level 2 by its number; letter each arrow once in its level;
    - rests: end the line with the ids, the `Q<n> picked`, the `said: "<words>"` or the `default: <why>` it rests on; a choice of our own code never rests on a `default:`: name the widely used library; name only real ids and questions; rest each newer requirement on the lines it changes;
    - tech: rest a line on each `## For the tech design` line it builds, `said: "<its words>"`, or quote it in the question whose pick follows it;
    - endpoints: follow `design-api` for each service a numbered Level 1 arrow ends at, and fix what its check finds as its step 8 says; remove an API no arrow calls for; name no endpoint in `system.md`;
    - one part: give each rule to the one component that decides it;
    - names: join each arrow to boxes of its level; keep data in a component; give every box its own name;
    - diagram: draw each level in its file, as SVG, never Mermaid, with every box and arrow mark its level names and no other;
    - tested: write the one line in its form; name a chaos or performance e2e variant only with the id that asks for it; fake only an outside box of Level 1;
    - quote, term: take out the quote or the `## Ruled out` word;
    - decisions: put `decisions.md` in its form, with no proposal, and rest a line on each question or remove it.
    It is the last thing run: after any change to `data/system.md`, a drawing, an API or `data/decisions.md`, run it again, every time.
12. Return what `## Out` says, not the design: its fixed lines copied from finish.py's last run as printed, never written by hand.
