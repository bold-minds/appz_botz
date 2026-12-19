# Copyright 2026 Bold Minds
"""What `bot` and `pull-request` share: the bot's token, and running gh or git as the bot or as the owner.

gh can't sign in as a GitHub App, so getting the bot's token is ours: PyJWT signs a short-lived key with the App's
private key, and two HTTPS calls trade it for a token that works on one repository. They're made from Python because
`gh api` would need the signed key on its command line, where any process could read it. As the bot, a call gets the
token as GH_TOKEN in its own environment and nowhere else; as the owner, gh uses the owner's own sign-in.
"""

import json
import os
import re
import subprocess  # ruff: ignore[suspicious-subprocess-import]: it runs gh and git, with argument lists
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Any

import jwt

if TYPE_CHECKING:
    from collections.abc import Callable

API = "https://api.github.com"  # the tests point it at their stand-in
WAITS = (5.0, 20.0)  # seconds before the second and the third try, while GitHub is busy
sleep = time.sleep  # the tests replace it, so they never wait
NEEDS = ("contents", "pull_requests", "issues", "workflows")  # what the bot has to be able to write
# what gh, git or GitHub say when GitHub is down or busy, as against a request it refuses
BUSY = re.compile(
    r"(HTTP|returned error:) (5\d\d|429)|rate limit|timed? ?out|connection (reset|refused)|could not resolve host",
    re.IGNORECASE,
)


class GitHubError(Exception):
    """A call that can't be made, or that GitHub refused, with one line saying why."""


class BusyError(GitHubError):
    """GitHub is down or busy, so the same call may work if it's tried again."""


def app() -> dict[str, Any]:
    """Read the bot's config, from the file APPZ_APP names or from appz's folder in the home folder.

    Raises:
        GitHubError: There's no config, or it isn't one.

    """
    path = Path(os.environ.get("APPZ_APP") or "~/.config/appz/app.json").expanduser()
    if not path.is_file():
        message = f"No bot: {path} isn't there. Make one as appz's README says"
        raise GitHubError(message)
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
        key = path.parent / Path(held["key"]).expanduser()  # a relative path is taken from the config's folder
        return {"client_id": held["client_id"], "slug": held["slug"], "login": f"{held['slug']}[bot]", "key": key}
    except (ValueError, TypeError, KeyError) as error:
        message = f"{path} isn't a bot's config: it needs id, slug, client_id and key ({error!r})"
        raise GitHubError(message) from error


def tried[T](attempt: Callable[[], T]) -> T:
    """Run an attempt, and again while GitHub is busy, three times in all, each wait longer than the last."""
    for wait in WAITS:
        try:
            return attempt()
        except BusyError:
            sleep(wait)
    return attempt()


