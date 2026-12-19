#!/usr/bin/env -S uv run --script
# Copyright 2026 Bold Minds
# /// script
# requires-python = "==3.14.*"
# dependencies = ["jsonschema==4.26.0", "skill-check @ git+https://github.com/bold-minds/skillz_botz@0c926ec54ec7a42676c9a7aed18299c0e35198a2#subdirectory=skill_check"]
# ///
"""Check write-code's reply, its report and the task's branch against the skill's `## Out` section."""

import atexit
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import]: the check runs git and task, with fixed commands
import sys
import tempfile
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from fnmatch import fnmatch
from functools import cache, cached_property
from pathlib import Path, PurePosixPath
from typing import Any

import skill_check

type Broken = list[tuple[str, object]]

HERE = Path(__file__).resolve().parents[1]
SHARED = importlib.util.spec_from_file_location("checks", HERE.parents[1] / "tools" / "checks.py")
checks = importlib.util.module_from_spec(SHARED)  # the code the plugin's checks share, loaded by its path
SHARED.loader.exec_module(checks)
REPORT, OPEN = HERE / "report.schema.json", HERE / "open-report.schema.json"
STARTER_URL = "https://github.com/bold-minds/starter"
MOST_LINES = 400
ALIKE = 0.5  # how alike a file must be to one of the starter's to be that file moved, as git's rename finder has it
CODE = {
    *(".go", ".ts", ".mts", ".cts", ".tsx", ".js", ".mjs", ".cjs", ".jsx", ".svelte", ".astro"),
    *(".py", ".rs", ".java", ".kt", ".rb", ".php", ".c", ".h", ".cc", ".cpp", ".cs", ".swift"),
}
SETTINGS = ("*.config.*", ".*rc*", "tsconfig*")  # a settings file is known by its name, whatever its extension
LOCKS = {"package-lock.json", "go.sum", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "poetry.lock", "uv.lock"}
FAILING = ["Error", "Errorf", "Fatal", "Fatalf", "Fail", "FailNow", "Skip", "Skipf", "SkipNow"]
MARKS = ["// Arrange", "// Act", "// Assert"]
FIELDS = "%H%x1f%an%x1f%ae%x1f%cn%x1f%ce%x1f%P%x1f%B%x1e"
STEP = re.compile(r"(?:Given|When|Then|And|But|\*)\s+(\S.*)")
HEADING = re.compile(r"Scenario(?: Outline)?: (\S.*)")
# How a Go unit test is named: Test_[<Type>_]<Function>_[With<Arrangement>_]<Succeeds|Fails>
GO_TEST_NAME = re.compile(
    r"Test_(?:[A-Za-z][A-Za-z0-9]*_)?[A-Za-z][A-Za-z0-9]*_(?:With[A-Z0-9][A-Za-z0-9]*_)?(?:Succeeds|Fails)"
)
LICENSES = {"license", "license.md", "license.txt", "copying"}  # the names a license file has at the repo's root
CLOSER = ".github/workflows/close-issues.yml"  # the workflow that closes a task's issues when its pull request merges
EMPTY = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"  # git's blob of an empty file, which any task may write
GO_TEST = re.compile(r"^func (Test\w*)\(", re.MULTILINE)
GO_REQUIRE = re.compile(r"^(?:require\s+)?(\S+)\s+v\S+(\s*//\s*indirect)?")
FAIL_CALL = re.compile(rf"\w+\.(?:{'|'.join(FAILING)})\(")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
ID_NAME = re.compile(r"(?<![A-Za-z0-9])(?:[tm][0-9]+|[0-9]{1,2}-[0-9]+)(?![A-Za-z0-9])", re.IGNORECASE)
COMMIT = re.compile(r"[0-9a-f]{4,40}")
SKILLS = sorted(path.name for path in HERE.parent.iterdir() if (path / "SKILL.md").is_file())
# What made the work: the plugins, Claude and the plugin's skills by name. A task may still be about a "skill".
MAKERS = rf"\b(?:appz|skillz|claude|{'|'.join(re.escape(name) for name in SKILLS)})\b"
BAD_MERGE_MESSAGE = re.compile(rf"https?://|co-authored-by|{MAKERS}", re.IGNORECASE)  # git writes a merge's message
BAD_MESSAGE = re.compile(rf"{BAD_MERGE_MESSAGE.pattern}|(?<![A-Za-z0-9])[tm][0-9]+(?![A-Za-z0-9])", re.IGNORECASE)


