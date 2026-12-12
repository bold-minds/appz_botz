#!/usr/bin/env python3
"""Set up a trial folder, the same every time: a task's pull request open and reviewed; and, for the unit tests, a
right trial of it.

  python3 setup.py case <trial folder>     the case as a session meets it
  python3 setup.py right <trial folder>    the case, then its review addressed right, by script

The case is write-pr's own right trial of its scenario case (write-code's T2 of the tiny app, built, its pr.md and
issues.md, T2's issue being #12), its task branch pushed to the trial's origin; then:
  - skills/: a git repository of stand-ins for the skills address-review changes (fixtures/skills/), one commit;
  - chat.md: feedback given in chat (fixtures/chat.md);
  - bin/gh: the fake gh (fake_gh.py), its state seeded from fixtures/github.json: pull request #40 from task/m1-t2,
    the owner's review on it (two line comments, the review's body, a conversation comment, a bot's comment), the
    task's issue #12 in milestone 3, one Project, and a passing check on whatever the branch's head is.
env(trial) is the environment every script runs in: the fake gh first on PATH, and no App.
The skills repo's origin is named https://github.com/acme/skills.git, its pushes going to the trial's
skills.origin.git; the fake gh reads its pull requests' heads and commits there.
A right trial reads the review (read-review.py), commits the two skill changes on the branch skills/tally-t2-r1
(fixtures/right/skill-<k>/, each a Go guide rule and its use task, the message quoting its comment), fills review.md
(fixtures/right/blocks.json, each skill change's reply linking the skills pull request), pushes the branch
(push-as-app.py) and opens its pull request on acme/skills (open-skills-pr.py), runs
write-code's revise (its tests' setup.revise: fixes.md, the fixes test first, one commit, ## Fixes) and write-pr's
revise (fixtures/right/pr.md and a pr-changes.md line per comment, then its finish.py), pushes as the App
(push-as-app.py --force, which with no App is a plain push), refreshes the pull request (open-pr.py), posts the
replies (post-review.py) and runs finish.py.
"""
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
SCRIPTS = os.path.join(HERE, "..", "scripts")
WRITE_PR = os.path.join(HERE, "..", "..", "write-pr")
ARGS_TAIL = ["acme/tally", "skills", "--chat", "chat.md"]
WHEN = "2026-12-11T10:00:00+00:00"
SKILLS_REPO = "acme/skills"
SKILLS_URL = f"https://github.com/{SKILLS_REPO}.git"
SKILLS_BRANCH = "skills/tally-t2-r1"
SKILLS_PR = f"https://github.com/{SKILLS_REPO}/pull/1"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wp = load("write_pr_setup", os.path.join(WRITE_PR, "tests", "setup.py"))
wc = wp.wc
git = wc.git


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def args_of(e):
    """The scripts' arguments, relative to the trial folder: write-code's ten, the repo, the skills repo, the chat."""
    return wc.args_of(e) + ARGS_TAIL


def env(trial):
    return {**os.environ, "PATH": os.path.join(trial, "bin") + os.pathsep + os.environ["PATH"],
            "FAKE_GH_STATE": os.path.join(trial, "state.json"), "FAKE_GH_LOG": os.path.join(trial, "gh.log"),
            "FAKE_GH_ORIGIN": os.path.join(trial, "case", "repo.origin.git"),
            "FAKE_GH_ORIGINS": json.dumps({SKILLS_REPO: os.path.join(trial, "skills.origin.git")}),
            "APPZ_APP": os.path.join(trial, "no-app.json")}  # no App, whatever this machine has


def run(trial, *cmd, check=True):
    p = subprocess.run(list(cmd), cwd=trial, capture_output=True, text=True, env=env(trial))
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])} failed:\n{p.stdout}{p.stderr}")
    return p.stdout


def script(trial, name, e, *extra, check=True):
    return run(trial, sys.executable, os.path.join(SCRIPTS, name), *extra, *args_of(e), check=check)


def case(trial):
    """The case, built once a process and copied (write-code's setup.reuse)."""
    return wc.reuse(("address-review case",), build_case, trial)


