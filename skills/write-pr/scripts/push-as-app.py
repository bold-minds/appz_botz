#!/usr/bin/env python3
"""Push a branch as the GitHub App (the bot): the caller's tool, run before open-pr.py. write-pr never pushes on its own.

Usage: python3 push-as-app.py <repo dir> <owner>/<name> <branch> [--force]
Pushes <branch> to https://github.com/<owner>/<name>.git (APPZ_GIT_BASE replaces https://github.com, for tests),
authenticating with a token for that one repository through a one-off http.extraheader passed in git's environment
(GIT_CONFIG_COUNT/KEY/VALUE): the token is never in a command line, never written to .git/config and never in a saved
remote URL. --force pushes with a lease on the branch's current commit
there. With no App configured it runs a plain `git push origin <branch>` (the signed-in user's credentials).

Prints:
  Push: <branch> to <owner>/<name> as <slug>[bot]     or  as the git user (no App)
  FAIL push: <what>                                    exit 1
  FAILS: <n>                                           last
"""
import base64
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app_token  # noqa: E402


def git(d, args, header=None):
    # the header goes through git's environment config, never argv, where any local process could read it
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    if header:
        env.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "http.extraheader", "GIT_CONFIG_VALUE_0": header})
    return subprocess.run(["git", "-C", d] + args, capture_output=True, text=True, env=env)


def fail(p):
    # git never echoes the header, but cut the text anyway
    return ((p.stderr or p.stdout).strip().splitlines() or ["git failed"])[-1][:200]


def push(d, repo, branch, force):
    cfg = app_token.load_config()
    if cfg is None:
        args = ["push", "origin"] + (["--force-with-lease"] if force else []) + [f"refs/heads/{branch}:refs/heads/{branch}"]
        p = git(d, args)
        if p.returncode != 0:
            raise app_token.AppError(fail(p))
        return "as the git user (no App)"
    token = app_token.token_for(repo, cfg)
    header = "AUTHORIZATION: basic " + base64.b64encode(f"x-access-token:{token}".encode()).decode()
    url = f"{os.environ.get('APPZ_GIT_BASE') or 'https://github.com'}/{repo}.git"
    ref = f"refs/heads/{branch}"
    args = ["push"]
    if force:
        # a URL has no remote-tracking ref, so the lease names the commit the branch is at there now
        ls = git(d, ["ls-remote", url, ref], header)
        if ls.returncode != 0:
            raise app_token.AppError(fail(ls))
        sha = ls.stdout.split()[0] if ls.stdout.strip() else ""
        args.append(f"--force-with-lease={ref}:{sha}")
    p = git(d, args + [url, f"{ref}:{ref}"], header)
    if p.returncode != 0:
        raise app_token.AppError(fail(p))
    return f"as {app_token.login(cfg)}"


def main(a):
    force = "--force" in a
    a = [x for x in a if x != "--force"]
    if len(a) != 3 or a[1].count("/") != 1 or not os.path.isdir(a[0]):
        print(__doc__)
        return 2
    try:
        who = push(a[0], a[1], a[2], force)
    except app_token.AppError as e:
        print(f"FAIL push: {e}\nFAILS: 1")
        return 1
    print(f"Push: {a[2]} to {a[1]} {who}\nFAILS: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
