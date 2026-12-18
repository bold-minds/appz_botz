---
name: design-app
description: Draw every screen of an app, finished-looking, on a phone and on a computer, from what the owner said, then redraw from their comments until they approve. Use when an app with screens has no design yet, or when its design has comments or new words to work in.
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

It makes the screens: it reads what the owner wants from `wants.json`, draws each screen, and has the whiteboard made from them.

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json`, the owner's words |
| `wants` | `wants.json`, from `/skillz:sort-words`. The `sorted.json` beside it says `through` the last of those words that isn't an answer or comment about this design, or a later one, and nothing in `asked` |
| `notes` | Their comments and answers on this design, from `words notes <words.json> --step design-app`. None the first time |
| `needs` | `Missing: design:` lines a later step gave, in a file. Most often none |
| `out` | The design's folder, `design/`. What is there already is the last version |

Typed: `/appz:design-app words=words.json wants=wants.json notes= needs= out=design`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/board.json`, a `Wrote:` line for each screen file drawn or changed, `Page: <out>/whiteboard.json`, and a `Took:` line for each default it took. When nothing has to change, `Nothing to change: <out>/board.json` stands for the `Wrote:` lines: the whiteboard is still made again, so `Page:` stays, and what is there is checked as always.
- `Missing: <input>: <what it must hold>`, a line for each input that is missing or short, and nothing written. When the sorting is behind the words, `Missing: wants: the words sorted through W12; it stops at W8`.
- `Q<n>: <question> Pick: <pick>`, a line for each, alone or under the lines of the first. The same questions, with why each pick, go in `<out>/open-board.json`, which is taken away once all are answered.

`<out>/board.json`:

```json
{
  "app": "Chores",
  "screens": [
    {"id": "today", "name": "Today's chores", "shows": "Everyone's chores for today, with the done ones grey", "group": "asked",
     "from": [{"word": "W1", "quote": "a page that shows today's chores for everyone in the house"},
              {"word": "W4", "quote": "make the done ones grey"}]},
    {"id": "people", "name": "People", "shows": "Each person's name and phone number", "group": "needed",
     "from": [{"word": "W6", "quote": "text them at 7 instead"}]}
  ]
}
```

- `id`: lower case and hyphens, never given to another screen later. No `id` or `name` is there twice.
- `group`: `asked`; `needed`, when the asked ones can't work without it; `accepted`, an idea the owner took that needed a screen of its own.
- `from`: the owner's words the screen comes from, at least one. `word` is an entry of `words.json`, `quote` the shortest exact words that say it.
- A pair is good when it is one of `wants.json`'s `wants`, or quotes a comment or answer about this design; never when `wants.json` lists it as replaced.
- `{"question": "Q1"}` stands here only while the owner is asked whether to take the screen away, and `open-board.json` holds that question.

