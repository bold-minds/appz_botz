"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: the Feedling system design written by hand from the Feedling chain's approved design and ready requirements
(the dry run), and a right trial of each case, each then broken one way. Also: the cases are frozen right. No model;
a few seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "cases")
SCRIPTS = os.path.join(HERE, "..", "scripts")
SKILLS = os.path.join(HERE, "..", "..")
FINISH = os.path.join(SCRIPTS, "finish.py")
SYSTEM_PAGE = os.path.join(SCRIPTS, "system_page.py")
CHECK_DESIGN = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
# the Feedling chain's design and requirements, as write-stories keeps them (the product it rebuilds unnamed)
FEEDLING_CASE = os.path.join(SKILLS, "write-stories", "tests", "fixtures", "feedling", "case")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "data")
RND, REQ, FOLDER = "case/design/round-1", "case/requirements", "case/system"
PUBLISH, NOTHING = "Publish: system.html; decide.html with the db capability", "Publish: system.html; nothing to decide"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dec = load("decisions", os.path.join(SKILLS, "write-requirements", "scripts", "decisions.py"))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(root, files):
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(text)


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


# ---- integration-found-it: a right draft is the revise case's frozen system, its questions still open -------------
FROZEN = os.path.join(CASES, "revise-found-it", "case", "system", "data")
L1, BOARD_SVG = "case/system/data/level-1.svg", "case/system/data/level-2-board.svg"


API = "case/system/data/api-items-program.md"


def drawings(src, dest):
    """Each level's drawing in src, and each API design-api wrote, keyed by its path under dest."""
    return {f"{dest}/{n}": read(os.path.join(src, n)) for n in sorted(os.listdir(src))
            if (n.startswith("level-") and n.endswith(".svg")) or (n.startswith("api-") and n.endswith(".md"))}


def found_md(md, brk):
    """The system broken one way."""
    if brk == "rests on nothing":
        md = swap(md, "JavaScript (Q1 picked)", "JavaScript")
    if brk == "language a default":  # a hard-to-undo choice taken as a default, its question dropped
        md = swap(md, "JavaScript (Q1 picked)", "JavaScript (default: small and fast)")
    if brk == "rule in two parts":
        md = swap(md, "kept on the office's small server (A5)", "kept on the office's small server (A5, A1)")
    if brk == "arrow from no part":
        md = swap(md, "- (a) `screens` -> `items client`", "- (a) `phones` -> `items client`")
    if brk == "edge undrawn":
        md = swap(md, "- `Item files`", "- `Photo printer` (outside): prints the photos.\n- `Item files`")
    if brk == "service without level 2":
        md = swap(md, "- `Item files`", "- `Printer app` (service): prints the list.\n- `Item files`")
    if brk == "chaos unasked":
        md = swap(md, "(Playwright on a phone-sized browser)", "(Playwright on a phone-sized browser, with chaos runs)")
    if brk == "layers renamed":
        md = swap(md, "- unit, behavior and e2e tests:", "- part, attach and flow tests:")
    if brk == "replaced quoted":
        md = swap(md, "on a phone (A1)", 'on a phone, to "take it off the board" (A1)')
    if brk == "ruled-out term":
        md = swap(md, "and Mark claimed (A4)", "and Mark claimed, no need to confirm first (A4)")
    if brk == "accounts assumed":
        md = swap(md, "on a phone (A1)", "on a phone, after a sign-in with an office account (A1)")
    if brk == "route in system.md":  # an endpoint named in system.md: the API's to name
        md = swap(md, "Interface: the items and their photos, as its API sets out.",
                  "Interface: the items and their photos: `GET /items`, `POST /items`.")
    if brk == "endpoint block in system.md":
        md = swap(md, "as its API sets out.\n", "as its API sets out.\n  - `list()`: what's in the box (A1).\n")
    if brk == "cross-cutting section":
        md = swap(md, "## How it's tested", "## Cross-cutting\n- install: copy the program\n\n## How it's tested")
    return md


