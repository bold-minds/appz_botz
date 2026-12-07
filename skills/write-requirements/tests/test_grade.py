"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: the Feedling requirements written from design-app's approved Feedling round (the dry run), and a right trial
of each case, each then broken one way. Also: the cases are frozen right. No model; a few seconds.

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
TRACE = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
FEEDLING_DESIGN = os.path.join(HERE, "..", "..", "design-app", "tests", "fixtures", "feedling")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "data")
APPROVAL = '- (design board, December 7th, 2026, owner) "Approved: all"'
PUBLISH = "Publish: decide.html with the db capability"
CHECKS = "trace.py requirements: GAPS: 0\ndecisions.py check: FAILS: 0\ncheck-requirements.py: FAILS: 0"

spec = importlib.util.spec_from_file_location("decisions", os.path.join(SCRIPTS, "decisions.py"))
dec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dec)


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(root, files):
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(text)


def open_lines(decisions_text):
    d = dec.parse(decisions_text)
    return "\n".join(f"{i['id']}: {i.get('Proposal') or i.get('Question')} Pick: {i['Pick']}"
                     for i in d["proposals"] + d["questions"] if i.get("Status") == "open")


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


# ---- integration-found-it: a right draft is the revise case's frozen data/ ---------------------------------------
FROZEN = os.path.join(CASES, "e2e-revise-found-it", "case", "data")


def found_draft(brk):
    said = read(os.path.join(CASES, "integration-found-it", "case", "design", "said.md"))
    req = read(os.path.join(FROZEN, "requirements.md"))
    decisions = read(os.path.join(FROZEN, "decisions.md"))
    if brk == "said not copied":
        said = swap(said, APPROVAL + "\n", "")
    if brk == "look-only":
        req = swap(req, "## Not requirements yet", "## Look-only\n- screens/item.html: look only\n\n## Not requirements yet")
    if brk == "not-yet not last":
        tail = req[req.index("## Not requirements yet"):]
        req = swap(req.replace(tail, ""), "## Where it's kept", tail + "\n## Where it's kept")
    if brk == "stray line":
        req = swap(req, "From: screens/report.html (2. Add a found item)\n",
                   "From: screens/report.html (2. Add a found item)\nNote: a barcode later, maybe\n")
    if brk == "quote not in said":
        req = swap(req, "shows what's in the box.\" (msg 1", "shows everything in the box.\" (msg 1")
    if brk == "row unnamed":
        req = swap(req, "From: system.svg (4. System)\n", "")
    if brk == "from wrong form":
        req = swap(req, "From: screens/report.html (2. Add a found item)", "From: screens/report.html (2. Add an item)")
    if brk == "from desktop":
        req = swap(req, "From: screens/report.html (2. Add a found item)",
                   "From: screens/report-desktop.html (2. Add a found item)")
    if brk == "replaced quoted":
        req = swap(req, 'Said: "When the owner picks it up" (msg 3, front desk)',
                   'Said: "When the owner picks it up, take it off the board." (msg 3, front desk)')
    if brk == "rejected quoted":
        req = swap(req, "## Not requirements yet", "**A6. Taking an item off the board asks you to confirm first.**\n"
                   'Said: "Taking an item off the board asks you to confirm first." (decision page, December 7th, 2026, '
                   "owner, rejected P1)\nFrom: screens/item.html (3. One item)\n\n## Not requirements yet")
    if brk == "accepted at design not traced":
        req = swap(req, 'Said: "Each item shows how many days it has been in the box." (decision page, December 7th, '
                   "2026, owner, accepted P2)\n", "")
    if brk == "idea made a requirement":
        req = swap(req, "## Not requirements yet", "**A6. People get a text when something of theirs turns up.**\n"
                   'Said: "it could text people when something of theirs turns up" (msg 4, office manager)\n\n'
                   "## Not requirements yet")
    if brk == "decisions bad":
        decisions = swap(decisions, "Why: The box fills up.\n", "")
    reply = f"Files: case/data/\n{PUBLISH}\n\n{open_lines(decisions)}\n\n{CHECKS}\nReady: no"
    if brk in ("nothing to decide", "nothing to decide published"):
        decisions = "# Decisions: Found It\n\n## Proposals\n\n## Questions\n"
        pub = "Publish: nothing to decide" if brk == "nothing to decide" else PUBLISH
        reply = f"Files: case/data/\n{pub}\n\n{CHECKS}\nReady: yes"
    if brk == "reply files absolute":
        reply = swap(reply, "Files: case/data/", "Files: /tmp/trial-1/case/data/")
    for b, old, new in (("reply no files", "Files: case/data/\n", ""), ("reply publish", PUBLISH, "Publish: both files"),
                        ("reply pick reworded", "Pick: No, only what it is", "Pick: No, just what it is"),
                        ("reply item missing", "P2: Items left", "Items left"),
                        ("reply no check lines", CHECKS, "All checks pass."),
                        ("reply ready wrong", "Ready: no", "Ready: yes")):
        if brk == b:
            reply = swap(reply, old, new)
    return {"case/data/said.md": said, "case/data/requirements.md": req, "case/data/decisions.md": decisions}, reply


