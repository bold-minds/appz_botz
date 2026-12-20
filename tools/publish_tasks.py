#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyjwt[crypto]==2.15.1", "cryptography==51.0.1"]
# ///
"""Put an approved milestone on GitHub as the bot, with an issue for each task in the stories' words.

On GitHub it makes the milestone's branch, its milestone, a label for each story, and an issue for each task, with
GitHub's own "blocked by" for the tasks it waits on.

Usage (uv fetches the pinned Python and packages), in the app's folder:
    publish_tasks.py <m> <clone>        such as publish_tasks.py m1 ../chores-repo

It reads words.json, plan/milestones.json, <m>/stories.json (but not for m0, which has no stories) and <m>/tasks.json,
and writes <m>/issues.json. gh does the work on GitHub. Ours is only what no tool can do: each issue's text, written
from the stories, and matching each issue to its task by a hidden mark, so that a run after the tasks changed changes
only what differs. The board's own workflows put the issues on it, so this never touches the board.

Exit 0 means done, 1 that it can't, with one line saying why, and 2 that it was used wrongly.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

SHARED = importlib.util.spec_from_file_location("github", Path(__file__).with_name("github.py"))
github = importlib.util.module_from_spec(SHARED)  # the code the commands that work on GitHub share, loaded by its path
SHARED.loader.exec_module(github)
GitHubError = github.GitHubError

WORDS = "words"  # skillz's command that knows what the owner approved
STORY = "story: "  # how every story's label starts
COLOUR = "5319e7"  # every story's label is this colour
MARK = re.compile(r"<!-- (m\d+) (t\d+) -->")  # the end of each task's issue, which finds it again
FIELDS = "number,title,body,state,milestone,labels,blockedBy,url"  # what gh says about an issue
type Held = dict[str, Any]  # a task, a scenario, or an issue as gh says it is


def label(action: str) -> str:
    """Return a story's label, from its action: GitHub takes 50 characters at most."""
    return f"{STORY}{action}"[:50].rstrip()


def scenario_lines(each: Held) -> list[str]:
    """Return a scenario's steps: Given, When and Then, with And for each step after the first of its kind."""
    kinds = ("given", "when", "then")
    return [
        f"{'And' if number else kind.capitalize()} {step}" for kind in kinds for number, step in enumerate(each[kind])
    ]


def body(m: str, task: Held, scenarios: dict[str, Held]) -> str:
    """Write a task's issue: what it builds, its scenarios in the stories' words, its tests by name, its size, its mark.

    No issue template can hold this, because the repository has only its README until the foundation brings one.
    """
    built = [*(scenarios[name] for name in task["scenarios"]), *task["own"]]
    parts = [task["builds"], *("\n".join([f"**{each['name']}**", *scenario_lines(each)]) for each in built)]
    for title, tests in (("Journeys", task["journeys"]), ("Chaos tests", task["chaos"])):
        parts += ["\n".join([f"{title}:", *(f"- {each['name']}" for each in tests)])] * bool(tests)
    return "\n\n".join([*parts, f"About {task['lines']} lines of source.", f"<!-- {m} {task['id'].lower()} -->"])


def flags(flag: str, names: set[str]) -> list[str]:
    """Return gh's flags that add or take away these labels."""
    return [part for name in sorted(names) for part in (flag, github.listed(name))]


def blocked_flags(flag: str, numbers: set[int]) -> list[str]:
    """Return gh's flag that adds or takes away these issues as "blocked by", or none."""
    return [flag, ",".join(map(str, sorted(numbers)))] * bool(numbers)


def edits(issue: Held, want: Held) -> list[str]:
    """Return gh's flags that put the task's words back on its issue where they differ, or none."""
    made = ["--title", want["title"]] * (issue["title"] != want["title"])
    made += ["--body-file", "-"] * ((issue["body"] or "").replace("\r\n", "\n").strip() != want["body"])
    made += ["--milestone", want["milestone"]] * ((issue["milestone"] or {}).get("title") != want["milestone"])
    stories = {each["name"] for each in issue["labels"] if each["name"].startswith(STORY)}  # people's own labels stay
    made += flags("--add-label", want["labels"] - stories) + flags("--remove-label", stories - want["labels"])
    blocked = {each["number"] for each in issue["blockedBy"]["nodes"]}
    made += blocked_flags("--add-blocked-by", want["blocked"] - blocked)
    return made + blocked_flags("--remove-blocked-by", blocked - want["blocked"])


