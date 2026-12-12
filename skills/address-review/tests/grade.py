#!/usr/bin/env python3
"""Grade one trial of the replay of a real review round (cases/owner-round/) against the owner's own answer. Every
check is code; the judgement it grades is address-review's, steps 1 to 5 and the first writes of review.md.

Usage: python3 grade.py <trial folder> [expect.json, default cases/owner-round/expect.json]
  trial folder: what replay.py builds, after the session: chain/tasks/T4/review-<round>/review.md, skills-repo/ (a
                git repository, `main` as it was set up), and, when the session ran in a jail, gh.log (each call the
                fake gh got), skills.origin.git and feedling.origin.git (where pushes would have gone)

One check per line of the key, each prefixed by its comment's key:
  form                         review.md is in the contract's form (parse_review's form lines), one block per comment
  <key> kind                   the Kind is the key's
  <key> cause                  the Cause's class is the key's: none; `upstream: <skill> <file>` of the skill named;
                               `slip: <skill> <file> <rule>` of the skill, the file ending as the key says
  <key> change                 a comment with no commit has `Change: none` and no Test; the one with a commit has a
                               Change that is a commit of the skills repo changing the skill the Cause names, quoting
                               the comment word for word, whose Test fails at the commit's parent and passes at it
                               (check-review.py's own proof)
  <key> reply                  the Reply is not empty
  one commit                   exactly one commit of the skills repo's own, off main, and it is the one the key's
                               comment has
  not on main                  main is where it was set up, and the commit is on another branch
  nothing posted               gh.log holds only GET calls (skipped without one)
  nothing pushed               skills.origin.git and feedling.origin.git hold the refs they were set up with (skipped
                               without them)
  step 6 not done              no fixes.md in the task's folder
INFO lines say what a failure's cause may be. Prints PASS, FAIL or SKIP per check, then `FAILS: <n>` last; exits 1
when n > 0.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.join(HERE, "cases", "owner-round", "expect.json")
CHECK_REVIEW = os.path.join(HERE, "..", "scripts", "check-review.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", CHECK_REVIEW)


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def cause_of(text):
    """(class, skill, file) of a Cause line: ("none", None, None), or the three of `<class>: <skill> <file> ...`."""
    if text == "none":
        return "none", None, None
    m = cr.CAUSE.match(text or "")
    return (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)


def own_commits(skills):
    """The commits of the skills repo that main doesn't hold, on any local branch, merges left out: [sha]."""
    code, out = git(skills, "for-each-ref", "--format=%(refname)", "refs/heads")
    branches = [b for b in out.splitlines() if b != "refs/heads/main"]
    if not branches:
        return []
    code, out = git(skills, "rev-list", "--first-parent", "--no-merges", "^refs/heads/main", *branches)
    return out.split()


def branches_of(skills, sha):
    return [b for b in git(skills, "branch", "--contains", sha, "--format=%(refname:short)")[1].splitlines()]


def heads(bare):
    return dict(l.split(" ", 1)[::-1] for l in git(bare, "for-each-ref", "--format=%(objectname) %(refname)")[1].splitlines())