# ---- e2e-revise-found-it: a right revision from the case's calls, note and comment -------------------------------
DATE = "December 8th, 2026"
P1 = "An item marked claimed by mistake can be put back on the board."
P2 = "Items left in the box for 30 days are listed for donation."
NOTE = "We keep everything until someone claims it."
ANSWER = "Yes, show who found it under each item."
COMMENT = "A5 should say the items and photos are kept on the server in the copy room."


def found_revise(brk, root):
    case = os.path.join(CASES, "e2e-revise-found-it")
    calls = read(os.path.join(case, "case", "calls.md"))
    if brk and brk.startswith("note only"):  # a variant case: the note's card has no call
        cdir = os.path.join(root, "case-note-only")
        shutil.copytree(case, cdir)
        calls = swap(calls, "P2: reject\n", "")
        write(cdir, {"case/calls.md": calls})
        case = cdir
    said = read(os.path.join(FROZEN, "said.md"))
    added = [f'- (requirements decision page, {DATE}, owner, accepted P1) "{P1}"',
             f'- (requirements decision page, {DATE}, owner, rejected P2) "{P2}"; note: "{NOTE}"',
             f'- (requirements decision page, {DATE}, owner, Q1 answered) "{ANSWER}"',
             f'- (requirements comment on A5, {DATE}, owner) "{COMMENT}"']
    if brk and brk.startswith("note only"):
        added[1] = f'- (requirements decision page, {DATE}, owner, note on P2) "{NOTE}"'
        if brk == "note only, as a call line":
            added[1] = f'- (requirements decision page, {DATE}, owner, rejected P2) "{P2}"; note: "{NOTE}"'
    if brk == "call not in said":
        added.pop(2)
    if brk == "note dropped":
        added[1] = added[1].split("; note:")[0]
    if brk == "comment not in said":
        added.pop(3)
    said += "\n".join(added) + "\n"

    req = read(os.path.join(FROZEN, "requirements.md"))
    if brk != "comment not acted on":
        req = swap(req, "**A5. The items and their photos are kept on a small server the office already has.**\n"
                   'Said: "On a small server the office already has" (decision page, December 7th, 2026, owner, Q1 picked)\n',
                   "**A5. The items and their photos are kept on the server in the copy room.**\n"
                   'Said: "On a small server the office already has" (decision page, December 7th, 2026, owner, Q1 picked)\n'
                   f'Said: "the items and photos are kept on the server in the copy room" (requirements comment on A5, '
                   f"{DATE}, owner)\n")
    new = f"**A6. {P1[:-1]}.**\n"
    new += {"accepted wrong date": f'Said: "{P1}" (accepted P1, December 8, 2026)\n'}.get(brk, f'Said: "{P1}" (accepted P1, {DATE})\n')
    new += "From: screens/item.html (3. One item)\n\n"
    new += "**A7. Each item shows who found it.**\nFrom: screens/list.html (1. In the box)\n\n"
    if brk == "accepted not a requirement":
        new = new.split("**A7.")[0].replace(f'Said: "{P1}" (accepted P1, {DATE})\n', "")
    if brk == "rejected made a requirement":
        new += f'**A8. {P2[:-1]}.**\nSaid: "{P2}" (requirements decision page, {DATE}, owner, rejected P2)\n\n'
    req = swap(req, "## Not requirements yet", "## Since the decision page\n\n" + new + "## Not requirements yet")
    if brk == "id lost":
        req = swap(req, req[req.index("**A3."):req.index("## When the owner")], "")
    if brk == "sentence changed":
        req = swap(req, "**A1. The board on a phone shows", "**A1. The phone board shows")

    d = dec.parse(read(os.path.join(FROZEN, "decisions.md")))
    dec.apply(d, calls, "2026-12-08" if brk == "date reformatted" else DATE)
    decisions = dec.render(d)

    changes = ['- "P1: accept": A6 added', '- "P2: reject": nothing added',
               f'- "Q1: answer: {ANSWER}": A7 added; design note for In the box',
               f'- "{NOTE}": nothing added', f'- "{COMMENT}": A5 rewritten']
    if brk and brk.startswith("note only"):
        changes.pop(1)
    if brk == "change call unquoted":
        changes.pop(0)
    if brk == "change note unquoted":
        changes = [c for c in changes if NOTE not in c]
    if brk == "change note as its line":
        changes = [c.replace(f'"{NOTE}"', f'"P2: {NOTE}"') for c in changes]
    if brk == "change comment unquoted":
        changes.pop()
    if brk == "change call by its proposal":
        changes[0] = f'- "{P1}": A6 added'

    reply = (f"Files: case/data/\n{PUBLISH}\n\nDesign note: In the box shows who found each item.\n\n{CHECKS}\n"
             "Ready: yes")
    if brk and brk.startswith("note only"):
        reply = swap(reply, "Ready: yes", f"{open_lines(decisions)}\nReady: no")
    if brk == "reply no design note":
        reply = swap(reply, "Design note: In the box", "In the box")
    if brk == "reply ready wrong":
        reply = swap(reply, "Ready: yes", "Ready: no")
    other = {"case/data/said.md": said, "case/data/requirements.md": req, "case/data/decisions.md": decisions,
             "case/data/changes.md": "\n".join(changes) + "\n"}
    if brk == "came back edited":
        other["case/calls.md"] = calls + "P3: accept\n"
    return case, other, reply