`<out>/screens/<id>-phone.html` (390 by 844, with a status bar of time, signal, wifi and battery) and `<out>/screens/<id>-computer.html` (1280 by 800, with the app's side list): each one self-contained, under 14,000 characters so a board can be published.

- A screen loads nothing from outside its own file: every `src`, `srcset`, link `href`, `@import` and `url()` in it is a `data:` address or a `#` part of the page, never another file or an outside address.
- `screens/` holds no other file.
- No term `wants.json` rules out is in a screen's name, its `shows` or its visible text, placeholders, values, labels and alt text too.

`<out>/whiteboard.json` is there, and its `made-from` is what `make-whiteboard` stamps now for `board.json`, the screens and the owner's calls: it is made again after the last change to any of them.

`<out>/open-board.json`, only while something is asked:

```json
{"title": "Chores: the design", "questions": [
  {"id": "Q1", "question": "Can a chore repeat?", "pick": "No", "why": "Nobody asked for it yet, and it adds a choice to the Add a chore screen"}]}
```

## Think

- Does every screen rest on words of `wants.json` or a comment, or on a screen those can't work without?
- Does anything on a screen overlap at its size?
- Does any screen still show something a later line replaced or ruled out, in a sample entry, an icon or a caption?
- Does each comment's wording name the part it means?

## Act

1. Check each input against `## In`. When one is missing or short, write nothing and reply `Missing:`. Typed with nothing kept yet, reply `Missing: words: what the owner wants, kept with words add`, and the same for `wants`, naming `/skillz:sort-words`. It never starts from the chat alone.
2. Data is JSON, and nothing is read out of markdown. There are no round folders; files are changed in place.
3. List the screens first: each thing people said they would do or see, then each one those can't work without, such as a wait, what a list opens to, or a list with nothing in it. The first screen is the first thing they said they would do.
4. Nothing is drawn that nobody asked for. Never accounts, sign-in or an outside service no one named.
5. Words about how or where the app is built or runs are left alone: never drawn, never asked about. They aren't lost: that is the tech design's (`design-system`), after the requirements, and it works from them; it comes back here only when it finds a screen can't work as drawn.
6. These four questions go straight to the owner, each as a `Q<n>` with a pick:
   - Who uses the app, and whether what one device saves shows on another, when no words say. Asked alone, before anything is drawn.
   - An idea nobody asked for that would help, as a question under the finished board: `Q1: Can a chore repeat? Pick: No`.
   - Whether to take a screen away, when later words replaced the only ones it rested on: `Q<n>: Remove "<screen name>"? It rests on "<words>", which "<later words>" replaced. Pick: <pick>` Or, when a ruled-out entry quoting those later words takes it away, `... which "<later words>" rules out. Pick: <pick>`
   - Which of two things a comment means, when it still could be both: `Q1: "move this" on Today's chores, phone: the list or the add button? Pick: The add button`. A comment that asks and doesn't say gets a question and a pick the same way.

   Every pick is a suggestion: nothing changes for a question until the owner answers.
7. Any other question goes through `/skillz:settle-question` first: run it on each, starting independent ones together, with a line each for `question=`, what must be chosen and what the work can't do until it is, `work=` and `words=`. `settled`: use the answer. `default`: use it, and reply `Took: <the answer>. Why: <the why>`. `question`: ask it, with the pick given. `returned`: add what its `Lacks:` line names, and run it once more. Run a `New question:` it gives once too, when the output depends on it, and none that those give. When it can't run, or returns a question twice, ask the question with a pick of your own. Never ask how or where the app is built or runs, what the words already say, anything they approved, or a choice of layout, colour or wording that a comment can change.
8. A screen looks finished: the app's name, one brand colour, real type sizes, icons drawn in the page, and sample entries of the kind these people would make. Never grey boxes. Text wraps and is never cut with "…". Phone and computer show the same entries.
9. Draw the first screen's pair yourself, first: it sets the look. Draw the others after it, at once, a subagent per screen (sonnet, medium effort), each given `wants.json`, the screen list with ids, its screen, the first pair as the style reference, and step 10.
10. Render each file with no window opened, outside `<out>`, look at the image, and fix it until it looks finished: `google-chrome --headless=new --hide-scrollbars --window-size=390,844 --screenshot=<png> file://<file>`, and `1280,800` for the computer.
11. Revising works in `notes`, the owner's comments and answers on this design, and any new want in `wants.json`: it changes what they ask for, and what that forces. Every other file stays byte for byte, and names stay: keep names, look and code where none touches them. Draw new or changed screens as steps 8 to 10 do, with an unchanged screen as the style reference.
    - A want no screen shows, such as one accepted after the design was approved: draw it, and the board is approved again.
    - A comment that could mean two things, or sits on a whole screen: ask it as step 6 says, and change nothing for it until it is answered.
    - An idea is turned down: reply `Nothing to change: <out>/board.json`. Only `open-board.json` goes and the whiteboard lists the call, so an approval already given still stands.
    - A later step lacks something on a screen: it is run with that step's lines as `needs`; draw what they ask for and what that forces. When the board or a screen changed, an approval no longer holds, and the owner approves again.
    - A `needs` line the design already meets, or that only the owner can meet, such as an approval: reply `Took: <where it is, or who has to give it>. Why: <why nothing changes for it>`, and nothing changes.
    - Comments after an approval: redraw. The approval was for the old version, so the owner approves again.
    - Cut off partway: typed again, look at what is in `out`, answer what `open-board.json` holds from `words.json`, and go on.
12. Write `board.json`, the screens and, while something is asked, `open-board.json`. The skill lays nothing out and writes no "Your calls".
13. Run `make-whiteboard <out> <words>`, the wrapper for appz's `tools/make_whiteboard.py`. It reads `board.json`, `screens/` and the owner's answers on the design, lists their calls from their words, writes `whiteboard.json` in `<out>`, and prints `Page: <path>`. It exits 1 with one line when a screen's file isn't there.
14. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_board.py <the file> <input>=<value> ...` as it stands, never through `python`: its first line starts it. Quote each value so the shell takes it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence around it and nothing else.