class Milestone:
    """A milestone of the app's folder, and what GitHub has of it."""

    def __init__(self, m: str, clone: Path) -> None:
        """Read the milestone's files, once the owner's approval of its tasks stands, and find its issues on GitHub."""
        self.m, folder = m, Path(m)
        told = [] if m == "m0" else [folder / "stories.json"]  # milestone 0 has no stories
        approved = [WORDS, "approved", "words.json", "--step", f"plan-tasks-{m}", *map(str, told)]
        github.run([*approved, f"{folder / 'tasks.json'}"])
        plans = github.load(Path("plan") / "milestones.json", "milestones")["milestones"]
        self.plan = next((each for each in plans if each["id"] == m.upper()), None)
        if self.plan is None:
            message = f"plan/milestones.json has no {m.upper()}"
            raise GitHubError(message)
        self.tasks = github.load(folder / "tasks.json", "tasks")["tasks"]
        stories = [story for path in told for story in github.load(path, "stories")["stories"]]
        self.scenarios = {each["name"]: each for story in stories for each in story["scenarios"]}
        self.labels = {each["name"]: label(story["action"]) for story in stories for each in story["scenarios"]}
        self.gh, self.path = github.GitHub(github.repo_of(clone)), folder / "issues.json"
        self.issues, self.after = self.found()
        self.counts = {"made": 0, "changed": 0, "closed": 0}

    def found(self) -> tuple[dict[str, Held], dict[int, set[str]]]:
        """Find each task's issue, by its number in issues.json or else by its mark, and the labels of the bot's issues.

        Anyone could write a mark, so it only counts in the bot's own issues. GitHub's list can take a few seconds to
        show an issue just made, so one that issues.json has and the list doesn't yet is asked for by its number.
        """
        # by the bot's login: GitHub finds nothing for app/<slug>, which gh's own help suggests
        author = ["--author", github.app()["login"], "--state", "all", "--limit", "1000"]
        bots = self.gh.json("issue", "list", "--repo", self.gh.repo, *author, "--json", FIELDS)
        marked = [(MARK.search(issue["body"] or ""), issue) for issue in bots]
        issues = {mark[2].upper(): issue for mark, issue in marked if mark and mark[1] == self.m}
        held = github.load(self.path) if self.path.exists() else {}
        listed = {issue["number"]: issue for issue in bots}
        for task in held.get("tasks", []) if held.get("repo") == self.gh.repo else []:
            view = ["issue", "view", f"{task['number']}", "--repo", self.gh.repo, "--json", FIELDS]
            issues[task["id"]] = listed.get(task["number"]) or self.gh.json(*view)
        after = {issue["number"]: {each["name"] for each in issue["labels"]} for issue in [*bots, *issues.values()]}
        return issues, after

    def branch(self) -> str:
        """Make the milestone's branch from main's last commit, on GitHub directly, when it isn't there."""
        name, repo = f"milestone/{self.m}", self.gh.repo
        refs = self.gh.json("api", f"repos/{repo}/git/matching-refs/heads/{name}")  # an empty list, not a 404
        if all(ref["ref"] != f"refs/heads/{name}" for ref in refs):  # it also lists the branches that start with it
            sha = self.gh.json("api", f"repos/{repo}/git/ref/heads/main")["object"]["sha"]
            made = json.dumps({"ref": f"refs/heads/{name}", "sha": sha})
            self.gh.gh("api", "--method", "POST", f"repos/{repo}/git/refs", "--input", "-", bot=True, stdin=made)
        return name

    def milestone(self) -> Held:
        """Make the milestone, or change it where it differs, found by the start of its title; gh has no command."""
        start, want = f"{self.m.upper()}: ", {"title": f"{self.m.upper()}: {self.plan['name']}"}
        want["description"] = self.plan["after"]
        held = self.gh.pages(f"repos/{self.gh.repo}/milestones?state=all&per_page=100")
        held = next((each for each in held if each["title"].startswith(start)), None)
        if held is None:
            method, path, change = "POST", f"repos/{self.gh.repo}/milestones", want
        else:
            method, path = "PATCH", f"repos/{self.gh.repo}/milestones/{held['number']}"
            change = {key: value for key, value in want.items() if held[key] != value}
            if held["state"] == "closed" and any(task["id"] not in self.issues for task in self.tasks):
                change["state"] = "open"  # a task was added since it was closed
        if not change:
            return held
        sent = self.gh.gh("api", "--input", "-", "--method", method, path, bot=True, stdin=json.dumps(change))
        return json.loads(sent)

    def wanted(self) -> dict[str, set[str]]:
        """Return the story labels of each task whose issue isn't closed: a closed one's task is merged."""
        open_ = [task for task in self.tasks if self.issues.get(task["id"], {}).get("state") != "CLOSED"]
        walked = {task["id"]: [name for each in task["journeys"] for name in each["scenarios"]] for task in open_}
        return {task["id"]: {self.labels[name] for name in [*task["scenarios"], *walked[task["id"]]]} for task in open_}

    def kind(self) -> list[str]:
        """Return gh's flag for the issue type Task when the repository's owner has it: a person's account can't."""
        if not self.gh.json("repo", "view", self.gh.repo, "--json", "isInOrganization")["isInOrganization"]:
            return []
        kinds = self.gh.json("api", f"orgs/{self.gh.repo.partition('/')[0]}/issue-types")
        return ["--type", "Task"] if any(each["name"] == "Task" for each in kinds) else []

    def issue(self, task: Held, want: Held, kind: list[str], record: Held) -> None:
        """Make the task's issue as the bot, or change it where it differs from the task."""
        if (issue := self.issues.get(task["id"])) is None:
            given = ["--title", want["title"], "--body-file", "-", "--milestone", want["milestone"], *kind]
            given += flags("--label", want["labels"]) + blocked_flags("--blocked-by", want["blocked"])
            url = self.gh.gh("issue", "create", "--repo", self.gh.repo, *given, bot=True, stdin=want["body"])
            self.issues[task["id"]] = {"number": int(url.split()[-1].rpartition("/")[2]), "state": "OPEN"}
            self.after[self.issues[task["id"]]["number"]] = want["labels"]
            self.counts["made"] += 1
            self.write(record)  # at once: a run cut off after this finds it here before GitHub's list shows it
        elif change := edits(issue, want):
            stdin = want["body"] if "--body-file" in change else None
            self.gh.gh("issue", "edit", f"{issue['number']}", "--repo", self.gh.repo, *change, bot=True, stdin=stdin)
            kept = {each for each in self.after[issue["number"]] if not each.startswith(STORY)}
            self.after[issue["number"]] = kept | want["labels"]
            self.counts["changed"] += 1

    def tidy(self, labels: set[str]) -> None:
        """Close the open issues of tasks that are gone, and delete the story labels no issue has any more."""
        ids = {task["id"] for task in self.tasks}
        for issue in [issue for each, issue in self.issues.items() if each not in ids and issue["state"] == "OPEN"]:
            close = ["issue", "close", f"{issue['number']}", "--repo", self.gh.repo, "--reason", "not planned"]
            self.gh.gh(*close, bot=True)  # the board's Auto-archive takes it off; a closed one's task is merged
            self.counts["closed"] += 1
        used = set().union(*self.after.values())
        for each in sorted(each for each in labels if each.startswith(STORY) and each not in used):
            self.gh.gh("label", "delete", each, "--repo", self.gh.repo, "--yes", bot=True)

    def write(self, record: Held) -> None:
        """Write issues.json whole, with the number GitHub gave each task's issue, in the tasks' order."""
        tasks = [
            {"id": each["id"], "number": self.issues[each["id"]]["number"]}
            for each in self.tasks
            if each["id"] in self.issues
        ]
        github.write_json(self.path, record | {"tasks": tasks})


