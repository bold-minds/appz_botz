# Copyright 2026 Bold Minds
"""The tests' stand-in for GitHub: answers recorded in each test's cases, in the JSON that gh and GitHub really give.

`Recorded` answers each command that github.run starts with the next of a case's `calls`, in order, and each request
for the bot's token with the next of its `app` answers. It keeps what was asked, so a test can check every call a
command made, as whom, and what it sent. Nothing runs and nothing reaches the network.

A call is kept as `run`, the command line joined by spaces; `as: bot` when it ran with the bot's token and nothing else
added to its environment, or else `env`, what was added; and `stdin`, when it was given any, as JSON when it's JSON.
Its answer is `out` (text, or JSON written as gh prints it), `err` and `code`, which is 0 unless it says.
`timeout: true` instead stops it as if its time ran out, and moves the clock on by the time it was given. A tool's own
clock reads `now`, and each wait it makes is kept in `waits` instead of being waited.
"""

import contextlib
import io
import json
import os
import subprocess  # ruff: ignore[suspicious-subprocess-import]: only for its CompletedProcess and TimeoutExpired
import tempfile
import urllib.error
import urllib.request
from functools import cache
from pathlib import Path
from typing import Any, Self
from unittest import mock

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

TOKEN = "ghs_thebotstoken0123456789"  # ruff: ignore[hardcoded-password-string]: the fake bot's token
SLUG, CLIENT_ID = "chores-bot", "Iv1.chores"
NOON = 946728000.0  # the time a tool's clock starts at
WRITE = {"contents": "write", "pull_requests": "write", "issues": "write", "workflows": "write", "metadata": "read"}
INSTALLED = {"id": 8, "html_url": "https://github.com/settings/installations/8", "permissions": WRITE}
# how GitHub answers the two calls that get the bot's token, when a case doesn't say otherwise
APP = [
    {"call": "GET /repos/example/chores/installation", "status": 200, "out": INSTALLED},
    {"call": "POST /app/installations/8/access_tokens", "status": 201, "out": {"token": TOKEN}},
]
ANSWERS = ("out", "err", "code", "timeout")  # what a call's answer is, not what was asked


@cache
def private_key() -> rsa.RSAPrivateKey:
    """Make the fake App's key once, because making one is slow. It's the size GitHub gives an App."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def asked(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return what a case's calls ask, without their answers, as `Recorded` keeps the calls that were made."""
    return [{key: held for key, held in call.items() if key not in ANSWERS} for call in calls]


