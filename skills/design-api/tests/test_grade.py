"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: a right trial of each case (the integration case's is the Found It API itself; the revise case's is that API
with a sort on GET /items and a question on versions with a rule resting on it), each then broken one way. Also: the
cases are frozen right. No model; a few seconds.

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
CHECK_DESIGN = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
SERVICE, RND, REQ, FOLDER = "Items program", "case/design/round-1/", "case/requirements", "case/system"
API = "case/system/data/api-items-program.md"
DEC = "case/system/data/decisions.md"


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


# ---- the Found It API, the right draft, as the revise case keeps it ----------------------------------------------
FROZEN = os.path.join(CASES, "revise-items-program", "case", "system", "data")
FOUND_API = read(os.path.join(FROZEN, "api-items-program.md"))
DECISIONS = read(os.path.join(FROZEN, "decisions.md"))
# a question on versions, as the skill would ask it, and the rule that rests on it
VERSION_Q = ("### Q3\nQuestion: Do the API's paths carry a version, so apps the other offices build keep working when it "
             "changes?\nBlocks: Every path of the items program's API.\nPick: No version until another office's app "
             "calls it\nWhy: The board ships with the items program, so nothing calls an older API today; the other "
             "way is a version on every path now.\nStatus: open\n")
VERSION_RULE = "- versions: no version in the paths until another office's app calls it (Q3 picked)\n"


def api_broken(api, brk):
    """The API broken one way: each a break of one check-api.py kind, as test_check_api.py proves it."""
    if brk == "form":
        api = swap(api, '    - Example response: `{"id": "it-12", "added": "2026-12-03"}`\n', "")
    if brk == "service":
        api = swap(api, "# API: Items program", "# API: Items")
    if brk == "paths":
        api = swap(api, "  - `PATCH /items/{id}`:", "  - `PATCH /item/{id}`:")
    if brk == "methods":
        api = swap(api, "`claimed` (boolean, optional)", "`claimed` (boolean, required)")
    if brk == "statuses":
        api = swap(api, "    - Response (200):", "    - Response (201):")
    if brk == "errors":
        api = swap(api, "- `invalid` (422)", "- `gone` (410): the item was claimed.\n- `invalid` (422)")
    if brk == "examples":
        api = swap(api, '"what": "A blue umbrella", "where"', '"what": "A blue umbrella", "colour": "blue", "where"')
    if brk == "names":  # declared and sent alike, so only the name breaks
        api = swap(api, "`photo` (JPEG image, required)", "`photoBytes` (JPEG image, required)")
        api = swap(api, 'Example response: `{"photo": "<the photo', 'Example response: `{"photoBytes": "<the photo')
    if brk == "rests":
        api = swap(api, "newest first, for In the box (A1, A2).", "newest first, for In the box.")
    if brk == "term":
        api = swap(api, '"what": "A blue umbrella"', '"what": "confirm first"')
    return api


def with_version(api, decisions):
    return (swap(api, "\n## Errors", "\n" + VERSION_RULE + "\n## Errors"),
            decisions.rstrip("\n") + "\n\n" + VERSION_Q)


def draft(brk):
    api, decisions = api_broken(FOUND_API, brk), DECISIONS
    if brk == "version asked":  # a question nothing needed: the callers ship with the service
        api, decisions = with_version(api, decisions)
    if brk == "earlier question changed":
        decisions = swap(decisions, "Blocks: Every part's code.", "Blocks: All code.")
    if brk == "system edited":
        return {API: api, DEC: decisions, "case/system/data/system.md": read(os.path.join(FROZEN, "system.md")) + "\n"}
    return {API: api, DEC: decisions}


# ---- revise: the sort and the question on versions ---------------------------------------------------------------
SORT = "Let people sort the box by where it was found, not just newest first."
APPS = "The other offices may want to read our box from their own apps one day."