def publish(args: argparse.Namespace) -> tuple[list[str], int]:
    """Put the milestone on GitHub in order, changing only what differs, and write issues.json."""
    milestone = Milestone(args.m, args.clone)
    gh, branch = milestone.gh, milestone.branch()
    held = milestone.milestone()
    wanted = milestone.wanted()
    there = {each["name"] for each in gh.json("label", "list", "--repo", gh.repo, "--limit", "1000", "--json", "name")}
    for each in sorted(set().union(*wanted.values()) - there):  # --force changes one made meanwhile
        gh.gh("label", "create", each, "--repo", gh.repo, "--color", COLOUR, "--force", bot=True)
    record = {"repo": gh.repo, "branch": branch, "milestone": {"number": held["number"], "url": held["html_url"]}}
    kind = milestone.kind() if any(task["id"] not in milestone.issues for task in milestone.tasks) else []
    for task in [task for task in milestone.tasks if task["id"] in wanted]:
        want = {"title": task["name"], "body": body(args.m, task, milestone.scenarios), "milestone": held["title"]}
        want |= {"labels": wanted[task["id"]], "blocked": {milestone.issues[each]["number"] for each in task["waits"]}}
        milestone.issue(task, want, kind, record)
    milestone.tidy(there)
    milestone.write(record)
    counts = milestone.counts
    said = f"Issues: {counts['made']} made, {counts['changed']} changed, {counts['closed']} closed"
    return [f"Milestone: {held['html_url']}", said, f"Wrote: {milestone.path}"], 0


def main(argv: list[str] | None = None) -> int:
    """Run publish-tasks, and print what it did or why it couldn't."""
    parser = argparse.ArgumentParser(prog="publish-tasks", description="Put an approved milestone on GitHub.")
    parser.add_argument("m", help="the milestone, such as m1")
    parser.add_argument("clone", type=Path)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"m\d+", args.m):
        parser.error(f"{args.m} isn't a milestone, such as m1")
    try:
        lines, code = publish(args)
    except GitHubError as error:
        lines, code = [f"{error}"], 1
    sys.stdout.write("\n".join(lines) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
