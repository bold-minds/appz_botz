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

## In

| Input | What it must hold |
| --- | --- |
| `words` | `words.json`, the owner's words |
| `wants` | `wants.json`, from `/skillz:sort-words`. The `sorted.json` beside it shows every word of the owner's is sorted, except comments and answers on this design, and nothing is waiting on an answer |
| `notes` | The owner's comments and answers on this design, from `words notes <words.json> --step design-app`. None the first time |
| `needs` | `Missing: design:` lines a later step gave, in a file. Usually none |
| `out` | The design's folder, `design/`. Whatever is there is the last version |

Typed: `/appz:design-app words=words.json wants=wants.json notes= needs= out=design`

## Out

The skill replies in one of these ways, and with nothing else:

- `Wrote: <out>/board.json`, then a `Wrote:` line for each screen file drawn or changed, then `Page: <out>/whiteboard.json`. Then a `Took: <what it chose>. Why: <why>` line for each default it took.
- `Nothing to change: <out>/board.json`, then the `Page:` line, when nothing has to change. The whiteboard is still made again, and the design is checked as always.
- `Missing: <input>: <what it must hold>`, one line each. Nothing is written.
- `Q<n>: <question> Pick: <pick>`, one line each. They come alone, or under the `Page:` line.

The same questions go in `<out>/open-board.json`, each with why it was picked. The file fits `${CLAUDE_SKILL_DIR}/open-board.schema.json`, and its title is `<app>: the design`. It holds the reply's questions and no others. Delete it once all are answered. When nothing is asked, it isn't there.

`<out>/board.json` fits `${CLAUDE_SKILL_DIR}/board.schema.json`. It holds the app's name and its screens. Each screen has an id, a name, what it shows, its group, and the owner's words it comes from.

- `id`: lower case words joined by hyphens. No two screens have the same one, and an id is never given to another screen later.
- `name`: no two screens have the same one.
- `group`: `asked` for what the owner asked for. `needed` for a screen the asked ones can't work without. `accepted` for an idea the owner took that needs a screen of its own.
- `from`: the owner's words the screen comes from, at least one. Each names an entry of `words.json` and quotes the shortest exact words of it that say it.
- A quote is one of `wants.json`'s wants, or comes from a comment or answer on this design. It is never one `wants.json` lists as replaced.
- While the owner is asked whether to take a screen away, its `from` names that question. `open-board.json` holds it.

Each screen has two files. `<out>/screens/<id>-phone.html` is 390 by 844, with a status bar. `<out>/screens/<id>-computer.html` is 1280 by 800.

- Each file stands alone and is under 14,000 characters, so the board can be published.
- A screen loads nothing from outside its own file. Every `src`, `srcset`, link `href`, `@import` and `url()` is a `data:` address or a `#` link inside the page.
- `screens/` holds no other file.
- No term `wants.json` rules out is anywhere people can read it: a screen's name, what it shows, or its text. That counts placeholders, values, labels and alt text.

`<out>/whiteboard.json` is made by `make-whiteboard` after the last change to the board, the screens or the owner's answers on the design.

## Think

- Does every screen rest on the owner's words, or is it one those can't work without?
- Does anything on a screen overlap at its size?
- Does a screen still show something later words replaced or ruled out? Look at the sample entries, icons and captions too.
- Which part of the screen does each comment mean?

## Act

1. Check each input against `## In`. If one is missing or not ready, write nothing. Reply a `Missing:` line for every problem.
2. When something is missing or changes, reply as this table says. Reply every line that applies.

   | What happens | What the skill replies |
   | --- | --- |
   | Typed with nothing kept yet | `Missing: words: what the owner wants, kept with words add`, and a `wants` line naming `/skillz:sort-words`. Never start from the chat alone |
   | The sorting is behind the words | `Missing: wants: the words sorted through W12; it stops at W8` |
   | A want no screen shows, such as one accepted after the design was approved | Draw it. The owner approves the board again |
   | A comment could mean two things, or sits on a whole screen | `Q1: "move this" on Today's chores, phone: the list or the add button? Pick: The add button`. Change nothing for it until it is answered |
   | A comment asks something and doesn't say what to do | Ask it back with a pick the same way, and change nothing for it |
   | An idea is turned down | `Nothing to change: <out>/board.json` and the `Page:` line. Only `open-board.json` goes. The whiteboard lists the call, so an approval already given still stands |
   | A later step can't build what it needs from a screen | That step's lines come in as `needs`. Draw what they ask for, and what that forces. If the board or a screen changed, the owner approves again |
   | A `needs` line the design already meets, or one only the owner can meet, like an approval | `Nothing to change: <out>/board.json`, the `Page:` line, and `Took: <where it is, or who has to give it>. Why: <why nothing changes>` |
   | Comments after an approval | Redraw. The approval was for the old version, so the owner approves again |
   | The run was cut off partway | When typed again, look at what is in `out`, read the answers to `open-board.json` from `words.json`, and go on |

