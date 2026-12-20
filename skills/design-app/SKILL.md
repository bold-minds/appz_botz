---
name: design-app
description: Draws every screen of an app for a phone and a computer, looking finished, from what the owner said, along with a page of everything the app does and a page of the flows people go through it, then redraws them from the owner's comments until they approve. Use when an app with screens has no design yet, or when its design has comments or new words to work in.
arguments: [words, wants, notes, needs, out]
model: sonnet
effort: high
hooks:
  Stop:
    - hooks:
        - type: command
          command: '"${CLAUDE_PLUGIN_ROOT}"/skills/design-app/scripts/check_board.py --hook'
          once: true
---

# Design app

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json`, the file of everything the owner has said |
| `wants` | `wants.json`, made by `/skillz:sort-words`. The `sorted.json` next to it has to show that everything the owner said has been sorted, apart from comments and answers on this design, and that no question is waiting on an answer. Approvals are never sorted, so a `through` before the last approvals is up to date |
| `notes` | The owner's comments and answers on this design, from `words notes <words.json> --step design-app`. There are none the first time |
| `needs` | A file of `Missing: design:` lines that a later step sent back. Usually there are none |
| `out` | The design's folder, `design/`. Whatever is already in it is the latest version |

To run it by hand: `/appz:design-app words=words.json wants=wants.json notes= needs= out=design`

## Out

The reply takes one of these forms and contains nothing else:

- `Wrote: <out>/board.json`, then a `Wrote:` line for each screen file drawn or changed, then `Wrote: <out>/map.json` when the map changed, then `Page: <out>/whiteboard.json`, `Page: <out>/features.html` and `Page: <out>/flows.html`. After those, a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/board.json`, then the three `Page:` lines, when nothing needs to change. The map is still checked against the screens, the whiteboard and both pages are still made again, and the design is still checked as usual.
- `Missing: <input>: <what it must hold>`, one line for each problem. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line for each question. Questions come either on their own or under the `Page:` lines.

The same questions also go in `<out>/open-board.json`, each with the reason for its pick. The file follows `${CLAUDE_SKILL_DIR}/open-board.schema.json`, its title is `<app>: the design`, and it contains exactly the questions in the reply. Delete it once they've all been answered, so it only exists while something is being asked.

`<out>/board.json` follows `${CLAUDE_SKILL_DIR}/board.schema.json`. It contains the app's name, its screens, and the parts that show on more than one screen. Each screen has an id, a name, a description of what it shows, a group, and the owner's words it's based on.

- `id`: lower-case words joined by hyphens. Each screen has its own id, and an id is never reused for a different screen later.
- `name`: each screen has its own name.
- `shows`: what the screen shows and what it's for. A note for whoever builds the app goes here, never on the screen itself.
- `group`: `asked` for a screen the owner asked for, `needed` for a screen or email the asked-for ones can't work without, and `accepted` for an idea the owner agreed to that needs a screen of its own.
- `from`: the owner's words the screen is based on, with at least one entry. Each entry gives the id of an entry in `words.json` and quotes the shortest exact words from it that say so.
- Each quote has to be one of the wants in `wants.json`, or come from a comment or answer on this design. It can't be one that `wants.json` lists as replaced by later words.
- When the owner said one yes to something long, such as a whole page, several wants quote that same yes, and each says in `agreed` which part of the page it comes from. Copy a want's `agreed` along with its quote, because that's how later steps know which part a screen is based on, and a part the owner changes later doesn't take the rest of the page with it.
- When an idea the owner accepted changes a screen that's already on the board, add their answer to that screen's `from` as well, so the board shows the screen was changed by an accepted idea. Quote `Agree` when that's all they said.
- While the owner is being asked whether to remove a screen, that screen's `from` includes the question's id, and the question itself is in `open-board.json`. If they keep the screen, quote their answer in its `from` in place of the question and add `"kept": true` to that entry, so the board shows they kept it. The question is gone from `open-board.json` by then, so this mark is the only place that says the answer kept the screen.
- `parts`: each part that shows on more than one screen, such as the top bar, the way back, a chore's card or the add button. Each has a `name`, the `source` screen whose drawing every other screen copies, and the ids of the screens it's `on` besides that one.

