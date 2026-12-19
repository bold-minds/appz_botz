# Copyright 2026 Bold Minds
"""A stand-in for gh in the tests: it answers the calls bot makes from GitHub's side, a dict.

`call` answers one call of gh, which the stand-in in stand_in.py hands it. GitHub's side holds: `user`, the owner's
login; `bot`, the bot's; `repo`; `users`, the id of each user; and `fail`, calls that fail a number of times first,
each with what gh says.
"""

import json
from typing import Any


def call(state: dict[str, Any], args: list[str], stdin: str, token: str) -> tuple[int, str, str, bool]:
    """Answer one call of gh, made with GH_TOKEN set to `token`, or unset when it's empty.

    Return its exit code, what it prints and what it says on stderr, and whether it wrote to GitHub's side.
    """
    del stdin, token  # bot's calls of gh read, as the owner
    failing = [each for each in state["fail"] if each["call"] in " ".join(args) and each["times"]]
    if failing:
        failing[0]["times"] -= 1
        return 1, "", f"{failing[0]['said']}\n", False
    if args[:2] == ["repo", "view"]:
        return 0, json.dumps({"nameWithOwner": state["repo"]}), "", False
    login = args[1].removeprefix("users/")  # gh api users/<login>
    if login not in state["users"]:
        return 1, "", "gh: Not Found (HTTP 404)\n", False
    return 0, json.dumps({"login": login, "id": state["users"][login]}), "", False
