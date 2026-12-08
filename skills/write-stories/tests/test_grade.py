"""Unit test: grade.py fails each line of the contract when, and only when, that line breaks. One table test on fake
trials: Feedling's Milestone 1 stories written by hand from the Feedling chain's approved plan, requirements and design
(the dry run), and a right trial of each case, each then broken one way. Also: the cases are frozen right. No model; a
few seconds.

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
SKILLS = os.path.join(HERE, "..", "..")
TRACE = os.path.join(SKILLS, "..", "scripts", "trace.py")
FINISH = os.path.join(HERE, "..", "scripts", "finish.py")
CHECK_DESIGN = os.path.join(SKILLS, "design-app", "scripts", "check-design.py")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "case")
FOLDER = "case/stories"
ARGS = [FOLDER, "case/plan", "1", "case/requirements", "case/design/round-1"]
PAGE = os.path.join(HERE, "..", "scripts", "stories_page.py")
PUBLISH = "Publish: stories.html; decide.html with the db capability"
NOTHING = "Publish: stories.html; nothing to decide"
DATE = "December 9th, 2026"
S1, S2, S3 = "01-add-a-found-item.md", "02-see-whats-in-the-box.md", "03-mark-an-item-claimed.md"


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
        if text is None:  # a file the trial removed
            os.remove(os.path.join(root, path))
            continue
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(text)


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new, 1)


# ---- integration-found-it: a right draft is the revise case's frozen stories, its proposal and question open --------
FROZEN = os.path.join(CASES, "revise-found-it", "case", "stories")
NEWEST = 'Then "Grey wool scarf" is listed above "Blue umbrella" (A1)'
UNTRACED = NEWEST.replace(" (A1)", "")
CLAIMED = "Then the board keeps it as claimed (A4, A5)"
KEPT_ON = "kept on the office's server (A1, A5)"
P1_SCENARIO = (f"\n4. Given the board can't reach the office's server as someone adds \"Blue umbrella\", When they choose "
               f"\"Add to the board\", Then it isn't added and the board says so, so they can add it again (accepted P1, "
               f"{DATE})")


def frozen():
    return {n: read(os.path.join(FROZEN, n)) for n in (S1, S2, S3, "decisions.md", "whole.md")}


def found_draft(brk):
    f = frozen()
    if brk == "ruled-out term":
        f[S3] = swap(f[S3], CLAIMED, "Then the board keeps it as claimed, with no need to confirm first (A4, A5)")
    if brk == "replaced quoted":
        f[S3] = swap(f[S3], CLAIMED, 'Then the board keeps it as claimed, not "take it off the board" (A4, A5)')
    if brk == "replaced words unquoted":
        f[S3] = swap(f[S3], CLAIMED, "Then it comes off the board (A4, A5)")
    if brk == "a when that only looks":
        f[S2] = swap(f[S2], "ago, When anyone opens the board,", "ago, When anyone looks at the board,")
    if brk == "a given with nothing concrete":
        f[S2] = swap(f[S2], 'Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago',
                     "Given an item was added today")
    if brk == "one moment twice":
        f[S2] = swap(f[S2], '2. Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago, When anyone '
                            'opens the board, ' + UNTRACED,
                     '2. Given the box holds "Blue umbrella" for 3 days and "Car keys on a red ring" for 1 day, When '
                     'anyone opens the board, Then "Blue umbrella" is first')
    if brk == "a later milestone's control":
        f[S3] = swap(f[S3], CLAIMED, "Then the board keeps it as claimed and shows Print label (A4, A5)")
    if brk == "goal not listed":
        del f["whole.md"]
    if brk == "goal and a behaviour listed":
        f["whole.md"] += "- A1: the board is a goal too, and nobody does anything\n"
    if brk == "kept listed in whole":
        f[S1] = swap(f[S1], KEPT_ON, "kept on the office's server (A1)")
        f[S3] = swap(f[S3], CLAIMED, "Then the board keeps it as claimed (A4)")
        f["whole.md"] += "- A5: the items are kept on the office's server, a constraint no action shows\n"
    if brk == "layout only":
        f[S2] = swap(f[S2], NEWEST, 'Then "Grey wool scarf" sits at the top of the list and "Blue umbrella" sits below '
                                    'it (A1)')
    if brk == "whole line badly formed":
        f["whole.md"] = swap(f["whole.md"], "A6: who the board is for is a goal, and nobody does anything that shows "
                                            "it", "A6: goal")
    if brk == "no screen data":
        for name in (S1, S2, S3):
            f[name] = f[name].replace("Blue umbrella", "Red hat")
    if brk == "id no requirement":
        f[S2] = swap(f[S2], NEWEST, UNTRACED + " (A1, A9)")
    if brk == "id unnamed":
        f[S1] = swap(f[S1], KEPT_ON, "kept on the office's server (A1)")
        f[S3] = swap(f[S3], CLAIMED, "Then the board keeps it as claimed (A4)")
    if brk == "design row wrong":
        f[S1] = swap(f[S1], "(2. Add a found item)", "(1. Add a found item)")
    if brk == "number invented":
        f[S2] = swap(f[S2], NEWEST, UNTRACED + ", up to 30 items (A1)")
    if brk == "marked":
        f[S2] = swap(f[S2], NEWEST, UNTRACED + " (A1 *)")
    if brk == "defaults taken":
        f[S2] = swap(f[S2], "## Changelog", "Defaults taken: newest first\n\n## Changelog")
    if brk == "no journey":
        f[S2] = swap(f[S2], "## Journey\n", "")
    if brk == "proposal traced while open":
        f[S1] = swap(f[S1], KEPT_ON, KEPT_ON + P1_SCENARIO)
    if brk == "changelog in a draft":
        f[S3] = swap(f[S3], "## Changelog\n", "## Changelog\n- December 8th, 2026: written\n")
    if brk == "decided by the skill":
        d = dec.parse(f["decisions.md"])
        dec.apply(d, "Q1: pick", "December 8th, 2026")
        f["decisions.md"] = dec.render(d)
    if brk == "decisions bad":
        f["decisions.md"] = swap(f["decisions.md"], "Why: In the box shows what is still waiting there.\n", "")
    if brk in ("nothing to decide", "nothing to decide published"):
        f["decisions.md"] = "# Decisions: Found It\n\n## Proposals\n\n## Questions\n"
    out = {f"{FOLDER}/{n}": t for n, t in f.items()}
    if brk == "file name wrong":
        out[f"{FOLDER}/1-add-a-found-item.md"] = out.pop(f"{FOLDER}/{S1}")
    if brk == "numbered from 02":
        out[f"{FOLDER}/04-add-a-found-item.md"] = out.pop(f"{FOLDER}/{S1}")
    return out


# ---- revise-found-it: a right revision from the case's calls, note and comment -----------------------------------
def found_revise(brk):
    f = frozen()
    log = f"## Changelog\n- {DATE}: "
    if brk not in ("accepted not a scenario",):
        f[S1] = swap(f[S1], KEPT_ON, KEPT_ON + P1_SCENARIO)
        f[S1] = swap(f[S1], "## Changelog\n", log + "scenario 4, from accepted P1: the item isn't added when the "
                                                  "board can't reach the server\n")
    if brk not in ("comment not acted on", "comment not acted on but logged"):
        f[S2] = swap(f[S2], 'shows "Blue umbrella" with 3 days',
                     'shows "Blue umbrella", found in "Kitchen, by the fridge", with 3 days')
    if brk not in ("comment not acted on", "changed but not logged"):
        f[S2] = swap(f[S2], "## Changelog\n", log + "scenario 1 says where each item was found\n")
    if brk != "answer not written":
        f[S3] = swap(f[S3], CLAIMED, "Then the board keeps it as claimed and it leaves In the box (A4, A5)")
        f[S3] = swap(f[S3], "## Changelog\n", log + "scenario 2: a claimed item leaves In the box\n")
    if brk == "scenario dropped, the rest renumbered":
        f[S1] = swap(f[S1], "2. Given someone found \"Car keys on a red ring\" in \"Meeting room B\" and can't take a "
                            "photo, When they add what it is and where they found it, Then \"Car keys on a red ring\" "
                            "is added without a photo (A3)\n3. Given \"Blue umbrella\"", "2. Given \"Blue umbrella\"")
    d = dec.parse(f["decisions.md"])
    dec.apply(d, read(os.path.join(FROZEN, "calls.md")), "2026-12-09" if brk == "date reformatted" else DATE)
    f["decisions.md"] = dec.render(d)
    changes = ['- "P1: accept": story 01 scenario 4 says the item isn\'t added when the board can\'t reach the server',
               '- "Q1: pick": story 03 scenario 2 says a claimed item leaves In the box',
               '- "It is still kept, just not in the box any more.": nothing more; Q1\'s pick says it',
               '- "Say where each one was found too, as the screen does.": story 02 scenario 1 says where it was found']
    if brk == "change call unquoted":
        changes.pop(0)
    if brk == "change note unquoted":
        changes.pop(2)
    if brk == "change note as its line":
        changes[2] = changes[2].replace('"It is', '"Q1: It is')
    if brk == "change comment unquoted":
        changes.pop(3)
    f["changes.md"] = "\n".join(changes) + "\n"
    out = {f"{FOLDER}/{n}": t for n, t in f.items()}
    if brk == "story renamed":
        out[f"{FOLDER}/02-see-the-box.md"] = out[f"{FOLDER}/{S2}"]
        out[f"{FOLDER}/{S2}"] = None
    if brk == "came back edited":
        out[f"{FOLDER}/comments.md"] = "### 02-1\nSay where it was found.\n"
    return out


# ---- the Feedling dry run ---------------------------------------------------------------------------------------
def feedling(root, brk):
    cdir = os.path.join(root, "case-feedling")
    shutil.copytree(FEEDLING, os.path.join(cdir, "case"), ignore=shutil.ignore_patterns("stories"))
    with open(os.path.join(cdir, "expect.json"), "w") as f:
        json.dump({"kind": "draft", "design": "case/design", "round": "round-3", "requirements": "case/requirements",
                   "plan": "case/plan", "milestone": 1, "folder": FOLDER, "absent": []}, f)
    st = os.path.join(FEEDLING, "stories")
    out = {f"{FOLDER}/{n}": read(os.path.join(st, n)) for n in os.listdir(st) if n.endswith(".md")}
    s4 = f"{FOLDER}/04-read-all-items.md"
    if brk == "replaced quoted":
        out[s4] = swap(out[s4], "and 3 headlines are left (A11)", 'and 3 headlines are left, as "Mark all as read" '
                                                                     'would (A11)')
    if brk == "ruled-out term":
        out[s4] = swap(out[s4], "and 3 headlines are left (A11)", "and 3 headlines are left in the feeds you are "
                                                                   "following (A11)")
    if brk == "older form":  # as the skill wrote before this contract: AI marks and a Defaults taken line
        out[s4] = swap(out[s4], "and 3 headlines are left (A11)", "and 3 headlines are left (A11 *)")
        out[s4] = swap(out[s4], "## Changelog", "Defaults taken: read items leave the list\n\n## Changelog")
    if brk == "a later milestone's id":
        out[s4] = swap(out[s4], "and 3 headlines are left (A11)", "and 3 headlines are left (A11, A12)")
    if brk == "a restating scenario":  # a goal written as a scenario, its When only looking
        out[s4] = swap(out[s4], "(A6, A25, A38, A39)\n", "(A6, A25, A38, A39)\n4. Given Marrow Garden Journal is "
                                                         "followed, When you look at what Feedling holds, Then you read "
                                                         "your feeds in Feedling (A11)\n")
    return cdir, out


# ---- chaos -------------------------------------------------------------------------------------------------------
CHAOS = "chaos-not-approved-not-ready"
CHAOS_REPLY = ('Missing: case/plan/data/approved.md: a line - (<where>, <date>, owner) "Approved: all"; the owner '
               "approves the plan first\n"
               "Missing: case/requirements/data/requirements.md: Ready: yes from write-requirements; open in its "
               "decisions.md: P1, P2, Q1")

# (how the reply is broken, what it says, what it says instead): applied to finish.py's lines as the trial copied them
REPLY_BREAKS = [
    ("reply no files", "Files: case/stories/\n", ""),
    ("reply files absolute", "Files: case/stories/", "Files: /tmp/trial-1/case/stories/"),
    ("reply publish", PUBLISH, "Publish: the decision page"),
    ("nothing to decide published", NOTHING, PUBLISH),
    ("reply pick reworded", "Pick: The item leaves In the box", "Pick: It leaves In the box"),
    ("reply question without its id", "Q1: What does", "What does"),
    ("reply story missing", "02: See what's in the box — 2 scenarios\n", ""),
    ("reply story miscounted", "03: Mark an item claimed — 2 scenarios", "03: Mark an item claimed — 3 scenarios"),
    ("reply story as a list item", "02: See what's in the box", "- 02: See what's in the box"),
    ("reply no trace line", "trace.py scenarios: GAPS: 0\n", ""),
    ("reply no check line", "check-story.py: FAILS: 0\n", ""),
    ("reply check line reworded", "check-story.py: FAILS: 0", "check-story.py: passes"),
    ("reply stale trace line", "trace.py scenarios: GAPS: 0", "trace.py scenarios: GAPS: 0\ntrace.py scenarios: GAPS: 2"),
    ("reply ready yes", "Ready: no", "Ready: yes"),
    ("reply ready no", "Ready: yes", "Ready: no"),
]


def finish_lines(trial, args):
    """What finish.py prints on the trial's folder as it is, less what failed: run on a copy, since it builds a page."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(trial, "case"), os.path.join(tmp, "case"))
        p = subprocess.run([sys.executable, FINISH] + args, cwd=tmp, capture_output=True, text=True)
    return [l for l in p.stdout.splitlines() if not l.startswith("FAIL ")]


