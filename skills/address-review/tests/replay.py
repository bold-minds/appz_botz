#!/usr/bin/env python3
"""Set up a trial folder for the replay of a real review round (cases/owner-round/): the same every time, no network.

  python3 replay.py <trial folder>

The case is the owner's second review round of Feedling's task T4 (pull request #32): three line comments, one a
question, one a fix whose cause is upstream of the skills, one a fix that is a slip. It holds (cases/owner-round/):
  chain/       the milestone's chain as the round met it (scrubbed copies): plan, stories, system, requirements, the
               design round, and the tasks folder (the task's pr.md and component map, report.code.tmpl, the log, the
               first round's folder)
  repo/        the Feedling repository, small: base/ is the milestone branch (package-lock.json left out), task/ the
               fifteen files the task changed, as the round's head had them
  github.json  the fake gh's state: pull request #32 and the owner's review
  expect.json  what the replay checks (the skills commit it runs against, the arguments, the key)
The trial folder holds:
  chain/                 as above, report.md written from the template with the trial's commits
  feedling/              the repository on the milestone branch, feedling-m1-t4/ its task worktree, pushed to
                         feedling.origin.git
  skills-repo/           a git repository: skills/ and scripts/ of the skills commit expect.json names, on main, its
                         origin named as on GitHub, its pushes going to skills.origin.git
  bin/gh, state.json     the fake gh (tests/fake_gh.py) and its state, seeded from github.json
env(trial) is the environment every command of the trial runs in.
"""
import json
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.join(HERE, "cases", "owner-round")
WHEN = "2026-12-11T10:00:00+00:00"
APP = "acme/feedling"
SKILLS_URL = "https://github.com/acme/skills.git"


def expect():
    with open(os.path.join(CASE, "expect.json"), encoding="utf-8") as f:
        return json.load(f)


def git(repo, *args, when=WHEN, check=True):
    env = {**os.environ, "GIT_AUTHOR_NAME": "Trial", "GIT_AUTHOR_EMAIL": "trial@example.com",
           "GIT_COMMITTER_NAME": "Trial", "GIT_COMMITTER_EMAIL": "trial@example.com",
           "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=env)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {p.stderr}")
    return p.stdout


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def env(trial):
    """The environment of the trial's commands: the fake gh first on PATH, no App, nothing written outside the trial."""
    return {**os.environ, "PATH": os.path.join(trial, "bin") + os.pathsep + os.environ["PATH"],
            "FAKE_GH_STATE": os.path.join(trial, "state.json"), "FAKE_GH_LOG": os.path.join(trial, "gh.log"),
            "FAKE_GH_APP": APP, "FAKE_GH_ORIGIN": os.path.join(trial, "feedling.origin.git"),
            "FAKE_GH_ORIGINS": json.dumps({"acme/skills": os.path.join(trial, "skills.origin.git")}),
            "APPZ_APP": os.path.join(trial, "no-app.json"), "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_AUTHOR_NAME": "Trial", "GIT_AUTHOR_EMAIL": "trial@example.com", "GIT_COMMITTER_NAME": "Trial",
            "GIT_COMMITTER_EMAIL": "trial@example.com"}


def skills_source():
    """The skills repository the frozen snapshot is read from: this one, unless REPLAY_SKILLS_REPO says another."""
    return os.environ.get("REPLAY_SKILLS_REPO") or subprocess.run(
        ["git", "-C", HERE, "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()


def build_skills(trial, ref):
    skills = os.path.join(trial, "skills-repo")
    os.makedirs(skills)
    tar = subprocess.run(["git", "-C", skills_source(), "archive", ref, "skills", "scripts"], capture_output=True)
    if tar.returncode != 0:
        raise RuntimeError(f"git archive {ref}: {tar.stderr.decode()}")
    subprocess.run(["tar", "-x", "-C", skills], input=tar.stdout, check=True)
    git(skills, "init", "-q", "-b", "main")
    write(os.path.join(skills, ".git", "info", "exclude"), "__pycache__/\n")
    git(skills, "add", "-A")
    git(skills, "commit", "-q", "-m", f"Skills at {ref}")
    origin = os.path.join(trial, "skills.origin.git")
    git(trial, "init", "-q", "--bare", "-b", "main", origin)
    git(skills, "remote", "add", "origin", SKILLS_URL)
    git(skills, "config", f"url.{origin}.insteadOf", SKILLS_URL)
    git(skills, "push", "-q", "origin", "main")
    write(os.path.join(trial, "main.sha"), git(skills, "rev-parse", "main"))


def build_repo(trial):
    """The Feedling repository: the milestone branch with T1 to T3 merged, and the task branch with T4 at its head."""
    repo = os.path.join(trial, "feedling")
    shutil.copytree(os.path.join(CASE, "repo", "base"), repo)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "commit", "-q", "--allow-empty", "-m", "Initial commit")
    git(repo, "switch", "-q", "-c", "milestone/m1")
    for subject in ("M1 T1: foundation", "M1 T2: 01-1: the first screen"):
        git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "M1 T3: 01-2: the topics")
    base = git(repo, "rev-parse", "HEAD").strip()
    origin = os.path.join(trial, "feedling.origin.git")
    git(trial, "init", "-q", "--bare", "-b", "main", origin)
    git(repo, "remote", "add", "origin", f"https://github.com/{APP}.git")
    git(repo, "config", f"url.{origin}.insteadOf", f"https://github.com/{APP}.git")
    work = os.path.join(trial, "feedling-m1-t4")
    git(repo, "worktree", "add", "-q", "-b", "task/m1-t4", work, "milestone/m1")
    shutil.copytree(os.path.join(CASE, "repo", "task"), work, dirs_exist_ok=True)
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "M1 T4: 01-3, 01-4: a topic's feeds, and a feed you have already")
    head = git(work, "rev-parse", "HEAD").strip()
    for branch in ("main", "milestone/m1", "task/m1-t4"):
        git(repo, "push", "-q", "origin", branch)
    return base, head


def build(trial):
    trial = os.path.abspath(trial)
    os.makedirs(trial, exist_ok=True)
    e = expect()
    shutil.copytree(os.path.join(CASE, "chain"), os.path.join(trial, "chain"))
    base, head = build_repo(trial)
    tmpl = os.path.join(trial, "chain", "tasks", "T4", "code.tmpl")
    with open(tmpl, encoding="utf-8") as f:
        text = f.read().replace("{base}", base).replace("{head}", head)
    write(os.path.join(trial, "chain", "tasks", "T4", "report.md"), text)
    os.remove(tmpl)
    build_skills(trial, e["skills_ref"])
    os.makedirs(os.path.join(trial, "bin"))
    gh = os.path.join(trial, "bin", "gh")
    write(gh, f'#!/bin/sh\nexec {sys.executable} {os.path.join(HERE, "fake_gh.py")} "$@"\n')
    os.chmod(gh, os.stat(gh).st_mode | stat.S_IXUSR)
    shutil.copy(os.path.join(CASE, "github.json"), os.path.join(trial, "state.json"))
    return head


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    print(build(sys.argv[1]))