def found_draft(brk):
    md = found_md(read(os.path.join(FROZEN, "system.md")), brk)
    svgs = drawings(FROZEN, "case/system/data")
    decisions = read(os.path.join(FROZEN, "decisions.md"))
    if brk == "mermaid":
        svgs[L1] = swap(svgs[L1], "<title>", "<desc>mermaid graph LR</desc><title>")
    if brk == "platform box":  # a box in the drawing that system.md doesn't name
        svgs[BOARD_SVG] = swap(svgs[BOARD_SVG], ">items client</text>",
                               '>items client</text><text class="box" x="0" y="0">share sheet</text>')
    if brk == "language a default":
        d = dec.parse(decisions)
        d["questions"] = [q for q in d["questions"] if q["id"] != "Q1"]
        decisions = dec.render(d)
    if brk == "proposal":
        decisions = swap(decisions, "## Proposals\n", "## Proposals\n\n### P1\nProposal: Items can be printed.\n"
                         "Why: For the wall.\nPick: accept\nStatus: open\n")
    if brk == "decisions bad":
        decisions = swap(decisions, "Blocks: Every part's code.\n", "")
    if brk == "language asked as no question":  # the language question asked another way: only the case catches it
        decisions = swap(decisions, "Question: What should the board and its program on the office server be built "
                         "with?", "Question: Which tools for the board and its program on the office server?")
    if brk == "no api":  # the items program takes calls over Level 1's (1), and design-api was never run for it
        del svgs[API]
    if brk == "api not restful":  # an action in a path: design-api's own check, given here under endpoints:
        svgs[API] = swap(svgs[API], "`PATCH /items/{id}`:", "`PATCH /items/{id}/claim`:")
    if brk == "api example undeclared":
        svgs[API] = swap(svgs[API], '"what": "A blue umbrella", "where"',
                         '"what": "A blue umbrella", "colour": "blue", "where"')
    if brk == "api ruled-out term":
        svgs[API] = swap(svgs[API], "marks an item claimed when", "marks an item claimed, no need to confirm first, "
                         "when")
    if brk == "api replaced quoted":
        svgs[API] = swap(svgs[API], "so it leaves In the box (A4)", 'so it leaves In the box, not "take it off the '
                         'board" (A4)')
    return {"case/system/data/system.md": md, **svgs, "case/system/data/decisions.md": decisions}


# ---- revise-found-it: a right revision from the case's calls, note and comment ------------------------------------
DATE = "December 8th, 2026"


def found_revise(brk):
    md = read(os.path.join(FROZEN, "system.md"))
    if brk != "answer not written":
        md = swap(md, "- language: Go for the items program,", "- language: Python for the items program,")
        md = swap(md, "with go test on a temporary folder", "with pytest on a temporary folder")
    if brk != "comment not acted on":
        md = swap(md, " each item shows how many days it has been in the box, counted from the day it was added (A2);",
                  "")
        md = swap(md, "every item and photo is kept on the office's small server (A5).",
                  "every item and photo is kept on the office's small server (A5); each item's days in the box are "
                  "counted from the day it was added, the same for every phone (A2).")
    if brk == "part renamed":
        md = md.replace("`items`", "`store`")
    d = dec.parse(read(os.path.join(FROZEN, "decisions.md")))
    dec.apply(d, read(os.path.join(CASES, "revise-found-it", "case", "system", "calls.md")),
              "2026-12-08" if brk == "date reformatted" else DATE)
    changes = ['- "Q1: answer: Python; the office\'s other scripts are Python": the language and the unit tests are '
               'Python now',
               '- "Q2: pick": one SQLite file, as it was',
               '- "Our IT person only knows Python.": nothing more; the answer gives Python',
               '- "Counting the days belongs on the server, so every phone shows the same number.": A2 moves from '
               '`board` to `items`']
    if brk == "change call unquoted":
        changes.pop(0)
    if brk == "change note unquoted":
        changes.pop(2)
    if brk == "change note as its line":
        changes[2] = changes[2].replace('"Our IT', '"Q1: Our IT')
    if brk == "change comment unquoted":
        changes.pop(3)
    other = {"case/system/data/system.md": md, "case/system/data/decisions.md": dec.render(d),
             **drawings(FROZEN, "case/system/data"), "case/system/data/changes.md": "\n".join(changes) + "\n"}
    if brk == "came back edited":
        other["case/system/comments.md"] = "### board\nCount the days on the server.\n"
    return other


