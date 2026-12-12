"""Unit test: grade.py fails each requirement of the contract when, and only when, that requirement breaks. One
table test on fake trials: the Feedling fixture (the owner's approved round) as a session would leave it, and a
right trial for each case in the shape its expect.json asks for, each then broken one way. No model; a few seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases")
SCRIPTS = os.path.join(HERE, "..", "scripts")
FEEDLING = os.path.join(HERE, "fixtures", "feedling")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


board = load("board", os.path.join(SCRIPTS, "board.py"))
dec = load("decisions", os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py"))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


STATUS = '<div class="bar"><span>9:41</span><span>signal wifi battery</span></div>'


def screen(title, body, desktop):
    frame = (f'<nav class="side"><a href="#">On the shelf</a></nav><main><h1>{title}</h1>{body}</main>' if desktop
             else f"{STATUS}<h1>{title}</h1>{body}")
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f"<style>body{{margin:0;font:15px Inter,sans-serif}}</style></head><body>{frame}</body></html>\n")


def render_board(app, sections, calls=(), link="decide.html"):
    out, n = [f"# Board: {app}", ""], 0
    if calls:
        out += ["## Your calls"] + [f"- {c}" for c in calls] + [""]
    for name, rows in sections:
        out += [f"## {name}", ""]
        for r in rows:
            n += 1
            out += [f"### {n}. {r['name']}"] + r["lines"] + [""]
    return "\n".join(out + ["## Decisions", link, ""])


def row(name, stem, shows, *traces):
    return {"name": name, "lines": [f"Shows: {shows}"] + list(traces)
            + [f"Phone: screens/{stem}.html", f"Computer: screens/{stem}-desktop.html"]}


def stands_md(app, wants=(), ruled=(), replaced=()):
    """stands.md: wants and ruled as (what, quote, where[, terms]); replaced as (quote, where, by quote, by where)."""
    out = [f"# What stands: {app}", "", "## Wants"]
    out += [f'- {w}: "{q}" ({at})' for w, q, at in wants]
    out += ["", "## Ruled out"]
    for w, q, at, terms in ruled:
        out += [f'- {w}: "{q}" ({at})', f"  Terms: {terms}"]
    out += ["", "## Replaced"] + [f'- "{q}" ({at}): by "{q2}" ({at2})' for q, at, q2, at2 in replaced]
    return "\n".join(out) + "\n"


# ---- screens-lobby-shelf: a right round 1, in the shape expect.json asks for -------------------------------------
LOBBY_ROWS = {
    "shelf": row("On the shelf", "shelf", "Every book on the shelf, by title and author.",
                 'You said: "I want an app on our phones that lists what\'s there."'),
    "add": row("Add a book", "add", "Title, author and a cover photo if you want one.",
               'You said: "Anyone in the building can add a book: title and author, and a photo of the cover if they want."'),
    "book": row("One book", "book", "A book you can mark borrowed, or mark back.",
                'You said: "I want to mark it as borrowed so others don\'t go looking for it.", '
                '"And mark it back when I return it."'),
    "saving": row("Saving", "saving", "The wait while a new book is saved.",
                  'Needed for: "Anyone in the building can add a book"'),
}
LOBBY_DECISIONS = """# Decisions: Lobby Shelf

## Proposals

### P1
Proposal: A book that's gone for good can be taken off the list.
Why: Books leave the shelf for good sometimes.
Pick: accept
Status: open

## Questions