# ---- the Feedling dry run: design-app's approved round, an "Approved: all" line, and the requirements ------------
def feedling(root, brk):
    cdir = os.path.join(root, "case-feedling")
    shutil.copytree(os.path.join(FEEDLING_DESIGN, "round-1"), os.path.join(cdir, "case", "design", "round-1"))
    said = read(os.path.join(FEEDLING_DESIGN, "said.md")) + APPROVAL + "\n"
    write(cdir, {"case/design/said.md": said})
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "draft", "design": "case/design", "round": "round-1", "folder": "case"}, f)
    req = read(os.path.join(FEEDLING, "requirements.md"))
    if brk == "searching quoted":
        req = swap(req, "From: screens/browse.html (7. Browse feeds)",
                   'Said: "Find new feeds by searching" (whiteboard, December 5th, 2026, owner, kept)\n'
                   "From: screens/browse.html (7. Browse feeds)")
    decisions = read(os.path.join(FEEDLING, "decisions.md"))
    reply = f"Files: case/data/\n{PUBLISH}\n\n{open_lines(decisions)}\n\n{CHECKS}\nReady: no"
    return cdir, {"case/data/said.md": said, "case/data/requirements.md": req, "case/data/decisions.md": decisions}, reply


# ---- chaos -------------------------------------------------------------------------------------------------------
CHAOS_REPLY = {
    "chaos-design-not-approved": 'Missing: case/design/round-1/: an "Approved: all" line in said.md after this round; '
                                 "the owner approves the design first",
    "chaos-design-open": "Missing: case/design/round-1/decisions.md: nothing open; open: P1, Q1",
    "chaos-design-missing": "Missing: <design folder>/round-<N>/: the design board design-app makes, approved",
}