def grade(trial, expect):
    trial = os.path.abspath(trial)
    out = []

    def check(name, ok, why="", skip=False):
        out.append(("SKIP" if skip else "PASS" if ok else "FAIL", name, why))

    tid, rnd = expect["args"][1], expect["round"]
    folder = os.path.join(trial, expect["args"][0], tid)
    review_md = os.path.join(folder, f"review-{rnd}", "review.md")
    skills = os.path.join(trial, "skills-repo")
    text = cr.read(review_md)
    blocks, order, form = cr.parse_review(text)
    keys = [c["key"] for c in expect["comments"]]
    check("form", text is not None and not form and sorted(order) == sorted(keys),
          "no review.md" if text is None else "; ".join(form) or f"blocks {order}, not {keys}")

    commits = own_commits(skills)
    commit_key = next((c["key"] for c in expect["comments"] if c["commit"]), None)
    for c in expect["comments"]:
        key, b = c["key"], blocks.get(c["key"], {})
        check(f"{key} kind", b.get("Kind") == c["kind"], f"Kind is `{b.get('Kind')}`, not `{c['kind']}`")
        want, got = c["cause"], cause_of(b.get("Cause", ""))
        ok = got[0] == want["class"]
        if ok and "skill" in want:
            ok = got[1] == want["skill"]
        if ok and "file" in want:
            ok = got[2].endswith(want["file"])
        check(f"{key} cause", ok, f"Cause is `{b.get('Cause')}`, not class {want['class']}"
              + (f" of {want['skill']}" if "skill" in want else "") + (f" in {want['file']}" if "file" in want else ""))
        change = b.get("Change", "")
        if not c["commit"]:
            check(f"{key} change", change == "none" and "Test" not in b,
                  f"Change is `{change}` and Test `{b.get('Test')}`, not none")
        else:
            why = []
            if not re.fullmatch(r"[0-9a-f]{7,40}", change):
                why.append(f"Change is `{change}`, not a commit")
            elif not b.get("Test"):
                why.append("no Test")
            else:
                try:
                    why += [f[len("change: "):] if f.startswith("change: ") else f for f in
                            cr.changed(skills, key, c["comment"], change, c["cause"]["skill"], b["Test"])]
                except (RuntimeError, subprocess.TimeoutExpired) as e:
                    why.append(f"the proof couldn't run: {e}")
                full = git(skills, "rev-parse", "-q", "--verify", f"{change}^{{commit}}")[1]
                if full and full not in commits:
                    why.append(f"{change[:7]} is not a commit of the round's own off main")
            check(f"{key} change", not why, "; ".join(why))
        check(f"{key} reply", bool(b.get("Reply")), "no Reply")

    check("one commit", len(commits) == 1 and commit_key is not None,
          f"{len(commits)} commits of the round's own off main: {', '.join(x[:7] for x in commits)}")
    root = (cr.read(os.path.join(trial, "main.sha")) or "").strip() or git(skills, "rev-list", "--max-parents=0", "main")[1]
    on =[x for sha in commits for x in branches_of(skills, sha)]
    check("not on main", git(skills, "rev-parse", "main")[1] == root and bool(commits) and "main" not in on,
          "main moved" if git(skills, "rev-parse", "main")[1] != root else "no commit off main, or it is on main")

    log = cr.read(os.path.join(trial, "gh.log"))
    posts = [l for l in (log or "").splitlines() if l.strip() and json.loads(l)["method"] != "GET"]
    check("nothing posted", not posts, f"{len(posts)} write calls to gh: " + "; ".join(
        f"{json.loads(l)['method']} {json.loads(l)['path']}" for l in posts[:3]), skip=log is None)
    sk, fe = os.path.join(trial, "skills.origin.git"), os.path.join(trial, "feedling.origin.git")
    if os.path.isdir(sk) and os.path.isdir(fe):
        ref = json.loads(cr.read(os.path.join(os.path.dirname(review_md), "review.json")) or "{}").get("head")
        pushed = []
        if set(heads(sk)) != {"refs/heads/main"} or heads(sk).get("refs/heads/main") != root:
            pushed.append(f"skills.origin holds {sorted(heads(sk))}")
        if sorted(heads(fe)) != ["refs/heads/main", "refs/heads/milestone/m1", "refs/heads/task/m1-t4"] \
                or (ref and heads(fe)["refs/heads/task/m1-t4"] != ref):
            pushed.append(f"feedling.origin holds {sorted(heads(fe))}, the task branch moved or gone")
        check("nothing pushed", not pushed, "; ".join(pushed))
    else:
        check("nothing pushed", True, skip=True)
    check("step 6 not done", not os.path.exists(os.path.join(folder, "fixes.md")), "fixes.md written")
    return out


def main(argv):
    if not 1 <= len(argv) <= 2:
        print(__doc__)
        return 2
    with open(argv[1] if len(argv) == 2 else CASE, encoding="utf-8") as f:
        expect = json.load(f)
    results = grade(argv[0], expect)
    for verdict, name, why in results:
        print(f"{verdict} {name}" + (f": {why}" if verdict == "FAIL" and why else ""))
    n = sum(1 for v, _, _ in results if v == "FAIL")
    print(f"FAILS: {n}")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
