"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: the Feedling plan cut against design-system's Feedling tech design, from write-stories' Feedling design and
requirements (the dry run), and a right trial of each case, each then broken one way. Also: the cases are frozen
right. No model; under a minute.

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
TRACE = os.path.join(SKILLS, "..", "scripts", "trace.py")
FINISH = os.path.join(SCRIPTS, "finish.py")
PLAN_PAGE = os.path.join(SCRIPTS, "plan_page.py")
CHECK_DESIGN = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
SYSTEM_FINISH = os.path.join(SKILLS, "design-system", "scripts", "finish.py")
# the Feedling dry run: write-stories' Feedling design and requirements, and design-system's Feedling tech design
FEEDLING_CASE = os.path.join(SKILLS, "write-stories", "tests", "fixtures", "feedling", "case")
FEEDLING_SYSTEM = os.path.join(SKILLS, "design-system", "tests", "fixtures", "feedling", "data")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "data")
# the Feedling plan as written by hand before this contract (December 7th, 2026): the grader must flag it
FEEDLING_BEFORE = os.path.join(HERE, "fixtures", "feedling", "before-new-form", "milestones.md")
# the Feedling plan the owner approved on December 7th, 2026, before the tech design: its parts are no components
FEEDLING_APPROVED = os.path.join(HERE, "fixtures", "feedling", "approved-2026-12-07", "milestones.md")
RND, REQ, SYS, FOLDER = "case/design/round-1", "case/requirements", "case/system", "case/plan"
PUBLISH, NOTHING = "Publish: plan.html; decide.html with the db capability", "Publish: plan.html; nothing to decide"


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


# ---- integration-found-it: a right draft is the revise case's frozen plan, its question still open ----------------
FROZEN = os.path.join(CASES, "revise-found-it", "case", "plan", "data")
M2_FLOWS = ("- `claim-an-item`: Open an item from In the box and tap Mark claimed when its owner picks it up.\n")
FRAME =("Frame:\n- get the board: open its web address, shared in the office's thread, on a phone (A1)\n"
         "- update: a new version of the board and the server takes over the next time the board is opened; "
         "the items stay (A5)\n")


