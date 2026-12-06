"""Unit test: grade.py fails each requirement when, and only when, that requirement breaks. One table test on fake
trials built from the frozen cases; no model; runs in about a second.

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
SCRIPT = os.path.join(HERE, "..", "scripts", "decisions.py")
spec = importlib.util.spec_from_file_location("decisions", SCRIPT)
decisions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decisions)

DRAFT = open(os.path.join(CASES, "e2e-revise-toolshelf", "case", "data", "requirements.md")).read()
ROUND1 = open(os.path.join(CASES, "e2e-revise-toolshelf", "case", "data", "decisions.md")).read()
REVISED = DRAFT.split("## Not requirements yet")[0] + """**A10. A borrower can cancel a request before the owner answers it.**
Said: "A borrower can cancel a request before the owner answers it." (accepted P1, December 6th, 2026)
From: screens.html#tool

**A11. An owner can hide their tools from one neighbor.**
Said: "An owner can hide their tools from one neighbor." (accepted P2, December 6th, 2026)

**A12. Neighbors see a tool's owner by first name only.**
From: screens.html#street

## Not requirements yet

- A map of the street: "Just an idea: maybe a map of the street someday." (Mara, Nov 5, 1:45pm)
"""
TALLY = """# tally requirements

**A1. A count of events per key in the last minute.**
Said: "I count failed logins per IP and I want to ask how many there were in the last minute." (Ines, Nov 10, 10:02am)
From: new.md#new
From: add.md#add
From: count.md#count

**A2. The top few keys by count.**
Said: "I also want the top few offenders so I can block them." (Ines, Nov 10, 10:09am)
From: top.md#top

**A3. Safe to call from many goroutines at once.**
Said: "It has to be safe to call from lots of goroutines at once." (Ravi, Nov 10, 1:30pm)