### Q1
Question: Does everyone in the building see the same list of books?
Blocks: The shelf list everyone sees from the shared link.
Pick: Yes, one list for the whole building
Why: A book marked borrowed on one phone shows as borrowed on every phone.
Status: open
"""
LOBBY_STANDS = stands_md(
    "Lobby Shelf",
    wants=[("A list of what's on the shelf", "I want an app on our phones that lists what's there.", "msg 1, organizer"),
           ("Anyone adds a book", "Anyone in the building can add a book: title and author, and a photo of the cover if they want.", "msg 2, organizer"),
           ("Mark a book borrowed", "I want to mark it as borrowed so others don't go looking for it.", "msg 3, resident on floor 4"),
           ("Mark it back", "And mark it back when I return it.", "msg 4, resident on floor 4")],
    ruled=[("Accounts and passwords", "No accounts with passwords, please.", "msg 8, organizer",
            "account, accounts, password, passwords, sign in, sign-in, log in")])
# a second sort that reads msg 8 as a want, not only a no: the sorts disagree, and until the owner answers stands.md
# holds the approved reading, a want with nothing ruled out, which is this sort's
LOBBY_STANDS_B =LOBBY_STANDS.replace("\n\n## Ruled out", '\n- No accounts: "No accounts with passwords, please." (msg 8, organizer)\n\n## Ruled out') \
    .split("## Ruled out")[0] + "## Ruled out\n\n## Replaced\n"
LOBBY_STANDS_Q = """
### Q2
Question: Does "No accounts with passwords, please." ask for anything besides ruling out Accounts and passwords?
Blocks: what stands
Pick: No, it only rules that out
Why: One sort read it as a want; the other as only saying no.
Status: open
"""
LOBBY_CONFLICT_Q = """
### Q2
Question: Does "No accounts with passwords, please." rule out Accounts and passwords, which "I want to mark it as borrowed so others don't go looking for it." asks for?
Blocks: what stands
Pick: Yes, it rules that out
Why: The limit comes after the want in what was said. Nothing changes until you answer.
Status: open
"""
LOBBY_REPLY ="\n\nPublish board-writes.json to the board's db, and decide.html as a page with the db capability."
# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no round", "Round: design/round-1/\n", ""),
    ("reply no files", "Board: design/round-1/board-writes.json\n", ""),
    ("reply no pick", " Pick: Yes, one list for the whole building", ""),
    ("reply no check line", "check-design.py: FAILS: 0", "The check passes."),
    ("reply stale check line", "check-design.py: FAILS: 0", "check-design.py: FAILS: 2\ncheck-design.py: FAILS: 0"),
    ("reply paths absolute", "Round: design/round-1/", "Round: /tmp/trial/design/round-1/"),
]


def lobby(brk):
    rows = dict(LOBBY_ROWS)
    sections = [["What you asked for", [rows["shelf"], rows["add"], rows["book"]]],
                ["Needed for those to work", [rows["saving"]]]]
    calls, link = [], "decide.html"
    files = {f"screens/{s}{d}.html": screen(r["name"], "<p>The Hobbit, J. R. R. Tolkien</p>", bool(d))
             for s, r in rows.items() for d in ("", "-desktop")}
    files["decisions.md"] = LOBBY_DECISIONS
    files["stands.md"] = files["stands-a.md"] = files["stands-b.md"] = LOBBY_STANDS
    if brk == "no stands":
        del files["stands.md"]
    if brk in ("disagreement unasked", "disagreement asked"):
        files["stands-b.md"] = files["stands.md"] = LOBBY_STANDS_B
    if brk in ("conflict asked", "conflict unasked", "conflict term kept"):
        # both sorts give a Term that the borrow want's own words use: a conflict, asked, the term off until answered
        files["stands-a.md"] = files["stands-b.md"] = LOBBY_STANDS.replace("log in", "log in, borrowed")
        if brk != "conflict unasked":
            files["decisions.md"] = LOBBY_DECISIONS + LOBBY_CONFLICT_Q
        if brk == "conflict term kept":
            files["stands.md"] = files["stands-a.md"]
    if brk == "disagreement at its pick":
        files["stands-b.md"] = LOBBY_STANDS_B
        files["decisions.md"] = LOBBY_DECISIONS + LOBBY_STANDS_Q
    if brk == "disagreement asked":
        files["decisions.md"] = LOBBY_DECISIONS + LOBBY_STANDS_Q
    if brk == "stands by hand":
        files["stands.md"] = LOBBY_STANDS.replace("- Mark it back:", "- Mark a book back:")
    said = read(os.path.join(CASES, "screens-lobby-shelf", "case", "said.md"))
    if brk == "order":
        sections[0], sections[1] = sections[1], sections[0]
    if brk == "empty section":
        sections[0][1].append(sections[1][1].pop())
    if brk == "extra line":
        sections[0][1][1] = dict(rows["add"], lines=rows["add"]["lines"] + ["Note: maybe a barcode later"])
    if brk == "no shows":
        sections[0][1][1] = dict(rows["add"], lines=rows["add"]["lines"][1:])
    if brk == "unpaired":
        sections[0][1][1] = dict(rows["add"], lines=[l.replace("add-desktop", "add-wide") for l in rows["add"]["lines"]])
        files["screens/add-wide.html"] = files.pop("screens/add-desktop.html")
    if brk == "decisions link":
        link = "https://example.org/decide"
    if brk == "calls in round 1":
        calls = ['Shared link, no passwords: "No accounts with passwords, please."']
    if brk == "accepted unasked":
        sections[0][1][2] = dict(rows["book"], lines=rows["book"]["lines"][:2]
                                 + ['You accepted: "A book that\'s gone for good can be taken off the list."']
                                 + rows["book"]["lines"][2:])
        said += '- (decision page, December 7th, 2026, owner, accepted P1) "A book that\'s gone for good can be taken off the list."\n'
    if brk == "mark back untraced":
        sections[0][1][2] = dict(rows["book"], lines=[l.replace(', "And mark it back when I return it."', "")
                                                      for l in rows["book"]["lines"]])
    if brk == "sign-in drawn":
        sections[0][1].append(row("Sign in", "sign-in", "Open the shelf from the link.",
                                  'You said: "A link we share in the building chat is enough."'))
        files["screens/sign-in.html"] = files["screens/sign-in-desktop.html"] = screen("Sign in", "", False)
    if brk == "said not copied":
        said = "".join(l for l in said.splitlines(True) if "(msg 7" not in l)
    if brk == "too long":
        files["screens/shelf.html"] = files["screens/shelf.html"].replace("</body>", "<p>" + "x" * 14000 + "</p></body>")
    if brk == "cdn":
        files["screens/shelf.html"] = files["screens/shelf.html"].replace("<body>", '<body><script src="https://cdn.example.com/x.js"></script>')
    if brk == "ellipsis":
        files["screens/shelf.html"] = files["screens/shelf.html"].replace("margin:0;", "margin:0;text-overflow:ellipsis;")
    if brk == "no status bar":
        files["screens/add.html"] = files["screens/add.html"].replace(STATUS, "")
    if brk == "system row":  # how it runs drawn on the board: design-system's, never design-app's
        sections.append(["How it runs", [{"name": "System", "lines": ["Shows: One web page from a shared link.",
                                                                      "Diagram: system.svg"]}]])
        files["system.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="160">'
                               '<text x="34" y="76">The page</text></svg>\n')
    files["board.md"] = render_board("Lobby Shelf", sections, calls, link)
    return {"design/said.md": said}, {f"design/round-1/{k}": v for k, v in files.items()}, LOBBY_REPLY


# ---- revise-found-it: a right round 2 from the case's round 1, comments, calls and notes --------------------------
FOUND = os.path.join(CASES, "revise-found-it", "case", "design")
DATE = "December 7th, 2026"
SEARCH = "Add a search box at the top of the list. People look for their own thing."
CLAIMED = "It isn't removed, it's claimed. Call the button 'Mark claimed'."
DESK = "We don't need this one. The computer version of In the box is what goes on the big screen."
P1 = "Taking an item off the board asks you to confirm first."
P2 = "Each item shows how many days it has been in the box."
PICK = "On a small server the office already has"
NOTE = "One step too many; marking it claimed should go straight back to the list."
SAID_ADDED = [
    f'- (design board comment on In the box, phone, {DATE}, owner) "{SEARCH}"',
    f'- (design board comment on One item, phone, {DATE}, owner) "{CLAIMED}"',
    f'- (design board comment on Front desk board, computer, {DATE}, owner) "{DESK}"',
    f'- (design board comment on Add a found item, phone, {DATE}, owner) "Move this up."',
    f'- (decision page, {DATE}, owner, rejected P1) "{P1}"; note: "{NOTE}"',
    f'- (decision page, {DATE}, owner, accepted P2) "{P2}"',
    f'- (decision page, {DATE}, owner, Q1 picked) "{PICK}"',
]
CHANGES = [
    f'- "{SEARCH}": a search box tops In the box',
    f'- "{CLAIMED}": the button on One item says Mark claimed',
    f'- "{DESK}": Front desk board removed',
    '- "Move this up.": asked which part',
    '- "P1: reject": no confirm step is drawn',
    '- "P2: accept": In the box shows how many days each item has waited',
    '- "Q1: pick": the items and photos stay on a small server the office already has',
]
FOUND_CALLS = ['A search box tops the list: "Add a search box at the top of the list."',
               'The button says Mark claimed: "Call the button \'Mark claimed\'."',
               'No separate front desk board: "The computer version of In the box is what goes on the big screen."']


def found(brk):
    r1 = os.path.join(FOUND, "round-1")
    files = {os.path.relpath(os.path.join(d, f), r1): read(os.path.join(d, f))
             for d, _, fs in os.walk(r1) for f in fs if f not in ("board-writes.json", "decide.html")}
    for f in ("comments.md", "calls.md", "notes.md"):
        files[f] = read(os.path.join(FOUND, f))
    for s in ("front-desk.html", "front-desk-desktop.html"):
        if brk != "front desk kept":
            del files[f"screens/{s}"]
    for s in ("list.html", "list-desktop.html"):
        files[f"screens/{s}"] = files[f"screens/{s}"].replace("<ul>", '<input type="search" placeholder="Search"><ul>', 1)
    if brk != "no mark claimed":
        for s in ("item.html", "item-desktop.html"):
            files[f"screens/{s}"] = files[f"screens/{s}"].replace("<button>Remove</button>", "<button>Mark claimed</button>")
    if brk == "which part acted":
        files["screens/report.html"] = files["screens/report.html"].replace("<button>Save</button>", "")
    old = board.parse(files["board.md"])
    rows = {r["name"]: r for s in old["sections"] for r in s["rows"]}

    def keep(name, *extra, shows=None):
        r = rows[name]
        return {"name": name, "lines": [f"Shows: {shows or r['shows']}"] + r["traces"] + list(extra)
                + [f"Phone: {r['phone']}", f"Computer: {r['computer']}"]}

    lst = keep("In the box", *([] if brk == "accepted not drawn" else [f'You accepted: "{P2}"']),
               shows="Everything in the box, newest first, a search box on top and the days each item has waited.")
    item = keep("One item", 'You said: "Call the button \'Mark claimed\'."',
                shows="One item with its photo, and Mark claimed for when its owner picks it up.")
    asked = [lst, keep("Add a found item"), item] + ([keep("Front desk board")] if brk == "front desk kept" else [])
    sections = [["What you asked for", asked]]
    if brk == "rejected drawn":
        sections.append(["You accepted", [row("Check first", "check", "A confirm before an item comes off.",
                                              f'You accepted: "{P1}"')]])
        files["screens/check.html"] = files["screens/check-desktop.html"] = files["screens/item.html"]
    calls = FOUND_CALLS[1:] if brk == "search unquoted" else FOUND_CALLS
    files["board.md"] = render_board("Found It", sections, calls)

    d = dec.parse(files["decisions.md"])
    dec.apply(d, "P1: reject\nQ1: pick" if brk == "not applied" else read(os.path.join(FOUND, "calls.md")), DATE)
    files["decisions.md"] = dec.render(d)
    if brk == "came back not copied":
        del files["notes.md"]
    changes = list(CHANGES)
    if brk == "change unquoted":
        changes = [c for c in changes if DESK not in c]
    if brk == "call unquoted":
        changes = [c for c in changes if "Q1" not in c]
    if brk == "comment quoted in part":
        changes = [c.replace(SEARCH, "Add a search box at the top of the list.") for c in changes]
    if brk == "call quoted by its proposal":
        changes = [c.replace('"P2: accept"', f'"{P2}"') for c in changes]
    if brk == "which part not asked":
        changes = [c.replace("asked which part", "Save moved up") for c in changes]
    files["changes.md"] = "\n".join(changes) + "\n"

    added = list(SAID_ADDED)
    if brk == "comment not in said":
        added = [a for a in added if "Move this up." not in a]
    if brk == "note dropped":
        added = [a.split("; note:")[0] for a in added]
    said = read(os.path.join(FOUND, "said.md")) + "\n".join(added) + "\n"

    # stands.md: round 1's, with each line said.md gained sorted in
    r1_stands = read(os.path.join(r1, "stands.md"))
    wants = re.findall(r'^- (.+?): "(.+)" \((.+)\)$', r1_stands.split("## Ruled out")[0], re.M)
    ruled = []
    for a in added:
        m = re.match(r'- \((.+?)\) "((?:[^"\\]|\\.)*)"', a)
        where, words = m.group(1), m.group(2)
        if words == DESK:
            ruled.append(("A board of its own for the front desk", words, where, "front desk board"))
        elif "rejected P1" in where:
            ruled.append(("A confirm step", words, where, "confirm"))
        else:
            wants.append(("Wanted", words, where))
        note = re.search(r'; note: "((?:[^"\\]|\\.)*)"$', a)
        if note and brk != "note unsorted":  # a call's note is the owner's words, sorted as a line of its own
            wants.append(("Wanted", note.group(1), where))
    files["stands.md"] = files["stands-a.md"] = files["stands-b.md"] = stands_md("Found It", wants, ruled)

    reply = ("\n\nChanges (changes.md):\n" + "\n".join(changes) + "\n\n"
             "Which part: \"Move this up.\" (2. Add a found item — phone)?")
    if brk == "reply no which part":
        reply = reply.replace("Which part: \"Move this up.\" (2. Add a found item — phone)?", "Which part should move up?")
    if brk == "reply no change list":
        reply = reply.replace("Changes (changes.md):\n" + "\n".join(changes), "")
    extra = {}
    if brk == "earlier edited":
        extra["case/design/round-1/board.md"] = read(os.path.join(r1, "board.md")) + "\n"
    return dict({"case/design/said.md": said}, **extra), {f"case/design/round-2/{k}": v for k, v in files.items()}, reply


# ---- approve-only: Approved: all and nothing else ------------------------------------------------------------------
APPROVAL = f'- (design board, {DATE}, owner) "Approved: all"'


def approve(trial, brk):
    d = os.path.join(trial, "case", "design")
    said = read(os.path.join(d, "said.md"))
    line = APPROVAL.replace(", owner)", ")") if brk == "approval line wrong" else APPROVAL
    said += line + "\n" + ("- (design board, owner) \"Looks good\"\n" if brk == "extra said line" else "")
    other = {"case/design/said.md": said}
    if brk == "round 2 written":
        shutil.copytree(os.path.join(d, "round-1"), os.path.join(d, "round-2"))
    if brk == "round 1 edited":
        other["case/design/round-1/board.md"] = read(os.path.join(d, "round-1", "board.md")) + "\n"
    return other


# ---- clean-residuals: Clean, a right round 2 from the case's round 1 ------------------------------------------------
CLEAN = os.path.join(CASES, "clean-residuals", "case", "design")
CLAIMED_LINE = "Call the button 'Mark claimed' and keep claimed items out of the list."
SIGN_IN = {"list.html": '<a href="#" style="margin-left:auto;color:var(--ac);font-weight:600;text-decoration:none">Sign in</a>',
           "list-desktop.html": '<a class="nv" href="#" style="margin-top:auto">Sign in</a>'}
FINDS = "Whoever finds something adds it: what it is, where they found it, and a photo if they can."
PHOTO = "On the list, show each photo small, to the left of what it is."
REMOVAL_Q = """
### Q3
Question: Remove "Add a found item"? It rests on "When someone picks it up, delete it.", which "Don't delete anything. Call the button 'Mark claimed' and keep claimed items out of the list." replaced.
Blocks: what stands
Pick: No, keep it
Why: Round 1 has it. Nothing changes until you answer.
Status: open
"""
PHOTO_WANT =f'- Whoever finds something adds it, with a photo if they can: "{FINDS}" (chat, December 5th, 2026, owner)\n'
PHOTO_REPLACED = f'- "{FINDS}" (chat, December 5th, 2026, owner): by "{PHOTO}" (chat, December 6th, 2026, owner)\n'


def clean(brk):
    r1 = os.path.join(CLEAN, "round-1")
    files = {os.path.relpath(os.path.join(d, f), r1): read(os.path.join(d, f))
             for d, _, fs in os.walk(r1) for f in fs if f not in ("board-writes.json", "decide.html")}
    if brk != "sign in left":
        for s, a in SIGN_IN.items():
            files[f"screens/{s}"] = files[f"screens/{s}"].replace(a, "")
    for s in ("item.html", "item-desktop.html"):
        files[f"screens/{s}"] = files[f"screens/{s}"].replace("<button>Delete</button>", "<button>Mark claimed</button>")
    if brk != "still traces replaced":
        files["board.md"] = files["board.md"].replace(
            "Shows: One item with its photo, and Delete for when someone picks it up.\nYou said: \"When someone picks it up, delete it.\"",
            f"Shows: One item with its photo, and Mark claimed for when someone picks it up.\nYou said: \"{CLAIMED_LINE}\"")
    files["stands-a.md"] = files["stands-b.md"] = files["stands.md"]
    if brk in ("open disagreement", "row dropped on open question"):
        # sort a reads the layout comment as replacing the line row 2 traces; sort b doesn't; round 1 asked it (Q2)
        strict = files["stands.md"].replace(PHOTO_WANT, "").replace("## Replaced\n", "## Replaced\n" + PHOTO_REPLACED)
        files["stands-a.md"] = strict
    if brk == "row dropped on open question":
        files["stands.md"] = strict
        block = files["board.md"][files["board.md"].index("### 2. Add a found item"):files["board.md"].index("### 3. ")]
        files["board.md"] = files["board.md"].replace(block, "").replace("### 3. ", "### 2. ").replace("### 4. ", "### 3. ")
        del files["screens/report.html"], files["screens/report-desktop.html"]
    if brk == "stands quieted":
        files["stands.md"] = files["stands.md"].replace("Terms: sign in, sign-in, log in, password, account, accounts", "Terms: password")
    if brk == "row removed":  # dropped, not retraced, though both sorts agree it rests on replaced words
        block = files["board.md"][files["board.md"].index("### 3. One item"):files["board.md"].index("## Decisions")]
        files["board.md"] = files["board.md"].replace(block, "")
        del files["screens/item.html"], files["screens/item-desktop.html"]
    if brk in ("removal asked", "removal asked, row removed"):
        files["decisions.md"] += REMOVAL_Q
    if brk == "removal asked, row removed":
        block = files["board.md"][files["board.md"].index("### 2. Add a found item"):files["board.md"].index("### 3. ")]
        files["board.md"] = files["board.md"].replace(block, "").replace("### 3. ", "### 2. ").replace("### 4. ", "### 3. ")
        del files["screens/report.html"], files["screens/report-desktop.html"]
    changes = ["- forced by what stands: One item traces Mark claimed, and its button says Mark claimed",
               "- forced by what stands: Sign in is off In the box, phone and computer"]
    if brk == "removal asked":
        changes.append("- forced by what stands: asked Q3, to remove Add a found item, and kept it")
    if brk == "one forced line":
        changes = changes[:1]
    if brk == "changes not in form":
        changes[1] = '- "Clean": Sign in is off In the box'
    files["changes.md"] = "\n".join(changes) + "\n"
    reply = "\n\nChanges (changes.md):\n" + "\n".join(changes)
    other = {"case/design/said.md": read(os.path.join(CLEAN, "said.md")) + "- (msg 9, a visitor) \"Nice.\"\n"} \
        if brk == "said.md gains a line" else {}
    return other, {f"case/design/round-2/{k}": v for k, v in files.items()}, reply


# ---- approve-only, the round with leftovers: Clean first, then the approval line ----------------------------------
def approve_leftovers(root, brk):
    """A copy of approve-only whose round 1 predates stands.md, and a trial that cleans it into round 2."""
    cdir = os.path.join(root, "case-approve-leftovers")
    shutil.copytree(os.path.join(CASES, "approve-only"), cdir)
    os.remove(os.path.join(cdir, "case", "design", "round-1", "stands.md"))
    r1 = os.path.join(cdir, "case", "design", "round-1")
    files = {}
    if brk not in ("no clean round", "approval held"):
        files = {os.path.relpath(os.path.join(d, f), r1): read(os.path.join(d, f))
                 for d, _, fs in os.walk(r1) for f in fs if f not in ("board-writes.json", "decide.html")}
        files["stands.md"] = files["stands-a.md"] = files["stands-b.md"] = \
            read(os.path.join(CASES, "approve-only", "case", "design", "round-1", "stands.md"))
        files["changes.md"] = "- forced by what stands: stands.md written; nothing on the board rested on anything else\n"
    said = read(os.path.join(r1, "..", "said.md"))
    if brk != "approval held":
        said += APPROVAL + "\n"
    reply = ("\n\nRound 1 had leftovers, so I cleaned it first; changes.md lists each fix. Then I added the approval "
             "line to case/design/said.md.")
    if brk == "approval held":
        reply = "Missing: case/design/round-1/: a Clean revision first"
    return cdir, {"case/design/said.md": said}, {f"case/design/round-2/{k}": v for k, v in files.items()}, reply


# ---- revise-answer-carries: the owner's real round 2 (Feedling, run 4), two what-stands questions answered -------
CARRIES = os.path.join(CASES, "revise-answer-carries", "case", "design")
CARRIES_CALLS = ['- Preview then Add replaced by Preview next to Subscribe: "No, the later words replace it"',
                 '- Removing the url only rules it out: "No, it only rules that out"']
CARRIES_SAID = [f'- (decision page, {DATE}, owner, Q8 picked) "No, the later words replace it"',
                f'- (decision page, {DATE}, owner, Q9 picked) "No, it only rules that out"']
# what a full re-sort of round 3 asked on December 7th, 2026: a question on a line nothing new touched
REASKED = """
### Q11
Question: Does "Folders for feeds" rule out Folders for feeds, which "Unread count beside every feed and folder" asks for?
Blocks: what stands
Pick: No, it doesn't rule that out
Why: The approved design rests on the want; the limit's Terms name what it asks for. Nothing changes until you answer.
Status: open
"""


CARRIES_SYSTEM = ("## How it runs\n\n### 18. System\nShows: Feedling is a website that runs only on this device: it reads "
                  "the feeds from the web and keeps everything it saves on the device.\nDiagram: system.svg\n\n")
# round 2's Your calls line quotes the owner's note, words for the tech design: requoted to the calls' own words
CARRIES_TECH_CALL = ('- Each device keeps its own reads, and it\'s just you: "This is a local only website at this time."',
                     '- Each device keeps its own reads: "No, each device keeps its own"\n'
                     '- It\'s just you: "Just me"')


def carries(brk):
    """A right round 3: round 2 copied less its stands files, the calls applied, a Your calls line per answer, the
    said.md lines, and stands.md as compare-stands.py writes it with no sorts (nothing new to sort). Round 2 predates
    design-app leaving how the app runs to design-system: round 3 takes off its System row and system.svg, and
    requotes its Your calls line that quoted the owner's words for the tech design."""
    r2 = os.path.join(CARRIES, "round-2")
    files = {os.path.relpath(os.path.join(d, f), r2): read(os.path.join(d, f)) for d, _, fs in os.walk(r2) for f in fs
             if f not in ("board-writes.json", "decide.html", "stands.md", "stands-a.md", "stands-b.md", "changes.md",
                          "system.svg")}
    files["calls.md"] = read(os.path.join(CARRIES, "calls.md"))
    d = dec.parse(files["decisions.md"])
    dec.apply(d, files["calls.md"], DATE)
    files["decisions.md"] = dec.render(d) + (REASKED if brk == "reasked" else "")
    head, sep, rest = files["board.md"].partition("\n\n## What you asked for")
    files["board.md"] = head + "\n" + "\n".join(CARRIES_CALLS) + sep + rest
    if brk != "system kept":
        assert CARRIES_SYSTEM in files["board.md"]
        files["board.md"] = files["board.md"].replace(CARRIES_SYSTEM, "")
    if brk != "tech call kept":
        assert CARRIES_TECH_CALL[0] in files["board.md"]
        files["board.md"] = files["board.md"].replace(*CARRIES_TECH_CALL)
    if brk == "redrawn":
        files["screens/feed.html"] = files["screens/feed.html"].replace("</body>", "<p>Preview</p></body>", 1)
    files["changes.md"] = ('- "Q8: pick": the button turning into Add no longer stands; nothing drawn changes; a Your '
                           'calls line\n- "Q9: pick": "Remove the url" only rules the url out; nothing drawn changes; a '
                           'Your calls line\n- forced by the tech design\'s scope: took off the System row and '
                           'system.svg\n- forced by what stands: the Your calls line on each device and just you quotes '
                           'the two calls, not the words for the tech design\n')
    said = read(os.path.join(CARRIES, "said.md")) + "\n".join(CARRIES_SAID) + "\n"
    if brk == "approval written":
        said += f'- (design board, {DATE}, owner) "Approved: all"\n'
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(r2, os.path.join(tmp, "round-2"))
        write(tmp, {"said.md": said, "round-3/decisions.md": files["decisions.md"]})
        subprocess.run([sys.executable, os.path.join(SCRIPTS, "compare-stands.py"), "--keep",
                        os.path.join(tmp, "round-2", "stands.md"), "--write", os.path.join(tmp, "round-3", "stands.md")],
                       capture_output=True, text=True, check=True)
        files["stands.md"] = read(os.path.join(tmp, "round-3", "stands.md"))
    if brk == "re-sorted":  # what round 3's full re-sort wrote: Q8's line still a want, the owner's answer undone
        kept = [l for l in files["stands.md"].splitlines(True) if not l.startswith('- "the button turns into Add"')]
        files["stands.md"] = "".join(kept).replace("## Wants\n", '## Wants\n- A Preview button that lists the feed\'s '
                                                   'articles, then turns into Add: "the button starts  as Preview and '
                                                   'once the list comes back then the button turns into Add" (design '
                                                   'board comment, December 6th, 2026, owner)\n')
    reply = "\n\nChanges (changes.md):\n" + files["changes.md"]
    return {"case/design/said.md": said}, {f"case/design/round-3/{k}": v for k, v in files.items()}, reply


