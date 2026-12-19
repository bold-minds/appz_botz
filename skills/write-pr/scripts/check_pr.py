#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check write-pr's reply and its pr.json against the skill's `## Out` section.

The check looks only at what would mislead a reviewer if it were wrong, never at the description's style.
"""

import importlib.util
import io
import json
import re
import subprocess  # ruff: ignore[suspicious-subprocess-import]: the check runs git, with fixed commands
import sys
from functools import cached_property, partial
from pathlib import Path
from typing import Any

import skill_check
from skill_check.check import TOOK

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
SCHEMA = HERE / "pr.schema.json"
REPORT = HERE.parent / "write-code" / "report.schema.json"
SHORTEST_NAME = 3  # a shorter author name or email would match ordinary words
EXTENSIONS = "go|py|md|js|jsx|ts|tsx|json|yml|yaml|sh|toml|txt|html|css|sql|mod|sum|lock|cfg|ini|rs|rb|java|c|h|feature"
FILE = re.compile(rf"(?:\.{{1,2}}/)*(?:[\w.-]+/)*[\w-][\w.-]*\.(?:{EXTENSIONS})", re.IGNORECASE)  # a file or its path
PRODUCT = re.compile(r"[A-Z][A-Za-z0-9]*\.js")  # a product's name, such as Node.js, rather than a file
LINK = re.compile(r"https?://\S*|\bwww\.\S*", re.IGNORECASE)
LOCAL = re.compile(r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?![\w.-])\S*")  # the reader's own machine
PRIVATE = [
    re.compile(r"https?://|\bwww\.", re.IGNORECASE),
    re.compile(r"(?<![\w.])(?:/home/|/Users/|/root/|/tmp/|~/|[A-Z]:\\)"),
    re.compile(r"[\w.+-]+@[\w-]+\.\w+"),
]
SKILLS = "|".join(re.escape(path.parent.name) for path in sorted(HERE.parent.glob("*/SKILL.md")))
MAKERS = re.compile(rf"\bclaude\b|\b(?:appz|skillz):[\w-]+|\b(?:{SKILLS})\b", re.IGNORECASE)
# A scenario, test or journey named in double quotes, with the word before or after the name
NAMED = re.compile(
    r"\b(?:scenario|test|journey)s?\s+[\"“]([^\"”]+)[\"”]|[\"“]([^\"”]+)[\"”]\s+(?:scenario|test|journey)s?\b",
    re.IGNORECASE,
)
NUMBERS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
COUNT = re.compile(rf"\b([0-9]+|{'|'.join(NUMBERS)})\s+(commit|fix|librar)(?:s|es|y|ies)?\b", re.IGNORECASE)
COUNTED = {"commit": "commits", "fix": "fixes", "librar": "libraries"}  # what a count is of, and the report's list

type Broken = list[tuple[str, object]]


def git(repo: str, *args: str) -> list[str] | None:
    """Run git in the repo and return the lines it prints, or None if it fails."""
    command = ["git", "-C", repo, *args]
    done = subprocess.run(command, capture_output=True, text=True, errors="replace", check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: git is on the path, and no shell reads the arguments
    return done.stdout.splitlines() if done.returncode == 0 else None


class Given:
    """The inputs the check was given, read in. Each is None if it wasn't given or can't be used."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Keep the inputs, and note whether they're for a task or a milestone."""
        self.inputs = inputs
        self.milestone = inputs.get("milestone")
        self.task = inputs.get("task")
        self.repo = inputs.get("repo")

    @cached_property
    def plan_file(self) -> dict[str, Any] | None:
        """Read milestones.json."""
        return checks.plan_at(Path(self.inputs["milestones"])) if "milestones" in self.inputs else None

    @cached_property
    def stories(self) -> dict[str, Any] | None:
        """Read the milestone's stories.json."""
        return checks.stories_at(Path(self.inputs["stories"]), self.milestone) if "stories" in self.inputs else None

    @cached_property
    def tasks_file(self) -> dict[str, Any] | None:
        """Read the milestone's tasks.json."""
        return checks.tasks_at(Path(self.inputs["tasks"]), self.milestone) if "tasks" in self.inputs else None

    @cached_property
    def plan(self) -> dict[str, Any] | None:
        """Find the milestone in milestones.json."""
        milestones = checks.listed(self.plan_file, "milestones")
        return next((each for each in milestones if each["id"] == self.milestone), None)

    @cached_property
    def tasks(self) -> list[dict[str, Any]] | None:
        """List the milestone's tasks."""
        return None if self.tasks_file is None else self.tasks_file["tasks"]

    @cached_property
    def entry(self) -> dict[str, Any] | None:
        """Find the task that was given among the tasks."""
        return next((each for each in self.tasks or [] if each["id"] == self.task), None)

    @cached_property
    def report(self) -> dict[str, Any] | None:
        """Read the task's report.json, unless it has an open question or is another task's."""
        if "report" not in self.inputs:
            return None
        path = Path(self.inputs["report"])
        held = checks.read(path)
        ready = checks.fits(REPORT, held) and not (path.parent / "open-report.json").exists()
        return held if ready and self.task in {None, held["task"]} else None

    @cached_property
    def branch(self) -> str | None:
        """Name the task's branch, or the milestone's branch on GitHub."""
        number = re.fullmatch(r"M([0-9]+)", self.milestone or "")
        if not number:
            return None
        if not self.task:
            return f"origin/milestone/m{number[1]}"
        task = re.fullmatch(r"T([0-9]+)", self.task)
        return f"task/m{number[1]}-t{task[1]}" if task else None

    def has_branch(self) -> bool:
        """Return whether the repo is a clone that has the branch."""
        ref = self.branch or "HEAD"
        return git(self.repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") is not None

    def span(self) -> str | None:
        """Return the commits the description is about: a task's since its base, or a milestone's since main."""
        if not (self.repo and self.branch) or (self.task and self.report is None):
            return None
        return f"{self.report['base']}..{self.branch}" if self.task else f"origin/main...{self.branch}"

    def commits_listed(self) -> bool:
        """Return whether the report lists every commit on the task's branch since its base."""
        if not (self.report and self.repo and self.task and self.branch and self.has_branch()):
            return True
        since = git(self.repo, "rev-list", f"{self.report['base']}..{self.branch}")
        return since is not None and set(since) <= set(self.report["commits"])

    def all_merged(self) -> bool:
        """Return whether a commit on the milestone's branch has each task's name as its title."""
        if self.task or self.tasks is None or not (self.repo and self.branch and self.has_branch()):
            return True
        titles = set(git(self.repo, "log", "--format=%s", self.branch) or [])
        # GitHub adds the pull request's number to the title of a squashed commit
        titles |= {re.sub(r" \(#[0-9]+\)$", "", title) for title in titles}
        return all(each["name"] in titles for each in self.tasks)

    def unready(self) -> list[str]:
        """List each input that was given but can't be used the way `## In` says."""
        right = {
            "milestones": lambda: self.plan is not None or self.milestone is None,
            "stories": lambda: self.stories is not None,
            "tasks": lambda: self.tasks is not None and self.all_merged(),
            "task": lambda: self.tasks is None or self.entry is not None,
            "report": lambda: self.report is not None and self.commits_listed(),
            "issue": lambda: re.fullmatch(r"[1-9][0-9]*", self.inputs["issue"]) is not None,
            "repo": self.has_branch,
        }
        return [name for name, ready in right.items() if name in self.inputs and not ready()]

    def authors(self) -> list[str]:
        """List the names and emails of everyone who made a commit on the branch."""
        if not (self.repo and self.branch) or (self.task and self.report is None):
            return []
        span = f"{self.report['base']}..{self.branch}" if self.task else self.branch
        found = {each.strip() for each in git(self.repo, "log", "--format=%an%n%ae%n%cn%n%ce", span) or []}
        # GitHub is the committer of anything merged on its site, and isn't a person
        return sorted(each for each in found - {"GitHub"} if len(each) >= SHORTEST_NAME)

    def names(self) -> list[str]:
        """List the task's or the milestone's name and the app's name, which a committer's name may be part of."""
        named = self.entry if self.task else self.plan
        apps = [held["app"] for held in (self.plan_file, self.tasks_file) if held is not None]
        return apps + ([named["name"]] if named else [])

    def changed(self) -> list[str] | None:
        """List the files the branch changes, or None if the repo can't say."""
        span = self.span()
        return git(self.repo, "diff", "--name-only", span) if span else None

    def tests(self) -> set[str] | None:
        """List the scenarios, tests and journeys in the stories, the tasks and the report, or None if none is given."""
        if self.stories is None and self.tasks is None and self.report is None:
            return None
        found = {each["name"] for story in checks.listed(self.stories, "stories") for each in story["scenarios"]}
        for task in self.tasks or []:
            found |= set(task["scenarios"])
            found |= {each["name"] for key in ("own", "journeys", "chaos") for each in task[key]}
        found |= {each["test"] for each in (self.report or {}).get("not_new", [])}
        return {name.casefold() for name in found}


def reply_given(argv: list[str]) -> str:
    """Read the reply the check was given: the file named first on the command line, or the hook's reply on stdin.

    skill_check takes the `Took:` lines out before `broken` sees the reply, so the check reads the reply itself to see
    them. A hook's JSON is put back on stdin for skill_check to read.
    """
    if argv == ["--hook"]:
        held = sys.stdin.read()
        sys.stdin = io.StringIO(held)
        return json.loads(held).get("last_assistant_message") or ""
    path = Path(argv[0]) if argv else None
    return path.read_text(encoding="utf-8") if path and path.is_file() else ""


def reply_form(output: list[str], asks: list[str], *, took: bool) -> Broken:
    """Report a reply that isn't one of the forms in `## Out`. `took` says whether it has a `Took:` line."""
    if not output:
        right = bool(asks) and all(line.startswith("Missing:") for line in asks)
    else:
        line = checks.LINE.fullmatch(output[0])
        right = len(output) == 1 and not asks and bool(line) and line[1] != "Page"
        # `Nothing to change:` is followed by a `Took:` line that says what already meets it
        right = right and (line[1] != "Nothing to change" or took)
    return [] if right else [("reply-form", "reply")]


def texts(doc: dict[str, Any]) -> list[tuple[str, str]]:
    """List every text in pr.json with the name of where it is."""
    found = [(key, doc[key]) for key in ("title", "why", "check") if isinstance(doc.get(key), str)]
    what = doc.get("what")
    lines = what if isinstance(what, list) else []
    return found + [(f"what[{place}]", line) for place, line in enumerate(lines) if isinstance(line, str)]


def files_named(text: str) -> list[str]:
    """List the files a text names, each as a path from the repo's root or a file's name, without `./` or `../`."""
    found = []
    for word in LINK.sub("", text).split():
        bare = word.strip("`\"'()[]“”").rstrip(".,;:!?").strip("`\"'()[]“”")
        if FILE.fullmatch(bare) and not PRODUCT.fullmatch(bare):
            found.append(re.sub(r"^(?:\.{1,2}/)+", "", bare))
    return found


def miscounted(text: str, report: dict[str, Any]) -> bool:
    """Return whether a text gives a number of commits, fixes or libraries that isn't what the report lists."""
    for number, thing in COUNT.findall(text):
        said = int(number) if number.isdecimal() else NUMBERS.index(number.lower()) + 1
        if said != len(report[COUNTED[thing.lower()]]):
            return True
    return False


def shared(doc: dict[str, Any], given: Given) -> Broken:
    """Report each text that gives away something private, or says who or what made the change."""
    found: Broken = []
    authors, names = given.authors(), given.names()
    # The title has to be the name exactly, so a committer's name that is part of the name, or of the app's, can't be
    # checked there. It's still checked everywhere else.
    in_names = {one for one in authors if any(checks.holds(name, one) for name in names)}
    for where, text in texts(doc):
        committers = [one for one in authors if where != "title" or one not in in_names]
        said = LOCAL.sub("", text) if where == "check" else text
        if any(pattern.search(said) for pattern in PRIVATE) or any(checks.holds(said, one) for one in committers):
            found.append(("nothing-private", where))
        if MAKERS.search(text):
            found.append(("no-makers", where))
    return found


def facts(doc: dict[str, Any], given: Given) -> Broken:
    """Report each file, scenario or count the description gives that the branch or the inputs don't back up."""
    found: Broken = []
    changed, known = given.changed(), given.tests()
    for where, text in texts(doc):
        named = files_named(text)
        if changed is not None and any(not any(f"/{path}".endswith(f"/{one}") for path in changed) for one in named):
            found.append(("files-in-diff", where))
        tests = [first or second for first, second in NAMED.findall(text)]
        if known is not None and any(name.strip().casefold() not in known for name in tests):
            found.append(("tests-exist", where))
        if given.report is not None and miscounted(text, given.report):
            found.append(("numbers-match", where))
    return found


def matches_inputs(doc: dict[str, Any], given: Given) -> Broken:
    """Report a title or a `closes` that isn't what the inputs say."""
    found: Broken = []
    named = given.entry if given.task else given.plan
    if named is not None and doc.get("title") != named["name"]:
        found.append(("title-name", "title"))
    issue = given.inputs.get("issue", "")
    # the hook has no inputs at all, so it can't tell that no issue was given
    if given.inputs and (not issue or issue.isdecimal()) and doc.get("closes") != (int(issue) if issue else None):
        found.append(("closes-issue", "closes"))
    return found


def broken(output: list[str], asks: list[str], inputs: dict[str, str], *, took: bool) -> Broken:
    """Find each rule the reply breaks, with the rule's id and where it breaks."""
    found = reply_form(output, asks, took=took)
    if found:
        return found
    given = Given(inputs)
    found = checks.inputs_ready(asks, given)
    if not output:
        return found
    path = checks.written_by(output)
    if (path.parent / "open-pr.json").exists():
        found.append(("open-form", path.parent / "open-pr.json"))
    doc = checks.read(path)
    elsewhere = "out" in inputs and Path(inputs["out"]).resolve() != path.parent.resolve()
    if path.name != "pr.json" or elsewhere or doc is None:
        return [*found, ("files-there", path)]
    if not checks.fits(SCHEMA, doc):
        found.append(("pr-schema", path))
    if not isinstance(doc, dict):
        return found
    return found + matches_inputs(doc, given) + shared(doc, given) + facts(doc, given)


if __name__ == "__main__":
    TOOK_LINE = any(TOOK.fullmatch(line.rstrip()) for line in reply_given(sys.argv[1:]).splitlines())
    sys.exit(skill_check.main(__file__, partial(broken, took=TOOK_LINE)))