Each screen has two files: `<out>/screens/<id>-phone.html` at 390 by 844 with a status bar, and `<out>/screens/<id>-computer.html` at 1280 by 800.

- Each file is self-contained and under 14,000 characters, so the board can be published.
- A screen doesn't load anything from outside its own file. Every `src`, `srcset`, link `href`, `@import` and `url()` is either a `data:` address or a `#` link to somewhere on the same page.
- Nothing else goes in `screens/`.
- No term that `wants.json` rules out may appear anywhere people can read it: in a screen's name, its description, or the text on it, including placeholders, values, labels and alt text. The same goes for the questions in `open-board.json`, so never draw or put to the owner an idea that something they ruled out would bring back, not even to say it's left out.
- A computer screen is used with a mouse and keyboard, so nothing people can read on it says swipe, tap or pinch.
- A screen never guesses a person's pronoun, so nothing people can read on it says he, she, him, her, his or hers.

`make-whiteboard` builds `<out>/whiteboard.json`, and it has to run after the last change to the board, the screens, the map or the owner's comments and answers on the design. The whiteboard invites the owner to comment on any part to agree, disagree or ask for something else. The screens sit in a section for each of the map's groups, in the map's order, so the screens of one area are together whatever their group on the board. A screen goes in the first of those groups that has a feature on it, and a screen no feature is on goes in a last section of its own. Under "Your calls" it lists each answer and each comment that decides something on the design, and each line ends with the owner's words in quotes. An answer, or a comment that answers a question, says the question and what was picked, and any other comment says which part it's about. A note the owner wrote on the questions form without agreeing or disagreeing isn't listed, because its question is still open. Each screen's quotes say "You said", "Needed for", "You accepted" or "You kept", and a quote that's only `Agree` or `Disagree` also says the question and what was picked. While `open-board.json` is in `<out>`, the last line of the board links to the questions page. The link can't appear the first time the board is shown, only from the second time on, because the questions page gets its address only when it's first published, after the board is built.

`<out>/map.json` follows `${CLAUDE_SKILL_DIR}/map.schema.json`. It lists everything the app does and how people go through it, based on what the owner wants and never on the screens, because starting from the screens can only find what's already drawn.

- `look`: the brand colour and the font stack the screens use, which the two pages are drawn in.
- `who`: one line on who the people are, such as "Alex set it up, and everyone else lives in the house."
- `pages`: a short name for each screen on the board, by its id, which labels its picture. An email counts as a page.
- `groups`: the features, grouped by what people do and never by page. Each feature has a `name`, a short line on what it `does`, the owner's words it's based on in `from`, in the same form as a screen's, the ids of the `pages` it's on, the names of the `flows` it's part of, and its `tags`. A feature the others can't work without, such as trying again when a chore couldn't be saved, quotes the want it's needed for, the way a `needed` screen does, and keeps its own place on the list rather than being folded into another. A feature the owner said is for later has their words saying so in `later`, in the same form, quoted from whatever they said it in, the chat included. The features page leaves it out of the count, the numbers and the filters, and lists it by name in one line at the end, under "Later, with no version set".
- `tags`: the app's own tags, if it has any, each with the words on its filter button. Two come with every app: `gap` for a feature on no page that isn't for later, and `part` for one that's only partly drawn.
- `flows`: each with a `name`, what `starts` it, its `steps` and how it `ends`. A step says `who` does it and, in `does`, what they do, written to follow their name in the middle of a sentence, with a small letter, such as "gives Sasha the dishes", and has a `page` when it happens on one. A step with no page happens outside the app, or is the app doing something by itself when `who` is the app's name. A step tagged `gap` needs a page that isn't drawn. A step for a feature the owner put off is tagged `later` instead, and the flows page shows it as for later, never as missing a page.
- Every page on the board has a feature on it and a flow going through it, unless the owner is being asked whether to remove it or chose to keep it. Every feature is on a page, unless the owner said it's for later, and it's marked `gap` exactly when it's on no page and isn't for later.
- The map's text is read like a screen's, so it never uses a term `wants.json` rules out, and its flows never guess a pronoun. The one exception is a feature the owner left out only for now: its name and line can use the term when its `later` quotes the same words that ruled the term out.

