# Copyright 2026 Bold Minds
"""The stand-in for GitHub that the tests of bot and pull-request share.

`GitHub` starts `FakeApp`, a local server that answers the two calls that get the bot's token, and takes each call the
commands make of `gh` or `words`, in the test's own process, for fake_gh.py and fake_words.py to answer from GitHub's
side, which the tests set. git is the real one. Nothing reaches the network. `clone` makes a clone whose `origin` is a
bare repository in a folder, with the same commits each time.
"""

import atexit
import contextlib
import copy
import json
import os
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import]: the tests run git to make clones
import tempfile
import threading
from functools import cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Self
from unittest import mock

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from tools.tests import fake_gh, fake_words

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
TEMPLATE = """## Why

<!-- Why this change is here, in a sentence or two. Then the issue it closes. -->

Closes #

## What

<!-- What it does, one short line each, twelve words at most. No file or code names. -->

-

## How to check

<!-- How the owner can see it working. -->
"""
REAL_RUN = subprocess.run  # git still runs for real while the stand-in answers gh and words
MADE = Path(tempfile.mkdtemp(prefix="appz-clones-"))  # each kind of clone, made once and copied for each test
atexit.register(shutil.rmtree, MADE, ignore_errors=True)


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


@cache
def parsed(pem: bytes) -> Any:  # ruff: ignore[any-type]: a private key, or the bytes when they aren't one
    """Read a private key once: reading one is slow, and every run of a command signs with the same key."""
    try:
        return serialization.load_pem_private_key(pem, password=None)
    except ValueError:
        return pem  # so PyJWT says what's wrong with it, as it does outside the tests


def encode(claims: dict[str, Any], key: bytes, algorithm: str) -> str:
    """Sign as PyJWT does, with the key read once."""
    return jwt.encode(claims, parsed(key), algorithm=algorithm)


SIGNING = SimpleNamespace(encode=encode, PyJWTError=jwt.PyJWTError)  # what github.py uses of PyJWT, with `encode`


class FakeApp:
    """A local server that answers the two calls that get the bot's token, and keeps each request it was sent."""

    def __init__(self) -> None:
        """Start the server; until told otherwise the App is installed on REPO with every permission it needs."""
        self.installed: dict[str, dict[str, Any]] = {}
        self.busy: list[tuple[int, str]] = []  # the answers given first, each an HTTP code and a body, such as a 502
        self.requests: list[dict[str, Any]] = []
        self.reset()
        app = self

        class Answer(BaseHTTPRequestHandler):
            def log_message(self, *_: object) -> None:
                """Say nothing about each request."""

            def do_POST(self) -> None:
                """Answer one of the two token calls."""
                size = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(size)) if size else None
                code, data = app.answer(self.command, self.path, self.headers.get("Authorization", ""), body)
                self.send_response(code)
                self.send_header("Content-Length", f"{len(data)}")
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                """Answer a request the same way, as GitHub's API answers both."""
                self.do_POST()

        self.server = HTTPServer(("127.0.0.1", 0), Answer)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()  # it stops when the tests end

    def answer(self, method: str, path: str, auth: str, body: Any) -> tuple[int, bytes]:  # ruff: ignore[any-type]: JSON
        """Answer a request as GitHub would, after checking the App's signed key."""
        try:
            claims = jwt.decode(auth.removeprefix("Bearer "), private_key().public_key(), algorithms=["RS256"])
        except jwt.PyJWTError:
            claims = None
        self.requests.append({"method": method, "path": path, "body": body, "signed": claims is not None})
        if self.busy:
            code, said = self.busy.pop(0)
            return code, said.encode()
        if claims is None or claims["iss"] != CLIENT_ID or claims["exp"] - claims["iat"] > LONGEST:
            code, held = 401, {"message": "A JSON web token could not be decoded"}
        elif method == "GET" and (repo := path.removeprefix("/repos/").removesuffix("/installation")) in self.installed:
            where = f"https://github.com/settings/installations/{INSTALLATION}"
            code, held = 200, {"id": INSTALLATION, "html_url": where} | self.installed[repo]
        elif method == "POST" and path == f"/app/installations/{INSTALLATION}/access_tokens":
            code, held = 201, {"token": TOKEN, "repositories": body["repositories"]}
        else:
            code, held = 404, {"message": "Not Found"}
        return code, json.dumps(held).encode()

    def reset(self) -> Self:
        """Start again as when it was made: installed on REPO with every permission, never busy, asked nothing."""
        self.installed, self.busy, self.requests = {REPO: {"permissions": dict(WRITE)}}, [], []
        return self


@cache
def fake_app() -> FakeApp:
    """Start the fake App once, for every test: starting and stopping a server for each one made the tests slow."""
    return FakeApp()


