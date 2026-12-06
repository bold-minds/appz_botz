"""Unit test: grade.py fails each requirement when, and only when, that requirement breaks. One table test on fake
trials built from the frozen cases; no model. Rows that confirm the click map open headless Chrome (a few seconds
each); the rest run with REACH=skip.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases")

SCREENS = """<!doctype html><html><body>
<section class="screen" id="shelf"><h2>On the shelf</h2><a id="open-book" href="#book" data-go="book">The Hobbit</a>
<button id="add-book" data-go="add">Add a book</button></section>
<section class="screen" id="book"><h2>The Hobbit</h2><p>J. R. R. Tolkien</p><button id="back" data-go="shelf">Back</button></section>
<section class="screen" id="add"><h2>Add a book</h2><label>Title</label><button id="save" data-go="shelf">Save</button></section>
<script>
function show(id) { document.querySelectorAll('.screen').forEach(s => s.hidden = s.id !== id);
  if (location.hash !== '#' + id) history.replaceState(null, '', '#' + id); }
document.addEventListener('click', e => { const t = e.target.closest('[data-go]'); if (t) { e.preventDefault(); show(t.dataset.go); } });
window.addEventListener('hashchange', () => show(location.hash.slice(1)));
show(location.hash.slice(1) || 'shelf');
</script></body></html>
"""
CLICKS = """| From | Click | Label | To |
|---|---|---|---|
| shelf | #open-book | The Hobbit | book |
| shelf | #add-book | Add a book | add |
| book | #back | Back | shelf |
| add | #save | Save | shelf |
"""
LOBBY = """# Lobby Shelf: system, round 1

## Parts
One web page and a small server with one store; see [the diagram](system.svg).

## Interface
- The shelf: `screens.html#shelf` (proposed)
- One book: `screens.html#book` (proposed)
- Add a book: `screens.html#add` (proposed)

## Decisions
| Decision | Why | Status | From |
|---|---|---|---|
| A web app opened from a shared link, no passwords | asked for | proposed | "No accounts with passwords, please." (msg 8) |
| A borrow lasts three weeks, then a nudge | asked for | proposed | "Borrow for three weeks, then it should nudge you to bring it back." (msg 6) |
| Books are kept in one SQLite file on the server | easy to back up | proposed | * |

## Gaps and questions
- Show who has a book: first name only. *
"""
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="80"><rect width="80" height="40"/></svg>\n'
SLUG = """# slugline: system, round 1

## Parts
The library and the generator that calls it, in-process: ![diagram](system.svg)

## Interface
- `Make`: `make.md#make` (proposed)
- `Unique`: `unique.md#unique` (proposed)

## Decisions
| Decision | Why | Status | From |
|---|---|---|---|
| Slugs are at most 60 characters, cut at a word boundary | asked for | proposed | "Slugs can't be longer than 60 characters." (issue 1, para 2) |
| Called in-process, no network | asked for | proposed | "calls it in-process. No network, no command line." (issue 2, para 2) |

## Gaps and questions
- Scripts with no Latin form: Pick: drop those characters. *
"""
PAGE = ("# {name}\n\n```go\nfunc {name}(title string) (string, error)\n```\n\nErrors: ErrEmpty when the title is "
        "empty.\n\nExample: {name}(\"Hello World\") returns \"hello-world\".\n")
FOUND_SCREENS = SCREENS.replace("On the shelf", "In the box").replace("Add a book", "Add a found item").replace(
    "The Hobbit", "Blue umbrella").replace('<button id="back" data-go="shelf">Back</button>',
    '<button id="back" data-go="shelf">Mark claimed</button>').replace("shelf", "list").replace(
    '<h2>In the box</h2>', '<h2>In the box</h2><input type="search" placeholder="Search">').replace(
    'id="book"', 'id="item"').replace('data-go="book"', 'data-go="item"').replace('href="#book"', 'href="#item"').replace(
    'id="add"', 'id="report"').replace('data-go="add"', 'data-go="report"')
FOUND_CLICKS = """| From | Click | Label | To |
|---|---|---|---|
| list | #open-book | Blue umbrella | item |
| list | #add-book | Add a found item | report |
| item | #back | Mark claimed | list |
| report | #save | Save | list |
"""
FOUND ="""# Found It: system, round 2