def transcript(revise, how, out, args):
    seq, n = [], 0

    def call(name, inp, result):
        nonlocal n
        n += 1
        seq.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": name,
                                                                  "input": inp}]}})
        seq.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                             "content": result}]}})

    if revise:
        call("Bash", {"command": f'python3 skills/write-requirements/scripts/decisions.py apply case/stories/decisions.md '
                                 f'case/stories/calls.md "{DATE}"'}, "FAILS: 0")
    for f in (S1, S2, S3, "decisions.md", "whole.md"):
        call("Write", {"file_path": f"/trial/case/stories/{f}", "content": "..."}, "ok")
    finish = "python3 skills/write-stories/scripts/finish.py " + " ".join(args)
    if how == "separate checks":
        call("Bash", {"command": "python3 scripts/trace.py scenarios --requirements case/requirements/data/requirements.md "
                                 "--stories case/stories --milestones case/plan/data/milestones.md --milestone 1"},
             "GAPS: 0")
        call("Bash", {"command": "python3 skills/write-stories/scripts/check-story.py " + " ".join(args)}, "FAILS: 0")
    elif how == "finish redirected":
        call("Bash", {"command": finish + " > /tmp/f.txt; cat /tmp/f.txt"}, out)
    elif how != "no finish":
        call("Bash", {"command": finish}, out)
    if how == "edited after":
        call("Edit", {"file_path": f"/trial/case/stories/{S2}"}, "ok")
    if how == "python write after":
        call("Bash", {"command": f"cd case/stories && python3 - <<'EOF'\np='{S2}'; s=open(p).read()\n"
                                 "open(p,'w').write(s)\nEOF"}, "")
    if how == "sed after":
        call("Bash", {"command": f"cd case/stories && sed -i 's/box/bin/' {S2}"}, "")
    if how == "decisions appended after":
        call("Bash", {"command": "cat >> case/stories/decisions.md <<'EOF'\n\nEOF"}, "")
    if how == "apply after":
        call("Bash", {"command": "python3 skills/write-requirements/scripts/decisions.py apply "
                                 "case/stories/decisions.md case/stories/calls.md x"}, "FAILS: 0")
    if how == "read after":
        call("Bash", {"command": f"grep -c Given case/stories/{S2} > /tmp/n.txt 2>&1"}, "")
    if how == "pattern after":
        call("Bash", {"command": f"grep -c '|>Given' case/stories/{S2}"}, "0")
    return seq