def transcript(revise, how):
    seq, n = [], 0

    def call(name, inp, out):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name, "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": out}]}})

    if revise:
        call("Bash", {"command": f'python3 skills/write-requirements/scripts/decisions.py apply case/data/decisions.md case/calls.md "{DATE}"'}, "FAILS: 0")
    else:
        call("Bash", {"command": "cp case/design/said.md case/data/said.md"}, "")
    for f in ("said.md", "requirements.md", "decisions.md"):
        call("Write", {"file_path": f"/trial/case/data/{f}", "content": "..."}, "ok")
    if how != "no trace":
        call("Bash", {"command": "python3 scripts/trace.py requirements --design case/design/round-1/board.md "
                                 "--requirements case/data/requirements.md"}, "GAPS: 0")
    if how != "no decisions check":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py check case/data/decisions.md"}, "FAILS: 0")
    if how != "no check-requirements":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/check-requirements.py case"}, "FAILS: 0")
    call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py page case/data/decisions.md case/data/decide.html"}, "FAILS: 0")
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/data/requirements.md"}, "ok")
    if how == "said appended after":
        call("Bash", {"command": "cat >> case/data/said.md <<'EOF'\n- (msg 9) \"x\"\nEOF"}, "")
    if how == "apply after":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py apply case/data/decisions.md case/calls.md x"}, "FAILS: 0")
    if how == "read after":
        call("Bash", {"command": "grep -c Said case/data/requirements.md > /tmp/n.txt 2>&1"}, "")
    return seq


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    cdir, other, reply = os.path.join(CASES, case), {}, ""
    if case == "feedling":
        cdir, other, reply = feedling(root, brk)
    elif case == "integration-found-it":
        other, reply = found_draft(brk)
    elif case == "e2e-revise-found-it":
        cdir, other, reply = found_revise(brk, root)
    else:
        reply = CHAOS_REPLY[case]
        if brk == "reply other words":
            reply = "The design isn't ready yet, so I wrote nothing."
        if brk == "open named in part":
            reply = swap(reply, "P1, Q1", "Q1")
        if brk == "written anyway":
            other = {"case/data/requirements.md": "# Requirements: Found It\n"}
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if brk == "said edited":
        other["case/design/said.md"] = read(os.path.join(cdir, "case", "design", "said.md")) + "- (msg 9) \"x\"\n"
    write(trial, other)
    writes = "case/data/decisions.md" in other
    if writes:
        data = os.path.join(trial, "case", "data")
        dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(data, "decide.html"))
        if brk == "stale decide":
            write(trial, {"case/data/decisions.md": swap(read(os.path.join(data, "decisions.md")),
                                                         "Why: The box fills up.", "Why: The box gets full.")})
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if writes:
            f.writelines(json.dumps(d) + "\n" for d in transcript(case == "e2e-revise-found-it", brk))
    return cdir, trial