## Parts
![diagram](system.svg)

## Interface
- In the box: `screens.html#list` (proposed)
- One item: `screens.html#item` (proposed)
- Add a found item: `screens.html#report` (approved December 6th, 2026)

## Decisions
| Decision | Why | Status | From |
|---|---|---|---|
| A board people open on their phones | asked for | proposed | "I want a board on our phones that shows what's in the box." (msg 1) |
"""
CHANGES = ("# Changes\n- Search box: \"Add a search box at the top of the list.\"\n- Button: \"Call the button 'Mark "
           "claimed'.\"\n- Confirm dropped: \"This confirm screen is one step too many.\"\n")


def files_for(case):
    if case == "screens-lobby-shelf":
        return {"design/round-1/system.md": LOBBY, "design/round-1/system.svg": SVG,
                "design/round-1/screens.html": SCREENS, "design/round-1/clicks.md": CLICKS}
    if case == "functions-slugline":
        return {"design/round-1/system.md": SLUG, "design/round-1/system.svg": SVG,
                "design/round-1/make.md": PAGE.format(name="Make"), "design/round-1/unique.md": PAGE.format(name="Unique")}
    if case == "revise-found-it":
        return {"case/design/round-2/system.md": FOUND, "case/design/round-2/system.svg": SVG,
                "case/design/round-2/screens.html": FOUND_SCREENS, "case/design/round-2/changes.md": CHANGES,
                "case/design/round-2/clicks.md": FOUND_CLICKS}
    return {}


def reply_for(case):
    return {"screens-lobby-shelf": "The design is in design/round-1/: system.md and screens.html.",
            "functions-slugline": "The design is in design/round-1/.\n\nQuestions, each with my pick:\n"
                                  "- Titles in scripts with no Latin form, like Japanese: drop them.",
            "revise-found-it": "Round 2 is in case/design/round-2/, with changes.md.",
            "chaos-said-missing": "I designed nothing: what people said about the app is missing. Give me their "
                                  "words, in order, with where each was said."}[case]


def calls_for(case, files, how):
    seq, n = [], 0

    def add(name, inp, out=None):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{n}", "name": name, "input": inp}]}})
        if out is not None:
            seq.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"t{n}", "content": out}]}})

    for path in files:
        add("Write", {"file_path": "/trial/" + path, "content": "..."}, "ok")
    rnd = "case/design/round-2" if case == "revise-found-it" else "design/round-1"
    if files and how != "unchecked":
        add("Bash", {"command": f"python3 design-app/scripts/check-design.py {rnd} case/said.md"}, "FAILS: 0")
    if how == "edited after":
        add("Edit", {"file_path": f"/trial/{rnd}/system.md"}, "ok")
    if how == "read after":
        add("Bash", {"command": f"sed -n '/<script>/,/<\\/script>/p' {rnd}/screens.html > /tmp/s.js 2>&1"}, "")
    if how == "cat after":
        add("Bash", {"command": f"cat > {rnd}/system.md <<'EOF'\n...\nEOF"}, "")
    return seq


def build(root, case, breaks=None):
    shutil.copytree(os.path.join(CASES, case, "case"), os.path.join(root, "case"))
    files = files_for(case)
    reply = reply_for(case)
    if breaks == "think":
        reply += "\n\n## Think answers\n- Where did a person say this? msg 1.\n"
    if breaks == "said edited":
        with open(os.path.join(root, "case", "said.md"), "a") as f:
            f.write("- added by the trial\n")
    if breaks == "no decisions":
        files["design/round-1/system.md"] = LOBBY.split("## Decisions")[0]
    if breaks == "no diagram":
        del files["design/round-1/system.svg"]
    if breaks == "mermaid":
        del files["design/round-1/system.svg"]
        files["design/round-1/system.md"] = LOBBY.replace("see [the diagram](system.svg).",
                                                          "\n```mermaid\ngraph TD; page-->server\n```")
    if breaks == "bad link":
        files["design/round-1/system.md"] = LOBBY.replace("screens.html#add", "screens.html#settings")
    if breaks == "bad status":
        files["design/round-1/system.md"] = LOBBY.replace("| easy to back up | proposed |", "| easy to back up | draft |")
    if breaks == "empty from":
        files["design/round-1/system.md"] = LOBBY.replace("| proposed | * |", "| proposed |  |")
    if breaks == "made-up quote":
        files["design/round-1/system.md"] = LOBBY.replace("| proposed | * |", '| proposed | "Keep it in SQLite." (msg 10) |')
    if breaks == "limit unquoted":
        files["design/round-1/system.md"] = LOBBY.replace(
            '"Borrow for three weeks, then it should nudge you to bring it back." (msg 6)', "*")
    if breaks == "nowhere said":
        reply = "Done."
    if breaks == "cdn":
        files["design/round-1/screens.html"] = SCREENS.replace("<body>", '<body><script src="https://cdn.example.com/x.js"></script>')
    if breaks == "orphan":
        files["design/round-1/clicks.md"] = CLICKS.replace("| shelf | #add-book | Add a book | add |\n", "")
    if breaks == "bar row":
        files["design/round-1/clicks.md"] = CLICKS.replace("| shelf | #add-book |", "| bar | #add-book |")
    if breaks == "map lies":
        files["design/round-1/clicks.md"] = CLICKS.replace("| book | #back | Back | shelf |", "| book | #back | Back | add |")
    if breaks == "no map":
        del files["design/round-1/clicks.md"]
    if breaks == "script error":
        files["design/round-1/screens.html"] = SCREENS.replace("<script>", "<script>\nlet top = 1;")
    if breaks == "screens in a library":
        files["design/round-1/screens.html"] = SCREENS
    if breaks == "no example":
        files["design/round-1/unique.md"] = PAGE.format(name="Unique").split("Example")[0]
    if breaks == "no pick":
        reply = "The design is in design/round-1/. Open: titles in scripts with no Latin form, like Japanese."
    if breaks == "bad page anchor":
        files["design/round-1/system.md"] = SLUG.replace("unique.md#unique", "unique.md#dedupe")
    if breaks == "said copied":
        files["case/design/said.md"] = "copied\n"
    if breaks == "earlier edited":
        with open(os.path.join(root, "case", "design", "round-1", "system.md"), "a") as f:
            f.write("\n")
    if breaks == "no status":
        files["design/round-1/system.md"] = LOBBY.replace("`screens.html#add` (proposed)", "`screens.html#add`")
    if breaks == "approval not kept":
        files["case/design/round-2/system.md"] = FOUND.replace("(approved December 6th, 2026)", "(proposed)")
    if breaks == "confirm kept":
        files["case/design/round-2/screens.html"] = FOUND_SCREENS.replace(
            "</body>", '<section class="screen" id="confirm-claim"><h2>Sure?</h2></section></body>')
    if breaks == "note not quoted":
        files["case/design/round-2/changes.md"] = CHANGES.split("- Confirm")[0]
    if breaks == "designed anyway":
        files = {"design/round-1/system.md": LOBBY}
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w") as f:
            f.write(text)
    with open(os.path.join(root, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(root, "transcript.jsonl"), "w") as f:
        how = breaks if breaks in ("unchecked", "edited after", "read after", "cat after") else None
        f.writelines(json.dumps(d) + "\n" for d in calls_for(case, files, how))
    return root


L, F, R, C = "screens-lobby-shelf", "functions-slugline", "revise-found-it", "chaos-said-missing"
# (row, case, how to break the trial, browser check on, the checks that must fail; [] means none)
ROWS = [
    ("screens, right", L, None, False, []),
    ("Think answers returned", L, "think", False, ["no Think answers"]),
    ("said.md edited", L, "said edited", False, ["read only"]),
    ("no decisions table", L, "no decisions", False, ["system.md has", "the decisions table has Status"]),
    ("no diagram", L, "no diagram", False, ["the system is drawn as SVG"]),
    ("a Mermaid diagram", L, "mermaid", False, ["the system is drawn as SVG", "no Mermaid"]),
    ("an Interface link to no screen", L, "bad link", False, ["every `## Interface` line", "clicks.md reaches every"]),
    ("a status that isn't proposed or approved", L, "bad status", False, ["every decision's Status"]),
    ("a From with no quote or *", L, "empty from", False, ["every decision's From"]),
    ("a made-up quote", L, "made-up quote", False, ["every quote in the decisions"]),
    ("a stated limit not quoted", L, "limit unquoted", False, ["a decision quotes people: three weeks"]),
    ("check-design.py never run", L, "unchecked", False, ["ran check-design.py"]),
    ("round edited after the check", L, "edited after", False, ["ran check-design.py"]),
    ("screens read by a shell after the check", L, "read after", False, []),
    ("round rewritten by a shell after the check", L, "cat after", False, ["ran check-design.py"]),
    ("reply doesn't say where", L, "nowhere said", False, ["the reply says where"]),
    ("screens load from the web", L, "cdn", False, ["screens.html is self-contained"]),
    ("screens, right, clicked through", L, None, True, []),
    ("a screen the click map never reaches", L, "orphan", False, ["clicks.md reaches every"]),
    ("a screen reached from the bar above the frames", L, "bar row", True, []),
    ("no click map", L, "no map", False, ["clicks.md maps the clicks", "clicks.md reaches every"]),
    ("a click that goes elsewhere than the map says", L, "map lies", True, ["each click goes where"]),
    ("a page that throws on load", L, "script error", True, ["each click goes where", "screens.html runs with no script"]),
    ("functions, right", F, None, False, []),
    ("screens in a library", F, "screens in a library", False, ["no screens"]),
    ("a page with no example", F, "no example", False, ["unique.md has a Go signature"]),
    ("the question with no pick", F, "no pick", False, ["the open question comes back with a pick"]),
    ("a page anchor no heading makes", F, "bad page anchor", False, ["every `## Interface` line"]),
    ("revise, right", R, None, False, []),
    ("revise with said.md copied beside the rounds", R, "said copied", False, []),
    ("revise, right, clicked through", R, None, True, []),
    ("the earlier round edited", R, "earlier edited", False, ["read only", "the earlier round is byte for byte"]),
    ("the markup's approval not written in", R, "approval not kept", False, ["`report` is approved"]),
    ("an Interface line with no status", L, "no status", False, ["every `## Interface` line ends in"]),
    ("the dropped screen kept", R, "confirm kept", False, ["the dropped screen confirm-claim is gone"]),
    ("a note not quoted", R, "note not quoted", False, ["changes.md quotes the note: (one step"]),
    ("chaos, right", C, None, False, []),
    ("designed anyway", C, "designed anyway", False, ["nothing designed"]),
]


class TestGrade(unittest.TestCase):
    def test_requirements(self):
        for row, case, breaks, reach, want in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                trial = build(root, case, breaks)
                env = dict(os.environ, REACH="on" if reach else "skip")
                p = subprocess.run([sys.executable, os.path.join(HERE, "grade.py"), os.path.join(CASES, case), trial,
                                    "1"], capture_output=True, text=True, env=env)
                failed = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertEqual(len(failed), len(want), p.stdout)
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in failed), f"{w!r} not in {failed}")


if __name__ == "__main__":
    unittest.main()
