# Copyright 2026 Bold Minds
"""The stand-in for GitHub that the tests of bot and pull-request share.

`GitHub` starts `FakeApp`, a local server that answers the two calls that get the bot's token, and puts a `gh` and a
`words` on the path that send each call to it, for fake_gh.py and fake_words.py to answer from GitHub's side, which
the tests set. Nothing reaches the network. `clone` makes a clone whose `origin` is a bare repository in a folder,
with the same commits each time.
"""

import contextlib
import copy
import json
import os
import subprocess  # ruff: ignore[suspicious-subprocess-import]: the tests run git to make clones
import tempfile
import threading
from functools import cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, Self
from unittest import mock

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from tools.tests import fake_gh, fake_words

if TYPE_CHECKING:
    from collections.abc import Callable

TOKEN = "ghs_thebotstoken0123456789"  # ruff: ignore[hardcoded-password-string]: the fake bot's token, which no output may ever contain
SLUG, CLIENT_ID, INSTALLATION = "chores-bot", "Iv1.chores", 8
LONGEST = 600  # seconds: the longest a signed key may last, as GitHub has it
BOT = f"{SLUG}[bot]"
NOON = 946728000.0  # the time pull-request's clock starts at: noon on the day of the fake GitHub's times
OWNER = "the-owner"
REPO = "example/chores"
URL = f"https://github.com/{REPO}/pull/14"
WRITE = {"contents": "write", "pull_requests": "write", "issues": "write", "workflows": "write", "metadata": "read"}
# git's settings for the tests: none of the person's own, and the same author and times, so a commit's id never changes
GIT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Someone",
    "GIT_AUTHOR_EMAIL": "someone@example.com",
    "GIT_COMMITTER_NAME": "Someone",
    "GIT_COMMITTER_EMAIL": "someone@example.com",
    "GIT_AUTHOR_DATE": "946684800 +0000",
    "GIT_COMMITTER_DATE": "946684800 +0000",
}
# The gh and words on the tests' path. Each sends its number of arguments, its GH_TOKEN, each argument and, when an
# argument is `-`, its stdin to the stand-in, which writes what it prints to two files and answers with its exit code.
# It's a shell script and curl so that a call takes milliseconds: a new Python for each one made the tests slow.
SCRIPT = """#!/bin/sh
reads=
for arg in "$@"; do [ "$arg" = - ] && reads=1; done
code=$({{ printf '%s\\0' "$#" "${{GH_TOKEN-}}" "$@"; [ -z "$reads" ] || cat; }} | curl -s --data-binary @- "{url}")
cat "{out}"
cat "{err}" >&2
exit "$code"
"""
TEMPLATE = """## Why

<!-- Why this change is here, in a sentence or two. Then the issue it closes. -->

Closes #

## What

<!-- What it does, one short line each, twelve words at most. No file or code names. -->

-

## How to check

<!-- How the owner can see it working. -->
"""