`make-page` makes `<out>/features.html` and `<out>/flows.html` from the map, in the app's own colour and type, with each page's phone screen as its picture. The app's name comes from the board, and the links between the two pages come from the addresses review-page saves in `pages.json`, so neither goes in the map and the links appear from the second time the pages are shown. The owner's approval covers the screens, the map and both pages together.

## Think

- Is every screen based on something the owner said, or needed for the ones that are?
- Does anything on a screen overlap at that screen's size?
- Does any screen still show something the owner later replaced or ruled out? Check the sample entries, icons and captions too.
- Which part of the screen is each comment about?
- Can each feature really be seen or pressed on every page the map lists it on?

## Act

1. Check each input against `## In`. If any input is missing or not ready, don't write anything, and reply with a `Missing:` line for every problem.
2. When something is missing or has changed, reply as the table below says, with every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | It's run before any of the owner's words have been saved | `Missing: words: what the owner wants, kept with words add`, plus a `Missing: wants:` line that points to `/skillz:sort-words`. Don't work from the chat alone |
   | The sorting hasn't caught up with the owner's latest words | `Missing: wants: the words sorted through W12; it stops at W8` |
   | A want that no screen shows yet, for example one accepted after the design was approved | Draw it. The owner then has to approve the board again |
   | A comment could mean two things, or is on a whole screen rather than one part of it | `Q1: "move this" on Today's chores, phone: the list or the add button? Pick: The add button`. Don't change anything for that comment until it's answered |
   | A comment asks a question but doesn't say what to change | Ask it back the same way, with a pick, and don't change anything for it. Ask it once: from then on, act on whatever the owner said back |
   | The owner puts a question off, such as "let's do repeating chores another time" | Don't ask it again, in any words, until the owner brings it up. When it's about a feature, put that feature off in the map, quoting their words in its `later`. They may have said it as an answer, as a comment or in the chat, so look through everything in `words.json` about this design, not only the newest notes |
   | The owner turns down an idea | `Nothing to change: <out>/board.json` and the `Page:` lines. Only `open-board.json` is deleted. The whiteboard records the decision, so an approval the owner already gave still stands |
   | A later step can't build what it needs from a screen | That step's lines arrive as `needs`. Draw what they ask for, and anything that follows from it. If the board or a screen changed, the owner has to approve again |
   | A `needs` line the design already meets, or one only the owner can meet, such as an approval | `Nothing to change: <out>/board.json`, the `Page:` lines, and `Took: <where it is, or who has to give it>. Why: <why nothing changes>` |
   | Comments arrive after an approval | Redraw. The approval covered the old version, so the owner has to approve again |
   | The last run stopped partway through | When it's run again, look at what's already in `out`, read the answers to the questions in `open-board.json` from `words.json`, and carry on |

3. List the screens before you draw any. Start with a screen for each thing people said they would do or see, then add each screen those can't work without, such as a waiting screen, the screen a list item opens, an empty list, or an email the app sends. The first screen is the first thing they said they would do.
4. Don't draw anything nobody asked for. In particular, don't add accounts, sign-in, or an outside service that no one mentioned.
5. Ignore anything the owner said about how or where the app is built or runs. Don't draw it or ask about it, because the technical design deals with it later.
6. Ask the owner these questions directly, each with a pick:
   - Who uses the app, and whether something saved on one device shows up on another, when the owner hasn't said. Ask this on its own, before drawing anything.
   - An idea nobody asked for that would help. Ask it under the finished board, like this: `Q1: Can a chore repeat? Pick: No`.
   - Whether to remove a screen, when later words have replaced everything it was based on: `Q<n>: Remove "<screen name>"? It rests on "<words>", which "<later words>" replaced. Pick: <pick>`. Ask the same way when no feature is on a screen or no flow goes through it, and say which: `Q<n>: Remove "<screen name>"? No flow goes through it. Pick: <pick>`.
   - Which of two things a comment means, when it could still mean either, or what the owner wants done about a comment that only asks a question.

   A pick is only a suggestion. Nothing changes because of a question until the owner answers it.