def found_plan(ms, brk):
    """The plan broken one way."""
    if brk in ("release to test", "release to test citing an id"):
        ids = " (A1)" if brk == "release to test citing an id" else ""
        ms = swap(ms, "the items stay (A5)\n", "the items stay (A5)\n- release to test: each milestone goes first to a "
                  f"test copy of the board{ids}\n")
    if brk == "frame line serving no id":
        ms = swap(ms, "the items stay (A5)\n", "the items stay\n")
    if brk == "frame line serving an id placed nowhere":
        ms = swap(ms, "the items stay (A5)\n", "the items stay (A5, A9)\n")
    if brk == "cross-cutting left in":  # the section the owner removed, December 7th, 2026: its rows only repeated
        ms = swap(ms, "## Not in any milestone yet\n", "## Cross-cutting\n| Concern | Owner | Serves | How or why |\n"
                  "|---|---|---|---|\n| update | Milestone 1 | A5 | The items and photos stay on the office server across "
                  "updates. |\n\n## Not in any milestone yet\n")
    if brk == "frame in milestone 2":
        ms = swap(ms, FRAME, "")
        ms = swap(ms, "- changes (b) `routes` -> `items`: Claim(id)\n", "- changes (b) `routes` -> `items`: Claim(id)\n"
                  + FRAME)
    if brk == "whole app left in":  # the whole app is the tech design's (owner, December 8th, 2026)
        ms = swap(ms, "## Milestone 1:", "## The whole app\nParts:\n- `Board`: the web page on phones\n\n## Milestone 1:")
    if brk == "arrow not the tech design's":
        ms = swap(ms, "- changes (b) `routes` -> `items`:", "- changes (c) `routes` -> `items`:")
    if brk == "component never added":
        ms = swap(ms, "- adds `items client` in `Board`: asks for the list and sends each new item with its photo\n", "")
    if brk == "component waiting, right":
        ms = swap(ms, "- adds `items client` in `Board`: asks for the list and sends each new item with its photo\n", "")
        ms = swap(ms, "- changes `items client` in `Board`: sends a claim\n", "")
        ms = swap(ms, "## Not in any milestone yet\n", "## Not in any milestone yet\n- `items client` in `Board`: "
                  "nothing asks for it yet\n")
    if brk == "requirement before its component":
        ms = swap(ms, "- adds `items` in `Items program`: keeps the items and their photos\n", "")
        ms = swap(ms, "- changes `items` in `Items program`: keeps which items are claimed",
                  "- adds `items` in `Items program`: keeps the items, their photos and which are claimed")
    if brk == "id placed twice":
        ms = swap(ms, "Requirements: A2, A4", "Requirements: A2, A4, A1")
    if brk == "row unreached":
        ms = swap(ms, "Requirements: A2, A4", "Requirements: A2")
        ms = swap(ms, "## Not in any milestone yet\n", '## Not in any milestone yet\n- A4: Said: "When the owner picks '
                  'it up" (msg 3, front desk)\n')
    if brk in ("not yet misquoted", "not yet right"):  # A5 left out: what served it serves A1 instead
        ms = swap(ms, "the items stay (A5)", "the items stay (A1)")
    if brk == "not yet misquoted":
        ms = swap(ms, "Requirements: A1, A3, A5", "Requirements: A1, A3")
        ms = swap(ms, "## Not in any milestone yet\n", '## Not in any milestone yet\n- A5: Said: "On a server '
                  'somewhere" (decision page, December 7th, 2026, owner, Q1 picked)\n')
    if brk == "not yet right":
        ms = swap(ms, "Requirements: A1, A3, A5", "Requirements: A1, A3")
        ms = swap(ms, "## Not in any milestone yet\n", '## Not in any milestone yet\n- A5: Said: "On a small server '
                  'the office already has" (decision page, December 7th, 2026, owner, Q1 picked)\n')
    if brk == "not yet none":
        ms = swap(ms, "## Not in any milestone yet\n", "## Not in any milestone yet\n- none\n")
    if brk == "replaced quoted":
        ms = swap(ms, "## Defaults taken\n", '## Defaults taken\n- Claiming comes second: "take it off the board" (msg 3, '
                  'front desk) needs an item on the board first.\n')
    if brk == "ruled-out quoted":
        ms = swap(ms, "## Defaults taken\n", '## Defaults taken\n- Mark claimed works in one tap: "Taking an item off the '
                  'board asks you to confirm first." was rejected.\n')
    if brk == "ruled-out term":
        ms = swap(ms, "when its owner picks it up.\n", "when its owner picks it up, with no need to confirm first.\n")
    if brk == "milestone numbered wrong":
        ms = swap(ms, "## Milestone 2: Mark items claimed", "## Milestone 3: Mark items claimed")
    if brk == "flow name twice":
        ms = swap(ms, "- `days-in-the-box`:", "- `add-and-see`:")
    if brk == "part not the tech design's":
        ms = swap(ms, "- changes `items` in `Items program`: keeps which items are claimed",
                  "- changes `items` in `Items program`: keeps which items are claimed\n- adds `photo store` in "
                  "`Items program`: keeps the photos")
    if brk == "heading the form lacks":
        ms = swap(ms, "## Not in any milestone yet", "### Notes\nSmall app.\n\n## Not in any milestone yet")
    if brk == "default with no reason":
        ms = swap(ms, "## Defaults taken\n", "## Defaults taken\n- Nobody gave an order.\n")
    if brk == "milestone with no flows":
        ms = swap(ms, "Flows:\n" + M2_FLOWS + "- `days-in-the-box`: In the box shows how many days each item has "
                  "waited.\n", "")
    return ms


def found_draft(brk):
    ms = found_plan(read(os.path.join(FROZEN, "milestones.md")), brk)
    decisions = read(os.path.join(FROZEN, "decisions.md"))
    if brk == "proposal":
        decisions = swap(decisions, "## Proposals\n", "## Proposals\n\n### P1\nProposal: Items can be printed as a "
                         "list.\nWhy: For the noticeboard.\nPick: accept\nStatus: open\n")
    if brk == "decisions bad":
        decisions = swap(decisions, "Why: Everyone in the office reads the thread.\n", "")
    if brk in ("nothing to decide", "nothing to decide published"):
        decisions = "# Decisions: Found It\n\n## Proposals\n\n## Questions\n"
    return {"case/plan/data/milestones.md": ms, "case/plan/data/decisions.md": decisions}


# ---- revise-found-it: a right revision from the case's call, note and comment -------------------------------------
DATE = "December 8th, 2026"