class GitHub(contextlib.ExitStack):
    """A folder with the fake App's config, GitHub's side that the fake gh and words answer from, and the fake App.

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
        self.app = fake_app().reset()
        pem = serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        (self.root / "bot.pem").write_bytes(private_key().private_bytes(*pem))
        config = self.root / "app.json"
        config.write_text(json.dumps({"id": 1, "slug": SLUG, "client_id": CLIENT_ID, "key": "bot.pem"}))
        self.enter_context(mock.patch.dict(os.environ, {"APPZ_APP": f"{config}", **GIT}))
        for name in ("GH_TOKEN", "GITHUB_TOKEN"):  # so the owner's calls are the owner's, whoever runs the tests
            os.environ.pop(name, None)
        self.enter_context(mock.patch.object(subprocess, "run", self.run))
        self.waits: list[float] = []
        self.cut = 0
        for module in self.modules:
            self.enter_context(mock.patch.object(module.github, "API", self.app.url))
            self.enter_context(mock.patch.object(module.github, "sleep", self.wait))
            self.enter_context(mock.patch.object(module.github, "jwt", SIGNING))
        for module in [each for each in self.modules if hasattr(each, "clock")]:
            self.enter_context(mock.patch.object(module, "sleep", self.wait))
            self.enter_context(mock.patch.object(module, "clock", self.clock))
        self.seed(state())
        return self

    def seed(self, held: dict[str, Any]) -> None:
        """Set GitHub's side, and start a new log."""
        self.state, self.log = copy.deepcopy(held), []

    def held(self) -> dict[str, Any]:
        """Return GitHub's side as it is now, less the issues its list doesn't show yet, which is how it lags."""
        return copy.deepcopy({key: held for key, held in self.state.items() if key != "hidden"})

    def calls(self) -> list[dict[str, Any]]:
        """Return each call made to gh and words since the state was set, in order."""
        return copy.deepcopy(self.log)

    def cut_after(self, writes: int) -> None:
        """Stop the next run right after this many writes, as if it had been cut off."""
        self.cut = writes

    def run(self, command: list[str], **given: Any) -> subprocess.CompletedProcess[str]:  # ruff: ignore[any-type]: subprocess.run's own arguments
        """Answer a call of gh or words, log it, and stop it after a write when it's cut off; run anything else.

        A call has its arguments, its GH_TOKEN, from the environment it's given or the tests' own, and its stdin.
        """
        if command[0] == "git":  # git fails as GitHub has it fail, such as with a 502, and otherwise runs for real
            failing = [each for each in self.state["fail"] if each["call"] in " ".join(command) and each["times"]]
            for each in failing[:1]:
                each["times"] -= 1
                return subprocess.CompletedProcess(command, 128, "", f"{each['said']}\n")
        if command[0] not in {"gh", "words"}:
            return REAL_RUN(command, **given)
        token, stdin, args = (given.get("env") or os.environ).get("GH_TOKEN", ""), given.get("input") or "", command[1:]
        if command[0] == "gh":
            code, out, err, wrote = fake_gh.call(self.state, args, stdin, token)
        else:
            code, out, err, wrote = fake_words.call(args)
            args = command  # a call of words is logged with its name, to tell it from gh's
        self.log.append({"args": args, "as": "bot" if token else "owner", "stdin": stdin, "wrote": wrote})
        if wrote and self.cut:
            self.cut -= 1
            if not self.cut:
                code, out, err = 1, "", "cut off\n"
        return subprocess.CompletedProcess(command, code, out, err)


def git(*args: str | Path) -> str:
    """Run git with the tests' settings and return what it printed."""
    command = ["git", *map(str, args)]
    done = REAL_RUN(command, capture_output=True, text=True, check=True, env=os.environ | GIT)
    return done.stdout.strip()


@cache
def made(template: str | None, *, pushed: bool) -> Path:
    """Make, once, the clone and its origin for this template and push, and return the folder they're in."""
    folder = Path(tempfile.mkdtemp(dir=MADE))
    origin, work = folder / "origin.git", folder / "clone"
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
    return folder


def clone(root: Path, *, template: str | None = TEMPLATE, pushed: bool = True) -> tuple[Path, str]:
    """Copy in a clone with a task's branch, its origin a bare repository; return it and the branch's commit.

    The clone has the pull request template unless `template` is None, and the branch is on origin when `pushed`.
    """
    for name in ("origin.git", "clone"):
        shutil.copytree(made(template, pushed=pushed) / name, root / name, symlinks=True)
    git("-C", root / "clone", "remote", "set-url", "origin", root / "origin.git")
    return root / "clone", git("-C", root / "clone", "rev-parse", "HEAD")