def run(command: list[str], where: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a fixed command, with git or task as its first word, and keep what it prints."""
    return subprocess.run(command, cwd=where, capture_output=True, text=True, check=False)  # ruff: ignore[subprocess-without-shell-equals-true]: the commands are fixed, and git and task are on the path


def git(where: Path, *args: str) -> str | None:
    """Run git in a folder and return what it prints, or None if it fails."""
    done = run(["git", "-C", str(where), *args])
    return done.stdout if done.returncode == 0 else None


def lines_of(text: str | None) -> list[str]:
    """Split what a command printed into its lines, or return an empty list if it printed nothing."""
    return text.splitlines() if text else []


def read_at(where: Path, commit: str, path: str) -> str:
    """Return a file as it is at a commit, or an empty string if it isn't there."""
    return git(where, "show", f"{commit}:{path}") or ""


def tree_at(where: Path, commit: str) -> dict[str, str]:
    """Return each file in a commit's tree as its path and its blob."""
    listed = (line.partition("\t") for line in lines_of(git(where, "ls-tree", "-r", commit)))
    return {path: head.split()[2] for head, _, path in listed}


def is_test_path(path: str) -> bool:
    """Return whether a file is a test's: under `tests/` or a `testdata/` folder, or a `_test.go` or `.test.ts` file."""
    where = PurePosixPath(path)
    return path.startswith("tests/") or where.name.endswith(("_test.go", ".test.ts")) or "testdata" in where.parts


def is_settings(path: str) -> bool:
    """Return whether a file's name says it is a settings file."""
    return any(fnmatch(PurePosixPath(path).name, pattern) for pattern in SETTINGS)


def quoted_in(text: str, name: str) -> bool:
    """Return whether the text has the name inside double quotes, single quotes or backticks."""
    return any(quote + name + quote in text for quote in "\"'`")


def parse_feature(text: str) -> dict[str, list[list[str]]]:
    """Read a `.feature` file into the steps of each copy of each scenario, by the scenario's name."""
    found: dict[str, list[list[str]]] = {}
    steps: list[str] | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if heading := HEADING.fullmatch(line):
            steps = []
            found.setdefault(heading[1], []).append(steps)
        elif steps is not None and (step := STEP.fullmatch(line)):
            steps.append(step[1])
        elif line and not line.startswith("#"):
            steps = None
    return found


def balanced(text: str) -> int:
    """Return how many more `{` than `}` the text has."""
    return text.count("{") - text.count("}")


def block_after(lines: list[str], start: int) -> tuple[list[str], str]:
    """Return the lines inside the braces that open on a line, and what follows the closing brace on its line."""
    depth, inside = 0, []
    for place in range(start, len(lines)):
        depth += balanced(lines[place])
        if place > start:
            inside.append(lines[place])
        if depth <= 0:
            return inside[:-1], lines[place].partition("}")[2]
    return inside, ""


@dataclass
class GoTest:
    """A Go test function of a test file: its name, its lines, and where it begins in the file."""

    name: str
    first: int
    lines: list[str]


def go_tests(text: str) -> list[GoTest]:
    """Find the test functions of a Go test file."""
    lines = text.splitlines()
    found = []
    for place, line in enumerate(lines, start=1):
        if match := GO_TEST.match(line):
            end = next((n for n in range(place, len(lines)) if lines[n].startswith("}")), len(lines) - 1)
            found.append(GoTest(match[1], place, lines[place - 1 : end + 1]))
    return found


def ifs_wrong(test: GoTest) -> bool:
    """Return whether an `if` of the test does anything but fail or skip the test, or has an `else`."""
    for place, line in enumerate(test.lines):
        if not line.strip().startswith("if "):
            continue
        inside, after = block_after(test.lines, place)
        if after.strip().startswith("else"):
            return True
        open_calls = 0
        for each in (one.strip() for one in inside if one.strip()):
            if open_calls <= 0 and not FAIL_CALL.match(each):
                return True
            open_calls += each.count("(") - each.count(")")
    return False


def marks_wrong(test: GoTest) -> bool:
    """Return whether the three marks aren't comments on lines of their own, in order, once or once per subtest."""
    found = [line.strip() for line in test.lines if line.strip() in MARKS]
    return not found or found != MARKS * (len(found) // len(MARKS))


def wrong_shape(test: GoTest) -> bool:
    """Return whether a Go test breaks the rules for its name, its marks or its `if`s."""
    return not GO_TEST_NAME.fullmatch(test.name) or marks_wrong(test) or ifs_wrong(test)


def changed_lines(diff: str) -> set[int]:
    """Return the line numbers a diff made with no context adds or changes."""
    found: set[int] = set()
    for hunk in HUNK.finditer(diff):
        first, count = int(hunk[1]), int(hunk[2]) if hunk[2] is not None else 1
        found.update(range(first, first + count))
    return found


def differing(old: str, new: str) -> tuple[int, set[int]]:
    """Compare a file with the one it came from: how many lines were added and removed, and which lines are new."""
    count, fresh = 0, set()
    matcher = SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False)
    for kind, old_first, old_end, first, end in matcher.get_opcodes():
        if kind != "equal":
            count += (old_end - old_first) + (end - first)
            fresh.update(range(first + 1, end + 1))
    return count, fresh


def kind_of(path: str) -> str:
    """Return what kind of file a path is: its extension, or its name when it has none, such as `Dockerfile`."""
    where = PurePosixPath(path)
    return where.suffix or where.name


def fingerprint(value: Any) -> str:  # ruff: ignore[any-type]: whatever JSON the files contain
    """Return a hash of a JSON value that doesn't depend on how its file was laid out."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def library_word(name: str) -> str:
    """Return the last word of a library's path, less a major version such as `/v3`."""
    return re.sub(r"/v[0-9]+$", "", name.strip()).rsplit("/", 1)[-1].lower()


def same_library(one: str, other: str) -> bool:
    """Return whether two names are for one library: the same path, or the same last word, in any case."""
    return one.strip().lower() == other.strip().lower() or library_word(one) == library_word(other)


def go_libraries(text: str) -> set[str]:
    """Return the Go modules a go.mod requires directly."""
    matches = (GO_REQUIRE.match(line.strip()) for line in text.splitlines())
    return {match[1] for match in matches if match and not match[2] and "." in match[1].split("/")[0]}


def site_libraries(text: str) -> set[str]:
    """Return the packages a package.json lists in its dependencies and devDependencies."""
    try:
        listing = json.loads(text)
    except ValueError:
        return set()
    groups = [listing.get(key) for key in ("dependencies", "devDependencies")] if isinstance(listing, dict) else []
    return {name for group in groups if isinstance(group, dict) for name in group}


def libraries_of(where: Path, commit: str, tree: dict[str, str]) -> set[str]:
    """Return every library a commit's go.mod and package.json files require."""
    found: set[str] = set()
    for path in tree:
        name = PurePosixPath(path).name
        if name == "go.mod":
            found |= go_libraries(read_at(where, commit, path))
        elif name == "package.json":
            found |= site_libraries(read_at(where, commit, path))
    return found


@dataclass
class Starter:
    """The starter at a tag, cloned into a folder of its own: the folder, and each of its files with its blob.

    `others` has the blob of each file the starter's other tags have and this tag doesn't, so a file copied from
    another tag can be told apart from one copied from this tag.
    """

    folder: Path
    tree: dict[str, str]
    others: set[str] = field(default_factory=set)
    texts: dict[str, str] = field(default_factory=dict)

    def text(self, path: str) -> str:
        """Return what one of the starter's files contains, reading it only once."""
        if path not in self.texts:
            self.texts[path] = read_at(self.folder, "HEAD", path)
        return self.texts[path]

    def origin(self, path: str, text: str) -> str | None:
        """Return the text of the starter's file that a file was copied from, wherever it was moved, or None.

        That's the starter's file at the same path if the text is the same, or else the most alike file of the same
        kind, if at least half of it is the same. So a file the copy renamed is found by what it contains.
        """
        if path in self.tree and text == self.text(path):
            return text
        best, most = None, ALIKE
        for each in (each for each in self.tree if kind_of(each) == kind_of(path)):
            matcher = SequenceMatcher(None, self.text(each).splitlines(), text.splitlines(), autojunk=False)
            if matcher.real_quick_ratio() >= most and matcher.quick_ratio() >= most and matcher.ratio() >= most:
                best, most = self.text(each), matcher.ratio()
        return best


@cache
def starter_at(tag: str) -> Starter | None:
    """Clone the starter at a tag into a temporary folder, which is removed when the check ends.

    The clone is whole, with every tag, because the starter is small and its other tags show what the tag lacks.
    """
    folder = Path(tempfile.mkdtemp(prefix="starter-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    done = run(["git", "clone", "--quiet", "--branch", tag, STARTER_URL, str(folder)])
    if done.returncode != 0:
        return None
    tree = tree_at(folder, "HEAD")
    tags = [each for each in lines_of(git(folder, "tag", "--list")) if each != tag]
    others = {blob for each in tags for blob in tree_at(folder, each).values()}
    return Starter(folder, tree, others - set(tree.values()) - {EMPTY})


def fix_ready(path: Path) -> bool:
    """Return whether the `fix` file is a review, with its list of items, or a checks file, with its commit."""
    fix = checks.read(path)
    return isinstance(fix, dict) and (isinstance(fix.get("items"), list) or "commit" in fix)


class Given(checks.Given):
    """The inputs the check was given, read in: the tasks, the stories and the design's folder."""

    def __init__(self, inputs: dict[str, str]) -> None:
        """Read everything the base class reads, plus the tasks and the stories."""
        super().__init__(inputs, "write-code")
        self.tasks = self.tasks_at(Path(inputs["tasks"])) if "tasks" in inputs else None
        self.stories = self.stories_at(Path(inputs["stories"])) if "stories" in inputs else None

    @staticmethod
    def system_at(path: Path) -> dict[str, Any] | None:
        """Read the design's folder: system.json, with an API for each service called over HTTP."""
        return checks.system_folder(path, drawings=False)

    def tasks_at(self, path: Path) -> dict[str, Any] | None:
        """Read tasks.json as plan-tasks' check does, or return None if it can't be used or lacks the task."""
        tasks = checks.tasks_at(path)
        ids = [each["id"] for each in checks.listed(tasks, "tasks")]
        return tasks if self.inputs.get("task") in ids else None

    def stories_at(self, path: Path) -> dict[str, Any] | None:
        """Read stories.json as plan-tasks' check does, or return None if it can't be used or is another milestone's."""
        return checks.stories_at(path, self.tasks["milestone"] if self.tasks else None)

    def unready(self) -> list[str]:
        """List each input that was given but can't be used the way `## In` says."""
        found = super().unready()
        found += ["tasks"] if "tasks" in self.inputs and self.tasks is None else []
        found += ["stories"] if "stories" in self.inputs and self.stories is None else []
        found += ["repo"] if "repo" in self.inputs and not Path(self.inputs["repo"]).is_dir() else []
        return found + (["fix"] if self.inputs.get("fix") and not fix_ready(Path(self.inputs["fix"])) else [])


@dataclass
class Work:
    """The task being checked, with its report and the folders and commits the rules look at."""

    task: dict[str, Any]
    milestone: str
    stories: dict[str, Any] | None
    system: dict[str, Any] | None
    repo: Path
    out: Path
    report: dict[str, Any]
    fix: Any  # whatever JSON review.json or checks.json contains
    words: list[dict[str, str]] | None = None  # the owner's words, when they were given
    origins: dict[tuple[str, str], str | None] = field(default_factory=dict)

    @property
    def number(self) -> str:
        """The number of the task, such as `3` for `T3`."""
        return self.task["id"][1:]

    @property
    def branch(self) -> str:
        """The name the task's branch has."""
        return f"task/m{self.milestone}-t{self.number}"

    @property
    def tree_path(self) -> Path:
        """Where the task's worktree is: the repo's real path, then `-m<N>-t<n>`."""
        return Path(f"{self.repo.resolve()}-m{self.milestone}-t{self.number}")

    @property
    def head(self) -> str:
        """The last commit of the report."""
        return self.report["commits"][-1]

    @property
    def base(self) -> str:
        """The commit of the milestone's branch the task is built on."""
        return self.report["base"]

    @property
    def kind(self) -> str:
        """The kind of the task."""
        return self.task["kind"]

    @property
    def tag(self) -> str | None:
        """The tag of the starter, from the technical design, or None if it doesn't say one."""
        start = (self.system or {}).get("start")
        tag = start.get("starter") if isinstance(start, dict) else None
        return tag if isinstance(tag, str) and tag else None

    def inputs(self) -> dict[str, Any]:
        """Return what the long run reads from the inputs, so that a change to any of them runs it again."""
        return {"milestone": self.milestone, "task": self.task, "stories": self.stories, "system": self.system}

    def scenarios(self) -> dict[str, list[str] | None]:
        """Return each scenario of the task by its name, with its steps, or None when the stories weren't given."""
        found: dict[str, list[str] | None] = dict.fromkeys(self.task["scenarios"])
        for story in checks.listed(self.stories, "stories") if self.stories else []:
            for scene in checks.listed(story, "scenarios"):
                if scene["name"] in found:
                    found[scene["name"]] = [*scene["given"], *scene["when"], *scene["then"]]
        for own in self.task["own"]:
            found[own["name"]] = [*own["given"], *own["when"], *own["then"]]
        return found

    def not_new(self) -> list[str]:
        """Return the tests the report says already passed."""
        return [each["test"] for each in self.report["not_new"]]

    @cached_property
    def starter(self) -> Starter | None:
        """The starter the foundation copies, or None for any other task, or when it can't be fetched."""
        return starter_at(self.tag) if self.kind == "foundation" and self.tag else None

    def origin(self, path: str, text: str) -> str | None:
        """Return the starter's file that the foundation copied to this file, or None if the task wrote it."""
        if self.starter is None:
            return None
        if (path, text) not in self.origins:
            self.origins[path, text] = self.starter.origin(path, text)
        return self.origins[path, text]

    def from_starter(self, path: str) -> bool:
        """Return whether a file of the last commit is one of the starter's that the foundation copied."""
        return self.origin(path, read_at(self.tree_path, self.head, path)) is not None

    def fresh_lines(self, path: str) -> set[int]:
        """Return the lines of a file at the last commit that are new: changed since the base, and not the starter's."""
        diff = git(self.tree_path, "diff", "--no-renames", "-U0", self.base, self.head, "--", path) or ""
        text = read_at(self.tree_path, self.head, path)
        old = self.origin(path, text)
        return changed_lines(diff) & differing(old, text)[1] if old is not None else changed_lines(diff)

    def changed(self, *flags: str) -> list[str]:
        """List the files that differ between the base and the last commit, by the flags given to `git diff`."""
        return lines_of(git(self.tree_path, "diff", "--no-renames", "--name-only", *flags, self.base, self.head))


def reply_form(output: list[str], asks: list[str]) -> Broken:
    """Report a reply that isn't exactly one of the allowed forms."""
    missing = [line for line in asks if line.startswith("Missing:")]
    if not output:
        right = bool(asks) and len(missing) in {0, len(asks)}
    else:
        match = checks.LINE.fullmatch(output[0])
        right = len(output) == 1 and bool(match) and match[1] != "Page" and not missing
    return [] if right else [("reply-form", "reply")]


def files_there(path: Path, inputs: dict[str, str]) -> Broken:
    """Report a report that can't be read, or isn't `report.json` in the folder given as `out`."""
    right = checks.read(path) is not None and path.name == "report.json"
    right = right and ("out" not in inputs or Path(inputs["out"]).resolve() == path.parent.resolve())
    return [] if right else [("files-there", path)]


def report_form(report: Any, inputs: dict[str, str]) -> Broken:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Report a report that doesn't match its schema or is for another task."""
    right = checks.fits(REPORT, report) and ("task" not in inputs or report["task"] == inputs["task"])
    return [] if right else [("report-form", "report.json")]


def branch_named(work: Work) -> Broken:
    """Report a branch that isn't named for the task, or that the repo doesn't have."""
    right = work.report["branch"] == work.branch
    right = right and git(work.repo, "rev-parse", "--verify", f"refs/heads/{work.branch}") is not None
    return [] if right else [("branch-named", work.branch)]


def worktree_clean(work: Work) -> Broken:
    """Report a worktree that isn't beside the repo, isn't on the task's branch, or has uncommitted work."""
    path = work.tree_path
    listed = {line.removeprefix("worktree ") for line in lines_of(git(work.repo, "worktree", "list", "--porcelain"))}
    right = str(path) in listed
    right = right and git(path, "rev-parse", "--abbrev-ref", "HEAD") == f"{work.branch}\n"
    status = git(path, "status", "--porcelain")
    right = right and status is not None and not status
    return [] if right else [("worktree-clean", path)]


def commits_match(work: Work) -> Broken:
    """Report commits that aren't exactly the branch's own commits since the base."""
    own = lines_of(git(work.tree_path, "rev-list", "--reverse", f"{work.base}..HEAD"))
    right = own == work.report["commits"] and git(work.tree_path, "rev-parse", "HEAD") == f"{work.head}\n"
    return [] if right else [("commits-match", "commits")]


def first_commit(work: Work) -> Broken:
    """Report a first commit whose message isn't the task's name, or that isn't made from the milestone's branch."""
    first = work.report["commits"][0]
    message = (git(work.tree_path, "log", "-1", "--format=%B", first) or "").strip()
    parent = (git(work.tree_path, "rev-parse", f"{first}^") or "").strip()
    reached = bool(parent) and git(work.tree_path, "merge-base", "--is-ancestor", parent, work.base) is not None
    return [] if message == work.task["name"] and reached else [("first-commit", first)]


def commit_records(work: Work) -> list[list[str]]:
    """Return the fields of each commit since the base, oldest first."""
    shown = git(work.tree_path, "log", "--reverse", f"--format={FIELDS}", f"{work.base}..{work.head}") or ""
    return [record.strip("\n").split("\x1f", 6) for record in shown.split("\x1e") if record.strip()]


def messages_clean(work: Work) -> Broken:
    """Report each commit message with a link, a second author, a mention of what made it, or an id."""
    found: Broken = []
    for sha, *_, parents, message in commit_records(work):
        bad = BAD_MERGE_MESSAGE if len(parents.split()) > 1 else BAD_MESSAGE
        found += [("messages-clean", sha)] if bad.search(message) else []
    return found


def identity_kept(work: Work) -> Broken:
    """Report each commit that wasn't made as the repo's own git identity."""
    mine = [(git(work.tree_path, "config", key) or "").strip() for key in ("user.name", "user.email")]
    found: Broken = []
    for sha, author, author_email, committer, committer_email, *_ in commit_records(work):
        if committer_email == "noreply@github.com":  # a merge commit made on GitHub
            continue
        found += [] if [author, author_email] == mine == [committer, committer_email] else [("identity-kept", sha)]
    return found


def tests_placed(work: Work) -> Broken:
    """Report each scenario that isn't in exactly one `.feature` file with its steps word for word."""
    tree = tree_at(work.tree_path, work.head)
    copies: dict[str, list[list[str]]] = {}
    for path in (path for path in tree if path.startswith("tests/behavior/") and path.endswith(".feature")):
        for name, found in parse_feature(read_at(work.tree_path, work.head, path)).items():
            copies.setdefault(name, []).extend(found)
    return [
        ("tests-placed", name)
        for name, steps in work.scenarios().items()
        if len(copies.get(name, [])) != 1 or (steps is not None and steps != copies[name][0])
    ]


def journeys_placed(work: Work) -> Broken:
    """Report each journey and chaos test that has no file of its own with its name in quotes."""
    tree = tree_at(work.tree_path, work.head)
    found: Broken = []
    for key, folder in (("journeys", "tests/e2e/"), ("chaos", "tests/chaos/")):
        texts = [read_at(work.tree_path, work.head, path) for path in tree if path.startswith(folder)]
        found += [
            ("journeys-placed", each["name"])
            for each in work.task[key]
            if not any(quoted_in(t, each["name"]) for t in texts)
        ]
    return found


def is_code(path: str) -> bool:
    """Return whether a file is code that needs unit tests."""
    return PurePosixPath(path).suffix in CODE and not is_test_path(path) and not is_settings(path)


def has_unit_tests(work: Work, tree: dict[str, str], path: str) -> bool:
    """Return whether a file of code has tests of its own in the tree."""
    where = PurePosixPath(path)
    if where.suffix == ".go":
        beside = [each for each in tree if each.endswith("_test.go") and PurePosixPath(each).parent == where.parent]
        return any("//go:build" not in read_at(work.tree_path, work.head, each) for each in beside)
    wanted = tuple(f"{mark}{name}.test." for name in {where.stem, where.name} for mark in ("", "_"))
    inside = (where.parent, where.parent / "tests", where.parent / "__tests__")
    if "src" in where.parts:
        at = where.parts.index("src")
        inside += (PurePosixPath(*where.parts[:at]) / "tests" / PurePosixPath(*where.parts[at + 1 : -1]),)
    return any(PurePosixPath(each).parent in inside and PurePosixPath(each).name.startswith(wanted) for each in tree)


def units_own(work: Work) -> Broken:
    """Report each file of code the task adds or changes that has no unit tests of its own.

    A file the foundation copied from the starter, moved or not, has the starter's tests, so it needs none of its own.
    """
    tree = tree_at(work.tree_path, work.head)
    files = [path for path in work.changed("--diff-filter=AM") if is_code(path) and not work.from_starter(path)]
    return [("units-own", path) for path in files if not has_unit_tests(work, tree, path)]


def is_source(path: str) -> bool:
    """Return whether a changed file's lines count against the size limit."""
    name = PurePosixPath(path).name
    return not (is_test_path(path) or name in LOCKS or name == "README.md")


def most_lines(work: Work) -> tuple[int, Broken]:
    """Return the task's size limit: the `limit` plan-tasks gave the task, when the owner's words say it, or else 400.

    The owner's words say a limit when the entry it points to contains its quote exactly, and the quote contains its
    number, which plan-tasks' check tests the same way. A limit they don't say is reported, and the limit stays 400.
    """
    limit = work.task.get("limit")
    if limit is None:
        return MOST_LINES, []
    said = work.words is not None and checks.limit_quoted(limit, work.words)
    return (limit["lines"], []) if said else (MOST_LINES, [("size-limit", "limit")])


def size_limit(work: Work) -> Broken:
    """Report a first commit that changes more source lines than the task's limit, and a limit the owner didn't give.

    In the foundation, a file copied from the starter counts only the lines that differ from the starter's file, even
    when the copy moved or renamed it.
    """
    most, found = most_lines(work)
    first = work.report["commits"][0]
    tree = tree_at(work.tree_path, first)
    total = 0
    for line in lines_of(git(work.tree_path, "diff", "--no-renames", "--numstat", f"{first}^", first)):
        added, removed, path = line.split("\t", 2)
        if not is_source(path) or added == "-":
            continue
        count = int(added) + int(removed)
        text = read_at(work.tree_path, first, path) if path in tree else None
        old = work.origin(path, text) if text is not None else None
        total += min(count, differing(old, text)[0]) if old is not None else count
    return found + ([] if total <= most else [("size-limit", f"{total} lines")])


def named_in_design(work: Work, name: str) -> bool:
    """Return whether a library is one `built_with` lists, or one the report lists."""
    built = [each.get("library") for each in checks.listed(work.system, "built_with")]
    built = [each for each in built if isinstance(each, str) and each]
    return any(same_library(name, each) for each in [*built, *(each["name"] for each in work.report["libraries"])])


def libraries_listed(work: Work) -> Broken:
    """Report each library the task adds that nothing lists: not the design, not the starter, not the report."""
    before = libraries_of(work.tree_path, work.base, tree_at(work.tree_path, work.base))
    after = libraries_of(work.tree_path, work.head, tree_at(work.tree_path, work.head))
    comes = libraries_of(work.starter.folder, "HEAD", work.starter.tree) if work.starter else set()
    return [
        ("libraries-listed", name)
        for name in sorted(after - before)
        if not named_in_design(work, name) and not any(same_library(name, each) for each in comes)
    ]


def changed_go_tests(work: Work) -> list[tuple[str, GoTest]]:
    """Return each Go unit test the task adds or changes, with the file it's in, leaving out the starter's own."""
    found = []
    for path in work.changed("--diff-filter=AM"):
        text = read_at(work.tree_path, work.head, path)
        if not path.endswith("_test.go") or "//go:build" in text:
            continue
        lines = work.fresh_lines(path)
        found += [
            (path, test) for test in go_tests(text) if lines & set(range(test.first, test.first + len(test.lines)))
        ]
    return found


def go_test_shape(work: Work) -> Broken:
    """Report each Go unit test the task adds or changes that breaks the shape rules, and each name a folder repeats."""
    changed = changed_go_tests(work)
    found: Broken = [("go-test-shape", f"{path} {test.name}") for path, test in changed if wrong_shape(test)]
    tree = tree_at(work.tree_path, work.head)
    for folder in sorted({PurePosixPath(path).parent for path, _ in changed}):
        names = []
        for path in (path for path in tree if path.endswith("_test.go") and PurePosixPath(path).parent == folder):
            text = read_at(work.tree_path, work.head, path)
            names += [] if "//go:build" in text else [test.name for test in go_tests(text)]
        found += [("go-test-shape", f"{folder} {name}") for name in sorted({n for n in names if names.count(n) > 1})]
    return found


def no_makefile(work: Work) -> Broken:
    """Report each Makefile in the last commit's tree, because the app's tasks are in its Taskfile."""
    return [
        ("no-makefile", path)
        for path in tree_at(work.tree_path, work.head)
        if PurePosixPath(path).name.lower() in {"makefile", "gnumakefile"}
    ]


def license_there(work: Work) -> Broken:
    """After the foundation, report a repo with no license, or a new license that isn't the starter's MIT one.

    A repo that had a license before the foundation keeps its own, so any license file will do.
    """
    if work.kind != "foundation":
        return []
    found = sorted(path for path in tree_at(work.tree_path, work.head) if path.lower() in LICENSES)
    if not found:
        return [("license-there", "no license file")]
    if any(path.lower() in LICENSES for path in tree_at(work.tree_path, work.base)):
        return []
    first = work.report["commits"][0]
    year = (git(work.tree_path, "log", "-1", "--format=%cd", "--date=format:%Y", first) or "").strip()
    text = read_at(work.tree_path, work.head, found[0])
    held = text.startswith("MIT License") and f"Copyright (c) {year} Bold Minds" in text
    return [] if held else [("license-there", found[0])]


def issues_closed(work: Work) -> Broken:
    """After the foundation, report a repo without the workflow that closes a task's issues."""
    there = work.kind != "foundation" or CLOSER in tree_at(work.tree_path, work.head)
    return [] if there else [("issues-closed", CLOSER)]


def one_tag(work: Work) -> Broken:
    """In the foundation, report each file it adds or changes that is a file of another tag of the starter.

    A file the same as one that only another tag has came from that tag, and not from the tag the design names.
    """
    if work.starter is None:
        return []
    tree = tree_at(work.tree_path, work.head)
    return [("one-tag", path) for path in work.changed("--diff-filter=AM") if tree[path] in work.starter.others]


def no_id_names(work: Work) -> Broken:
    """Report each file the task adds that is named after an id."""
    return [
        ("no-id-names", path) for path in work.changed("--diff-filter=A") if ID_NAME.search(PurePosixPath(path).name)
    ]


def fix_items(review: Any) -> list[dict[str, Any]]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Return the items of review.json that ask for a fix, or an empty list for anything else."""
    items = review.get("items") if isinstance(review, dict) else None
    items = items if isinstance(items, list) else []
    return [each for each in items if isinstance(each, dict) and each.get("kind") == "fix"]


def fixes_made(work: Work) -> Broken:
    """Report a review item with no entry in `fixes`, and red checks with no commit after the one they were about."""
    if work.fix is None:
        return []
    done = {each["for"] for each in work.report["fixes"]}
    ids = [each.get("id") for each in fix_items(work.fix)]
    found: Broken = [("fixes-made", each) for each in ids if not isinstance(each, str) or each not in done]
    about = work.fix.get("commit") if isinstance(work.fix, dict) else None
    if about is None:
        return found
    newer = (
        isinstance(about, str)
        and COMMIT.fullmatch(about) is not None
        and not work.head.startswith(about)
        and git(work.tree_path, "merge-base", "--is-ancestor", about, work.head) is not None
    )
    return found + ([] if newer else [("fixes-made", about)])


def fast(work: Work) -> Broken:
    """Run the rules that read only the repo's commits and files."""
    found = branch_named(work) + worktree_clean(work) + commits_match(work)
    if found or not work.tree_path.is_dir():
        return found
    for rule in (first_commit, messages_clean, identity_kept, tests_placed, journeys_placed, units_own, size_limit):
        found += rule(work)
    for rule in (libraries_listed, go_test_shape, no_id_names, no_makefile, license_there, issues_closed, one_tag):
        found += rule(work)
    return found + fixes_made(work)


@dataclass
class Passed:
    """What a run of the tests recorded as passing: scenarios, Go tests, Vitest files and Playwright specs."""

    scenarios: set[str]
    go: set[tuple[str, str]]
    files: dict[str, set[str]]
    specs: dict[str, set[str]]
    failing: set[str]  # the Vitest files in which a test failed


def passed_scenarios(held: Any) -> set[str]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read the scenarios in which every step passed from a Cucumber JSON report."""
    found = set()
    for feature in held if isinstance(held, list) else []:
        for element in feature.get("elements", []):
            steps = element.get("steps", [])
            if steps and all(step.get("result", {}).get("status") == "passed" for step in steps):
                found.add(element["name"])
    return found


def passed_go(text: str) -> set[tuple[str, str]]:
    """Read the tests that passed from the lines `go test -json` prints, as the package and the test's name."""
    found = set()
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("Action") == "pass" and event.get("Test"):
            found.add((event["Package"], event["Test"]))
    return found


def vitest_files(held: Any, root: Path) -> dict[str, list[dict[str, Any]]]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read each test file's results from a Vitest JSON report, by the file's path."""
    found: dict[str, list[dict[str, Any]]] = {}
    for result in held.get("testResults", []) if isinstance(held, dict) else []:
        name = (
            Path(result["name"]).relative_to(root).as_posix()
            if Path(result["name"]).is_relative_to(root)
            else result["name"]
        )
        found[name] = result.get("assertionResults", [])
    return found


def passed_files(held: Any, root: Path) -> dict[str, set[str]]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read the tests that passed from a Vitest JSON report, by the path of the test file."""
    return {
        name: {each["fullName"] for each in tests if each.get("status") == "passed"}
        for name, tests in vitest_files(held, root).items()
    }


def failing_files(held: Any, root: Path) -> set[str]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read the test files in which a test didn't pass from a Vitest JSON report."""
    files = vitest_files(held, root)
    return {name for name, tests in files.items() if any(each.get("status") != "passed" for each in tests)}


def passed_specs(suite: Any) -> set[str]:  # ruff: ignore[any-type]: whatever JSON the file contains
    """Read the specs that passed from a Playwright JSON report."""
    if not isinstance(suite, dict):
        return set()
    found = {spec["title"] for spec in suite.get("specs", []) if spec.get("ok")}
    for inner in suite.get("suites", []):
        found |= passed_specs(inner)
    return found


def results_of(folder: Path) -> Passed:
    """Read what the last runs in a copy of the repo left in `.checks/`."""
    done = folder / ".checks"
    go = checks.text_of(done / "unit-go.json") or ""
    site = checks.read(done / "unit-site.json")
    return Passed(
        passed_scenarios(checks.read(done / "behavior.json")),
        passed_go(go),
        passed_files(site, folder),
        {kind: passed_specs(checks.read(done / f"{kind}.json")) for kind in ("e2e", "chaos")},
        failing_files(site, folder),
    )


def copy_of(source: Path, commit: str, folder: Path) -> bool:
    """Clone a repo into a folder and check out a commit, and return whether that worked."""
    cloned = run(["git", "clone", "--quiet", "--no-checkout", str(source), str(folder)])
    return cloned.returncode == 0 and git(folder, "checkout", "--quiet", "--detach", commit) is not None


def run_task(folder: Path, *steps: str) -> bool:
    """Run `task` with the given steps in a folder, and return whether it exited with 0."""
    return run(["task", *steps], folder).returncode == 0


def after_run(work: Work, last: Path) -> Broken:
    """Run the starter's checks on a clean copy of the last commit, and report what doesn't pass."""
    found: Broken = []
    if not (run_task(last, "setup") and run_task(last, "validate")):
        found.append(("validate-passes", work.head))
    passed = results_of(last)
    found += [("tests-pass", name) for name in work.scenarios() if name not in passed.scenarios]
    for key, kind in (("journeys", "e2e"), ("chaos", "chaos")):
        found += [("tests-pass", each["name"]) for each in work.task[key] if each["name"] not in passed.specs[kind]]
    return found


def tests_copied(last: Path, base: Path) -> None:
    """Copy the last commit's tests into the other copy: `tests/`, `_test.go` and `.test.ts` files, and `testdata/`."""
    for path in tree_at(last, "HEAD"):
        if is_test_path(path):
            (base / path).parent.mkdir(parents=True, exist_ok=True)
            (base / path).write_bytes((last / path).read_bytes())


def base_copy(work: Work, folder: Path) -> bool:
    """Make the copy the tests run in without the new code: the repo at the base, or the starter for the foundation."""
    if work.kind == "foundation":
        return work.starter is not None and copy_of(work.starter.folder, "HEAD", folder)
    return copy_of(work.tree_path, work.base, folder)


def red_unit_tests(work: Work, passed: Passed) -> Broken:
    """Report each unit test the task adds or changes that passes without the new code and isn't in `not_new`."""
    listed, found = work.not_new(), []
    for path, test in changed_go_tests(work):
        folder = str(PurePosixPath(path).parent)
        ran = any(
            name == test.name and (package == folder or package.endswith(f"/{folder}")) for package, name in passed.go
        )
        if ran and path not in listed:
            found.append(("tests-red", f"{path} {test.name}"))
    added = set(work.changed("--diff-filter=A"))
    changed = [path for path in work.changed("--diff-filter=AM") if path.endswith(".test.ts") and path not in listed]
    found += [("tests-red", path) for path in changed if not file_red(path, added, passed) and work.fresh_lines(path)]
    return found


def file_red(path: str, added: set[str], passed: Passed) -> bool:
    """Return whether a Vitest file the task adds or changes fails as it should without the new code.

    A file the task adds is new throughout, so none of its tests may pass. A file it changes keeps its old tests, which
    still pass, so at least one of its tests has to fail.
    """
    if path in added:
        return not passed.files.get(path)
    return path not in passed.files or path in passed.failing


def before_run(work: Work, last: Path, base: Path) -> Broken:
    """Run the new tests on the copy without the new code, and report each that passes there."""
    if not base_copy(work, base):
        return [("tests-red", "the copy without the new code")]
    tests_copied(last, base)
    run_task(base, "setup")
    run_task(base, "behavior")
    run_task(base, "unit")
    passed = results_of(base)
    listed = work.not_new()
    found: Broken = [
        ("tests-red", name) for name in work.scenarios() if name in passed.scenarios and name not in listed
    ]
    return found + red_unit_tests(work, passed)


def slow(work: Work) -> Broken:
    """Run the starter's checks, which take long, on the last commit and on the copy without the new code.

    Each copy's folder has a name no other run has, because the starter takes its Compose project's name from it.
    """
    with tempfile.TemporaryDirectory(prefix="write-code-") as folder:
        last = Path(tempfile.mkdtemp(prefix="last-", dir=folder))
        base = Path(tempfile.mkdtemp(prefix="base-", dir=folder))
        if not copy_of(work.tree_path, work.head, last):
            return [("validate-passes", work.head)]
        return after_run(work, last) + before_run(work, last, base)


def kept(out: Path, commit: str) -> Path:
    """Return the file where the results of the long run for a commit are kept."""
    return out / ".runs" / f"{commit}.json"


def slow_kept(work: Work) -> Broken:
    """Return nothing when a passing long run was kept for this commit, report and inputs, or else run it."""
    results = checks.read(kept(work.out, work.head))
    passed = isinstance(results, dict) and [results.get(key) for key in ("commit", "report", "inputs", "slow")] == [
        work.head,
        fingerprint(work.report),
        fingerprint(work.inputs()),
        [],
    ]
    return [] if passed else slow(work)


def keep(work: Work, slow_found: Broken | None, found: Broken) -> Broken:
    """Write what the check found for the last commit, and report it if the file can't be written.

    The results are kept with a hash of the report and of the inputs, so a change to either runs the long run again.
    Only a long run that passed is kept as `[]`. One that failed, such as with Docker down or a flaky test, or one
    that was skipped, is kept as null, so the next check runs it again.
    """
    path = kept(work.out, work.head)
    results = {
        "commit": work.head,
        "report": fingerprint(work.report),
        "inputs": fingerprint(work.inputs()),
        "slow": [] if slow_found == [] else None,
        "broken": [[rule, str(where)] for rule, where in found],
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(results), encoding="utf-8")
    except OSError:
        return [("check-ran", path)]
    return []


def check_ran(report: dict[str, Any], out: Path) -> Broken:
    """Report a last commit, or a report, that this check hasn't run on and passed."""
    head = report["commits"][-1]
    results = checks.read(kept(out, head))
    right = isinstance(results, dict) and [results.get(key) for key in ("commit", "report", "broken")] == [
        head,
        fingerprint(report),
        [],
    ]
    return [] if right else [("check-ran", head)]


def work_of(path: Path, report: dict[str, Any], inputs: dict[str, str], given: Given) -> Work | None:
    """Collect what the rules that read the repo need, or return None when the inputs for them weren't all given."""
    if not {"tasks", "task", "repo"} <= inputs.keys() or given.tasks is None:
        return None
    task = next(each for each in checks.listed(given.tasks, "tasks") if each["id"] == inputs["task"])
    fix = checks.read(Path(inputs["fix"])) if inputs.get("fix") else None
    milestone, repo = given.tasks["milestone"][1:], Path(inputs["repo"])
    return Work(task, milestone, given.stories, given.system, repo, path.parent, report, fix, given.words)


def written(path: Path, inputs: dict[str, str], given: Given) -> Broken:
    """Report what's wrong with the report and with the work it describes."""
    found = files_there(path, inputs)
    report = checks.read(path)
    found += report_form(report, inputs) if report is not None else []
    if found or not checks.fits(REPORT, report):
        return found
    work = work_of(path, report, inputs, given)
    if work is None:
        return check_ran(report, path.parent)
    found = fast(work)
    slow_found = slow_kept(work) if work.tree_path.is_dir() and not found else None
    found += slow_found or []
    return found + keep(work, slow_found, found)


def broken(output: list[str], asks: list[str], inputs: dict[str, str]) -> Broken:
    """Return each rule the reply breaks, as its id and where it breaks."""
    found = reply_form(output, asks)
    given = Given(inputs)
    found += checks.inputs_ready(asks, given)
    out = checks.out_of(output, inputs)
    if out is None or any(line.startswith("Missing:") for line in asks):
        return found
    found += checks.open_form(asks, out / "open-report.json", OPEN)
    path = checks.written_by(output)
    return found + (written(path, inputs, given) if path is not None else [])


if __name__ == "__main__":
    sys.exit(skill_check.main(__file__, broken))