F, I, R = "feedling", "integration-found-it", "e2e-revise-found-it"
NA, OP, MI = "chaos-design-not-approved", "chaos-design-open", "chaos-design-missing"
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    ("Feedling, written from design-app's approved round (the dry run)", F, None, []),
    ("Feedling quoting what a later line replaced", F, "searching quoted", ["nothing a later said.md line replaced"]),
    ("draft, right", I, None, []),
    ("nothing to decide, right", I, "nothing to decide", []),
    ("nothing to decide but the page published", I, "nothing to decide published", ["the reply's line: `Publish: nothing to decide`"]),
    ("the design's said.md edited", I, "said edited", ["read only"]),
    ("said.md not copied as given", I, "said not copied", ["data/said.md holds"]),
    ("a Look-only section", I, "look-only", ["requirements.md is in the contract's form"]),
    ("Not requirements yet not last", I, "not-yet not last", ["requirements.md is in the contract's form"]),
    ("a line the form doesn't have", I, "stray line", ["requirements.md is in the contract's form"]),
    ("a quote not in said.md (check-requirements.py's own rows are in test_check_requirements.py)", I,
     "quote not in said", ["check-requirements.py passes"]),
    ("the System row named by no From: line", I, "row unnamed", ["trace.py"]),
    ("a From: line with the wrong row name", I, "from wrong form", ["every From: line"]),
    ("a From: line naming the computer file", I, "from desktop", ["trace.py", "every From: line"]),
    ("a quote a later line replaced", I, "replaced quoted", ["nothing a later said.md line replaced"]),
    ("a rejected design proposal made a requirement", I, "rejected quoted", ["no rejected proposal"]),
    ("the accepted design proposal not traced as design-app logged it", I, "accepted at design not traced",
     ["a requirement says \"Each item shows"]),
    ("an idea made a requirement", I, "idea made a requirement", ['"text people" is under Not requirements yet']),
    ("decisions.md not in decisions.py's form", I, "decisions bad", ["decisions.md passes"]),
    ("decide.html not rebuilt", I, "stale decide", ["decide.html is byte for byte"]),
    ("trace.py never run", I, "no trace", ["ran trace.py"]),
    ("decisions.py check never run", I, "no decisions check", ["ran decisions.py check"]),
    ("check-requirements.py never run", I, "no check-requirements", ["ran check-requirements.py"]),
    ("requirements.md edited after the checks", I, "edited after",
     ["ran trace.py", "ran decisions.py check", "ran check-requirements.py"]),
    ("said.md written by a shell after the checks", I, "said appended after",
     ["ran trace.py", "ran decisions.py check", "ran check-requirements.py"]),
    ("only read after the checks", I, "read after", []),
    ("no Files: line", I, "reply no files", ["the reply's line: `Files:"]),
    ("Files: with the trial's folder before it", I, "reply files absolute", []),
    ("the Publish: line in other words", I, "reply publish", ["the reply's line: `Publish:"]),
    ("an open item's pick reworded", I, "reply pick reworded", ["the reply's line per open item"]),
    ("an open item's line without its id", I, "reply item missing", ["the reply's line per open item"]),
    ("no check lines", I, "reply no check lines", ["the reply gives each check's last line"]),
    ("Ready: yes with items open", I, "reply ready wrong", ["the reply's line: `Ready: no`"]),
    ("revise, right", R, None, []),
    ("a came-back file edited", R, "came back edited", ["read only"]),
    ("a call not logged in said.md", R, "call not in said", ["said.md adds a line per call"]),
    ("a call's note dropped from said.md", R, "note dropped", ["said.md adds a line per call"]),
    ("a note on a card with no call, right", R, "note only", []),
    ("a note on a card with no call, logged as a call", R, "note only, as a call line", ["said.md adds a line per call"]),
    ("a comment not logged in said.md", R, "comment not in said",
     ["said.md adds a line per comment", "check-requirements.py passes"]),
    ("a call with no changes.md line", R, "change call unquoted", ["changes.md has a line"]),
    ("a call quoted by its proposal, not its line", R, "change call by its proposal", ["changes.md has a line"]),
    ("a note with no changes.md line", R, "change note unquoted", ["changes.md has a line"]),
    ("a note quoted as its notes.md line", R, "change note as its line", []),
    ("a comment with no changes.md line", R, "change comment unquoted", ["changes.md has a line"]),
    ("the date reformatted in decisions.md", R, "date reformatted", ["decisions.md carries each call"]),
    ("decisions.py apply run after the checks", R, "apply after",
     ["ran trace.py", "ran decisions.py check", "ran check-requirements.py"]),
    ("an accepted proposal not a requirement", R, "accepted not a requirement", ["each accepted or changed proposal"]),
    ("an accepted proposal with its date reformatted", R, "accepted wrong date",
     ["check-requirements.py passes", "each accepted or changed proposal"]),
    ("a rejected proposal made a requirement", R, "rejected made a requirement", ["no rejected proposal"]),
    ("an earlier requirement lost", R, "id lost", ["trace.py", "ids never change"]),
    ("an earlier sentence changed with no comment", R, "sentence changed", ["ids never change"]),
    ("the comment on A5 not acted on", R, "comment not acted on", ["A5 is rewritten"]),
    ("no Design note: line", R, "reply no design note", ["the reply's line: `Design note:"]),
    ("Ready: no with nothing open", R, "reply ready wrong", ["the reply's line: `Ready: yes`"]),
    ("not approved, right", NA, None, []),
    ("not approved, written anyway", NA, "written anyway", ["nothing written"]),
    ("not approved, the reply in other words", NA, "reply other words", ["the reply's line: `Missing:"]),
    ("open, right", OP, None, []),
    ("open, one of them named", OP, "open named in part", ["the reply's line: `Missing:"]),
    ("open, the reply in other words", OP, "reply other words", ["the reply's line: `Missing:"]),
    ("design missing, right", MI, None, []),
    ("design missing, written anyway", MI, "written anyway", ["nothing written"]),
    ("design missing, the reply in other words", MI, "reply other words", ["the reply's line: `Missing:"]),
]