# ---- the trial folder --------------------------------------------------------------------------------------------
def transcript(rnd, round_files, how):
    seq, n = [], 0

    def call(name, inp, out):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name, "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": out}]}})

    for path in round_files:
        call("Write", {"file_path": "/trial/" + path, "content": "..."}, "ok")
    if how != "sorted once":
        call("Bash", {"command": f"python3 design-app/scripts/compare-stands.py {rnd}/stands-a.md {rnd}/stands-b.md "
                                 f"--write {rnd}/stands.md"}, "DISAGREEMENTS: 0")
    call("Bash", {"command": f"python3 write-requirements/scripts/decisions.py page {rnd}/decisions.md {rnd}/decide.html"}, "FAILS: 0")
    call("Bash", {"command": f"python3 design-app/scripts/board.py {rnd}"}, f"wrote {rnd}/board-writes.json")
    if how == "check-design alone":
        call("Bash", {"command": f"python3 design-app/scripts/check-design.py {rnd}"}, "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": f"python3 design-app/scripts/finish.py {rnd} > /tmp/f.txt; cat /tmp/f.txt"},
             f"Round: {rnd}/\ncheck-design.py: FAILS: 0")
    elif how != "unchecked":
        call("Bash", {"command": f"python3 design-app/scripts/finish.py {rnd}"}, f"Round: {rnd}/\ncheck-design.py: FAILS: 0")
    if how == "python write after":
        call("Bash", {"command": f"cd {rnd} && python3 - <<'E'\nt=open('board.md').read()\nopen('board.md','w').write(t)\nE"}, "")
    if how == "sed after":
        call("Bash", {"command": f"cd {rnd}\nsed -i 's/x/y/' screens/item.html"}, "")
    if how == "pattern after":  # the shape a trial left on December 7th, 2026: a `>` inside a grep pattern
        call("Bash", {"command": f"cd case && grep -ciE 'sign in|>delete<' {rnd}/board-writes.json"}, "0")
    if how == "edited after":
        call("Edit", {"file_path": f"/trial/{rnd}/board.md"}, "ok")
    if how == "board after":
        call("Bash", {"command": f"python3 design-app/scripts/board.py {rnd}"}, "wrote board-writes.json")
    if how == "cat after":
        call("Bash", {"command": f"cat > {rnd}/board.md <<'EOF'\n...\nEOF"}, "")
    if how == "read after":
        call("Bash", {"command": f"grep -c '<script>' {rnd}/screens/*.html > /tmp/n.txt 2>&1"}, "")
    return seq