# ---- the Feedling dry run ---------------------------------------------------------------------------------------
def feedling(root, brk):
    """The case: write-stories' Feedling design (its two later what-stands answers left out of said.md: they sort what
    stands and draw nothing, and that fixture keeps no calls.md to carry the approval) and requirements."""
    cdir = os.path.join(root, "case-feedling")
    shutil.copytree(os.path.join(FEEDLING_CASE, "design", "round-3"), os.path.join(cdir, "case", "design", "round-1"))
    said = "".join(l for l in read(os.path.join(FEEDLING_CASE, "design", "said.md")).splitlines(keepends=True)
                   if "Q8 picked" not in l and "Q9 picked" not in l)
    write(cdir, {"case/design/said.md": said,
                 "case/requirements/data/requirements.md": read(os.path.join(FEEDLING_CASE, "requirements", "data",
                                                                             "requirements.md")),
                 "case/requirements/data/decisions.md": read(os.path.join(FEEDLING_CASE, "requirements", "data",
                                                                          "decisions.md"))})
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "draft", "design": "case/design", "round": "round-1", "requirements": REQ,
                   "folder": FOLDER, "absent": ["sign-in", "account"],
                   "asked": [["share"], ["how often"]]}, f)
    md = read(os.path.join(FEEDLING, "system.md"))
    if brk == "server assumed":
        md = swap(md, "- update it: a new Feedling program replaces the old one",
                  "- update it: a new Feedling program comes from our server")
    if brk == "kept in step":
        md = swap(md, "everything is kept on this computer and nowhere else (A4)",
                  "everything is kept on this computer and synced to your phone (A4)")
    if brk == "replaced quoted":
        md = swap(md, "come with the app (A29)", 'come with the app, not "Find new feeds by searching" (A29)')
    if brk == "share sheet":  # the box the owner asked about: a name system.md doesn't give, drawn anyway
        md = swap(md, "- (6) `Screens` -> `Other apps`.", "- (6) `Screens` -> `share sheet`.")
    apis = {k: v for k, v in drawings(FEEDLING, "case/system/data").items() if k.endswith(".md")}
    if brk == "old routes":  # the API the owner called not restful: actions in its paths, read and starred by POST
        key = "case/system/data/api-feedling-program.md"
        apis[key] = swap(apis[key], "`PATCH /api/items/{id}`: marks", "`POST /api/items/{id}/star`: marks")
        apis[key] = swap(apis[key], "`POST /api/read-batches`: Mark all read", "`POST /api/mark-all-read`: Mark all "
                         "read")
    decisions = read(os.path.join(FEEDLING, "decisions.md"))
    if brk == "tech unhonoured":  # their words on how it runs quoted nowhere: no said: rest, no question
        said = 'said: "This is a local only website at this time."'
        md = md.replace(said + ", ", "").replace(", " + said, "").replace(" (" + said + ")", "")
        decisions = swap(decisions, 'You said "This is a local only website at this time." ', "")
    return cdir, {"case/system/data/system.md": md, **drawings(FEEDLING, "case/system/data"), **apis,
                  "case/system/data/decisions.md": decisions}


# ---- chaos -------------------------------------------------------------------------------------------------------
CHAOS_REPLY = ("Missing: case/design/round-1/: the owner's approval in said.md, as check-design.py --approved finds it; "
               "the owner approves the design first\n"
               "Missing: case/requirements/data/decisions.md: nothing open; open: P1, P2, Q1")

# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no files", "Files: case/system/data/\n", ""),
    ("reply files absolute", "Files: case/system/data/", "Files: /tmp/trial-1/case/system/data/"),
    ("reply publish", PUBLISH, "Publish: both pages"),
    ("nothing to decide published", NOTHING, PUBLISH),
    ("reply pick reworded", "Pick: Go, with plain", "Pick: Go with plain"),
    ("reply question without its id", "Q1: What should", "What should"),
    ("reply part missing", "Items program: routes, items\n", ""),
    ("reply part as a list item", "Board: screens", "- Board: screens"),
    ("reply no check line", "check-system.py: FAILS: 0\n", ""),
    ("reply check line reworded", "check-system.py: FAILS: 0", "check-system.py: passes"),
    ("reply stale check line", "check-system.py: FAILS: 0", "check-system.py: FAILS: 0\ncheck-system.py: FAILS: 2"),
    ("reply ready yes", "Ready: no", "Ready: yes"),
    ("reply ready no", "Ready: yes", "Ready: no"),
]


def finish_lines(trial):
    """What finish.py prints on the trial's folder as it is, less what failed: run on a copy, since it builds pages."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, FOLDER, RND, REQ], cwd=tmp, capture_output=True, text=True)
    return [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]


def transcript(revise, how, out):
    seq, n = [], 0

    def call(name, inp, result):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name,
                                                                  "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                             "content": result}]}})

    S = "skills/design-system/scripts"
    if revise:
        call("Bash", {"command": f'python3 skills/write-requirements/scripts/decisions.py apply '
                                 f'case/system/data/decisions.md case/system/calls.md "{DATE}"'}, "FAILS: 0")
    for f in ("system.md", "level-1.svg", "level-2-board.svg", "decisions.md"):
        call("Write", {"file_path": f"/trial/case/system/data/{f}", "content": "..."}, "ok")
    finish = f"python3 {S}/finish.py case/system case/design/round-1 case/requirements"
    if how == "check alone":
        call("Bash", {"command": f"python3 {S}/check-system.py case/system case/design/round-1 case/requirements"},
             "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/system/data/system.md"}, "ok")
    if how == "svg edited after":
        call("Write", {"file_path": "/trial/case/system/data/level-2-items-program.svg"}, "ok")
    if how == "api edited after":
        call("Edit", {"file_path": "/trial/case/system/data/api-items-program.md"}, "ok")
    if how == "python write after":
        call("Bash", {"command": "cd case/system && python3 - <<'EOF'\np='data/system.md'; s=open(p).read()\n"
                                 "open(p,'w').write(s)\nEOF"}, "")
    if how == "sed after":
        call("Bash", {"command": "cd case/system/data && sed -i 's/box/bin/' system.md"}, "")
    if how == "apply after":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py apply "
                                 "case/system/data/decisions.md case/system/calls.md x"}, "FAILS: 0")
    if how == "read after":
        call("Bash", {"command": "grep -c Owns case/system/data/system.md > /tmp/n.txt 2>&1"}, "")
    return seq


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    cdir, other, reply = os.path.join(CASES, case), {}, ""
    if case == "feedling":
        cdir, other = feedling(root, brk)
    elif case == "integration-found-it":
        other = found_draft(brk)
    elif case == "revise-found-it":
        other = found_revise(brk)
    else:
        reply = CHAOS_REPLY
        if brk == "reply other words":
            reply = "The design isn't approved yet, so I wrote nothing."
        if brk == "reply names another file":
            reply = swap(reply, "requirements/data/decisions.md", "requirements/data/requirements.md")
        if brk == "open named in part":
            reply = swap(reply, "open: P1, P2, Q1", "open: P1, Q1")
        if brk == "not approved unsaid":
            reply = reply.split("\n", 1)[1]
        if brk == "written anyway":
            other = {"case/system/data/system.md": "# System: Found It\n"}
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if brk == "design edited":
        other["case/design/round-1/board.md"] = read(os.path.join(cdir, "case", "design", "round-1", "board.md")) + "\n"
    write(trial, other)
    writes = "case/system/data/decisions.md" in other
    printed = ""
    if writes:
        data = os.path.join(trial, "case", "system", "data")
        dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(data, "decide.html"))
        subprocess.run([sys.executable, SYSTEM_PAGE, os.path.join(data, "system.md"),
                        os.path.join(data, "system.html")], capture_output=True, check=True)
        if brk == "stale decide":
            write(trial, {"case/system/data/decisions.md": swap(read(os.path.join(data, "decisions.md")),
                                                                "Blocks: Every part's code.", "Blocks: All code.")})
        if brk == "stale page":
            write(trial, {"case/system/data/system.md": swap(read(os.path.join(data, "system.md")),
                                                             "keeps what was typed", "keeps what was written")})
        if brk == "stale page from the drawing":
            write(trial, {L1: swap(read(os.path.join(data, "level-1.svg")), ">claims</text>", ">and claims</text>")})
        if brk == "page fetches":
            write(trial, {"case/system/data/system.html": swap(read(os.path.join(data, "system.html")), "</head>",
                                                               '<link rel="stylesheet" href="https://fonts.example/x.css">'
                                                               "</head>")})
        # a trial copies finish.py's lines on its folder as it left it
        printed = reply = "\n".join(finish_lines(trial))
        for b, old, new in REPLY_BREAKS:
            if brk == b:
                reply = swap(reply + "\n", old, new).rstrip("\n")
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if writes:
            f.writelines(json.dumps(d) + "\n" for d in transcript(case == "revise-found-it", brk, printed))
    return cdir, trial


F, I, R, C = "feedling", "integration-found-it", "revise-found-it", "chaos-not-approved-and-open"
FORM = "system.md is in the contract's form"
RESTS = "every line rests on"
ONE = "each rule sits in exactly one component"
ENDPOINTS = "each service other parts call has its API from design-api"
NAMES = "arrows join boxes of their level"
DIAGRAM = "each level's drawing is hand-drawn SVG"
LEVELS = "drawn in levels"
TESTED = "tests are unit, behavior and e2e"
QUOTE = "no quote rests on a line"
TERM = "no ## Ruled out term"
DECISIONS = "decisions.md holds only questions"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
CHANGES = "changes.md has a line"
ASKED = 'an open question asks about "built with"'
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    ("Feedling, written by hand from the chain's approved design and ready requirements (the dry run)", F, None, []),
    ("Feedling with a server it never asked for", F, "server assumed", [TERM]),
    ("Feedling keeping devices in step", F, "kept in step", [TERM]),
    ("Feedling quoting what a later line replaced", F, "replaced quoted", [QUOTE]),
    ("Feedling's sharing arrow to a box named in platform words, its drawing left as it was", F, "share sheet",
     [LEVELS, DIAGRAM]),
    ("Feedling with the owner's words on how it runs honoured nowhere", F, "tech unhonoured",
     ["every line of ## For the tech design"]),
    ("Feedling's API as the owner found it, actions in its paths", F, "old routes", [ENDPOINTS]),
    ("the called service with no API: design-api never run", I, "no api", [ENDPOINTS]),
    ("an action in an API's path", I, "api not restful", [ENDPOINTS]),
    ("an API example holding a field its response doesn't declare", I, "api example undeclared", [ENDPOINTS]),
    ("a Ruled out term in the API", I, "api ruled-out term", [TERM]),
    ("a quote a later line replaced, in the API", I, "api replaced quoted", [QUOTE]),
    ("an endpoint named in system.md", I, "route in system.md", [ENDPOINTS]),
    ("an endpoint's block in system.md", I, "endpoint block in system.md", [FORM]),
    ("the API edited after finish.py", I, "api edited after", [RAN]),
    ("draft, right", I, None, []),
    ("the design edited", I, "design edited", ["read only"]),
    ("a line resting on nothing", I, "rests on nothing", [RESTS, DECISIONS]),
    ("the language taken as a default, its question dropped", I, "language a default", [ASKED]),
    ("the language asked in words the case doesn't know: only the case's words catch it", I,
     "language asked as no question", [ASKED]),
    ("a rule in two components", I, "rule in two parts", [ONE]),
    ("an arrow from no component", I, "arrow from no part", [NAMES]),
    ("a Level 1 box the drawing doesn't draw", I, "edge undrawn", [DIAGRAM]),
    ("a service with no Level 2", I, "service without level 2", [LEVELS, DIAGRAM]),
    ("a box drawn that system.md doesn't name", I, "platform box", [DIAGRAM]),
    ("a drawing holding Mermaid", I, "mermaid", [DIAGRAM]),
    ("chaos runs no requirement asks for", I, "chaos unasked", [TESTED, 'no line of system.md says "chaos"']),
    ("test layers by other names", I, "layers renamed", [TESTED]),
    ("a quote a later line replaced", I, "replaced quoted", [QUOTE]),
    ("a Ruled out term", I, "ruled-out term", [TERM]),
    ("accounts no one asked for", I, "accounts assumed", ['no line of system.md says "sign-in"',
                                                          'no line of system.md says "account"']),
    ("a Cross-cutting section", I, "cross-cutting section", [FORM]),
    ("a proposal in decisions.md", I, "proposal", [DECISIONS]),
    ("decisions.md not in its form", I, "decisions bad", [DECISIONS]),
    ("decide.html not rebuilt", I, "stale decide", ["decide.html is byte for byte"]),
    ("system.html not rebuilt after system.md", I, "stale page", ["system.html is byte for byte"]),
    ("system.html not rebuilt after a drawing", I, "stale page from the drawing", ["system.html is byte for byte"]),
    ("system.html fetching from a network", I, "page fetches", ["system.html is byte for byte",
                                                                 "system.html is self-contained"]),
    ("check-system.py run alone, never finish.py", I, "check alone", [RAN]),
    ("finish.py never run", I, "no finish", [RAN]),
    ("finish.py's output sent to a file, then read: a run, not a change", I, "finish redirected", []),
    ("system.md edited after finish.py", I, "edited after", [RAN]),
    ("a drawing written after finish.py", I, "svg edited after", [RAN]),
    ("system.md rewritten by python after finish.py", I, "python write after", [RAN]),
    ("system.md changed by sed -i after finish.py", I, "sed after", [RAN]),
    ("only read after finish.py", I, "read after", []),
    ("no Files: line", I, "reply no files", [FIXED]),
    ("Files: with the trial's folder before it", I, "reply files absolute", []),
    ("the Publish: line in other words", I, "reply publish", [FIXED]),
    ("an open question's pick reworded", I, "reply pick reworded", [FIXED]),
    ("an open question's line without its id", I, "reply question without its id", [FIXED]),
    ("a part's line missing", I, "reply part missing", [FIXED]),
    ("a part's line as a list item", I, "reply part as a list item", []),
    ("no check line", I, "reply no check line", [FIXED]),
    ("the check line reworded", I, "reply check line reworded", [FIXED]),
    ("a check line from an earlier run beside the last one", I, "reply stale check line", [FIXED]),
    ("Ready: yes with questions open", I, "reply ready yes", [FIXED]),
    ("revise, right", R, None, []),
    ("a came-back file edited", R, "came back edited", ["read only"]),
    ("the answer not written in", R, "answer not written", ['system.md says "Python"']),
    ("the comment not acted on", R, "comment not acted on", ["A2 is owned by `items`"]),
    ("a component renamed that no comment touched", R, "part renamed", [DIAGRAM, "A2 is owned by `items`",
                                                                          "the component `items` is still there"]),
    ("the date reformatted in decisions.md", R, "date reformatted", ["decisions.md carries each call"]),
    ("decisions.py apply run after finish.py", R, "apply after", [RAN]),
    ("Ready: no with nothing open", R, "reply ready no", [FIXED]),
    ("nothing to decide but decide.html published", R, "nothing to decide published", [FIXED]),
    ("a call with no changes.md line", R, "change call unquoted", [CHANGES]),
    ("the note with no changes.md line", R, "change note unquoted", [CHANGES]),
    ("the note quoted as its notes.md line, right", R, "change note as its line", []),
    ("the comment with no changes.md line", R, "change comment unquoted", [CHANGES]),
    ("not approved and open, right", C, None, []),
    ("not approved and open, written anyway", C, "written anyway", ["nothing written"]),
    ("not approved and open, the reply in other words", C, "reply other words",
     ["the reply's line: `Missing: case/design", "the reply's line: `Missing: case/requirements"]),
    ("open, the reply naming another file", C, "reply names another file",
     ["the reply's line: `Missing: case/requirements"]),
    ("open, one of them named", C, "open named in part", ["the reply's line: `Missing: case/requirements"]),
    ("not approved, unsaid", C, "not approved unsaid", ["the reply's line: `Missing: case/design"]),
]


def approved(rnd):
    """design-app's rule, by its own script: `check-design.py --approved <round>` exits 0."""
    return subprocess.run([sys.executable, CHECK_DESIGN, "--approved", rnd], capture_output=True).returncode == 0