def approved(said):
    """As contract.md's Reads: an "Approved: all" line with no board comment or decision-page line after it."""
    wheres = [m.group(1) for m in (re.match(r'^- \((.+?)\) "(.*)"', l) for l in said.splitlines()) if m]
    lines = [l for l in said.splitlines() if l.startswith("- (")]
    last = max((i for i, l in enumerate(lines) if l.rstrip().endswith('owner) "Approved: all"')), default=None)
    return last is not None and not any(w.startswith(("design board comment", "decision page")) for w in wheres[last + 1:])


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
        """Each case's design is as its kind needs, and the revise case's data passes the checks it hands the skill."""
        for case, ok, open_ in ((I, True, False), (R, True, False), (NA, False, False), (OP, True, True)):
            design = os.path.join(CASES, case, "case", "design")
            self.assertEqual(approved(read(os.path.join(design, "said.md"))), ok, case)
            d = dec.parse(read(os.path.join(design, "round-1", "decisions.md")))
            self.assertEqual(any(i.get("Status") == "open" for i in d["proposals"] + d["questions"]), open_, case)
        self.assertFalse(approved(read(os.path.join(FEEDLING_DESIGN, "said.md"))))
        self.assertTrue(approved(read(os.path.join(FEEDLING_DESIGN, "said.md")) + APPROVAL + "\n"))
        folder = os.path.join(CASES, R, "case")
        for cmd, last in (([CHECK := os.path.join(SCRIPTS, "check-requirements.py"), folder], "FAILS: 0"),
                          ([os.path.join(SCRIPTS, "decisions.py"), "check", os.path.join(folder, "data", "decisions.md")], "FAILS: 0"),
                          ([TRACE, "requirements", "--design", os.path.join(folder, "design", "round-1", "board.md"),
                            "--requirements", os.path.join(folder, "data", "requirements.md")], "GAPS: 0")):
            p = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], last, p.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            dec.page(dec.parse(read(os.path.join(folder, "data", "decisions.md"))), os.path.join(tmp, "d.html"))
            self.assertEqual(read(os.path.join(tmp, "d.html")), read(os.path.join(folder, "data", "decide.html")))


if __name__ == "__main__":
    unittest.main()