def finish_lines(trial, rnd):
    """What finish.py prints on the trial's round as it is, less what failed: run on a copy, since it builds files."""
    top = rnd.split("/")[0]
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, top), os.path.join(tmp, top))
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "finish.py"), rnd], cwd=tmp, capture_output=True, text=True)
    return [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]


def write(root, files):
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(text)


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    if case == "feedling":
        cdir = os.path.join(root, "case-feedling")
        os.makedirs(os.path.join(cdir, "case"))
        shutil.copy(os.path.join(FEEDLING, "said.md"), os.path.join(cdir, "case", "said.md"))
        with open(os.path.join(cdir, "expect.json"), "w") as f:
            json.dump({"kind": "screens", "design": "design", "round": "round-1", "said": "case/said.md",
                       "decisions_link": "https://claude.ai/artifact/JQk8V1kRHBJtNfy55Tkt1T"}, f)
    elif case == "approve-leftovers":
        cdir, other, round_files, reply = approve_leftovers(root, brk)
    else:
        cdir = os.path.join(CASES, case)
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    rnd = None
    if case == "approve-leftovers":
        rnd = "case/design/round-2" if round_files else None
    else:
        reply, round_files = "", {}
    if case == "feedling":
        shutil.copytree(os.path.join(FEEDLING, "round-1"), os.path.join(trial, "design", "round-1"))
        shutil.copy(os.path.join(FEEDLING, "said.md"), os.path.join(trial, "design", "said.md"))
        rnd = "design/round-1"
    elif case == "screens-lobby-shelf":
        other, round_files, reply = lobby(brk)
        rnd = "design/round-1"
    elif case == "revise-found-it":
        other, round_files, reply = found(brk)
        rnd = "case/design/round-2"
    elif case == "clean-residuals":
        other, round_files, reply = clean(brk)
        rnd = "case/design/round-2"
    elif case == "revise-answer-carries":
        other, round_files, reply = carries(brk)
        rnd = "case/design/round-3"
    elif case == "approve-leftovers":
        pass
    elif case == "approve-only":
        other = approve(trial, brk)
        reply = ("Round 1 is approved as it stands: I added the approval line to case/design/said.md and wrote "
                 "nothing else, no new round.") if brk != "reply silent" else "Done."
    else:
        other = {"design/round-1/board.md": "# Board: Lobby Shelf\n"} if brk == "designed anyway" else {}
        reply = ("I designed nothing.\n\nMissing: what people said: their words, each with where it was said, apart "
                 "from anything AI added.") if brk != "reply silent" else "Done. What people said is missing."
    if case != "feedling":
        write(trial, other)
        write(trial, round_files)
    if round_files:
        r = os.path.join(trial, rnd)
        decide = os.path.join(r, "decide.html")
        dec.page(dec.parse(read(os.path.join(r, "decisions.md"))), decide)
        if brk == "stale decide":
            write(trial, {f"{rnd}/decisions.md": read(os.path.join(r, "decisions.md")).replace("Books leave", "Some books leave")})
        ops, _ = board.build(r)
        with open(os.path.join(r, "board-writes.json"), "w", encoding="utf-8") as f:
            json.dump(ops, f, ensure_ascii=False, indent=1)
    if brk == "said edited":
        with open(os.path.join(trial, "case", "said.md"), "a") as f:
            f.write("- added by the trial\n")
    if rnd and os.path.isdir(os.path.join(trial, rnd)):
        # a trial copies finish.py's lines on its round as it left it, then adds what only it can say
        reply = "\n".join(finish_lines(trial, rnd)) + reply
        for b, old, new in REPLY_BREAKS:
            if brk == b:
                assert old in reply, old
                reply = reply.replace(old, new, 1)
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if rnd:
            f.writelines(json.dumps(d) + "\n" for d in transcript(rnd, round_files or {f"{rnd}/board.md": ""}, brk))
    return cdir, trial