def shared(listed: list[str | dict[str, Any]], calls: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a case's calls, with each shared call it names in place.

    A call given as a name is the shared call of that name, and one with `like` is that shared call with the case's own
    fields in place of its fields.
    """
    made = [calls[each] if isinstance(each, str) else calls.get(each.get("like"), {}) | each for each in listed]
    return [{key: held for key, held in each.items() if key != "like"} for each in made]


def filled(held: Any, work: Path) -> Any:  # ruff: ignore[any-type]: any JSON, and the same back
    """Put the work folder in place of `<work>`."""
    return json.loads(json.dumps(held).replace("<work>", f"{work}"))


def present(files: dict[str, Any]) -> dict[str, Any]:
    """Leave out each file set to null, which isn't there."""
    return {name: held for name, held in files.items() if held is not None}


def put(work: Path, files: dict[str, Any]) -> None:
    """Write each file into the work folder, creating its folders: a string as is, anything else as JSON."""
    for name, held in present(files).items():
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text(held if isinstance(held, str) else json.dumps(held, indent=2), encoding="utf-8")


def there(work: Path) -> dict[str, Any]:
    """Read every file in the work folder: JSON as JSON, anything else as text."""
    found: dict[str, Any] = {}
    for path in sorted(each for each in work.rglob("*") if each.is_file()):
        found[f"{path.relative_to(work)}"] = text = path.read_text(encoding="utf-8")
        with contextlib.suppress(ValueError):  # a file that isn't JSON stays text
            found[f"{path.relative_to(work)}"] = json.loads(text)
    return found


class Recorded(contextlib.ExitStack):
    """A folder with the bot's config, and the recorded answers in place of gh, git, words and GitHub's API."""

    def __init__(self, module: Any, calls: list[dict[str, Any]], app: list[dict[str, Any]] | None = None) -> None:  # ruff: ignore[any-type]: a tool's module
        """Answer the commands and token calls of this tool's module with these answers."""
        super().__init__()
        self.module, self.answers, self.app = module, list(calls), list(APP if app is None else app)
        self.calls: list[dict[str, Any]] = []
        self.requests: list[dict[str, Any]] = []
        self.waits: list[float] = []
        self.now = NOON

    def __enter__(self) -> Self:
        """Set it all up; it's all taken away at the end."""
        super().__enter__()
        self.root = Path(self.enter_context(tempfile.TemporaryDirectory())).resolve()
        pem = serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        (self.root / "bot.pem").write_bytes(private_key().private_bytes(*pem))
        config = {"id": 1, "slug": SLUG, "client_id": CLIENT_ID, "key": "bot.pem"}
        (self.root / "app.json").write_text(json.dumps(config), encoding="utf-8")
        self.enter_context(mock.patch.dict(os.environ, {"APPZ_APP": f"{self.root / 'app.json'}"}))
        for name in ("GH_TOKEN", "GITHUB_TOKEN"):  # so the owner's calls are the owner's, whoever runs the tests
            os.environ.pop(name, None)
        self.enter_context(mock.patch.object(self.module.github.subprocess, "run", self.run))
        self.enter_context(mock.patch.object(urllib.request, "urlopen", self.urlopen))
        for name, fake in (("clock", lambda: self.now), ("sleep", self.sleep)):
            if hasattr(self.module, name):
                self.enter_context(mock.patch.object(self.module, name, fake))
        return self

    def sleep(self, seconds: float) -> None:
        """Keep a wait instead of waiting, and move the clock on."""
        self.waits.append(seconds)
        self.now += seconds

    def run(self, command: list[str], **given: Any) -> subprocess.CompletedProcess[str]:  # ruff: ignore[any-type]: subprocess.run's own arguments
        """Keep the call, and answer it with the next recorded answer.

        Raises:
            subprocess.TimeoutExpired: The answer is that its time ran out.

        """
        added = {key: held for key, held in (given.get("env") or os.environ).items() if os.environ.get(key) != held}
        who = {"as": "bot"} if added == {"GH_TOKEN": TOKEN} else {"env": added} if added else {}
        stdin = {"stdin": given["input"]} if given.get("input") else {}
        if (given.get("input") or "")[:1] in {"[", "{"}:  # JSON is kept as JSON, so a case can write it as JSON
            stdin["stdin"] = json.loads(given["input"])
        self.calls.append({"run": " ".join(command)} | who | stdin)
        answer = self.answers.pop(0) if self.answers else {"err": "no answer recorded", "code": 1}
        if answer.get("timeout"):
            self.now += given["timeout"]
            raise subprocess.TimeoutExpired(command, given["timeout"])
        out = answer.get("out", "")
        out = out if isinstance(out, str) else json.dumps(out)
        return subprocess.CompletedProcess(command, answer.get("code", 0), out, answer.get("err", ""))

    def urlopen(self, request: urllib.request.Request, **_: Any) -> io.BytesIO:  # ruff: ignore[any-type]: urlopen's own arguments
        """Keep the request, with who signed its key and for how long, and answer it with the next recorded answer.

        Raises:
            urllib.error.HTTPError: GitHub refused it.
            urllib.error.URLError: Nothing answered.

        """
        try:
            key = request.get_header("Authorization").removeprefix("Bearer ")
            claims = jwt.decode(key, private_key().public_key(), algorithms=["RS256"])
            signed = {"by": claims["iss"], "lasts": claims["exp"] - claims["iat"]}
        except jwt.PyJWTError:
            signed = {"by": None}
        path = request.full_url.removeprefix("https://api.github.com")
        body = {"body": json.loads(request.data)} if request.data else {}
        self.requests.append({"call": f"{request.get_method()} {path}"} | body | signed)
        answer = self.app.pop(0) if self.app else {"status": 404, "out": {"message": "Not Found"}}
        if "down" in answer:
            raise urllib.error.URLError(answer["down"])
        out = answer["out"] if isinstance(answer["out"], str) else json.dumps(answer["out"])
        if answer["status"] >= 400:  # ruff: ignore[magic-value-comparison]: where HTTP's errors start
            reason = answer.get("reason", "")
            raise urllib.error.HTTPError(request.full_url, answer["status"], reason, {}, io.BytesIO(out.encode()))
        return io.BytesIO(out.encode())