def found_revise(brk):
    ms = read(os.path.join(FROZEN, "milestones.md"))
    if brk != "answer not written":
        ms = swap(ms, "- get the board: open its web address, shared in the office's thread, on a phone (A1)",
                  "- get the board: scan the QR code taped to the box with a phone (A1)")
    if brk != "comment not acted on":
        ms = swap(ms, "Requirements: A1, A3, A5", "Requirements: A1, A2, A3, A5")
        ms = swap(ms, "Requirements: A2, A4", "Requirements: A4")
        ms = swap(ms, "- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.\n",
                  "- `add-and-see`: Add a found item with its photo, and see it at the top of In the box.\n"
                  "- `days-in-the-box`: In the box shows how many days each item has waited.\n")
        ms = swap(ms, "- `days-in-the-box`: In the box shows how many days each item has waited.\nParts:",
                  "Parts:")
        ms = swap(ms, "- Days in the box comes with claiming: nobody placed it; In the box works without it, so the "
                  "first milestone stays small.\n", "")
    d = dec.parse(read(os.path.join(FROZEN, "decisions.md")))
    dec.apply(d, read(os.path.join(CASES, "revise-found-it", "case", "plan", "calls.md")),
              "2026-12-08" if brk == "date reformatted" else DATE)
    if brk == "untouched milestone renamed":
        ms = swap(ms, "## Milestone 2: Mark items claimed", "## Milestone 2: Claim items")
    if brk == "untouched flow renamed":
        ms = swap(ms, "- `claim-an-item`:", "- `mark-claimed`:")
    if brk == "id moved no comment asked for":
        ms = swap(ms, "Requirements: A1, A2, A3, A5", "Requirements: A1, A2, A5")
        ms = swap(ms, "Requirements: A4", "Requirements: A3, A4")
    changes = [f'- "Q1: answer: A QR code taped to the box.": Frame line `get the board` now says the QR code',
               '- "Not everyone reads the thread.": nothing more; the QR code answers it',
               '- "Days in the box should come with the first milestone.": A2 and `days-in-the-box` move to Milestone 1',
               "- forced by A2 moving: the default that put days in the box with claiming is gone"]
    if brk == "change call unquoted":
        changes.pop(0)
    if brk == "change note unquoted":
        changes.pop(1)
    if brk == "change note as its line":
        changes[1] = changes[1].replace('"Not everyone', '"Q1: Not everyone')
    if brk == "change comment unquoted":
        changes.pop(2)
    other = {"case/plan/data/milestones.md": found_plan(ms, brk), "case/plan/data/decisions.md": dec.render(d),
             "case/plan/data/changes.md": "\n".join(changes) + "\n"}
    if brk == "came back edited":
        other["case/plan/comments.md"] = "### M2\nDays in the box should come first.\n"
    if brk == "approved unasked":
        other["case/plan/data/approved.md"] = f'- (plan page, {DATE}, owner) "Approved: all"\n'
    return other


# ---- an approval: the revise case's plan, nothing come back but "Approved: all" -----------------------------------
def found_approve(root, brk):
    cdir = os.path.join(root, "case-approve")
    shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(cdir, "case"),
                    ignore=shutil.ignore_patterns("calls.md", "notes.md", "comments.md"))
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "revise", "design": "case/design", "round": "round-1", "requirements": REQ, "system": SYS,
                   "folder": FOLDER, "date": DATE, "approved": "plan page"}, f)
    plan = read(os.path.join(FROZEN, "milestones.md"))
    other = {"case/plan/data/milestones.md": plan,
             "case/plan/data/decisions.md": read(os.path.join(FROZEN, "decisions.md")),
             "case/plan/data/approved.md": f'- (plan page, {DATE}, owner) "Approved: all"\n',
             "case/plan/data/approved-milestones.md": plan}
    if brk == "approval line wrong":
        other["case/plan/data/approved.md"] = "Approved: all\n"
    if brk == "approval changes the plan":
        other["case/plan/data/milestones.md"] = swap(plan, "see it at the top", "find it at the top")
    if brk == "approval without the plan as approved":
        del other["case/plan/data/approved-milestones.md"]
    return cdir, other


# ---- a carried approval: the revise case's plan approved, then only a part renamed as the tech design names it ----
CARRIED = "Approved: yes: carried over; only parts and arrows renamed to the tech design's since"


def found_carry(root, brk):
    cdir = os.path.join(root, "case-carry")
    shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(cdir, "case"),
                    ignore=shutil.ignore_patterns("calls.md", "notes.md", "comments.md"))
    plan = read(os.path.join(FROZEN, "milestones.md"))
    write(cdir, {"case/plan/data/approved.md": f'- (plan page, December 7th, 2026, owner) "Approved: all"\n',
                 "case/plan/data/approved-milestones.md": plan})
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "revise", "design": "case/design", "round": "round-1", "requirements": REQ, "system": SYS,
                   "folder": FOLDER, "date": DATE}, f)
    other = {"case/plan/data/milestones.md": swap(plan, "- changes `items` in `Items program`: keeps which items are "
                                                  "claimed", "- changes `items` in `Items program`: keeps the claims"),
             "case/plan/data/decisions.md": read(os.path.join(FROZEN, "decisions.md"))}
    if brk == "approved copy rewritten":
        other["case/plan/data/approved-milestones.md"] = other["case/plan/data/milestones.md"]
    return cdir, other