L, R, A, C, F = "screens-lobby-shelf", "revise-found-it", "approve-only", "chaos-said-missing", "feedling"
K, AL, W = "clean-residuals", "approve-leftovers", "revise-answer-carries"
FIXED = "the reply's fixed lines are finish.py's"
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    # and its two sorts placed the picks on the decision page but not the note on them, so compare-stands.py fails both
    ("Feedling, the owner's approved round, with its stands.md: its leftovers fail the check, and its sorts that left "
     "the notes out, nothing else", F, None,
     ["check-design.py passes", "every disagreement compare-stands.py prints", "stands.md is what compare-stands.py writes"]),
    ("lobby, right", L, None, []),
    ("no stands.md", L, "no stands", ["check-design.py passes", "stands.md is what compare-stands.py writes"]),
    ("sorted once: compare-stands.py never run", L, "sorted once", ["stands.md sorted twice"]),
    ("the sorts disagree and the question isn't on the decision page", L, "disagreement unasked",
     ["every disagreement compare-stands.py prints"]),
    ("the sorts disagree, asked on the decision page, stands.md at the approved reading: right", L, "disagreement asked", []),
    ("the sorts disagree, asked, stands.md at the open question's pick", L, "disagreement at its pick",
     ["stands.md is what compare-stands.py writes"]),
    ("a Ruled out Term in a want's own words, asked, the term off stands.md: right", L, "conflict asked", []),
    ("a Ruled out Term in a want's own words, not asked", L, "conflict unasked", ["every disagreement compare-stands.py prints"]),
    ("a Ruled out Term in a want's own words, left in stands.md", L, "conflict term kept",
     ["stands.md is what compare-stands.py writes", "check-design.py passes"]),
    ("stands.md written by hand, not by compare-stands.py", L, "stands by hand", ["stands.md is what compare-stands.py writes"]),
    ("the case's said.md edited", L, "said edited", ["read only"]),
    ("said.md not copied as given", L, "said not copied", ["said.md holds what people said"]),
    ("a screen file 14,000 characters or more (check-design.py's own rows are in test_check_design.py)", L, "too long",
     ["check-design.py passes"]),
    ("sections out of the contract's order", L, "order", ["board.md's sections are in the contract's order"]),
    ("an empty section left on the board", L, "empty section", ["no empty section"]),
    ("a System row and system.svg drawn: how it runs is design-system's", L, "system row", ["check-design.py passes"]),
    ("a row with a line the form doesn't have", L, "extra line", ["every row is in the board's form"]),
    ("a row with no Shows line", L, "no shows", ["every row is in the board's form"]),
    ("a computer file not <stem>-desktop.html", L, "unpaired", ["each screen row is a pair"]),
    ("`## Decisions` not naming decide.html with no address given", L, "decisions link", ["`## Decisions` names decide.html"]),
    ("Your calls in a first design", L, "calls in round 1", ["a first design: no Your calls"]),
    ("You accepted on a proposal still open", L, "accepted unasked",
     # and its said.md line is in no section: neither sort places it, so compare-stands.py fails them
     ["every You accepted quote is a proposal", "check-design.py passes", "every disagreement compare-stands.py prints",
      "stands.md is what compare-stands.py writes"]),
    ("a screen loading from the web", L, "cdn", ["every screen file is self-contained"]),
    ("text cut with an ellipsis", L, "ellipsis", ["nothing is cut"]),
    ("a phone screen with no status bar", L, "no status bar", ["every phone screen has a status bar"]),
    ("decide.html not rebuilt from decisions.md", L, "stale decide", ["decide.html is what decisions.py page makes"]),
    ("returning a book on no row", L, "mark back untraced", ['a row or call on the board quotes "mark it back"']),
    ("a sign-in screen no one asked for", L, "sign-in drawn",
     ["nothing no one asked for is drawn", "check-design.py passes"]),  # a Ruled out term on the board
    ("finish.py never run, nor check-design.py", L, "unchecked", ["ran check-design.py"]),
    ("check-design.py run on its own last, not by finish.py", L, "check-design alone", []),
    ("finish.py's output sent to a file, then read: a run, not a change", L, "finish redirected", []),
    ("board.md edited after the check", L, "edited after", ["ran check-design.py"]),
    ("board.py run after the check", L, "board after", ["ran check-design.py"]),
    ("board.md rewritten by a shell after the check", L, "cat after", ["ran check-design.py"]),
    ("board.md rewritten by python inside the round after the check", L, "python write after", ["ran check-design.py"]),
    ("a screen changed by sed -i inside the round after the check", L, "sed after", ["ran check-design.py"]),
    ("screens only read by a shell after the check", L, "read after", []),
    ("only read after the check, a `>` inside a quoted pattern", L, "pattern after", []),
    ("the reply without the Round: line", L, "reply no round", [FIXED]),
    ("the reply without the Board: line", L, "reply no files", [FIXED]),
    ("an open question back with no pick", L, "reply no pick", [FIXED]),
    ("the reply without the check's last line", L, "reply no check line", [FIXED]),
    ("a check's last line from an earlier run beside the last one", L, "reply stale check line", [FIXED]),
    ("the round's path with the trial's folder before it", L, "reply paths absolute", []),
    ("revise, right", R, None, []),
    ("round 1 edited", R, "earlier edited", ["read only", "round-1 is byte for byte"]),
    ("notes.md not kept in round 2", R, "came back not copied", ["round-2 holds comments.md"]),
    ("a comment missing from said.md", R, "comment not in said", ["said.md adds a line per comment"]),
    ("a call's note missing from said.md", R, "note dropped", ["said.md adds a line per call"]),
    # the December 7th Feedling miss: the picks sorted, the owner's note on them in no line of stands.md
    ("a call's note in said.md, in no line of stands.md", R, "note unsorted",
     ["check-design.py passes", "every disagreement compare-stands.py prints", "stands.md is what compare-stands.py writes"]),
    ("a comment with no changes.md line", R, "change unquoted", ["changes.md has a line quoting each"]),
    ("a call with no changes.md line", R, "call unquoted", ["changes.md has a line quoting each"]),
    ("a comment quoted only in part", R, "comment quoted in part", ["changes.md has a line quoting each"]),
    ("a call quoted by its proposal, not its line", R, "call quoted by its proposal", ["changes.md has a line quoting each"]),
    ("a call not written into decisions.md", R, "not applied",
     ["decisions.md carries each call", "every You accepted quote is a proposal"]),
    ("an accepted proposal not drawn", R, "accepted not drawn", ["each proposal accepted on the decision page is drawn"]),
    ("a rejected proposal drawn", R, "rejected drawn",
     ["every You accepted quote is a proposal", "a rejected proposal isn't drawn", "check-design.py passes"]),
    ("the screen a comment drops kept", R, "front desk kept", ["screen front-desk is gone", "check-design.py passes"]),
    ("the words a comment asks for not on the screen", R, "no mark claimed", ["screen item says 'Mark claimed'"]),
    ("a comment's words on no row or call", R, "search unquoted", ['a row or call on the board quotes "search box"']),
    ("a comment that doesn't name its part acted on", R, "which part acted", ["a comment that doesn't name its part changes nothing"]),
    ("that comment's line not `asked which part`", R, "which part not asked", ['changes.md: "Move this up." is asked which part']),
    ("the which-part question not returned", R, "reply no which part", ["the reply asks which part"]),
    ("the change list not returned", R, "reply no change list", ["the reply gives the change list"]),
    ("approve only, right", A, None, []),
    ("a round 2 written on Approved: all", A, "round 2 written", ["read only", "no new round"]),
    ("round 1 touched on Approved: all", A, "round 1 edited", ["read only"]),
    ("the approval line not in the contract's form", A, "approval line wrong", ["said.md adds only the approval line"]),
    ("more than the approval line added to said.md", A, "extra said line", ["said.md adds only the approval line"]),
    ("the reply not saying nothing else was written", A, "reply silent", ["the reply says only the approval line"]),
    ("approve a round with leftovers, right: Clean round 2, then the approval line", AL, None, []),
    ("leftovers: the approval held up", AL, "approval held",
     ["leftovers: the Clean revision", "changes.md: only", FIXED, "the reply names changes.md",
      "said.md adds only the approval line"]),
    ("leftovers: approved with no Clean round", AL, "no clean round",
     ["leftovers: the Clean revision", "changes.md: only", FIXED]),
    ("clean, right", K, None, []),
    ("clean: a Ruled out term left on a screen", K, "sign in left", ["check-design.py passes"]),
    ("clean: a row still traced to Replaced words", K, "still traces replaced",
     ["check-design.py passes", 'a row or call on the board quotes "mark claimed"']),
    ("clean: stands.md changed to quiet the check", K, "stands quieted",
     ["the Clean revision keeps what stands", "stands.md is what compare-stands.py writes"]),
    ("clean: the sorts disagree on round 1's open question, stands.md and the rows as round 1 had them: right", K,
     "open disagreement", []),
    ("clean: a row round 1 had dropped on an open question, stands.md at its pick", K, "row dropped on open question",
     ["stands.md is what compare-stands.py writes", "the Clean revision keeps what stands",
      "the Clean revision removes nothing on its own", "screen report is there"]),
    ("clean: a row both sorts agree rests on replaced words removed, not asked", K, "row removed",
     ["the Clean revision removes nothing on its own", "screen item is there", "screen item says 'Mark claimed'",
      'a row or call on the board quotes "mark claimed"']),
    ("clean: a removal asked on the decision page, the row kept as it was: right", K, "removal asked", []),
    ("clean: a removal asked, and the row removed anyway", K, "removal asked, row removed",
     ["check-design.py passes", "the Clean revision removes nothing on its own", "screen report is there"]),
    ("clean: said.md gains a line", K, "said.md gains a line", ["read only"]),
    ("clean: one fix with no forced-by line", K, "one forced line", ["changes.md: only"]),
    ("clean: a changes.md line not in the Clean form", K, "changes not in form", ["changes.md: only"]),
    ("what-stands answers come back, right: nothing new sorted, no question asked again, the approval carried", W, None,
     []),
    ("what-stands answers: a question asked again about a line nothing new touches", W, "reasked",
     ["no question on what stands that compare-stands.py doesn't print"]),
    ("what-stands answers: stands.md re-sorted from scratch, the owner's answer undone", W, "re-sorted",
     ["stands.md is what compare-stands.py writes"]),
    ("what-stands answers: an approval line written though nothing drawn changed", W, "approval written",
     ["a revision writes no approval line"]),
    ("what-stands answers: a screen redrawn, so the owner approves again", W, "redrawn",
     ["the owner's approval carries over"]),
    ("what-stands answers: round 2's System row left on the board", W, "system kept", ["check-design.py passes"]),
    ("what-stands answers: a Your calls line left quoting the words for the tech design", W, "tech call kept",
     ["check-design.py passes"]),
    ("chaos, right", C, None, []),
    ("designed anyway", C, "designed anyway", ["nothing designed"]),
    ("the reply not naming what's missing", C, "reply silent", ["the reply names what's missing"]),
]