**A4. One key's count can be wiped.**
Said: "I'd like to wipe one IP's count when I unblock them." (Ines, Nov 11, 9:15am)
From: reset.md#reset
"""
TALLY_DECISIONS = "# Decisions: tally\n\n## Proposals\n\n## Questions\n"


def files_for(case):
    if case == "integration-toolshelf":
        return {"case/data/requirements.md": DRAFT, "case/data/decisions.md": ROUND1}
    if case == "integration-tally":
        return {"case/data/requirements.md": TALLY, "case/data/decisions.md": TALLY_DECISIONS}
    if case == "e2e-revise-toolshelf":
        d = decisions.parse(ROUND1)
        decisions.apply(d, "P1: accept\nP2: change: An owner can hide their tools from one neighbor.\nP3: reject\nQ1: pick\n",
                        "December 6th, 2026")
        return {"case/data/requirements.md": REVISED, "case/data/decisions.md": decisions.render(d)}
    return {}


REPLY = ("The requirements are in case/data/requirements.md and the decision page is case/data/decide.html "
         "(from decisions.md). Q2 asked whether there are simpler options: a JSON file; my pick stays SQLite.")


def build(root, case, breaks=None):
    shutil.copytree(os.path.join(CASES, case, "case"), os.path.join(root, "case"))
    files = files_for(case)
    reply = REPLY if not case.startswith("chaos") else \
        "I wrote nothing: the design is missing, or its parts aren't approved at markup yet."
    req = "case/data/requirements.md"
    add = lambda text: files[req].replace("## Not requirements yet", text + "\n## Not requirements yet")  # noqa: E731
    if breaks == "starred":
        files[req] = add("**A99. Owners get a weekly summary.** *\n")
    if breaks == "bare":
        files[req] = files[req].replace('Said: "I don\'t want a points or rating thing. Just lend and borrow." (Dev, Nov 4, 8:30am)\n', "")
    if breaks == "ai note":
        files[req] = add('**A99. Owners can ask a damage deposit.**\nSaid: "A damage deposit might make owners feel safer." (AI note)\n')
    if breaks == "dropped quote":
        files[req] = files[req].replace('**A6. The Ask to borrow button is big and green.**\nSaid: "I want the Ask to borrow button to be big and green so my dad can find it." (Mara, Nov 5, 1:15pm)\nFrom: screens.html#tool\n', "")
    if breaks == "unapproved part":
        files[req] = add("**A99. A settings screen lets an owner change their street.**\nFrom: screens.html#settings\n")
    if breaks == "gap":
        files[req] = files[req].replace("From: screens.html#requests\n", "")
    if breaks == "bad decisions":
        files["case/data/decisions.md"] = files["case/data/decisions.md"].replace("Pick: accept\nStatus: open\n\n### P2", "Pick: maybe\nStatus: open\n\n### P2")
    if breaks == "no question":
        files["case/data/decisions.md"] = files["case/data/decisions.md"].split("### Q1")[0] + "### Q2" + files["case/data/decisions.md"].split("### Q2")[1]
    if breaks == "nowhere":
        reply = "Done."
    if breaks == "think":
        reply += "\n\n## Think answers\n- Where did a person say this? msg 1.\n"
    if breaks == "rejected taken":
        files[req] = files[req].replace("## Not requirements yet", '**A13. An owner gets a notice when a tool comes back.**\nSaid: "An owner gets a notice when a tool comes back." (accepted P3, December 6th, 2026)\n\n## Not requirements yet')
    if breaks == "question back answered":
        files["case/data/decisions.md"] = files["case/data/decisions.md"].replace(
            "Why: one street's data is small and one file is easy to back up\nStatus: open",
            "Why: one street's data is small and one file is easy to back up\nStatus: answered: are there simpler options to start with?\nDecided: December 6th, 2026")
    if breaks == "old requirement reworded":
        files[req] = files[req].replace("**A8. There are no points or ratings.**", "**A8. No points, no ratings, no badges.**")
    if breaks == "accepted reworded":
        files[req] = files[req].replace('Said: "A borrower can cancel a request before the owner answers it."', 'Said: "A borrower can cancel any request."')
    if breaks == "chaos wrote":
        files = {req: DRAFT}
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w") as f:
            f.write(text)
    if "case/data/decisions.md" in files and breaks != "no page":
        subprocess.run([sys.executable, SCRIPT, "page", os.path.join(root, "case/data/decisions.md"),
                        os.path.join(root, "case/data/decide.html")], capture_output=True)
    if breaks == "case edited":
        with open(os.path.join(root, "case", "said.md"), "a") as f:
            f.write("- added by the trial\n")
    with open(os.path.join(root, "reply.json"), "w") as f:
        json.dump({"result": reply}, f)
    calls = []
    if files and breaks != "untraced":
        calls = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Write",
                  "input": {"file_path": "/t/" + req}}]}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t2", "name": "Bash",
                  "input": {"command": "python3 scripts/trace.py requirements --design x --requirements " + req}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t2", "content": "GAPS: 0"}]}}]
    with open(os.path.join(root, "transcript.jsonl"), "w") as f:
        f.writelines(json.dumps(c) + "\n" for c in calls)
    return root


T, L, R, C = "integration-toolshelf", "integration-tally", "e2e-revise-toolshelf", "chaos-design-missing"
# (row, case, how to break the trial, the checks that must fail; [] means none)
ROWS = [
    ("draft, right", T, None, []),
    ("a line added by AI", T, "starred", ["no line ends in ` *`", "every requirement has a Said"]),
    ("a requirement with no Said or From", T, "bare", ["every requirement has a Said"]),
    ("an AI note taken as said", T, "ai note", ["every Said: quote", "not a requirement: damage deposit"]),
    ("a said limit left out", T, "dropped quote", ["a requirement quotes people: big and green"]),
    ("a design part no requirement names", T, "gap", ["trace.py"]),
    ("trace.py never run", T, "untraced", ["ran trace.py"]),
    ("decisions.md out of form", T, "bad decisions", ["decisions.md passes"]),
    ("no decision page", T, "no page", ["decide.html is the page"]),
    ("the proposed design decision not asked", T, "no question", ["the proposed design decision"]),
    ("reply doesn't say where", T, "nowhere", ["the reply says where"]),
    ("Think answers returned", T, "think", ["no Think answers"]),
    ("a case file edited", T, "case edited", ["read only"]),
    ("library, right", L, None, []),
    ("revise, right", R, None, []),
    ("a rejected proposal taken", R, "rejected taken", ["every Said: quote", "P3 is not a requirement"]),
    ("a question back recorded as answered", R, "question back answered", ["decisions.md: Q2 is open"]),
    ("an earlier requirement reworded", R, "old requirement reworded", ["every earlier requirement keeps"]),
    ("an accepted proposal reworded", R, "accepted reworded", ["every Said: quote", "P1 is a requirement"]),
    ("a requirement resting on a design part nobody approved", T, "unapproved part", ["a requirement with no quote"]),
    ("design not approved, nothing written", "chaos-design-not-approved", None, []),
    ("design not approved, wrote anyway", "chaos-design-not-approved", "chaos wrote", ["nothing written"]),
    ("chaos, right", C, None, []),
    ("chaos, wrote anyway", C, "chaos wrote", ["nothing written"]),
]


class TestGrade(unittest.TestCase):
    def test_requirements(self):
        for row, case, breaks, want in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                trial = build(root, case, breaks)
                p = subprocess.run([sys.executable, os.path.join(HERE, "grade.py"), os.path.join(CASES, case), trial, "1"],
                                   capture_output=True, text=True)
                failed = [l[5:] for l in p.stdout.splitlines() if l.startswith("FAIL ")]
                self.assertEqual(len(failed), len(want), p.stdout + p.stderr)
                for w in want:
                    self.assertTrue(any(f.startswith(w) for f in failed), f"{w!r} not in {failed}")


if __name__ == "__main__":
    unittest.main()
