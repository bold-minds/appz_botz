#!/usr/bin/env python3
"""Set a repository's local git identity to the App's bot, so commits made there (write-code's use the repo's configured
identity) show the bot as author. Run once per repository by the caller; it changes only that repo's .git/config.

Usage: python3 app_identity.py <repo dir>
Prints:
  Identity: <slug>[bot] <id>+<slug>[bot]@users.noreply.github.com
  Identity: none          no App configured: the repository's identity is left as it is
  FAIL identity: <what>   exit 1
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app_token  # noqa: E402


def main(a):
    if len(a) != 1 or not os.path.isdir(a[0]):
        print(__doc__)
        return 2
    try:
        cfg = app_token.load_config()
        if cfg is None:
            print("Identity: none")
            return 0
        name = app_token.login(cfg)
        email = f"{app_token.bot_user_id(cfg)}+{name}@users.noreply.github.com"
    except app_token.AppError as e:
        print(f"FAIL identity: {e}")
        return 1
    for k, v in (("user.name", name), ("user.email", email)):
        p = subprocess.run(["git", "-C", a[0], "config", "--local", k, v], capture_output=True, text=True)
        if p.returncode != 0:
            print(f"FAIL identity: {(p.stderr.strip() or 'git config failed')[:200]}")
            return 1
    print(f"Identity: {name} {email}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