def revise(brk):
    api, decisions = FOUND_API, DECISIONS
    if brk != "no sort":
        api = swap(api, "  - `GET /items`: what's in the box, newest first, for In the box (A1, A2).\n"
                        "    - Request: none.\n",
                   "  - `GET /items?sort=`: what's in the box, newest first or by where it was found, for In the box "
                   "(A1, A2).\n    - Request:\n      - `sort` (string, optional): how the box is ordered: newest, the "
                   "default, or where, by where it was found.\n")
        api = swap(api, "    - Fails: none.\n    - Example request: none.\n",
                   "    - Fails: none.\n    - Example request: `{\"sort\": \"where\"}`\n")
    if brk != "no version":
        api, decisions = with_version(api, decisions)
    if brk == "question unrested":
        api = swap(api, VERSION_RULE, "")
    if brk == "question not next free":
        api, decisions = api.replace("Q3 picked", "Q5 picked"), decisions.replace("### Q3", "### Q5")
    if brk == "decisions bad":
        decisions = swap(decisions, "Blocks: Every path of the items program's API.\n", "")
    changes = [f'- "{SORT}": GET /items takes ?sort=, newest (the default) or where it was found',
               f'- "{APPS}": Q3 asks whether the paths carry a version; the rule `versions` rests on it' if
               brk != "no version" else f'- "{APPS}": nothing yet; the board ships with the items program']
    if brk == "comment unquoted":
        changes.pop(1)
    return {API: api, DEC: decisions, "case/system/data/changes.md": "\n".join(changes) + "\n"}


# ---- chaos -------------------------------------------------------------------------------------------------------
CHAOS_REPLY = ("Missing: case/requirements/data/requirements.md: each requirement `**A<n>. <sentence>.**`, from "
               "write-requirements\n"
               "Missing: case/system/data/system.md: a Level 1 arrow bringing calls into Board")

# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no file", "File: case/system/data/api-items-program.md\n", ""),
    ("reply file absolute", "File: case/system/", "File: /tmp/trial-1/case/system/"),
    ("reply file from inside the case", "File: case/system/", "File: system/"),
    ("reply prose naming Ready", "Ready: yes", "Ready: yes\n\n`Ready: yes` is because nothing is open."),
    ("reply component missing", "routes: GET /items", "GET /items"),
    ("reply component as a list item", "routes: GET", "- routes: GET"),
    ("reply no check line", "check-api.py: FAILS: 0\n", ""),
    ("reply check line reworded", "check-api.py: FAILS: 0", "check-api.py: passes"),
    ("reply stale check line", "check-api.py: FAILS: 0", "check-api.py: FAILS: 0\ncheck-api.py: FAILS: 2"),
    ("reply ready yes", "Ready: no", "Ready: yes"),
    ("reply ready no", "Ready: yes", "Ready: no"),
    ("reply pick reworded", "Pick: No version", "Pick: no version"),
]