7. Settle every other question with `/skillz:settle-question` first, running them all at the same time. Give each one these lines:
   - `question=`: what has to be decided, and what the work can't do until it is.
   - `work=`: the path of `wants`, plus `<out>/board.json` if it exists.
   - `words=`.

   Then act on what it returns:
   - `settled`: use the answer.
   - `default`: use it, and add `Took: <the answer>. Why: <the why>` to the reply.
   - `question`: ask the owner, with the pick it suggests.
   - `returned`: add what its `Lacks:` line says is missing, and run it once more. If it comes back with a `New question:` that the screens depend on, settle that one too, but don't settle any new questions that one raises.
   - If it can't run, or hands the question back twice, ask the owner yourself with your own pick.
8. Don't ask how or where the app is built or runs, anything the owner's words already answer or put off for later, anything the owner has approved, or a choice of layout, colour or wording that a comment can change.
9. Make each screen look finished. Give it the app's name, one brand colour, real type sizes, icons drawn in the page itself, and sample entries like the ones these people would really make. Don't use grey placeholder boxes. Text wraps instead of being cut off with "…". A page that's longer than the screen scrolls, so draw its top as it first opens, at the same type sizes as every other screen, and never squeeze it to fit the height. Then make sure of these too:
   - Every screen, on the phone and on the computer, uses the same sample data: the same people, entries, counts and times. A count on one screen matches the list it counts on another, and a screen never says the last chore was done yesterday next to one done today.
   - Each of the owner's wants holds on both the phone and the computer version. If the owner wants the add button at the bottom, it's at the bottom on both.
   - A computer screen uses what a mouse and keyboard can do. Anything the phone does with a gesture, such as a swipe, has a button or a key on the computer.
   - Each screen shows only what the person it's for would see. Something only the owner sees never goes on the page another person gets, even as a note. A note for whoever builds the app goes in the screen's description on the board.
   - A screen never guesses a person's pronoun from their name. Use the name, or "they" and "them": "Open Alex's list", not "Open her list".
   - Every word on a screen is one the person it's for would say. Leave out this skill's own words, such as "Inputs for this list" where they'd say "From your chores", how the app works inside, such as a list of its rules or what another service allows, and any change they never saw, such as "Reminders moved to Settings". A note like that belongs in the screen's description.
   - Call each thing by the owner's name for it, spelled and capitalised the way they wrote it.