def state(**changed: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any part of GitHub's side
    """Return GitHub's side as a pull request of a task finds it, with the given parts in place of the usual ones."""
    usual = {
        "user": OWNER,
        "token": TOKEN,
        "bot": BOT,
        "repo": REPO,
        "users": {BOT: 4242},
        "next": 15,
        "next_id": 500,
        "clock": 3600,
        "milestones": {"1": "Today's chores on one page"},
        "issues": {
            "12": {
                "title": "Add a chore and see it on its day",
                "body": "",
                "by": BOT,
                "milestone": "Today's chores on one page",
                "labels": ["story: Add a chore"],
            }
        },
        "pulls": {"14": pull()},
        "comments": [],
        "reviews": [],
        "checks": {},
        "watched": {},
        "logs": {},
        "activity": [],
        "board": {"3": []},
        "scopes": ["repo", "project"],
        "branches": {},
        "fail": [],
    }
    return copy.deepcopy(usual | changed)


def pull(**changed: Any) -> dict[str, Any]:  # ruff: ignore[any-type]: any field of a pull request
    """Return the task's pull request as GitHub has it, with the given fields in place of the usual ones."""
    usual = {
        "head": "task/m1-t3",
        "base": "milestone/m1",
        "title": "Add a chore and see it on its day",
        "body": "",
        "state": "OPEN",
        "commit": "b" * 40,
        "milestone": "Today's chores on one page",
        "labels": ["story: Add a chore"],
        "assignees": [OWNER],
        "asked": [],
        "by": BOT,
    }
    return usual | changed


@cache
def private_key() -> rsa.RSAPrivateKey:
    """Make one key for the fake App, once, because making one is slow. It's the size GitHub gives an App."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeApp:
    """A local server that answers the two calls that get the bot's token, and keeps each request it was sent.

    It also takes each call of the `gh` and `words` on the tests' path, at /gh and /words, and hands it to `relay`.
    """

    def __init__(self, relay: Callable[[str, bytes], str]) -> None:
        """Start the server; until told otherwise the App is installed on REPO with every permission it needs."""
        self.installed: dict[str, dict[str, Any]] = {REPO: {"permissions": dict(WRITE)}}
        self.busy = 0  # how many requests are answered with HTTP 502 first
        self.requests: list[dict[str, Any]] = []
        app = self

        class Answer(BaseHTTPRequestHandler):
            def log_message(self, *_: object) -> None:
                """Say nothing about each request."""

            def do_POST(self) -> None:
                """Answer a request: a call of gh or words, or one of the two token calls."""
                size = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(size)
                if self.path in {"/gh", "/words"}:
                    code, data = 200, relay(self.path[1:], raw).encode()
                else:
                    body = json.loads(raw) if size else None
                    code, held = app.answer(self.command, self.path, self.headers.get("Authorization", ""), body)
                    data = json.dumps(held).encode()
                self.send_response(code)
                self.send_header("Content-Length", f"{len(data)}")
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                """Answer a request the same way, as GitHub's API answers both."""
                self.do_POST()

        self.server = HTTPServer(("127.0.0.1", 0), Answer)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        # it looks for the stop every hundredth of a second, so stopping it doesn't hold the tests up
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()

    def answer(self, method: str, path: str, auth: str, body: Any) -> tuple[int, Any]:  # ruff: ignore[any-type]: JSON
        """Answer a request as GitHub would, after checking the App's signed key."""
        try:
            claims = jwt.decode(auth.removeprefix("Bearer "), private_key().public_key(), algorithms=["RS256"])
        except jwt.PyJWTError:
            claims = None
        self.requests.append({"method": method, "path": path, "body": body, "signed": claims is not None})
        if self.busy:
            self.busy -= 1
            return 502, {"message": "Server Error"}
        if claims is None or claims["iss"] != CLIENT_ID or claims["exp"] - claims["iat"] > LONGEST:
            return 401, {"message": "A JSON web token could not be decoded"}
        repo = path.removeprefix("/repos/").removesuffix("/installation")
        if method == "GET" and repo in self.installed:
            where = f"https://github.com/settings/installations/{INSTALLATION}"
            return 200, {"id": INSTALLATION, "html_url": where} | self.installed[repo]
        if method == "POST" and path == f"/app/installations/{INSTALLATION}/access_tokens":
            return 201, {"token": TOKEN, "repositories": body["repositories"]}
        return 404, {"message": "Not Found"}

    def close(self) -> None:
        """Stop the server."""
        self.server.shutdown()
        self.server.server_close()


class GitHub(contextlib.ExitStack):
    """A folder with the fake gh and words on its path, the state they answer from, the fake App and its config.

    In each module given, the address of GitHub's API is the fake App's, and each wait is kept in `waits` instead of
    being waited. The clock of pull-request reads `now`, which each wait moves on.
    """

    def __init__(self, *modules: Any) -> None:  # ruff: ignore[any-type]: the modules of bot and pull-request
        """Set up a stand-in for the commands in these modules."""
        super().__init__()
        self.modules = modules
        self.now = NOON

    def clock(self) -> float:
        """Return the time on the tests' clock."""
        return self.now

    def wait(self, seconds: float) -> None:
        """Keep a wait instead of waiting, and move the clock on."""
        self.waits.append(seconds)
        self.now += seconds

    def __enter__(self) -> Self:
        """Set it all up; it's all taken away at the end."""
        super().__enter__()
        self.root = Path(self.enter_context(tempfile.TemporaryDirectory()))
        bin_folder = self.root / "bin"
        bin_folder.mkdir()
        self.app = FakeApp(self.relay)
        self.callback(self.app.close)
        self.out, self.err = self.root / "out", self.root / "err"
        for name in ("gh", "words"):
            (bin_folder / name).write_text(SCRIPT.format(url=f"{self.app.url}/{name}", out=self.out, err=self.err))
            (bin_folder / name).chmod(0o755)
        key = self.root / "bot.pem"
        pem = serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        key.write_bytes(private_key().private_bytes(*pem))
        config = self.root / "app.json"
        config.write_text(json.dumps({"id": 1, "slug": SLUG, "client_id": CLIENT_ID, "key": "bot.pem"}))
        env = {"PATH": f"{bin_folder}{os.pathsep}{os.environ['PATH']}", "APPZ_APP": f"{config}", **GIT}
        self.enter_context(mock.patch.dict(os.environ, env))
        for name in ("GH_TOKEN", "GITHUB_TOKEN"):  # so the owner's calls are the owner's, whoever runs the tests
            os.environ.pop(name, None)
        self.waits: list[float] = []
        self.cut = 0
        for module in self.modules:
            self.enter_context(mock.patch.object(module.github, "API", self.app.url))
            self.enter_context(mock.patch.object(module.github, "sleep", self.wait))
            if hasattr(module, "clock"):
                self.enter_context(mock.patch.object(module, "sleep", self.wait))
                self.enter_context(mock.patch.object(module, "clock", self.clock))
        self.seed(state())
        return self

    def seed(self, held: dict[str, Any]) -> None:
        """Set GitHub's side, and start a new log."""
        self.state, self.log = copy.deepcopy(held), []

    def held(self) -> dict[str, Any]:
        """Return GitHub's side as it is now."""
        return copy.deepcopy(self.state)

    def calls(self) -> list[dict[str, Any]]:
        """Return each call made to gh and words since the state was set, in order."""
        return copy.deepcopy(self.log)

    def cut_after(self, writes: int) -> None:
        """Stop the next run right after this many writes, as if it had been cut off."""
        self.cut = writes

    def relay(self, tool: str, raw: bytes) -> str:
        """Answer a call of gh or words, log it, and stop it after a write when it's cut off; return its exit code.

        The call comes as its number of arguments, its GH_TOKEN, each argument and its stdin, split by NULs.
        """
        count, token, *rest = raw.decode().split("\0", int(raw.split(b"\0", 1)[0]) + 2)
        args, stdin = rest[: int(count)], "".join(rest[int(count) :])
        code, out, err, wrote = fake_gh.call(self.state, args, stdin, token) if tool == "gh" else fake_words.call(args)
        name = ["words", *args] if tool == "words" else args
        self.log.append({"args": name, "as": "bot" if token else "owner", "stdin": stdin, "wrote": wrote})
        if wrote and self.cut:
            self.cut -= 1
            if not self.cut:
                code, out, err = 1, "", "cut off\n"
        self.out.write_text(out, encoding="utf-8")
        self.err.write_text(err, encoding="utf-8")
        return f"{code}"


def git(*args: str | Path) -> str:
    """Run git with the tests' settings and return what it printed."""
    command = ["git", *map(str, args)]
    done = subprocess.run(command, capture_output=True, text=True, check=True, env=os.environ | GIT)  # ruff: ignore[subprocess-without-shell-equals-true]: the git on the path, with an argument list
    return done.stdout.strip()


def clone(root: Path, *, template: str | None = TEMPLATE, pushed: bool = True) -> tuple[Path, str]:
    """Make a clone of an app with a task's branch, its origin a bare repository; return it and the branch's commit.

    The clone has the pull request template unless `template` is None, and the branch is on origin when `pushed`.
    """
    origin, work = root / "origin.git", root / "clone"
    git("init", "--quiet", "--bare", "-b", "main", origin)
    git("init", "--quiet", "-b", "main", work)
    if template is not None:
        (work / ".github").mkdir()
        (work / ".github" / "pull_request_template.md").write_text(template, encoding="utf-8")
    (work / "README.md").write_text("Chores\n", encoding="utf-8")
    git("-C", work, "add", ".")
    git("-C", work, "commit", "--quiet", "-m", "The start")
    git("-C", work, "remote", "add", "origin", origin)
    git("-C", work, "push", "--quiet", "origin", "main")
    git("-C", work, "switch", "--quiet", "-c", "task/m1-t3")
    (work / "chores.txt").write_text("Feed the cat\n", encoding="utf-8")
    git("-C", work, "add", ".")
    git("-C", work, "commit", "--quiet", "-m", "Add a chore and see it on its day")
    if pushed:
        git("-C", work, "push", "--quiet", "origin", "task/m1-t3")
    return work, git("-C", work, "rev-parse", "HEAD")
