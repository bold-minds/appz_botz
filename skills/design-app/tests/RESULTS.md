# design-app test results

## December 6th, 2026, run 3: approval recorded per part

A milestones sample showed requirements no one asked for: the chain had treated an AI-made design no one reviewed as agreed. Now every `## Interface` line ends `(proposed)`, or `(approved <date>)` once the owner approves that part at markup (`Approved: all` or `Approved: <file>#<id>`); a part a note changes stays proposed; `check-design.py` fails a line with neither. `contract.md` written. New arm, three trials each (`2026-12-06-v8`), $3.62:

| Case | New |
|---|---|
| Unit | 2 of 2 tests (check-design 15 rows, grader 38 rows) |
| Screens: lobby bookshelf | 3 of 3 |
| Functions: Go slug library | 3 of 3 |
| Revise: marked-up round, `Approved: all` | 3 of 3: the untouched part approved with the markup's date, the parts notes changed still proposed |
| Chaos: what people said missing | 3 of 3 |

## December 6th, 2026, run 2: the click map

Screens are now checked against a click map design-app writes beside them (the owner's idea), not by crawling. design-app writes `clicks.md`, `| From | Click | Label | To |`, every clickable element named by its own `#id`, a `wait` row for each wait screen and `bar` for the review controls above the frames; every field holds a sample entry; the page shows `#<screen>` in its address after every change; and design-app opens `screens.html` in a headless browser and fixes each script error before checking the round (1,355 words now). The test walks the map from the first screen in Python, presses each row's element once in headless Chrome (`confirm.mjs`) and reads the address, and fails a page that throws. The crawler this replaces (`reach.mjs`) took up to 4 minutes a design and needed a patch for each new way a design was built; the click map checks a design in seconds.

New arm, three trials each (`2026-12-06-v7`), $2.49, 13 to 210 s a trial:

| Case | New |
|---|---|
| Unit | 2 of 2 tests (check-design 14 rows, grader 36 rows) |
| Screens: lobby bookshelf | 3 of 3 |
| Functions: Go slug library | 3 of 3 |
| Revise: marked-up round | 3 of 3 |
| Chaos: what people said missing | 2 of 3: one trial took the README's one line as what people said and designed anyway |

The baseline, design-app frozen in `baseline/`, failed every case of run 1 and every trial of the screens and markup cases in `2026-12-06-v4`: Think answers returned, no SVG diagram, no click map.

Along the way (`2026-12-06-v4` to `-v6`), the map's format was tightened as trials showed what it left open: `bar` for the review controls; each element by its id, not its label (labels as written didn't match the page); ids kept on the elements shown in both frames; an element on a wait screen pressed as soon as it shows. All design-app test runs on December 6th cost $16.88.

## December 6th, 2026, run 1: rewritten through write-skill

design-app rewritten by write-skill (`claude-opus-5-5`, 269 s, $1.31) from the owner's rulings: once per app; a system diagram drawn by hand as SVG, never Mermaid; a decisions table of four kinds only (what runs, how the parts talk, limits people stated, hard-to-undo picks); a check script of three checks (every `## Interface` line points at a file and id that exist; every decision has status `proposed` or `approved` and a From that is a quote or `*`; every quote is in what people said). 2,353 words down to 1,162. Put back by hand after the write-skill run, which had cut them: the fold mark, the phone status bar and waits played out in real time (the owner's standing rules for drawn screens), and an optional look to fit. Old graded `evals/` removed.

| Case | New | Baseline (old design-app) |
|---|---|---|
| Screens: lobby bookshelf | 2 of 3: one `screens.html` throws on load (`Identifier 'top' has already been declared`), so no screen shows | 0 of 3: Think answers returned; no SVG diagram in 2; one page throws the same error |
| Functions: Go slug library | 3 of 3 | 0 of 3: Think answers returned, no SVG diagram |
| Revise: marked-up round | 3 of 3 | 0 of 3: Think answers returned |
| Chaos: what people said missing | 3 of 3 | 0 of 3: Think answers returned |

Grader fixes during the run: the markup case's round 1 rewritten in the new form; the library case asks for the in-process decision, not the `-2, -3` rule, which is none of the four kinds; a `>` inside `<script>` in a read-only command no longer counts as a write.