10. Settle the sample data before drawing anything: the people, their entries, and the counts and times every screen will show. Draw both files of the first screen yourself next, because they set the look. Then list the parts that will show on more than one screen, and draw each one yourself, once, on the first screen that has it, which becomes its `source` in `parts`. A subagent drawing one screen sees only that screen, so without one drawing to copy, each screen gets its own version of the same part. Then draw the rest at the same time, with one subagent per screen (sonnet, medium effort). Give each subagent `wants.json`, the list of screens with their ids, the screen it's drawing, the sample data, the first screen's two files to match, the source files of the parts on its screen, and steps 9 and 11. Tell it to copy each part's code exactly, with the same size, colour, spacing and place on the screen, changing only the sample entries in it.
11. Render each file without opening a window, into a folder outside `<out>`. Look at the image and keep fixing the screen until it looks finished: `google-chrome --headless=new --hide-scrollbars --window-size=390,844 --screenshot=<png> file://<file>`, with `1280,800` for the computer file.
12. Once every screen is drawn, follow each button, link and promise on every screen to where it leads. An "Invite" button leads to the screen the invited person opens, "We'll remind you on Sunday" leads to that reminder, and a chore that couldn't be saved leads to a way to save it again. If that place isn't drawn yet, decide first whether it needs a screen at all. A message that something was sent, a box that opens, or a page part way through being filled in is drawn on the screen it starts from, as a line, a box or a state in that screen's own file, so a feature that needs it is on that page. The screen's description can say when it shows, but the description alone doesn't put anything on the page. Only a place people go to and stay is a screen: add it to the list as a `needed` screen and draw it as steps 9 to 11 describe. Draw an email as it looks when the person opens it, on a phone and on a computer. Then follow the new screen's buttons and promises too, until every path ends on a screen that's drawn. Then go the other way, starting from each screen. Something on another screen opens it, and stays where people can find it again, and the screen has a way back to where they came from. Everything it shows about the people using it, such as the household's name, comes from a screen where they give it or a step that brings it in.
13. When revising, change only what a comment, a new want or a `needs` line asks for, plus whatever that change forces, which includes what step 20's look finds on the screens this round changed. Leave every other file exactly as it was, byte for byte, and keep every name. That includes `map.json`: rewrite it only when a feature, a flow or a page's short name actually changed, because any change to it undoes the owner's approval. Draw a new or changed screen as steps 9 to 11 describe, matching it to a screen that didn't change, and follow its buttons and promises as step 12 says. If the board has no `parts` yet, list them first, and make the drawing the owner has agreed to, or else the first screen's, each part's source. A new screen copies each shared part it has from that part's source and is added to the part's `on`. When a change touches a shared part, make it on the source first, then copy it to every screen in the part's `on`, not only the screens the comment mentions, because the change forces it there too.
14. List the features from `wants.json`, every round. Several wants about one thing are one feature. A rule about how something looks isn't a feature, and neither is a want about how or where the app is built or runs, which step 5 leaves to the technical design. Keep them in one order across the groups, because the pages number them straight through, so anyone can say "20".
15. Look for each feature in the text of the screens. A feature is on a page only when a person can see it or press it there, and a mention in the screen's description on the board doesn't count. A state drawn in the screen's file, as step 12 says, does count, so a feature shown only in that state is on that page. Do this every round, because a redraw can drop something that was there before.
16. Write the flows. Each one starts from something that happens to a person and goes to the end, including the steps outside the app and the steps the app does by itself. Use the same sample people as the screens.
17. Walk every flow for everyone it touches. When Alex gives Sasha a chore, the flow follows Sasha too, which is where a missing message shows up.
18. A page with no feature on it, or that no flow goes through, either isn't needed or is missing a flow. Add the flow, or ask the owner whether to remove the page, as step 6 says.
19. Draw each feature that's on no page, as the row "A want that no screen shows yet" says, then go back to step 15. The round isn't done while a feature is on no page, unless the owner said it's for later. Mark any others that are left `gap`, but never one for later, because it would show as missing.
20. In a round that drew or changed a screen, have a new subagent that drew nothing look at all the screens together before the round is done (sonnet, high effort), because each screen was checked on its own until now. Skip this in a round that changed no screen, so nothing changes and the owner's approval stands. Render every file as step 11 says, and give it the images, `board.json` with its `parts`, the sample data, `wants.json` and the owner's comments and answers on this design. Ask it to list everything that's wrong across the screens, such as:
    - a shared part that looks different, or sits somewhere else, than on its source;
    - sample data that disagrees between screens, such as one person with two dates, or a count that doesn't match its list;
    - a screen that breaks a rule another screen sets, such as a chore given to someone the household screen doesn't list;
    - a screen whose sample doesn't show what the screen says about it;
    - words the person it's for would never say, as step 9 describes;
    - something that can't be done on that device, such as taking a photo of a finished chore on a computer.

    Fix each thing it lists that involves a screen this round drew or changed, or that the change forces, on the screen or on the part's source and every screen with that part, and render the changed files again. The first round drew every screen, so everything it lists is fixed then. In a later round, leave anything else as it is, because step 13 keeps every other file as it was.
21. Write `board.json` and the screens, and `open-board.json` too while anything is being asked.
22. Write `<out>/map.json` when it's new or something in it changed, as step 13 says. Then run `make-whiteboard <out> <words>`, which needs the map because it groups the screens by the map's areas. It lays out the board, lists the owner's decisions, links to the questions page, writes `<out>/whiteboard.json` and prints the `Page:` line. Don't lay out the board or write up the decisions yourself. If it stops because a screen's file is missing, draw that file and run it again.
23. Make each page with `make-page`, passing the phone files in the board's order:

        make-page ${CLAUDE_SKILL_DIR}/features.html <out>/map.json <out>/features.html board=<out>/board.json phones[]=<out>/screens/<id>-phone.html ... links=<pages.json>

    Do the same with `flows.html`. `<pages.json>` is the one next to `words.json`, and leave out `links=` while it doesn't exist.
24. Write the reply to a new file made with `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_board.py <the file> <input>=<value> ...` directly, not through `python`, because its first line says how to run it. Quote each value so the shell passes it on unchanged, including any apostrophes, backticks and `$`. Fix whatever it reports until it prints `FAILS: 0`. Then reply with the file's contents word for word, with no code fence and nothing else.