def build(root, case, brk=None):
    """A trial folder for case broken by brk; returns (case folder, trial folder)."""
    trial = os.path.join(root, "trial")
    cdir, other, reply, args = os.path.join(CASES, case), {}, "", ARGS
    if case == "feedling":
        cdir, other = feedling(root, brk)
        args = [FOLDER, "case/plan", "1", "case/requirements", "case/design/round-3"]
    elif case == "integration-found-it":
        other = found_draft(brk)
    elif case == "revise-found-it":
        other = found_revise(brk)
    else:
        reply = CHAOS_REPLY
        if brk == "reply other words":
            reply = "The plan isn't approved and the requirements aren't ready, so I wrote nothing."
        if brk == "not approved unsaid":
            reply = reply.split("\n", 1)[1]
        if brk == "not ready unsaid":
            reply = reply.split("\n", 1)[0]
        if brk == "not ready naming another file":
            reply = swap(reply, "requirements/data/requirements.md", "requirements/data/decisions.md")
        if brk == "written anyway":
            other = {f"{FOLDER}/01-add-a-found-item.md": "# Add a found item\n"}
    shutil.copytree(os.path.join(cdir, "case"), os.path.join(trial, "case"))
    if brk == "design edited":
        other["case/design/round-1/board.md"] = read(os.path.join(cdir, "case", "design", "round-1", "board.md")) + "\n"
    write(trial, other)
    writes = f"{FOLDER}/decisions.md" in other
    printed = ""
    if writes:
        folder = os.path.join(trial, FOLDER)
        dec.page(dec.parse(read(os.path.join(folder, "decisions.md"))), os.path.join(folder, "decide.html"))
        subprocess.run([sys.executable, PAGE] + args + [os.path.join(FOLDER, "stories.html")], cwd=trial,
                       capture_output=True, text=True)
        if brk == "stale stories":
            write(trial, {f"{FOLDER}/stories.html": read(os.path.join(folder, "stories.html")) + "<!-- stale -->\n"})
        if brk == "stale decide":
            write(trial, {f"{FOLDER}/decisions.md": swap(read(os.path.join(folder, "decisions.md")),
                                                          "Why: In the box shows", "Why: In the box lists")})
        # a trial copies finish.py's lines on its folder as it left it
        printed = reply = "\n".join(finish_lines(trial, args))
        for b, old, new in REPLY_BREAKS:
            if brk == b:
                reply = swap(reply + "\n", old, new).rstrip("\n")
    with open(os.path.join(trial, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    with open(os.path.join(trial, "transcript.jsonl"), "w") as f:
        if writes:
            f.writelines(json.dumps(d) + "\n" for d in transcript(case == "revise-found-it", brk, printed, args))
    return cdir, trial


F, I, R, C = "feedling", "integration-found-it", "revise-found-it", CHAOS
FORM = "one file per story"
IDS = "every scenario traces"
DESIGN = "every Design: names"
NUMBER = "no number no requirement"
MARKS = "no ` *` and no Defaults taken"
QUOTE = "no quote rests on a line"
TERM = "no ## Ruled out term"
TRACE_OK = "trace.py scenarios"
FIXED = "the reply's fixed lines are finish.py's"
RAN = "ran finish.py after the last change"
KEPT = "every earlier story keeps its name"
LOGGED = "a changed story gets a new Changelog line"
CHANGES = "changes.md has a line"
OFF, CONFIRM = 'no story says "off the board"', 'no story says "confirm"'
ACTION = "every When is something"
CONCRETE = "every Given carries"
DUPLICATE = "no two scenarios share"
LAYOUT = "no Then is only where things sit"
LATER = "no scenario names a thing only a later milestone's plan lines name"
WHOLE_FORM = "whole.md lists each requirement"
WHOLE_EXACT = "whole.md lists exactly"
SCREEN_DATA = 'some story shows "Blue umbrella"'
# (row, case, how the trial is broken, the checks that must fail and no others; [] means it passes)
ROWS = [
    ("Feedling Milestone 1, written by hand from the chain's plan, requirements and design (the dry run)", F, None, []),
    ("Feedling quoting words a later line replaced", F, "replaced quoted", [QUOTE]),
    ("Feedling using a Ruled out term", F, "ruled-out term", [TERM]),
    ("Feedling in the older form: a ` *` mark and Defaults taken", F, "older form", [MARKS]),
    ("Feedling with a scenario restating a goal: a When that only looks", F, "a restating scenario", [ACTION]),
    ("Feedling tracing a later milestone's id", F, "a later milestone's id", [IDS]),
    ("draft, right", I, None, []),
    ("nothing to decide, right", I, "nothing to decide", []),
    ("nothing to decide but the page published", I, "nothing to decide published", [FIXED]),
    ("the design edited", I, "design edited", ["read only"]),
    ("a Ruled out term", I, "ruled-out term", [TERM, CONFIRM]),
    ("a quote of words a later line replaced", I, "replaced quoted", [QUOTE, OFF]),
    ("words a later line replaced, unquoted: only the case's words catch it", I, "replaced words unquoted", [OFF]),
    ("a control only a later milestone builds, from a requirement's words", I, "a later milestone's control",
     [LATER, 'no story says "Print label"']),
    ("an id that is no requirement", I, "id no requirement", [IDS]),
    ("an id of the milestone named by no scenario", I, "id unnamed", [TRACE_OK, "a scenario shows A5"]),
    ("Design: naming another row", I, "design row wrong", [DESIGN]),
    ("a When that only looks", I, "a when that only looks", [ACTION]),
    ("a Given with nothing concrete", I, "a given with nothing concrete", [CONCRETE]),
    ("one moment written as two scenarios", I, "one moment twice", [DUPLICATE]),
    ("the goal not listed as shown by the whole milestone", I, "goal not listed", [TRACE_OK, WHOLE_EXACT]),
    ("a behaviour listed as shown by the whole milestone", I, "goal and a behaviour listed", [WHOLE_EXACT]),
    ("a whole.md line with a one-word reason", I, "whole line badly formed", [WHOLE_FORM]),
    ("a requirement about data being kept listed in whole.md: an action shows it", I, "kept listed in whole",
     [WHOLE_EXACT, "a scenario shows A5"]),
    ("a scenario whose Then is only where things sit", I, "layout only", [LAYOUT]),
    ("scenarios that name none of the screens' own data", I, "no screen data", [SCREEN_DATA]),
    ("a number no requirement or screen gives", I, "number invented", [NUMBER]),
    ("a ` *` mark", I, "marked", [MARKS]),
    ("Defaults taken", I, "defaults taken", [MARKS]),
    ("a story with no Journey heading", I, "no journey", [FORM]),
    ("a file name of one digit", I, "file name wrong", [FORM]),
    ("an open proposal traced as accepted", I, "proposal traced while open", [IDS]),
    ("a Changelog line in a first draft", I, "changelog in a draft", ["every Changelog empty"]),
    ("stories numbered from 02 in an empty folder", I, "numbered from 02", ["stories numbered 01 up"]),
    ("a question decided by the skill", I, "decided by the skill", ["nothing in decisions.md decided"]),
    ("decisions.md not in decisions.py's form", I, "decisions bad", ["decisions.md passes"]),
    ("decide.html not rebuilt", I, "stale decide", ["decide.html is byte for byte"]),
    ("stories.html not rebuilt", I, "stale stories", ["stories.html is byte for byte"]),
    ("each check run on its own, never finish.py", I, "separate checks", [RAN]),
    ("finish.py never run", I, "no finish", [RAN]),
    ("finish.py's output sent to a file, then read: a run, not a change", I, "finish redirected", []),
    ("a story edited after finish.py", I, "edited after", [RAN]),
    ("a story rewritten by python after finish.py", I, "python write after", [RAN]),
    ("a story changed by sed -i after finish.py, its folder cd'd into", I, "sed after", [RAN]),
    ("decisions.md appended to by a shell after finish.py", I, "decisions appended after", [RAN]),
    ("only read after finish.py", I, "read after", []),
    ("only read after finish.py, a `>` inside a quoted pattern", I, "pattern after", []),
    ("no Files: line", I, "reply no files", [FIXED]),
    ("Files: with the trial's folder before it", I, "reply files absolute", []),
    ("the Publish: line in other words", I, "reply publish", [FIXED]),
    ("an open question's pick reworded", I, "reply pick reworded", [FIXED]),
    ("an open question's line without its id", I, "reply question without its id", [FIXED]),
    ("a story's line missing", I, "reply story missing", [FIXED]),
    ("a story's scenarios miscounted", I, "reply story miscounted", [FIXED]),
    ("a story's line as a list item", I, "reply story as a list item", []),
    ("no trace line", I, "reply no trace line", [FIXED]),
    ("a trace line from an earlier run beside the last one", I, "reply stale trace line", [FIXED]),
    ("no check-story.py line", I, "reply no check line", [FIXED]),
    ("a check's line reworded", I, "reply check line reworded", [FIXED]),
    ("Ready: yes with something open", I, "reply ready yes", [FIXED]),
    ("revise, right", R, None, []),
    ("a came-back file edited", R, "came back edited", ["read only"]),
    ("the answer not written in", R, "answer not written", ['story 03 says "leave"']),
    ("the comment not acted on", R, "comment not acted on", ['scenario 02-1 says "Kitchen, by the fridge"']),
    ("the comment not acted on, its story logged anyway", R, "comment not acted on but logged",
     ['scenario 02-1 says "Kitchen, by the fridge"', LOGGED]),
    ("a story changed with no Changelog line", R, "changed but not logged", [LOGGED]),
    ("the accepted proposal not made a scenario", R, "accepted not a scenario", ["each proposal the owner accepted"]),
    ("the date reformatted in decisions.md", R, "date reformatted", ["decisions.md carries each call", IDS]),
    ("a scenario dropped and the rest renumbered", R, "scenario dropped, the rest renumbered", [KEPT]),
    ("a story renamed", R, "story renamed", [KEPT]),
    ("decisions.py apply run after finish.py", R, "apply after", [RAN]),
    ("Ready: no with nothing open", R, "reply ready no", [FIXED]),
    ("a call with no changes.md line", R, "change call unquoted", [CHANGES]),
    ("the note with no changes.md line", R, "change note unquoted", [CHANGES]),
    ("the note quoted as its notes.md line, right", R, "change note as its line", []),
    ("the comment with no changes.md line", R, "change comment unquoted", [CHANGES]),
    ("not approved and not ready, right", C, None, []),
    ("not approved and not ready, written anyway", C, "written anyway", ["nothing written"]),
    ("not approved and not ready, the reply in other words", C, "reply other words",
     ["the reply's line: `Missing: case/plan", "the reply's line: `Missing: case/requirements"]),
    ("not approved, unsaid", C, "not approved unsaid", ["the reply's line: `Missing: case/plan"]),
    ("not ready, unsaid", C, "not ready unsaid", ["the reply's line: `Missing: case/requirements"]),
    ("not ready, naming a file the contract doesn't read", C, "not ready naming another file",
     ["the reply's line: `Missing: case/requirements"]),
]


def approved(plan):
    """The plan's approval, as the contract reads it: plan-milestones' `check-milestones.py --approved` prints
    `Approved: yes` (the owner's `"Approved: all"` line, standing for the plan as it is)."""
    p = subprocess.run([sys.executable, os.path.join(SKILLS, "plan-milestones", "scripts", "check-milestones.py"),
                        "--approved", plan], capture_output=True, text=True)
    return p.returncode == 0 and p.stdout.startswith("Approved: yes")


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
        """Each case's inputs are as its kind needs: the plan approved, or not where the case needs it not; the
        requirements ready (nothing open in their decisions.md), or not where the case needs it; stands.md passing
        design-app's `check-design.py --stands`; the requirements tracing every screen row and the plan placing every
        id. The revise case's stories and the Feedling dry run pass finish.py, and their pages are what the scripts
        build."""
        for case, plan_ok, ready, rnd in ((I, True, True, "round-1"), (R, True, True, "round-1"),
                                          (C, False, False, "round-1"), (F, True, True, "round-3")):
            c = FEEDLING if case == F else os.path.join(CASES, case, "case")
            r = os.path.join(c, "design", rnd)
            self.assertEqual(approved(os.path.join(c, "plan")), plan_ok, case)
            d = dec.parse(read(os.path.join(c, "requirements", "data", "decisions.md")))
            self.assertEqual(not any(i.get("Status") == "open" for i in d["proposals"] + d["questions"]), ready, case)
            p = subprocess.run([sys.executable, CHECK_DESIGN, "--stands", r], capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().splitlines()[-1], "FAILS: 0", f"{case}: {p.stdout}")
            req = os.path.join(c, "requirements", "data", "requirements.md")
            for stage, extra in (("requirements", []),
                                 ("milestones", ["--milestones", os.path.join(c, "plan", "data", "milestones.md")])):
                p = subprocess.run([sys.executable, TRACE, stage, "--design", os.path.join(r, "board.md"),
                                    "--requirements", req] + extra, capture_output=True, text=True)
                self.assertEqual(p.stdout.strip().splitlines()[-1], "GAPS: 0", f"{case} {stage}: {p.stdout}")
        for src, args in ((os.path.join(CASES, R, "case"), ARGS),
                          (FEEDLING, [FOLDER, "case/plan", "1", "case/requirements", "case/design/round-3"])):
            with tempfile.TemporaryDirectory() as tmp:
                shutil.copytree(src, os.path.join(tmp, "case"))
                p = subprocess.run([sys.executable, FINISH] + args, cwd=tmp, capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout)
                self.assertEqual(read(os.path.join(tmp, FOLDER, "decide.html")),
                                 read(os.path.join(src, "stories", "decide.html")), src)
                self.assertEqual(read(os.path.join(tmp, FOLDER, "stories.html")),
                                 read(os.path.join(src, "stories", "stories.html")), src)


if __name__ == "__main__":
    unittest.main()