def https(method: str, path: str, key: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Make one call to GitHub's API with the App's signed key, and return GitHub's answer.

    Raises:
        BusyError: GitHub is down or busy.

    """
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {key}"}
    request = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)  # ruff: ignore[suspicious-url-open-usage]: API is https, or the tests' stand-in
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:  # ruff: ignore[suspicious-url-open-usage]: as above
            return json.loads(answer.read())
    except urllib.error.HTTPError as error:
        with error:
            said = error.read().decode(errors="replace")
        try:
            said = json.loads(said)["message"]
        except ValueError, KeyError, TypeError:  # GitHub's page for a 502 is HTML, so its reason says it instead
            said = error.reason
        message = f"{method} {path}: HTTP {error.code}: {said}"
    except OSError as error:  # no answer at all
        message = f"{method} {path}: {error}"
        raise BusyError(message) from error
    raise (BusyError if BUSY.search(message) else GitHubError)(message)


def installation(bot: dict[str, Any], repo: str) -> tuple[dict[str, Any], str]:
    """Find the App's installation on the repository, and return it with the key signed to ask for its token.

    Raises:
        GitHubError: The private key can't be used, or the App isn't installed there.

    """
    now = int(time.time())
    claims = {"iat": now - 60, "exp": now + 540, "iss": bot["client_id"]}  # ten minutes at most, as GitHub allows
    try:  # GitHub only takes RS256 for an App's key
        key = jwt.encode(claims, bot["key"].read_bytes(), algorithm="RS256")
    except (OSError, ValueError, jwt.PyJWTError) as error:
        message = f"The bot's private key {bot['key']} can't be used: {error}"
        raise GitHubError(message) from error
    try:
        return tried(lambda: https("GET", f"/repos/{repo}/installation", key)), key
    except GitHubError as error:
        if "HTTP 404" not in f"{error}":
            raise
        message = (
            f"The bot isn't installed on {repo}: install it at https://github.com/apps/{bot['slug']}/installations/new"
        )
        raise GitHubError(message) from error


def token(bot: dict[str, Any], repo: str, found: tuple[dict[str, Any], str] | None = None) -> str:
    """Get a token that works as the bot on this one repository, for an hour."""
    place, key = found or installation(bot, repo)
    only = {"repositories": [repo.partition("/")[2]]}
    return tried(lambda: https("POST", f"/app/installations/{place['id']}/access_tokens", key, only))["token"]


type Done = subprocess.CompletedProcess[str]


def run(
    command: list[str],
    *,
    env: dict[str, str] | None = None,
    stdin: str | None = None,
    ok: tuple[int, ...] = (0,),
    once: bool = False,
) -> Done:
    """Run gh, git or words, trying again while GitHub is busy; an exit not in `ok` passes on what it said.

    A failing exit that's in `ok`, such as gh's 1 for a failed check, is still busy when what it says is. A call made
    `once` isn't tried again: a write GitHub made but answered with a 502 would be made twice, and the command's next
    run finds it by its mark instead.
    """

    def attempt() -> Done:
        done = subprocess.run(command, input=stdin, capture_output=True, text=True, env=env, check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: an argument list
        said = " ".join((done.stderr or done.stdout).split()) or f"{command[0]} exited with {done.returncode}"
        if done.returncode and BUSY.search(done.stderr):  # gh and git say it on stderr; stdout may be checks' names
            raise BusyError(said)
        if done.returncode not in ok:
            raise GitHubError(said)
        return done

    return attempt() if once else tried(attempt)


class GitHub:
    """gh calls on one repository, as the bot or as the owner. The bot's token is got when it's first needed."""

    def __init__(self, repo: str) -> None:
        """Work on this repository, `<owner>/<name>`."""
        self.repo, self.env, self.login = repo, None, None

    def gh(self, *args: str, bot: bool = False, stdin: str | None = None) -> str:
        """Run gh as the bot or as the owner, and return what it printed. The bot only writes, so it tries once."""
        if bot and self.env is None:
            self.env = os.environ | {"GH_TOKEN": token(app(), self.repo)}
        return run(["gh", *args], env=self.env if bot else None, stdin=stdin, once=bot).stdout

    def json(self, *args: str) -> Any:  # ruff: ignore[any-type]: whatever JSON gh printed
        """Run gh as the owner and return the JSON it printed."""
        return json.loads(self.gh(*args))

    def pages(self, path: str) -> list[dict[str, Any]]:
        """Read every page of a list from GitHub's API, as the owner."""
        return [each for page in self.json("api", "--paginate", "--slurp", path) for each in page]

    def owner(self) -> str:
        """Return the owner's login: whoever gh is signed in as."""
        self.login = self.login or self.json("api", "user")["login"]
        return self.login


def repo_of(clone: Path) -> str:
    """Return `<owner>/<name>` of the clone's origin, as gh works it out from its address."""
    origin = run(["git", "-C", f"{clone}", "remote", "get-url", "origin"]).stdout.strip()
    return json.loads(run(["gh", "repo", "view", origin, "--json", "nameWithOwner"]).stdout)["nameWithOwner"]


def write_json(path: Path, held: dict[str, Any]) -> None:
    """Write a JSON file whole or not at all, so a run cut off partway leaves the old file, or none."""
    part = path.with_name(f".{path.name}.part")
    part.write_text(json.dumps(held, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(path)