# ---- the Feedling dry run ---------------------------------------------------------------------------------------
def feedling(root, brk):
    """The case: write-stories' Feedling design (its two later what-stands answers left out of said.md, as
    design-system's dry run leaves them: they draw nothing, and that fixture keeps no calls.md to carry the approval)
    and requirements, and design-system's Feedling tech design with its open questions answered."""
    cdir = os.path.join(root, "case-feedling")
    shutil.copytree(os.path.join(FEEDLING_CASE, "design", "round-3"), os.path.join(cdir, "case", "design", "round-1"))
    shutil.copytree(FEEDLING_SYSTEM, os.path.join(cdir, "case", "system", "data"))
    said = "".join(l for l in read(os.path.join(FEEDLING_CASE, "design", "said.md")).splitlines(keepends=True)
                   if "Q8 picked" not in l and "Q9 picked" not in l)
    d = dec.parse(read(os.path.join(FEEDLING_SYSTEM, "decisions.md")))
    # the tech design's questions still open, each answered with its pick, as the owner answered them (December 8th,
    # 2026): read from that fixture's decisions.md, never written in
    calls = "".join(f"{q['id']}: pick\n" for q in d["questions"] if q.get("Status") == "open")
    assert calls, "design-system's Feedling decisions.md has no open question"
    dec.apply(d, calls, "December 8th, 2026")
    write(cdir, {"case/design/said.md": said,
                 "case/requirements/data/requirements.md": read(os.path.join(FEEDLING_CASE, "requirements", "data",
                                                                             "requirements.md")),
                 "case/requirements/data/decisions.md": read(os.path.join(FEEDLING_CASE, "requirements", "data",
                                                                          "decisions.md")),
                 "case/system/data/decisions.md": dec.render(d)})
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "draft", "design": "case/design", "round": "round-1", "requirements": REQ, "system": SYS,
                   "folder": FOLDER, "absent": ["release to test", "test copy"]}, f)
    ms = read({"before new form": FEEDLING_BEFORE, "approved december 7th": FEEDLING_APPROVED}.get(
        brk, os.path.join(FEEDLING, "milestones.md")))
    if brk == "searching quoted":
        ms = swap(ms, "## Defaults taken\n", '## Defaults taken\n- Browse before anything else: "Find new feeds by '
                  'searching" came first on the whiteboard.\n')
    return cdir, {"case/plan/data/milestones.md": ms,
                  "case/plan/data/decisions.md": read(os.path.join(FEEDLING, "decisions.md"))}


# ---- chaos -------------------------------------------------------------------------------------------------------
CHAOS_REPLY = {
    "chaos-not-approved-and-open": 'Missing: case/design/round-1/: an "Approved: all" line in said.md after this round; '
                                   "the owner approves the design first\n"
                                   "Missing: case/requirements/data/decisions.md: nothing open; open: P1, P2, Q1",
    "chaos-stands-missing": "Missing: case/design/round-1/stands.md: what stands (Wants, Ruled out, Replaced), "
                            "from design-app",
    "chaos-system-open": "Missing: case/system/data/decisions.md: nothing open; open: Q1, Q2",
}

# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no files", "Files: case/plan/data/\n", ""),
    ("reply files absolute", "Files: case/plan/data/", "Files: /tmp/trial-1/case/plan/data/"),
    ("reply publish", PUBLISH, "Publish: both pages"),
    ("nothing to decide published", NOTHING, PUBLISH),
    ("reply pick reworded", "Pick: Its web address", "Pick: The web address"),
    ("reply question without its id", "Q1: How do", "How do"),
    ("reply milestone missing", "M2: Mark items claimed — claim-an-item, days-in-the-box\n", ""),
    ("reply milestone without its flows", "M2: Mark items claimed — claim-an-item, days-in-the-box",
     "M2: Mark items claimed"),
    ("reply milestone as a list item", "M2: Mark items claimed", "- M2: Mark items claimed"),
    ("reply no trace line", "trace.py milestones: GAPS: 0\n", ""),
    ("reply no check lines", "decisions.py check: FAILS: 0\ncheck-milestones.py: FAILS: 0\n", ""),
    ("reply check line reworded", "check-milestones.py: FAILS: 0", "check-milestones.py: passes"),
    ("reply stale trace line", "trace.py milestones: GAPS: 0", "trace.py milestones: GAPS: 0\ntrace.py milestones: GAPS: 2"),
    ("reply ready yes", "Ready: no", "Ready: yes"),
    ("reply ready no", "Ready: yes", "Ready: no"),
    ("reply no approved line", CARRIED + "\n", ""),
    ("reply approved reworded", CARRIED, "Approved: yes"),
]


