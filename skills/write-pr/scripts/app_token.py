#!/usr/bin/env python3
"""Mint a short-lived GitHub App installation token for ONE repository: the way write-pr's tools act as the App
(the bot) instead of the signed-in user. Other scripts import `token_for`; the CLI is for a check or a shell eval.

Config: ~/.config/appz/app.json ({id, slug, client_id, key, owner, ...}; `key` is the path to the PEM), or the file
APPZ_APP names. No such file means "no App": `token_for` answers None and callers fall back to the signed-in gh user.
APPZ_API overrides https://api.github.com (tests).

Usage: python3 app_token.py <owner>/<name> [--env]
Prints, never the token unless --env is given:
  App: <slug>[bot] can act on <owner>/<name>        the token minted (the installation exists and covers the repo)
  App: none                                          no config: callers use the signed-in gh user
  GH_TOKEN=<token>                                   with --env only, for `eval`
  FAIL app: <what>                                   exit 1
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import quote

API = "https://api.github.com"


class AppError(Exception):
    pass


def config_path():
    return os.environ.get("APPZ_APP") or os.path.expanduser("~/.config/appz/app.json")


def load_config():
    """The App's config, or None when there is none (no App)."""
    path = config_path()
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        key = os.path.expanduser(cfg["key"])
        if not os.path.isabs(key):
            key = os.path.join(os.path.dirname(os.path.abspath(path)), key)
        cfg["key"] = key
        cfg["slug"], cfg["id"]
        return cfg
    except (OSError, ValueError, KeyError) as e:
        raise AppError(f"{path} is not a usable App config ({type(e).__name__})")


def login(cfg):
    return f"{cfg['slug']}[bot]"


def api(method, path, bearer=None, body=None):
    base = os.environ.get("APPZ_API") or API
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or "null")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("message", "")
        except ValueError:
            msg = ""
        raise AppError(f"{method} {path.split('?')[0]}: HTTP {e.code} {msg}"[:200])
    except (urllib.error.URLError, OSError) as e:
        raise AppError(f"{method} {path.split('?')[0]}: {e}"[:200])


def app_jwt(cfg):
    import jwt  # PyJWT, with cryptography

    with open(cfg["key"], "rb") as f:
        pem = f.read()
    now = int(time.time())
    return jwt.encode({"iat": now - 60, "exp": now + 540, "iss": str(cfg.get("client_id") or cfg["id"])}, pem,
                      algorithm="RS256")


def token_for(repo, cfg=None):
    """An installation token limited to `repo` ("owner/name"), or None when no App is configured."""
    cfg = cfg or load_config()
    if cfg is None:
        return None
    owner, name = repo.split("/")
    bearer = app_jwt(cfg)
    page, found = 1, None
    while found is None:
        installs = api("GET", f"/app/installations?per_page=100&page={page}", bearer)
        found = next((i for i in installs if (i.get("account") or {}).get("login", "").lower() == owner.lower()), None)
        if len(installs) < 100:
            break
        page += 1
    if found is None:
        raise AppError(f"{cfg['slug']} isn't installed on {owner}")
    got = api("POST", f"/app/installations/{found['id']}/access_tokens", bearer, {"repositories": [name]})
    if not got or not got.get("token"):
        raise AppError(f"no token for {repo}")
    return got["token"]


def bot_user_id(cfg):
    """The bot's numeric user id (public profile of `<slug>[bot]`)."""
    return api("GET", f"/users/{quote(login(cfg))}")["id"]


def main(a):
    env = "--env" in a
    a = [x for x in a if x != "--env"]
    if len(a) != 1 or a[0].count("/") != 1:
        print(__doc__)
        return 2
    try:
        cfg = load_config()
        tok = token_for(a[0], cfg)
    except AppError as e:
        print(f"FAIL app: {e}")
        return 1
    if tok is None:
        print("App: none")
        return 0
    print(f"App: {login(cfg)} can act on {a[0]}")
    if env:
        print(f"GH_TOKEN={tok}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
