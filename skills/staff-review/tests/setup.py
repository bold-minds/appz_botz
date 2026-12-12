#!/usr/bin/env python3
"""Set up a trial folder, the same every time: a task's pull request open as a draft, the owner not asked; and, for
the unit tests, a right trial of its staff review.

  python3 setup.py case <trial folder>     the case as a session meets it
  python3 setup.py right <trial folder>    the case, then its staff review done right, by script (no App)

The case is address-review's case (write-pr's right trial of its scenario case, T2 of the tiny app, its branch pushed
to the trial's origin, the fake gh on PATH), with GitHub's state seeded from fixtures/github.json instead: pull request
#40 from task/m1-t2, a draft, no comment, no review, nobody asked; T2's issue #12 in milestone 3; one Project; a
passing check on whatever the branch's head is.
A right trial runs brief.py, puts the reviewer's answer (fixtures/findings.md, on the pull request's head: a finding on
a line of the diff, one on a file, one on a line outside the diff, one on the change as a whole) in staff/findings.md,
then address-review --staff: read-review.py (from findings.md; nothing on the pull request), review.md filled
(fixtures/blocks.json: a one-off slip and an upstream gap asked, both fixes, a later and a question), write-code's
revise (its tests' setup.revise), write-pr's revise (address-review's fixtures/right/pr.md, then the staff line and
its question, SUMMARY) and its finish.py, push-as-app.py --force, open-pr.py, post-review.py (no reply posted; the
later's issue) and finish.py; then open-pr.py --ready. `app`, a running fake App (write-pr's fake_app.FakeApp), makes
every GitHub write the App's.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
SCRIPTS = os.path.join(HERE, "..", "scripts")
SKILLS = os.path.join(HERE, "..", "..")
ADDRESS = os.path.join(SKILLS, "address-review")
WRITE_PR = os.path.join(SKILLS, "write-pr")
REPO = "acme/tally"
# write-pr's staff line for the right trial's round, and its one question for the owner
SUMMARY = ("Staff review: 4 findings, 2 fixed, 1 kept as is, 1 later.\n- The usage words now sit in a JSON file the "
           "commands embed. Should the tech design say where an app's words live? Pick: yes, in data files the code "
           "reads.\n")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ar = load("address_review_setup", os.path.join(ADDRESS, "tests", "setup.py"))
wc, git, read, write = ar.wc, ar.git, ar.read, ar.write
fake_app = load("fake_app", os.path.join(WRITE_PR, "tests", "fake_app.py"))


def args_of(e):
    """The scripts' arguments, relative to the trial folder: write-code's ten and the repository."""
    return wc.args_of(e) + [REPO]


def env(trial, app=None):
    return {**ar.env(trial), **(app.env() if app else {})}


def run(trial, *cmd, app=None, check=True):
    p = subprocess.run(list(cmd), cwd=trial, capture_output=True, text=True, env=env(trial, app))
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])} failed:\n{p.stdout}{p.stderr}")
    return p.stdout


def script(trial, name, e, *extra, app=None, check=True):
    return run(trial, sys.executable, os.path.join(SCRIPTS, name), *extra, *args_of(e), app=app, check=check)


def address(trial, name, e, app=None, check=True):
    return run(trial, sys.executable, os.path.join(ADDRESS, "scripts", name), *args_of(e), "--staff", app=app,
               check=check)


def state(trial):
    return json.loads(read(os.path.join(trial, "state.json")))


def save(trial, s):
    write(os.path.join(trial, "state.json"), json.dumps(s))


def case(trial):
    e = ar.case(trial)
    shutil.copy(os.path.join(FIX, "github.json"), os.path.join(trial, "state.json"))
    return e


def head(trial):
    return git(os.path.join(trial, "case", "repo.origin.git"), "rev-parse", "refs/heads/task/m1-t2").strip()


def answer(trial, text=None):
    """The reviewer's answer, on the pull request's head, in staff/findings.md."""
    text = (text or read(os.path.join(FIX, "findings.md"))).replace("{sha}", head(trial))
    write(os.path.join(trial, "case", "tasks", "T2", "staff", "findings.md"), text)


def right(trial, app=None):
    """The right trial; with no App, built once a process and copied (write-code's setup.reuse). With an App, every
    GitHub write lands in that App's own record, so it is built each time."""
    if app is None:
        return wc.reuse(("staff-review right",), build_right, trial)
    return build_right(trial, app)


def build_right(trial, app=None):
    e = case(trial)
    script(trial, "brief.py", e)
    answer(trial)
    address(trial, "read-review.py", e, app=app)
    folder = os.path.join(trial, "case", "tasks", "T2")
    rounds = sorted(d for d in os.listdir(folder) if d.startswith("review-"))
    ar.fill(os.path.join(folder, rounds[-1], "review.md"), json.loads(read(os.path.join(FIX, "blocks.json"))))
    wc.revise(trial, e, keys={"key1": "staff-1", "key2": "staff-2"})
    write(os.path.join(folder, "pr.md"), read(os.path.join(ADDRESS, "tests", "fixtures", "right", "pr.md")).rstrip("\n")
          + "\n\n" + SUMMARY)
    write(os.path.join(folder, "pr-changes.md"), "".join(
        f'- "{l}": {"the What says what changed" if l.startswith(("staff-1", "staff-2")) else "nothing in the text changed; it waits or asks"}\n'
        for l in read(os.path.join(folder, "comments.md")).splitlines() if l.strip()))
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "finish.py"), *wc.args_of(e))
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "push-as-app.py"), "case/repo", REPO, "task/m1-t2",
        "--force")  # the push itself as the git user: the fake origin is a folder, not GitHub
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "open-pr.py"), *wc.args_of(e), REPO, "task/m1-t2",
        app=app)
    address(trial, "post-review.py", e, app=app)
    address(trial, "finish.py", e, app=app, check=False)
    run(trial, sys.executable, os.path.join(WRITE_PR, "scripts", "open-pr.py"), *wc.args_of(e), REPO, "task/m1-t2",
        "--ready", app=app)
    return e


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2 or a[0] not in ("case", "right"):
        print(__doc__)
        sys.exit(2)
    os.makedirs(a[1], exist_ok=True)
    (case if a[0] == "case" else right)(os.path.abspath(a[1]))
