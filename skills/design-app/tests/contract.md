# design-app contract

What design-app reads and writes, exactly. The skill's `## In` and `## Out` say this; the tests grade it.

## Reads

- What people said: their words, each with where it was said, apart from anything AI added.
- A folder to write the design in.
- When revising: the latest round, `round-<N>/`, and its markup, with the date it was made: each note on the part named; any decision it approves; `Approved: <file>#<id>` or `Approved: all` for the parts the owner approves as they stand.

## Writes, in the folder

- `said.md`: what people said, copied as given.
- `round-<N>/screens.html` (screens): one self-contained playable file; each screen `id="<id>"`, opened at `#<id>`, and the address shows `#<id>` of the screen on view.
- `round-<N>/clicks.md` (with screens): `| From | Click | Label | To |`, each element by its own `#id`, `wait` rows, `bar` for the review controls.
- `round-<N>/<part>.md` (endpoints, commands, functions): `# <part>`, `## Signature`, `## Inputs`, `## Outputs`, `## Errors`, `## Example`.
- `round-<N>/system.svg`: the system diagram, hand-drawn SVG, never Mermaid.
- `round-<N>/system.md`: `![System](system.svg)`, `## Parts`, `## Interface` (`- <part>: <file>#<id> (proposed)`, or `(approved <date>)` once the owner approves that part at markup), `## Decisions` (`| Decision | Kind | Status | From |`, four kinds), `## Questions` (`- <question> Pick: <pick>`).
- When revising: `round-<N+1>/` beside `round-<N>/` (left byte for byte), with `markup.md` and `changes.md`; each part the markup approves becomes `(approved <the markup's date>)`; a part a note changes, or a new one, stays `(proposed)`.

Only an approved part counts as agreed: write-requirements writes nothing while any part is `(proposed)`.

## Returns

The round's folder, its `## Interface` lines, each question with its pick, the change list when revising, and the check's last line.