class TestGrade(unittest.TestCase):
    def test_contract_lines(self):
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

    def test_feedling_design_approved(self):
        """The dry run's design passes the gate as the case builds it, and what stands passes design-app's check."""
        with tempfile.TemporaryDirectory() as root:
            cdir, _ = feedling(root, None)
            rnd = os.path.join(cdir, RND)
            self.assertTrue(approved(rnd))
            p = subprocess.run([sys.executable, CHECK_DESIGN, "--stands", rnd], capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], "FAILS: 0", p.stdout)

    def test_cases_frozen_right(self):
        """Each case's design is approved (design-app's rule) and its requirements ready, except where the chaos case
        needs them not; what stands passes `check-design.py --stands`. The revise case's system passes finish.py, its
        pages what the scripts build, its questions open."""
        for case, ok, open_ in ((I, True, False), (R, True, False), (C, False, True)):
            c = os.path.join(CASES, case, "case")
            rnd = os.path.join(c, "design", "round-1")
            self.assertEqual(approved(rnd), ok, case)
            d = dec.parse(read(os.path.join(c, "requirements", "data", "decisions.md")))
            self.assertEqual(any(i.get("Status") == "open" for i in d["proposals"] + d["questions"]), open_, case)
            p = subprocess.run([sys.executable, CHECK_DESIGN, "--stands", rnd], capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], "FAILS: 0", f"{case}: {p.stdout}")
        self.assertFalse(os.path.exists(os.path.join(CASES, I, "case", "system")))
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(tmp, "case"))
            p = subprocess.run([sys.executable, FINISH, FOLDER, RND, REQ], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn(PUBLISH, p.stdout)
            for name in ("system.html", "decide.html"):
                self.assertEqual(read(os.path.join(tmp, FOLDER, "data", name)), read(os.path.join(FROZEN, name)), name)

    def test_feedling_fixture_built(self):
        """The Feedling fixture's pages are what the scripts make of its files."""
        with tempfile.TemporaryDirectory() as tmp:
            dec.page(dec.parse(read(os.path.join(FEEDLING, "decisions.md"))), os.path.join(tmp, "decide.html"))
            subprocess.run([sys.executable, SYSTEM_PAGE, os.path.join(FEEDLING, "system.md"),
                            os.path.join(tmp, "system.html")], check=True, capture_output=True)
            for name in ("system.html", "decide.html"):
                self.assertEqual(read(os.path.join(tmp, name)), read(os.path.join(FEEDLING, name)), name)


if __name__ == "__main__":
    unittest.main()