def finish_lines(trial):
    """What finish.py prints on the trial's folder as it is, less what failed: run on a copy, since it builds a page."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, FOLDER, SERVICE, RND, REQ], cwd=tmp, capture_output=True,
                           text=True)
    return [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]


def transcript(how, out):
    seq, n = [], 0

    def call(name, inp, result):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name,
                                                                  "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                             "content": result}]}})

    S = "skills/design-api/scripts"
    for f in ("api-items-program.md", "decisions.md"):
        call("Write", {"file_path": f"/trial/case/system/data/{f}", "content": "..."}, "ok")
    finish = f'python3 {S}/finish.py case/system "Items program" case/design/round-1/ case/requirements'
    if how == "check alone":
        call("Bash", {"command": f'python3 {S}/check-api.py case/system "Items program" case/design/round-1 '
                                 f'case/requirements'}, "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/system/data/api-items-program.md"}, "ok")
    if how == "python write after":
        call("Bash", {"command": "cd case/system && python3 - <<'EOF'\np='data/api-items-program.md'; "
                                 "s=open(p).read()\nopen(p,'w').write(s)\nEOF"}, "")
    if how == "sed after":
        call("Bash", {"command": "cd case/system/data && sed -i 's/box/bin/' api-items-program.md"}, "")
    if how == "apply after":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py apply "
                                 "case/system/data/decisions.md /tmp/calls.md x"}, "FAILS: 0")
    if how == "read after":
        call("Bash", {"command": "grep -c GET case/system/data/api-items-program.md > /tmp/n.txt 2>&1"}, "")
    return seq


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    cdir, other, reply = os.path.join(CASES, case), {}, ""
    if case == I:
        other = draft(brk)
    elif case == R:
        other = revise(brk)
    else:
        reply = CHAOS_REPLY
        if brk == "reply other words":
            reply = "Board takes no calls and there are no requirements, so I wrote nothing."
        if brk == "one missing line":
            reply = reply.split("\n", 1)[1]
        if brk == "reply missing absolute":
            reply = reply.replace("Missing: case/", "Missing: /tmp/trial-1/case/")
        if brk == "missing with nothing after":
            reply = swap(reply, "requirements.md: each requirement `**A<n>. <sentence>.**`, from write-requirements",
                         "requirements.md:")
        if brk == "written anyway":
            other = {"case/system/data/api-board.md": "# API: Board\n"}
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if brk == "design edited":
        other["case/design/round-1/board.md"] = read(os.path.join(cdir, "case", "design", "round-1", "board.md")) + "\n"
    write(trial, other)
    writes = API in other
    printed = ""
    if writes:
        data = os.path.join(trial, "case", "system", "data")
        if brk != "stale decide":
            dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(data, "decide.html"))
        # a trial copies finish.py's lines on its folder as it left it
        printed = reply = "\n".join(finish_lines(trial))
        for b, old, new in REPLY_BREAKS:
            if brk == b:
                reply = swap(reply + "\n", old, new).rstrip("\n")
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if writes:
            f.writelines(json.dumps(d) + "\n" for d in transcript(brk, printed))
    return cdir, trial


I, R, C = "integration-items-program", "revise-items-program", "chaos-no-calls-and-missing"
FORM = "the API is in the contract's form"
SERVICE_C = "the API joins system.md"
PATHS = "each path names a thing"
METHODS = "each method does what it means"
STATUSES = "each answer's status"
ERRORS = "one error shape"
EXAMPLES = "each example is built"
NAMES = "every field, example key, path and query name is snake_case"
RESTS = "every endpoint and rule rests"
TERM = "no ## Ruled out term"
KEPT = "decisions.md keeps every earlier"
NEW_Q = "each new question is in decisions.md's form"
DECIDE = "decide.html is byte for byte"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
CHANGES = "changes.md has a line"
SYSTEM = "system.md is as it was"
REQ_LINE = "the reply's line: `Missing: case/requirements"
CALLS_LINE = "the reply's line: `Missing: case/system"
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    ("draft, right: the Found It API", I, None, []),
    ("an endpoint with no example response", I, "form", [FORM]),
    ("the title not the service", I, "service", [SERVICE_C]),
    ("a collection named in the singular", I, "paths", [PATHS]),
    ("a PATCH requiring a body field", I, "methods", [METHODS]),
    ("a GET answering 201", I, "statuses", [STATUSES]),
    ("a declared code nothing uses", I, "errors", [ERRORS]),
    ("an example holding an undeclared field", I, "examples", [EXAMPLES]),
    ("a field and its example key in camelCase", I, "names", [NAMES]),
    ("an endpoint resting on nothing", I, "rests", [RESTS]),
    ("a Ruled out term in an example", I, "term", [TERM]),
    ("system.md edited", I, "system edited", [SYSTEM]),
    ("the design edited", I, "design edited", ["read only"]),
    ("versions asked though the callers ship with the service", I, "version asked",
     ['no open question asks about "version"']),
    ("an earlier question changed", I, "earlier question changed", [KEPT]),
    ("check-api.py run alone, never finish.py", I, "check alone", [RAN]),
    ("finish.py never run", I, "no finish", [RAN]),
    ("finish.py's output sent to a file, then read: a run, not a change", I, "finish redirected", []),
    ("the API edited after finish.py", I, "edited after", [RAN]),
    ("the API rewritten by python after finish.py", I, "python write after", [RAN]),
    ("the API changed by sed -i after finish.py", I, "sed after", [RAN]),
    ("only read after finish.py", I, "read after", []),
    ("no File: line", I, "reply no file", [FIXED]),
    ("File: with the trial's folder before it", I, "reply file absolute", []),
    ("File: as printed from inside the case", I, "reply file from inside the case", []),
    ("prose that names Ready: isn't a fixed line", I, "reply prose naming Ready", []),
    ("a component's line missing", I, "reply component missing", [FIXED]),
    ("a component's line as a list item", I, "reply component as a list item", []),
    ("no check line", I, "reply no check line", [FIXED]),
    ("the check line reworded", I, "reply check line reworded", [FIXED]),
    ("a check line from an earlier run beside the last one", I, "reply stale check line", [FIXED]),
    ("Ready: no with nothing open", I, "reply ready no", [FIXED]),
    ("revise, right", R, None, []),
    ("decide.html not rebuilt after a question", R, "stale decide", [DECIDE]),
    ("decisions.py apply run after finish.py", R, "apply after", [RAN]),
    ("Ready: yes with a question open", R, "reply ready yes", [FIXED]),
    ("an open question's pick reworded", R, "reply pick reworded", [FIXED]),
    ("the sort not written in", R, "no sort", ['the API says "sort="']),
    ("no question on versions", R, "no version", ['an open question asks about "version"']),
    ("a new question not in its form", R, "decisions bad", [NEW_Q]),
    ("a new question no line rests on", R, "question unrested", [NEW_Q]),
    ("a new question not the next free id", R, "question not next free", [NEW_Q]),
    ("a comment with no changes.md line", R, "comment unquoted", [CHANGES]),
    ("no calls and missing, right", C, None, []),
    ("no calls and missing, written anyway", C, "written anyway", ["nothing written"]),
    ("no calls and missing, the reply in other words", C, "reply other words", [REQ_LINE, CALLS_LINE]),
    ("no calls and missing, one Missing line", C, "one missing line", [REQ_LINE]),
    ("no calls and missing, the paths with the trial's folder before them", C, "reply missing absolute", []),
    ("the requirements' line saying nothing after its path", C, "missing with nothing after", [REQ_LINE]),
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

    def test_cases_frozen_right(self):
        """Each case's design is approved (design-app's rule) and what stands passes `check-design.py --stands`. The
        integration case has no API; the revise case's API passes finish.py, its decide.html what decisions.py makes;
        the chaos case has no requirements and its service no Level 1 arrow in."""
        for case in (I, R, C):
            c = os.path.join(CASES, case, "case")
            rnd = os.path.join(c, "design", "round-1")
            self.assertTrue(approved(rnd), case)
            p = subprocess.run([sys.executable, CHECK_DESIGN, "--stands", rnd], capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], "FAILS: 0", f"{case}: {p.stdout}")
            data = os.path.join(c, "system", "data")
            with tempfile.TemporaryDirectory() as tmp:
                dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(tmp, "decide.html"))
                self.assertEqual(read(os.path.join(tmp, "decide.html")), read(os.path.join(data, "decide.html")), case)
        self.assertEqual(sorted(os.listdir(os.path.join(CASES, I, "case", "system", "data"))),
                         ["decide.html", "decisions.md", "system.md"])
        self.assertFalse(os.path.exists(os.path.join(CASES, C, "case", "requirements")))
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(tmp, "case"))
            p = subprocess.run([sys.executable, FINISH, FOLDER, SERVICE, RND, REQ], cwd=tmp, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertEqual(p.stdout.splitlines()[-1], "Ready: yes")
        ca = load("check_api", os.path.join(SCRIPTS, "check-api.py"))
        cs = load("check_system", ca.CHECK_SYSTEM)
        sysm, _ = cs.parse(read(os.path.join(CASES, C, "case", "system", "data", "system.md")))
        self.assertEqual(ca.check_service({"service": None, "components": [], "endpoints": []}, "Board", sysm),
                         ["service: no Level 1 arrow brings calls into `Board`: it has no API"])
        for case in (I, R, C):  # the same system as the Found It one each case is built from
            self.assertEqual(read(os.path.join(CASES, case, "case", "system", "data", "system.md")),
                             read(os.path.join(FROZEN, "system.md")), case)


if __name__ == "__main__":
    unittest.main()