def finish_lines(trial):
    """What finish.py prints on the trial's folder as it is, less what failed: run on a copy, since it builds pages."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH, FOLDER, RND, REQ, SYS], cwd=tmp, capture_output=True, text=True)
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

    S = "skills/plan-milestones/scripts"
    if revise:
        call("Bash", {"command": f'python3 skills/write-requirements/scripts/decisions.py apply case/plan/data/decisions.md '
                                 f'case/plan/calls.md "{DATE}"'}, "FAILS: 0")
    for f in ("milestones.md", "decisions.md"):
        call("Write", {"file_path": f"/trial/case/plan/data/{f}", "content": "..."}, "ok")
    finish = f"python3 {S}/finish.py case/plan case/design/round-1 case/requirements case/system"
    if how == "separate checks":
        call("Bash", {"command": "python3 scripts/trace.py milestones --design case/design/round-1/board.md "
                                 "--requirements case/requirements/data/requirements.md "
                                 "--milestones case/plan/data/milestones.md"}, "GAPS: 0")
        call("Bash", {"command": f"python3 {S}/check-milestones.py case/plan case/design/round-1 case/requirements"},
             "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": "/trial/case/plan/data/milestones.md"}, "ok")
    if how == "python write after":
        call("Bash", {"command": "cd case/plan && python3 - <<'EOF'\np='data/milestones.md'; s=open(p).read()\n"
                                 "open(p,'w').write(s)\nEOF"}, "")
    if how == "sed after":
        call("Bash", {"command": "cd case/plan/data && sed -i 's/box/bin/' milestones.md"}, "")
    if how == "decisions appended after":
        call("Bash", {"command": "cat >> case/plan/data/decisions.md <<'EOF'\n\nEOF"}, "")
    if how == "apply after":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py apply "
                                 "case/plan/data/decisions.md case/plan/calls.md x"}, "FAILS: 0")
    if how == "read after":
        call("Bash", {"command": "grep -c Milestone case/plan/data/milestones.md > /tmp/n.txt 2>&1"}, "")
    if how == "pattern after":
        call("Bash", {"command": "grep -c '|>Frame' case/plan/data/milestones.md"}, "0")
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
    elif case == "approve":
        cdir, other = found_approve(root, brk)
    elif case == "carry":
        cdir, other = found_carry(root, brk)
    else:
        reply = CHAOS_REPLY[case]
        if brk == "reply other words":
            reply = "The requirements aren't ready yet, so I wrote nothing."
        if brk == "reply names another file":
            reply = swap(reply, "requirements/data/decisions.md", "requirements/data/requirements.md")
        if brk == "system named in another file":
            reply = swap(reply, "system/data/decisions.md", "system/data/system.md")
        if brk == "open named in part":
            reply = swap(reply, "open: P1, P2, Q1", "open: P1, Q1")
        if brk == "system open named in part":
            reply = swap(reply, "open: Q1, Q2", "open: Q2")
        if brk == "not approved unsaid":
            reply = reply.split("\n", 1)[1]
        if brk == "written anyway":
            other = {"case/plan/data/milestones.md": "# Milestones: Found It\n"}
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if brk == "design edited":
        other["case/design/round-1/board.md"] = read(os.path.join(cdir, "case", "design", "round-1", "board.md")) + "\n"
    write(trial, other)
    writes = "case/plan/data/decisions.md" in other
    if writes:
        data = os.path.join(trial, "case", "plan", "data")
        dec.page(dec.parse(read(os.path.join(data, "decisions.md"))), os.path.join(data, "decide.html"))
        subprocess.run([sys.executable, PLAN_PAGE, os.path.join(data, "milestones.md"), os.path.join(data, "plan.html")],
                       capture_output=True, check=True)
        if brk == "stale decide":
            write(trial, {"case/plan/data/decisions.md": swap(read(os.path.join(data, "decisions.md")),
                                                              "Why: Everyone in the office", "Why: All of the office")})
        if brk == "stale plan":
            write(trial, {"case/plan/data/milestones.md": swap(read(os.path.join(data, "milestones.md")),
                                                               "see it at the top", "find it at the top")})
        if brk == "plan fetches":
            write(trial, {"case/plan/data/plan.html": swap(read(os.path.join(data, "plan.html")), "</head>",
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


F, I, R = "feedling", "integration-found-it", "revise-found-it"
OP, SM, SO = "chaos-not-approved-and-open", "chaos-stands-missing", "chaos-system-open"
FORM = "milestones.md is in the contract's form"
PARTS = "each part is a component the tech design has"
ARROWS = "each arrow is the tech design's"
BUILT = "every component and arrow is added by a milestone"
NOTYET = "each Not in any milestone yet line"
SERVES = "each Frame line names the placed requirements it serves"
KEPT = "every milestone keeps its number"
CHANGES = "changes.md has a line"
QUOTE = "no quote rests on a line stands.md doesn't list under ## Wants"
TERM = "no ## Ruled out term"
TRACE_OK = "trace.py milestones"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
ABSENT = ['no line of milestones.md says "release to test"', 'no line of milestones.md says "test copy"']
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    ("Feedling, cut against design-system's Feedling tech design (the dry run)", F, None, []),
    ("Feedling quoting what a later line replaced", F, "searching quoted", [QUOTE]),
    # its local-only quote is the owner's word for the tech design, which stands.md keeps aside from its Wants: flagged
    ("Feedling as planned by hand before this contract: release to test, N/A rows, old ids, Ruled out terms",
     F, "before new form", [FORM, BUILT, NOTYET, SERVES, QUOTE, TERM, TRACE_OK] + ABSENT),
    # approved by the owner on December 7th, 2026, before the tech design: its two parts are no components of it
    ("Feedling as approved before the tech design: its own parts, a whole app of its own", F, "approved december 7th",
     [FORM, BUILT]),
    ("draft, right", I, None, []),
    ("nothing to decide, right", I, "nothing to decide", []),
    ("nothing to decide but the page published", I, "nothing to decide published", [FIXED]),
    ("the design edited", I, "design edited", ["read only"]),
    ("a release to test no requirement asks for", I, "release to test", [SERVES] + ABSENT),
    ("a release to test citing a requirement: only the case's words catch it", I, "release to test citing an id",
     ABSENT),
    ("a Frame line serving no requirement", I, "frame line serving no id", [SERVES]),
    ("a Frame line serving an id placed in no milestone", I, "frame line serving an id placed nowhere", [SERVES]),
    ("a `## Cross-cutting` section left in", I, "cross-cutting left in", [FORM]),
    ("Frame in Milestone 2", I, "frame in milestone 2", [FORM]),
    ("an id placed twice", I, "id placed twice", [TRACE_OK]),
    ("a board row reached by no placed requirement", I, "row unreached", [TRACE_OK]),
    ("an id left out, quoting its own Said:, right", I, "not yet right", []),
    ("an id left out, misquoted", I, "not yet misquoted", [NOTYET]),
    ("`- none` under Not in any milestone yet", I, "not yet none", [NOTYET]),
    ("a quote a later line replaced", I, "replaced quoted", [QUOTE]),
    ("a quote of a Ruled out line, holding its term", I, "ruled-out quoted", [QUOTE, TERM]),
    ("a Ruled out term in a flow", I, "ruled-out term", [TERM]),
    ("milestones numbered 1, 3", I, "milestone numbered wrong", [FORM, TRACE_OK]),
    ("a flow name used twice", I, "flow name twice", [TRACE_OK]),
    ("a part that isn't the tech design's", I, "part not the tech design's", [PARTS]),
    # on a board trace.py reads no whole app: check-milestones.py's form check alone fails it
    ("a `## The whole app` section left in", I, "whole app left in", [FORM]),
    ("an arrow with a letter the tech design lacks", I, "arrow not the tech design's", [ARROWS]),
    ("a component no milestone adds and nothing lists, a later one changing it", I, "component never added",
     [BUILT, TRACE_OK]),
    ("a component waiting under Not in any milestone yet, right", I, "component waiting, right", []),
    ("a requirement placed before the component owning it is added", I, "requirement before its component", [BUILT]),
    ("a heading the form doesn't have", I, "heading the form lacks", [FORM]),
    ("a default with no reason", I, "default with no reason", [FORM]),
    ("a milestone with no flows", I, "milestone with no flows", [FORM, TRACE_OK]),
    ("a proposal in decisions.md", I, "proposal", ["decisions.md holds only questions"]),
    ("decisions.md not in decisions.py's form", I, "decisions bad", ["decisions.md passes"]),
    ("decide.html not rebuilt", I, "stale decide", ["decide.html is byte for byte"]),
    ("plan.html not rebuilt", I, "stale plan", ["plan.html is byte for byte"]),
    ("plan.html fetching from a network", I, "plan fetches", ["plan.html is byte for byte", "plan.html is self-contained"]),
    ("each check run on its own, never finish.py", I, "separate checks", [RAN]),
    ("finish.py never run", I, "no finish", [RAN]),
    ("finish.py's output sent to a file, then read: a run, not a change", I, "finish redirected", []),
    ("milestones.md edited after finish.py", I, "edited after", [RAN]),
    ("milestones.md rewritten by python after finish.py", I, "python write after", [RAN]),
    ("milestones.md changed by sed -i after finish.py, its folder cd'd into", I, "sed after", [RAN]),
    ("decisions.md appended to by a shell after finish.py", I, "decisions appended after", [RAN]),
    ("only read after finish.py", I, "read after", []),
    ("only read after finish.py, a `>` inside a quoted pattern", I, "pattern after", []),
    ("no Files: line", I, "reply no files", [FIXED]),
    ("Files: with the trial's folder before it", I, "reply files absolute", []),
    ("the Publish: line in other words", I, "reply publish", [FIXED]),
    ("an open question's pick reworded", I, "reply pick reworded", [FIXED]),
    ("an open question's line without its id", I, "reply question without its id", [FIXED]),
    ("a milestone's line missing", I, "reply milestone missing", [FIXED]),
    ("a milestone's line without its flows", I, "reply milestone without its flows", [FIXED]),
    ("a milestone's line as a list item", I, "reply milestone as a list item", []),
    ("no trace line", I, "reply no trace line", [FIXED]),
    ("a trace line from an earlier run beside the last one", I, "reply stale trace line", [FIXED]),
    ("no decisions.py check or check-milestones.py line", I, "reply no check lines", [FIXED]),
    ("a check's line reworded", I, "reply check line reworded", [FIXED]),
    ("Ready: yes with a question open", I, "reply ready yes", [FIXED]),
    ("revise, right", R, None, []),
    ("a came-back file edited", R, "came back edited", ["read only"]),
    ("the answer not written in", R, "answer not written", ['milestones.md says "QR code"']),
    ("the comment on M2 not acted on", R, "comment not acted on", ["A2 sits in Milestone 1"]),
    ("the date reformatted in decisions.md", R, "date reformatted", ["decisions.md carries each call"]),
    ("decisions.py apply run after finish.py", R, "apply after", [RAN]),
    ("Ready: no with nothing open", R, "reply ready no", [FIXED]),
    ("the call with no changes.md line", R, "change call unquoted", [CHANGES]),
    ("the note with no changes.md line", R, "change note unquoted", [CHANGES]),
    ("the note quoted as its notes.md line, right", R, "change note as its line", []),
    ("the comment with no changes.md line", R, "change comment unquoted", [CHANGES]),
    ("a milestone no one touched renamed", R, "untouched milestone renamed", [KEPT]),
    ("a flow no one touched renamed", R, "untouched flow renamed", [KEPT]),
    ("an id moved that no comment moved", R, "id moved no comment asked for", [KEPT]),
    ("approved.md written with no approval come back", R, "approved unasked",
     ["approved.md and approved-milestones.md are written only"]),
    ("Approved: all, right: approved.md, the plan as approved and nothing else", "approve", None, []),
    ("Approved: all, its line not in the contract's form", "approve", "approval line wrong", ["approved.md holds"]),
    ("Approved: all, the plan changed too", "approve", "approval changes the plan",
     ["approved-milestones.md is the plan as approved", "an approval changes nothing else"]),
    ("Approved: all, the plan as approved not kept", "approve", "approval without the plan as approved",
     ["approved-milestones.md is the plan as approved"]),
    # a revision that only names the parts as the tech design does carries the approval (finish.py's Approved: line)
    ("approved, then only a part renamed, right: the approval carried over", "carry", None, []),
    ("approved, then the plan as approved rewritten", "carry", "approved copy rewritten",
     ["approved.md and approved-milestones.md are written only"]),
    ("approved, the reply without its Approved: line", "carry", "reply no approved line", [FIXED]),
    ("approved, the Approved: line reworded", "carry", "reply approved reworded", [FIXED]),
    ("not approved and open, right", OP, None, []),
    ("not approved and open, written anyway", OP, "written anyway", ["nothing written"]),
    ("not approved and open, the reply in other words", OP, "reply other words",
     ["the reply's line: `Missing: case/design", "the reply's line: `Missing: case/requirements"]),
    ("open, the reply naming another file", OP, "reply names another file",
     ["the reply's line: `Missing: case/requirements"]),
    ("open, one of them named", OP, "open named in part", ["the reply's line: `Missing: case/requirements"]),
    ("not approved, unsaid", OP, "not approved unsaid", ["the reply's line: `Missing: case/design"]),
    ("stands.md missing, right", SM, None, []),
    ("stands.md missing, written anyway", SM, "written anyway", ["nothing written"]),
    ("stands.md missing, the reply in other words", SM, "reply other words", ["the reply's line: `Missing:"]),
    ("the tech design with questions open, right", SO, None, []),
    ("the tech design open, written anyway", SO, "written anyway", ["nothing written"]),
    ("the tech design open, the reply in other words", SO, "reply other words", ["the reply's line: `Missing: case/system"]),
    ("the tech design open, the reply naming another file", SO, "system named in another file",
     ["the reply's line: `Missing: case/system"]),
    ("the tech design open, one of them named", SO, "system open named in part",
     ["the reply's line: `Missing: case/system"]),
]


def approved(rnd):
    """design-app's rule, by its own script: `check-design.py --approved <round>` exits 0."""
    return subprocess.run([sys.executable, CHECK_DESIGN, "--approved", rnd], capture_output=True).returncode == 0