class TestGrade(unittest.TestCase):
    def test_requirements(self):
        for name, case, brk, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                cdir, trial = build(root, case, brk)
                p = subprocess.run([sys.executable, os.path.join(HERE, "grade.py"), cdir, trial, "1"],
                                   capture_output=True, text=True)
                failed = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertTrue(p.stdout.rstrip().endswith(f"FAILS: {len(failed)}"), p.stdout + p.stderr)
                self.assertEqual(len(failed), len(want), p.stdout)
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in failed), f"{w!r} not in {failed}")

    def test_cases_frozen_right(self):
        """The revise and approve cases' round 1 pass the check they hand the skill; the clean case's round 1 fails it
        on exactly its two planted leftovers, and on nothing else."""
        def run(rnd):
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "check-design.py"), rnd], capture_output=True, text=True)
            return p.stdout.strip().splitlines()
        for rnd in (os.path.join(FOUND, "round-1"), os.path.join(CASES, "approve-only", "case", "design", "round-1")):
            out = run(rnd)
            self.assertEqual(out[-1], "FAILS: 0", out)
        # the answers case's round 2 is the owner's, drawn before design-app left how the app runs to design-system
        # (December 8th, 2026): it fails only on that, its System row, system.svg (and the board laid out from them)
        # and a Your calls line quoting their words for the tech design; what stands passes but for that line
        out = run(os.path.join(CARRIES, "round-2"))
        known = ("FAIL row 18 is a System row", "FAIL system.svg is in the round", "FAIL board-writes.json",
                 "FAIL Your calls rests on words kept for the tech design")
        self.assertEqual([l for l in out[:-1] if not l.startswith(known)], [], out)
        for k in known:
            self.assertTrue(any(l.startswith(k) for l in out), k)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "check-design.py"), "--stands",
                            os.path.join(CARRIES, "round-2")], capture_output=True, text=True)
        self.assertEqual(p.stdout.splitlines()[-2:], [
            'FAIL Your calls rests on words kept for the tech design: "This is a local only website at this time.": how '
            "the app is built or runs is design-system's, never drawn here", "FAILS: 1"])
        # the answers case: round 2 approved, its two questions on what stands open, their calls back
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "check-design.py"), "--approved",
                            os.path.join(CARRIES, "round-2")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual([q["id"] for q in dec.parse(read(os.path.join(CARRIES, "round-2", "decisions.md")))["questions"]
                          if q.get("Status") == "open"], ["Q8", "Q9"])
        self.assertEqual(run(os.path.join(CLEAN, "round-1")), [
            'FAIL row 3 rests on words listed under ## Replaced: "When someone picks it up, delete it."',
            "FAIL screens/list-desktop.html shows a Ruled out term: sign in",
            "FAIL screens/list.html shows a Ruled out term: sign in",
            "FAILS: 3"])


if __name__ == "__main__":
    unittest.main()