3. List the screens before drawing any. First each thing people said they would do or see. Then each screen those can't work without, such as a wait, what a list opens to, or a list with nothing in it. The first screen is the first thing they said they would do.
4. Draw nothing nobody asked for. Never accounts, sign-in or an outside service no one named.
5. Leave alone any words about how or where the app is built or runs. Never draw them or ask about them. The technical design works from them later.
6. These questions go straight to the owner, each with a pick:
   - Who uses the app, and whether what one device saves shows on another, when no words say. Ask it alone, before anything is drawn.
   - An idea nobody asked for that would help. Ask it under the finished board: `Q1: Can a chore repeat? Pick: No`.
   - Whether to take a screen away, when later words replaced the only ones it rested on: `Q<n>: Remove "<screen name>"? It rests on "<words>", which "<later words>" replaced. Pick: <pick>`.
   - Which of two things a comment means, when it could still be both, or what a comment that only asks wants done.

   A pick is only a suggestion. Nothing changes for a question until the owner answers it.
7. Settle every other question with `/skillz:settle-question` first. Start them all at once. Give each one a line for each of these:
   - `question=`: what must be chosen, and what the work can't do until it is.
   - `work=`: the paths of `wants`, and of `<out>/board.json` when it is there.
   - `words=`.

   What it returns:
   - `settled`: use the answer.
   - `default`: use it, and reply `Took: <the answer>. Why: <the why>`.
   - `question`: ask it, with the pick it gives.
   - `returned`: add what its `Lacks:` line names, and run it once more. If it gives a `New question:` the screens depend on, settle that once too. Don't settle the new questions that one gives.
   - If it can't run, or hands the question back twice, ask the question with your own pick.
8. Never ask how or where the app is built or runs, what the words already say, anything the owner approved, or a choice of layout, colour or wording a comment can change.
9. Make each screen look finished. Give it the app's name, one brand colour, real type sizes, icons drawn in the page, and sample entries of the kind these people would make. Never grey boxes. Text wraps and is never cut short with "…". The phone and the computer show the same entries.
10. Draw the first screen's pair yourself, first: it sets the look. Then draw the others all at once, a subagent per screen (sonnet, medium effort). Give each one `wants.json`, the list of screens with their ids, its own screen, the first pair to match, and step 11.
11. Render each file with no window opened, into a folder outside `<out>`. Look at the image, and fix the screen until it looks finished: `google-chrome --headless=new --hide-scrollbars --window-size=390,844 --screenshot=<png> file://<file>`, and `1280,800` for the computer.
12. When revising, change only what a comment, a new want or a `needs` line asks for, and what that forces. Every other file stays byte for byte, and every name stays. Draw a new or changed screen as steps 9 to 11 say, with an unchanged screen to match.
13. Write `board.json` and the screens. While something is asked, write `open-board.json` too.
14. Run `make-whiteboard <out> <words>`. It lays out the board, lists the owner's calls, writes `<out>/whiteboard.json` and prints the `Page:` line. Never lay out the board or write the calls yourself. If it stops because a screen's file is missing, draw it and run it again.
15. Write the reply to a new file from `mktemp`. Run `${CLAUDE_SKILL_DIR}/scripts/check_board.py <the file> <input>=<value> ...` as it is, never through `python`: its first line starts it. Quote each value so the shell keeps it as written, with its apostrophes, backticks and `$`. Fix what it prints until it prints `FAILS: 0`. Then reply with what the file holds, word for word, with no code fence and nothing else.
