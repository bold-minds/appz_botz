# Copyright 2026 Bold Minds
"""What the commands that work on GitHub share: the bot's token, and running gh or git as the bot or as the owner.

gh can't sign in as a GitHub App, so getting the bot's token is ours: PyJWT signs a short-lived key with the App's
private key, and two HTTPS calls trade it for a token that works on one repository. They're made from Python because
`gh api` would need the signed key on its command line, where any process could read it. As the bot, a call gets the
token as GH_TOKEN in its own environment and nowhere else; as the owner, gh uses the owner's own sign-in.

Nothing is tried again. Every command is safe to run again instead, so when GitHub fails, it says so in its own words.
"""

import json
import os
import subprocess  # ruff: ignore[suspicious-subprocess-import]: it runs gh and git, with argument lists
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import jwt

API = "https://api.github.com"
NEEDS = ("contents", "pull_requests", "issues", "workflows")  # what the bot has to be able to write


class GitHubError(Exception):
    """A call that can't be made, or that GitHub refused, with one line saying why."""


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


def https(method: str, path: str, key: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Make one call to GitHub's API with the App's signed key, and return GitHub's answer.

    Raises:
        GitHubError: GitHub refused the call, or didn't answer at all.

    """
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {key}"}
    request = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)  # ruff: ignore[suspicious-url-open-usage]: API is https
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:  # ruff: ignore[suspicious-url-open-usage]: as above
            return json.loads(answer.read())
    except urllib.error.HTTPError as error:
        with error:
            said = error.read().decode(errors="replace")
        # GitHub explains a refusal in JSON, but its page for a 502 is HTML, so the reason says it instead
        said = json.loads(said)["message"] if said.startswith("{") else error.reason
        message = f"{method} {path}: HTTP {error.code}: {said}"
    except OSError as error:  # no answer at all
        message = f"{method} {path}: {error}"
    raise GitHubError(message)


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
        return https("GET", f"/repos/{repo}/installation", key), key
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
    return https("POST", f"/app/installations/{place['id']}/access_tokens", key, only)["token"]


def run(
    command: list[str],
    *,
    env: dict[str, str] | None = None,
    stdin: str | None = None,
    ok: tuple[int, ...] = (0,),
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run gh, git or words, and return what it did. An exit in `ok`, such as gh's 1 for a failed check, is no failure.

    Raises:
        GitHubError: It failed, with what it said, on one line.

    """
    done = subprocess.run(command, input=stdin, capture_output=True, text=True, env=env, timeout=timeout, check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: an argument list
    if done.returncode not in ok:
        message = " ".join((done.stderr or done.stdout).split()) or f"{command[0]} exited with {done.returncode}"
        raise GitHubError(message)
    return done


class GitHub:
    """gh calls on one repository, as the bot or as the owner. The bot's token is got when it's first needed."""

    def __init__(self, repo: str) -> None:
        """Work on this repository, `<owner>/<name>`."""
        self.repo, self.env, self.login = repo, None, None

    def gh(self, *args: str, bot: bool = False, stdin: str | None = None) -> str:
        """Run gh as the bot or as the owner, and return what it printed."""
        if bot and self.env is None:
            self.env = os.environ | {"GH_TOKEN": token(app(), self.repo)}
        return run(["gh", *args], env=self.env if bot else None, stdin=stdin).stdout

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


def listed(name: str) -> str:
    """Return a name as gh reads it in a flag that takes a list, such as --label.

    gh reads those as CSV and splits them at each comma, so a name with a comma or a double quote goes in double
    quotes, with its own double quotes doubled.
    """
    return f'"{name.replace('"', '""')}"' if {",", '"'} & set(name) else name


def load(path: Path, *needs: str) -> Any:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read a JSON file, an object with these fields when any are named.

    Raises:
        GitHubError: It isn't there, isn't JSON, or lacks a field.

    """
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        message = f"{path}: {error.strerror}"
        raise GitHubError(message) from error
    except ValueError as error:
        message = f"{path}: isn't JSON: {error}"
        raise GitHubError(message) from error
    if needs and not (isinstance(held, dict) and set(needs) <= held.keys()):
        message = f"{path}: needs {', '.join(needs)}"
        raise GitHubError(message)
    return held


def write_json(path: Path, held: dict[str, Any]) -> None:
    """Write a JSON file whole or not at all, so a run cut off partway leaves the old file, or none."""
    part = path.with_name(f".{path.name}.part")
    part.write_text(json.dumps(held, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(path)