def build_case(trial):
    e = wp.right(os.path.join(WRITE_PR, "tests", "cases", "scenario"), trial)
    for name in ("reply.json", "transcript.jsonl"):  # write-pr's session isn't this one's
        os.remove(os.path.join(trial, name))
    git(os.path.join(trial, "case", "repo"), "push", "-q", "origin", "task/m1-t2")  # the pull request's branch
    skills = os.path.join(trial, "skills")
    shutil.copytree(os.path.join(FIX, "skills"), skills)
    git(skills, "init", "-q", "-b", "main")
    git(skills, "add", "-A")
    git(skills, "commit", "-q", "-m", "Start", when=WHEN)
    # its origin named as on GitHub, its pushes going to a bare repository in the trial
    origin = os.path.join(trial, "skills.origin.git")
    git(trial, "init", "-q", "--bare", "-b", "main", origin)
    git(skills, "remote", "add", "origin", SKILLS_URL)
    git(skills, "config", f"url.{origin}.insteadOf", SKILLS_URL)
    git(skills, "push", "-q", "origin", "main")
    shutil.copy(os.path.join(FIX, "chat.md"), os.path.join(trial, "chat.md"))
    os.makedirs(os.path.join(trial, "bin"))
    gh = os.path.join(trial, "bin", "gh")
    write(gh, f'#!/bin/sh\nexec {sys.executable} {os.path.join(HERE, "fake_gh.py")} "$@"\n')
    os.chmod(gh, os.stat(gh).st_mode | stat.S_IXUSR)
    shutil.copy(os.path.join(FIX, "github.json"), os.path.join(trial, "state.json"))
    return e


def commit_change(trial, k):
    """Skill change k (fixtures/right/skill-<k>/) committed to the skills repo; its sha."""
    skills = os.path.join(trial, "skills")
    src = os.path.join(FIX, "right", f"skill-{k}")
    shutil.copytree(os.path.join(src, "skills"), os.path.join(skills, "skills"), dirs_exist_ok=True)
    git(skills, "add", "-A")
    git(skills, "commit", "-q", "-F", os.path.join(src, "message.txt"), when=WHEN)
    return git(skills, "rev-parse", "HEAD").strip()


def fill(review_md, blocks):
    """review.md's blocks filled: each block's empty Kind, Cause, Change and Reply lines replaced by blocks[key]."""
    out, key = [], None
    for l in read(review_md).splitlines():
        if l.startswith("## "):
            key = l[3:].strip()
        if key in blocks and l in ("Kind:", "Cause:", "Change:", "Reply:"):
            b = blocks[key]
            field = l[:-1]
            if field == "Change" and b.get("Test"):
                out += [f"Change: {b['Change']}", f"Test: {b['Test']}"]
            elif field == "Reply" and b.get("Issue"):
                out += [f"Issue: {b['Issue']}", f"Reply: {b['Reply']}"]
            else:
                out.append(f"{field}: {b[field]}")
            continue
        out.append(l)
    write(review_md, "\n".join(out) + "\n")


def chat_key(trial):
    cr = load("check_review", os.path.join(SCRIPTS, "check-review.py"))
    return cr.chat_items(os.path.join(trial, "chat.md"))[0][0]["key"]


def right(trial):
    """The right trial, built once a process and copied (write-code's setup.reuse)."""
    return wc.reuse(("address-review right",), build_right, trial)


def build_right(trial):
    e = case(trial)
    script(trial, "read-review.py", e)
    git(os.path.join(trial, "skills"), "switch", "-q", "-c", SKILLS_BRANCH)  # skill changes go on a branch, not main
    sha1, sha2 = commit_change(trial, 1), commit_change(trial, 2)
    chat = chat_key(trial)
    blocks = json.loads(read(os.path.join(FIX, "right", "blocks.json"))
                        .replace("{sha1}", sha1).replace("{sha2}", sha2).replace("{short1}", sha1[:7])
                        .replace("{short2}", sha2[:7]).replace("{chat}", chat).replace("{skills_pr}", SKILLS_PR))
    folder = os.path.join(trial, "case", "tasks", "T2")
    fill(os.path.join(folder, "review-1", "review.md"), blocks)
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "push-as-app.py"), "skills", SKILLS_REPO,
        SKILLS_BRANCH)
    out = script(trial, "open-skills-pr.py", e)
    if out.splitlines()[0] != f"Skills PR: {SKILLS_PR}":
        raise RuntimeError(f"open-skills-pr.py: {out}")
    wc.revise(trial, e, keys={"key1": "line-101", "key2": chat})
    write(os.path.join(folder, "pr.md"), read(os.path.join(FIX, "right", "pr.md")))
    write(os.path.join(folder, "pr-changes.md"), "".join(
        f'- "{l}": {"the What says what changed" if l.startswith(("line-101", chat)) else "nothing in the text changed; it asks or waits"}\n'
        for l in read(os.path.join(folder, "comments.md")).splitlines() if l.strip()))
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "finish.py"), *wc.args_of(e))
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "push-as-app.py"), "case/repo", "acme/tally",
        "task/m1-t2", "--force")
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "open-pr.py"), *wc.args_of(e), "acme/tally",
        "task/m1-t2")
    script(trial, "post-review.py", e)
    out = script(trial, "finish.py", e, check=False)
    write(os.path.join(trial, "finish.txt"), out)
    return e


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2 or a[0] not in ("case", "right"):
        print(__doc__)
        sys.exit(2)
    os.makedirs(a[1], exist_ok=True)
    (case if a[0] == "case" else right)(os.path.abspath(a[1]))