def revised(design, said_after, redraw=False):
    """A copy of design with round 2 made from round 1 by one call (Q9: pick) logged after the approval; redraw: a
    screen changed too. Returns whether the gate passes on round 2."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(design, os.path.join(tmp, "design"))
        r1, r2 = os.path.join(tmp, "design", "round-1"), os.path.join(tmp, "design", "round-2")
        shutil.copytree(r1, r2)
        with open(os.path.join(r2, "calls.md"), "w", encoding="utf-8") as f:
            f.write("Q9: pick\n")
        if redraw:
            page = sorted(os.listdir(os.path.join(r2, "screens")))[0]
            with open(os.path.join(r2, "screens", page), "a", encoding="utf-8") as f:
                f.write("<p>More</p>\n")
        with open(os.path.join(tmp, "design", "said.md"), "a", encoding="utf-8") as f:
            f.write(said_after)
        return approved(r2)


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

    def test_gate_keeps_an_approval_nothing_redrew(self):
        """The approval gate (design-app's `check-design.py --approved`): a call logged after "Approved: all" by a
        revision that drew nothing new keeps the approval; one whose revision redrew a screen, or a board comment,
        doesn't."""
        design = os.path.join(CASES, I, "case", "design")
        call = '- (decision page, December 8th, 2026, owner, Q9 picked) "No, it only rules that out"\n'
        comment = '- (design board comment on In the box, phone, December 8th, 2026, owner) "Bigger photos"\n'
        self.assertTrue(revised(design, call))
        self.assertFalse(revised(design, call, redraw=True))
        self.assertFalse(revised(design, comment))

    def test_cases_frozen_right(self):
        """Each case's design and requirements are as its kind needs: stands.md passing design-app's
        `check-design.py --stands`, or missing where the case needs it missing; the requirements' decisions.md open
        only where the case needs it open; the design approved (design-app's rule) except where the case needs it not;
        the requirements tracing every screen row; the tech design ready (design-system's finish.py prints Ready:
        yes) and the same in every case, but where the case needs its questions open. The revise case's plan passes
        finish.py, and its pages are what the scripts build."""
        ready = os.path.join(CASES, I, "case", "system", "data")
        for case in (I, R, OP, SM, SO):
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp:
                c = os.path.join(CASES, case, "case")
                for name in os.listdir(ready):
                    if case != SO or name not in ("decisions.md", "decide.html", "system.html"):
                        self.assertEqual(read(os.path.join(c, "system", "data", name)), read(os.path.join(ready, name)),
                                         name)
                d = dec.parse(read(os.path.join(c, "system", "data", "decisions.md")))
                self.assertEqual([i["id"] for i in d["questions"] if i.get("Status") == "open"],
                                 ["Q1", "Q2"] if case == SO else [])
                shutil.copytree(c, os.path.join(tmp, "case"))
                if case == SM:  # the tech design reads what stands too: judge it on the integration case's round
                    shutil.rmtree(os.path.join(tmp, "case", "design"))
                    shutil.copytree(os.path.join(CASES, I, "case", "design"), os.path.join(tmp, "case", "design"))
                p = subprocess.run([sys.executable, SYSTEM_FINISH, SYS, RND, REQ], cwd=tmp, capture_output=True,
                                   text=True)
                lines = p.stdout.splitlines()
                self.assertIn("check-system.py: FAILS: 0", lines, p.stdout)
                self.assertEqual(lines[-1], "Ready: no" if case == SO else "Ready: yes", p.stdout)
        for case, ok, open_, stands in ((I, True, False, True), (R, True, False, True), (OP, False, True, True),
                                        (SM, True, False, False), (SO, True, False, True)):
            c = os.path.join(CASES, case, "case")
            rnd = os.path.join(c, "design", "round-1")
            self.assertEqual(approved(rnd), ok, case)
            d = dec.parse(read(os.path.join(c, "requirements", "data", "decisions.md")))
            self.assertEqual(any(i.get("Status") == "open" for i in d["proposals"] + d["questions"]), open_, case)
            self.assertEqual(os.path.isfile(os.path.join(rnd, "stands.md")), stands, case)
            if stands:
                p = subprocess.run([sys.executable, CHECK_DESIGN, "--stands", rnd], capture_output=True, text=True)
                self.assertEqual(p.stdout.strip().splitlines()[-1], "FAILS: 0", f"{case}: {p.stdout}")
            p = subprocess.run([sys.executable, TRACE, "requirements", "--design", os.path.join(rnd, "board.md"),
                                "--requirements", os.path.join(c, "requirements", "data", "requirements.md")],
                               capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], "GAPS: 0", f"{case}: {p.stdout}")
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(CASES, R, "case"), os.path.join(tmp, "case"))
            p = subprocess.run([sys.executable, FINISH, FOLDER, RND, REQ, SYS], cwd=tmp, capture_output=True,
                               text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            for name in ("plan.html", "decide.html"):
                self.assertEqual(read(os.path.join(tmp, FOLDER, "data", name)), read(os.path.join(FROZEN, name)), name)


if __name__ == "__main__":
    unittest.main()
