#!/usr/bin/env python3
"""Check a review round of a task's pull request: facts, not prose. Every comment sorted and answered once, every fix
in the code the pull request now holds, every skill change citing its comment word for word and proven by a test that
fails without it, the pull request refreshed, its checks green, the log written.

Usage: python3 check-review.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                               <requirements folder> <round> <repo> <base> <owner>/<name> <skills repo> [--chat <file>]
       python3 check-review.py <the first eleven> --staff
  (the first ten are write-code's arguments; then the app's GitHub repository, the git repository holding the skills
  write-code, plan-tasks and design-system as skills/<name>/, and the file of review feedback given in chat, if any.
  --staff: the round is staff-review's findings (<tasks folder>/T<n>/staff/findings.md), not the owner's comments;
  it takes no skills repo (none is changed: the skills these scripts sit among are read) and no chat)

Reads the latest round of its kind (the owner's, or with --staff the findings'), <tasks folder>/T<n>/review-<r>/
(review.json, written by read-review.py; review.md, its blocks filled), <tasks folder>/T<n>/fixes.md, comments.md,
pr.md, pr-changes.md, report.md and validate.txt, <tasks folder>/data/issues.md, <tasks folder>/reviews.md (the log),
the skills repo, and GitHub through `gh` (as the App when one is configured: write-pr's app_token.py).

Prints each FAIL, one per broken fact, each starting with its kind, then `FAILS: <n>` last; exits 1 when n > 0:
  inputs:  read-review.py --inputs' Missing: lines; no round read yet
  form:    a comment of review.json with no `## <key>` block in review.md, or a block for none; a block's Kind not
           fix, question, owner's call or later; a fix's Cause not `missing: write-code <file>`, `wrong: write-code
           <file>`, `upstream: <skill> <file>`, `slip: <skill> <file> <rule>` (the file in skills/<skill>/) or
           `slip: <skill> one-off` (a judgement, no rule broken and none to write), any other kind's not `none`; a
           finding's (`staff-<k>`) fix Cause not a slip or upstream; a Change not a commit, `asked` (missing, wrong or
           upstream) or `none` (a slip, an upstream finding, and every kind but fix); a commit with no `Test:`; a
           later with no `Issue: <title>`; no Reply
  ask:     an owner's call, or a fix whose rule is asked (Change: asked), with no `Pick:` in its Reply
  change:  a finding's Change a commit (findings are not the owner's words: they never change a skill); a Change that
           isn't a commit of the skills repo; a commit that changes nothing under skills/<skill>/ of its
           Cause; a commit message without the comment, in double quotes, word for word; a Test that doesn't prove it:
           a use task folder (references/tests/<area>/<n>/) whose grade.py doesn't print `FAILS: 0` on good/ and more
           on bad/, or whose rule's line in references/<area>.md is the same at the commit's parent; a
           `<file>::<Class>.<method>` unit test that doesn't pass at the commit or doesn't fail at its parent with
           the commit's test files added. A skill change is the owner's to review: no pull request on the skills
           repo's GitHub repository (its origin) from skills/<app>-t<n>-r<round>, or the commit not one of its
           commits, or on the skills repo's main while it is unmerged; its body without the comment quoted
           (`> <comment>`); the Reply not linking it; the signed-in gh user not its assignee or, with an App, not
           asked to review it
  slip:    a slip of the owner's comment whose cause the log already holds as a slip, with no commit making it a test
           case (a one-off slip and a finding's slip take none)
  fixes:   a fix with no line ``- `<key>`: …`` in T<n>/fixes.md, or a line there for no fix; fixes.md not on the
           round's head (`# Fixes: M<N> T<n>, on <sha>`)
  head:    with a fix: the pull request's head still the round's; not the task branch's commit; report.md's
           `## Built` Commit or validate.txt's HEAD another commit (write-code's revise not run on it)
  pr:      the pull request's title or body not pr.md's; comments.md not one line `<key>: <comment>` per comment;
           pr-changes.md without a line `- "<comments.md's line>": …` for each
  replies: a comment without exactly one reply carrying its marker (`<!-- address-review: <key> -->`); a line
           comment's reply, or a chat item's that names a thread, not in that thread; another's not a comment on the
           pull request quoting it; with an App configured, a reply not by the App. With --staff: a finding's reply on
           the pull request at all (it is recorded in review.md's Reply, never posted)
  later:   a later's reply naming no issue `#<n>`, or that issue not there, not in the task issue's milestone, or not
           carrying the comment's marker; with --staff, no issue carrying the finding's marker, or one in another
           milestone
  checks:  the checks on the pull request's head: none, one not finished, or one that didn't pass
  log:     <tasks folder>/reviews.md without exactly one line per comment of the round, in the form
           `- T<n> #<pr> r<round> <key>: "<comment>" → <kind> → <cause> → <change> → <result>`
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "..")
CHECK_CODE = os.path.join(SKILLS, "write-code", "scripts", "check-code.py")
CHECK_TASKS = os.path.join(SKILLS, "plan-tasks", "scripts", "check-tasks.py")
sys.path.insert(0, os.path.join(SKILLS, "write-pr", "scripts"))
import app_token  # noqa: E402

KINDS = ("fix", "question", "owner's call", "later")
FIELDS = ("Comment", "Where", "Kind", "Cause", "Change", "Test", "Issue", "Reply")
CAUSE = re.compile(r"^(missing|wrong|upstream|slip): ([a-z]+-[a-z]+) (\S+)(?: (\S.*))?$")
SHA = re.compile(r"^[0-9a-f]{7,40}$")
CHAT = re.compile(r"^- ([A-Z][a-z]+ \d{1,2}(?:st|nd|rd|th), \d{4}), (.+?): (\S.*)$")
FIXES_HEAD = re.compile(r"^# Fixes: M(\d+) (T\d+), on ([0-9a-f]{7,40})$")
ISSUE = re.compile(r"^- (T\d+): #(\d+) https://\S+$")
GREEN = {"success", "neutral", "skipped"}
ARROW = " → "


def marker(key):
    return f"<!-- address-review: {key} -->"


MARKED = re.compile(r"<!-- address-review: (\S+) -->")
# staff-review's marks: each finding's, and its review's body
STAFF = re.compile(r"<!-- staff-review: (\d+) -->")
STAFF_REVIEW = "<!-- staff-review: review -->"
# a chat item's <where> naming the line-comment thread it answers
THREAD = re.compile(r"^(?:thread |line-)(\d+)$")
# a GitHub remote's URL, https or ssh
GITHUB = re.compile(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")
CHECK_STAFF = os.path.join(SKILLS, "staff-review", "scripts", "check-staff.py")


def staff_marker(k):
    return f"<!-- staff-review: {k} -->"


def is_finding(key):
    return key.startswith("staff-")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return p.returncode, p.stdout


def given(folder, *rest):
    return "/".join([folder.rstrip("/") or "/"] + list(rest))


def plain(text):
    """A comment as one line: its whitespace runs made one space."""
    return " ".join((text or "").split())


# ---- GitHub ---------------------------------------------------------------------------------------------------------
class GitHubError(Exception):
    pass


class GitHub:
    """`gh api`, as the App when one is configured (a token for this one repository), else the signed-in gh user."""

    def __init__(self, repo):
        self.repo = repo
        try:
            self.cfg = app_token.load_config()
            self.token = app_token.token_for(repo, self.cfg)
        except app_token.AppError as e:
            raise GitHubError(f"app: {e}")
        self.bot = app_token.login(self.cfg) if self.token else None

    def call(self, method, path, body=None):
        env = dict(os.environ)
        if self.token:
            env["GH_TOKEN"] = self.token
        args = ["gh", "api", path, "-X", method] + (["--input", "-"] if body is not None else [])
        p = subprocess.run(args, input=None if body is None else json.dumps(body), capture_output=True, text=True,
                           env=env)
        if p.returncode != 0:
            raise GitHubError(((p.stderr or p.stdout).strip().splitlines() or ["gh failed"])[0][:200])
        return json.loads(p.stdout) if p.stdout.strip() else None

    def get(self, path):
        return self.call("GET", f"/repos/{self.repo}{path}")

    def pages(self, path):
        out, page = [], 1
        while True:
            got = self.get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}") or []
            out += got
            if len(got) < 100:
                return out
            page += 1

    def pull(self, branch):
        owner = self.repo.split("/")[0]
        got = self.get(f"/pulls?state=open&head={owner}:{branch}") or []
        return got[0] if got else None

    def comments(self, number):
        """Every comment on the pull request: (line comments, reviews, conversation comments)."""
        return (self.pages(f"/pulls/{number}/comments"), self.pages(f"/pulls/{number}/reviews"),
                self.pages(f"/issues/{number}/comments"))


def me():
    """The signed-in gh user, read without the App's token: the owner who reviews."""
    p = subprocess.run(["gh", "api", "/user"], capture_output=True, text=True)
    if p.returncode != 0:
        raise GitHubError(((p.stderr or p.stdout).strip().splitlines() or ["gh failed"])[0][:200])
    return json.loads(p.stdout)["login"]


def skills_github(skills):
    """The skills repo's GitHub repository, `<owner>/<name>`, from its origin's URL as configured; None without one."""
    m = GITHUB.search(git(skills, "config", "--get", "remote.origin.url")[1].strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def skills_branch(a, r):
    """The skills repo's branch for round r's skill changes: skills/<the app's repository name>-t<n>-r<r>."""
    return f"skills/{a[10].split('/')[1].lower()}-{a[1].lower()}-r{r}"


def skills_pr(gh, branch):
    """The skills repo's pull request from the branch, open, closed or merged; None when there is none."""
    got = gh.get(f"/pulls?state=all&head={gh.repo.split('/')[0]}:{branch}") or []
    return got[0] if got else None


def on_main(skills, sha):
    return git(skills, "merge-base", "--is-ancestor", sha, "refs/heads/main")[0] == 0


def staff_issue(gh, key):
    """The issue a later finding opened, found by its marker; None when there is none."""
    return next((i["number"] for i in gh.pages("/issues?state=all")
                 if marker(key) in (i.get("body") or "") and "pull_request" not in i), None)


def is_bot(user, bot):
    return (user or {}).get("type") == "Bot" or (bot is not None and (user or {}).get("login") == bot)


def replies_of(lines, talk):
    """Each marked reply on the pull request: {key: [(kind, comment)]}."""
    out = {}
    for kind, items in (("line", lines), ("talk", talk)):
        for c in items:
            for key in MARKED.findall(c.get("body") or ""):
                out.setdefault(key, []).append((kind, c))
    return out


def chat_items(path):
    """The chat file's items: ([{key, date, where, words}], form FAILs)."""
    text = read(path)
    if text is None:
        return [], [f"{path}: no such file"]
    items, fails = [], []
    for l in text.splitlines():
        if not l.strip() or l.startswith("# "):
            continue
        m = CHAT.match(l.rstrip())
        if not m:
            fails.append(f"{path}: a line not `- <Month> <day>, <year>, <where>: <the owner's words>`: {l[:70]}")
            continue
        date, where, words = m.group(1), m.group(2).strip("`"), m.group(3)
        key = "chat-" + hashlib.sha1(f"{date}|{where}|{plain(words)}".encode()).hexdigest()[:7]
        t = THREAD.match(where)
        items.append({"key": key, "date": date, "where": where, "words": plain(words),
                      "answers": int(t.group(1)) if t else None})
    return items, fails


# ---- the round ------------------------------------------------------------------------------------------------------
def rounds(tasks, tid):
    """The round folders of the task, in order: [(r, path)]."""
    folder = os.path.join(tasks, tid)
    found = []
    for name in os.listdir(folder) if os.path.isdir(folder) else []:
        m = re.fullmatch(r"review-(\d+)", name)
        if m and os.path.isfile(os.path.join(folder, name, "review.json")):
            found.append((int(m.group(1)), os.path.join(folder, name)))
    return sorted(found)


def parse_review(text):
    """review.md's blocks: ({key: {field: value}}, [keys in order], form FAILs)."""
    blocks, order, fails, cur = {}, [], [], None
    for l in (text or "").splitlines():
        if l.startswith("## "):
            cur = l[3:].strip()
            if cur in blocks:
                fails.append(f"form: review.md has `## {cur}` twice")
            blocks[cur] = {}
            order.append(cur)
            continue
        if cur is None or not l.strip():
            continue
        m = re.match(r"^(\w+):(?: (.*))?$", l)
        if m and m.group(1) in FIELDS:
            blocks[cur][m.group(1)] = (m.group(2) or "").strip()
        else:
            fails.append(f"form: `## {cur}`: a line not `<{'|'.join(FIELDS)}>: <value>`: {l[:60]}")
    return blocks, order, fails


def task_issue(tasks, tid):
    for l in (read(os.path.join(tasks, "data", "issues.md")) or "").splitlines():
        m = ISSUE.match(l.rstrip())
        if m and m.group(1) == tid:
            return int(m.group(2))
    return None


def log_line(tid, pr, r, c, b, result):
    cause = b.get("Cause") or "none"
    change = b.get("Change") or "none"
    if SHA.match(change):
        change = change[:7]
    return (f"- {tid} #{pr} r{r} {c['key']}: \"{c['text']}\"{ARROW}{b.get('Kind') or '?'}{ARROW}{cause}{ARROW}"
            f"{change}{ARROW}{result}")


def log_prefix(tid, pr, r, key):
    return f"- {tid} #{pr} r{r} {key}: "


# ---- proofs ---------------------------------------------------------------------------------------------------------
class Checkout:
    """A fresh checkout of a commit of the skills repo, removed on exit."""

    def __init__(self, repo, rev):
        self.repo, self.rev = repo, rev

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="address-review-")
        self.path = os.path.join(self.tmp, "co")
        if git(self.repo, "worktree", "add", "--detach", "-q", self.path, self.rev)[0] != 0:
            raise RuntimeError(f"can't check out {self.rev}")
        return self.path

    def __exit__(self, *exc):
        git(self.repo, "worktree", "remove", "--force", self.path)
        shutil.rmtree(self.tmp, ignore_errors=True)
        git(self.repo, "worktree", "prune")


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600)
    return p.returncode, (p.stdout + p.stderr).strip().splitlines()


def fails_n(lines):
    last = lines[-1] if lines else ""
    m = re.fullmatch(r"FAILS: (\d+)", last)
    return int(m.group(1)) if m else None


def prove(skills, sha, test, key):
    """Whether the Test proves the change: a list of FAILs."""
    parent = git(skills, "rev-parse", "-q", f"{sha}^")[1].strip()
    if "::" in test:
        path, name = test.split("::", 1)
        folder, module = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0]
        changed = git(skills, "diff", "--name-only", parent, sha)[1].splitlines() if parent else []
        tests = [p for p in changed if re.search(r"(^|/)tests/", p)]
        with Checkout(skills, sha) as co:
            code, out = run([sys.executable, "-m", "unittest", f"{module}.{name}"], os.path.join(co, folder))
            if code != 0:
                return [f"change: `{key}`'s Test `{test}` doesn't pass at {sha[:7]}: {(out or [''])[-1][:70]}"]
        if not parent:
            return [f"change: `{key}`'s commit {sha[:7]} has no parent to fail its Test on"]
        with Checkout(skills, parent) as co:
            for p in tests:
                body = subprocess.run(["git", "-C", skills, "show", f"{sha}:{p}"], capture_output=True).stdout
                os.makedirs(os.path.dirname(os.path.join(co, p)), exist_ok=True)
                with open(os.path.join(co, p), "wb") as f:
                    f.write(body)
            code, out = run([sys.executable, "-m", "unittest", f"{module}.{name}"], os.path.join(co, folder))
            if code == 0:
                return [f"change: `{key}`'s Test `{test}` passes at {sha[:7]}'s parent too: it proves nothing"]
        return []
    folder = test.rstrip("/")
    m = re.match(r"^(skills/[a-z]+-[a-z]+/references)/tests/([a-z0-9_-]+)/[^/]+$", folder)
    if not m:
        return [f"change: `{key}`'s Test `{test}` is neither a use task folder (skills/<skill>/references/tests/<area>/"
                f"<n>) nor `<test file>::<Class>.<method>`"]
    ref = f"{m.group(1)}/{m.group(2)}.md"
    fails = []
    with Checkout(skills, sha) as co:
        task = read(os.path.join(co, folder, "task.json"))
        if task is None:
            return [f"change: `{key}`'s use task `{folder}` isn't at {sha[:7]}"]
        for arm, want in (("good", 0), ("bad", None)):
            code, out = run([sys.executable, os.path.join(co, folder, "grade.py"), os.path.join(co, folder, arm)], co)
            n = fails_n(out)
            if n is None or (want == 0 and n != 0) or (want is None and n == 0):
                fails.append(f"change: `{key}`'s use task `{folder}` grades {arm}/ `{(out or ['no output'])[-1][:40]}`,"
                             f" not {'FAILS: 0' if want == 0 else 'a FAIL'}")
        rule = (json.loads(task).get("rule") or "")
    line = lambda text: next((l for l in (text or "").splitlines() if l.startswith(f"**{rule}. ")), None)
    now = line(subprocess.run(["git", "-C", skills, "show", f"{sha}:{ref}"], capture_output=True, text=True).stdout)
    before = line(subprocess.run(["git", "-C", skills, "show", f"{parent}:{ref}"], capture_output=True,
                                 text=True).stdout) if parent else None
    if now is None:
        fails.append(f"change: `{key}`'s use task is for {rule or 'no rule'}, which `{ref}` doesn't hold at {sha[:7]}")
    elif now == before:
        fails.append(f"change: `{key}`'s rule {rule} is the same before {sha[:7]}: the commit neither adds nor changes it")
    return fails


# ---- the check ------------------------------------------------------------------------------------------------------
def is_staff_round(folder):
    return bool(json.loads(read(os.path.join(folder, "review.json"))).get("staff"))


def state(a):
    """What the round is: the arguments, its folder, review.json and review.md's blocks. The latest round of its kind:
    the owner's, or with --staff the findings'."""
    tasks, tid = a[0], a[1]
    found = [x for x in rounds(tasks, tid) if is_staff_round(x[1]) == a[13]]
    if not found:
        return None
    r, folder = found[-1]
    data = json.loads(read(os.path.join(folder, "review.json")))
    blocks, order, fails = parse_review(read(os.path.join(folder, "review.md")))
    return {"r": r, "folder": folder, "data": data, "blocks": blocks, "order": order, "form": fails}


def pre_post(a, s, gh=None):
    """The facts that hold before any reply is posted: form, ask, change, slip, fixes, head, pr."""
    tasks, tid, n, repo, base, skills = a[0], a[1], int(a[3]), a[8], a[9], a[11]
    fails = list(s["form"])
    comments = s["data"]["comments"]
    keys = [c["key"] for c in comments]
    for k in keys:
        if k not in s["blocks"]:
            fails.append(f"form: `{k}` has no `## {k}` block in review.md")
    for k in s["order"]:
        if k not in keys:
            fails.append(f"form: review.md has `## {k}`, a comment the round doesn't hold")
    log = read(os.path.join(tasks, "reviews.md")) or ""
    any_fix, proposed = False, []
    for c in comments:
        b = s["blocks"].get(c["key"])
        if b is None:
            continue
        k, kind, cause, change = c["key"], b.get("Kind", ""), b.get("Cause", ""), b.get("Change", "")
        if kind not in KINDS:
            fails.append(f"form: `{k}`'s Kind `{kind}` isn't fix, question, owner's call or later")
            continue
        if not b.get("Reply"):
            fails.append(f"form: `{k}` has no Reply")
        if kind == "later" and not b.get("Issue"):
            fails.append(f"form: `{k}`, a later, has no `Issue: <title>`")
        if kind == "owner's call" and "Pick:" not in b.get("Reply", ""):
            fails.append(f"ask: `{k}`, an owner's call, asks with no `Pick:` in its Reply")
        if kind != "fix":
            if cause != "none" or change != "none":
                fails.append(f"form: `{k}`, a {kind}, has Cause `{cause}` and Change `{change}`, not none and none")
            continue
        any_fix = True
        cm = CAUSE.match(cause)
        one_off = bool(cm) and cm.group(1) == "slip" and cm.group(3) == "one-off" and not cm.group(4)
        if not cm or (cm.group(1) in ("missing", "wrong") and cm.group(2) != "write-code") or \
                (cm.group(1) == "upstream" and cm.group(2) == "write-code") or \
                (cm.group(1) == "slip" and not cm.group(4) and not one_off):
            fails.append(f"form: `{k}`'s Cause `{cause}` isn't `missing: write-code <file>`, `wrong: write-code "
                         f"<file>`, `upstream: <skill> <file>`, `slip: <skill> <file> <rule>` or `slip: <skill> "
                         f"one-off`")
            continue
        how, skill, file_ = cm.group(1), cm.group(2), cm.group(3)
        finding = is_finding(k)
        if not os.path.isdir(os.path.join(skills, "skills", skill)):
            fails.append(f"form: `{k}`'s Cause names {skill}, which the skills repo doesn't hold")
        if finding and how not in ("slip", "upstream"):
            fails.append(f"form: `{k}`, a staff-review finding, has Cause `{cause}`: a finding's fix is a slip or an "
                         f"upstream gap, never a rule of write-code")
        if finding and SHA.match(change):
            fails.append(f"change: `{k}`, a staff-review finding, has the skill commit {change[:7]}: findings are not "
                         f"the owner's words and never change a skill")
            continue
        if how == "slip":
            if one_off and change != "none":
                fails.append(f"form: `{k}`, a one-off slip, has Change `{change}`: a judgement makes no rule, so none")
            elif change != "none" and not SHA.match(change):
                fails.append(f"form: `{k}`, a slip, has Change `{change}`, not none or a commit")
            seen = [l for l in log.splitlines() if f"{ARROW}fix{ARROW}{cause}{ARROW}" in l
                    and not l.startswith(log_prefix(tid, s["data"]["pr"], s["r"], k))]
            if seen and not SHA.match(change) and not one_off and not finding:
                fails.append(f"slip: `{k}`'s slip, `{cause}`, is in the log already: a slip seen twice becomes a test "
                             f"case, committed")
        elif finding and change not in ("asked", "none"):
            fails.append(f"form: `{k}`, a staff-review finding, has Change `{change}`, not `asked` or `none`")
        elif not finding and change != "asked" and not SHA.match(change):
            fails.append(f"form: `{k}`'s Change `{change}` is neither a commit of the skills repo nor `asked`")
        if change == "asked" and "Pick:" not in b.get("Reply", ""):
            fails.append(f"ask: `{k}`'s rule is asked, with no `Pick:` in its Reply")
        if SHA.match(change):
            if not b.get("Test"):
                fails.append(f"form: `{k}`'s Change {change[:7]} has no `Test:`")
            fails += changed(skills, k, c["text"], change, skill, b.get("Test"))
            if git(skills, "rev-parse", "-q", "--verify", f"{change}^{{commit}}")[0] == 0:
                proposed.append((k, c["text"], change, b.get("Reply", "")))
    if proposed:
        fails += skill_prs(a, s, proposed)
    # fixes.md: the code fixes for write-code's revise
    fx = read(os.path.join(tasks, tid, "fixes.md"))
    fixes = [c["key"] for c in comments if s["blocks"].get(c["key"], {}).get("Kind") == "fix"]
    if fixes:
        lines = [l.rstrip() for l in (fx or "").splitlines() if l.strip()]
        m = FIXES_HEAD.match(lines[0]) if lines else None
        if fx is None:
            fails.append(f"fixes: no {tid}/fixes.md for write-code's revise")
        elif not m or (int(m.group(1)), m.group(2)) != (n, tid) or not s["data"]["head"].startswith(m.group(3)):
            fails.append(f"fixes: fixes.md isn't `# Fixes: M{n} {tid}, on {s['data']['head'][:12]}`, the round's head")
        listed = [mm.group(1) for l in lines[1:] for mm in [re.match(r"^- `([^`]+)`: \S", l)] if mm]
        for k in fixes:
            if listed.count(k) != 1:
                fails.append(f"fixes: `{k}`, a fix, has {listed.count(k)} lines in fixes.md, not one")
        for k in listed:
            if k not in fixes:
                fails.append(f"fixes: fixes.md lists `{k}`, which isn't a fix")
    # the pull request
    try:
        gh = gh or GitHub(a[10])
        pr = gh.pull(f"task/m{n}-{tid.lower()}")
    except GitHubError as e:
        return fails + [f"head: can't read the pull request: {e}"]
    if pr is None:
        return fails + [f"head: no open pull request from task/m{n}-{tid.lower()}"]
    head = pr["head"]["sha"]
    local = git(repo, "rev-parse", "-q", "--verify", f"refs/heads/task/m{n}-{tid.lower()}")[1].strip()
    if any_fix:
        if head == s["data"]["head"]:
            fails.append(f"head: the pull request's head is still {head[:12]}, the round's: push the fixed commit "
                         f"(push-as-app.py --force)")
        if head != local:
            fails.append(f"head: the pull request's head {head[:12]} isn't the task branch's commit {local[:12]}")
        report = read(os.path.join(tasks, tid, "report.md")) or ""
        built = re.search(r"^Commit: `([0-9a-f]+)`", report, re.M)
        if not built or not head.startswith(built.group(1)[:12]):
            fails.append(f"head: report.md's ## Built names commit {built.group(1)[:12] if built else 'none'}, not "
                         f"{head[:12]}: run write-code's revise on it")
        v = (read(os.path.join(tasks, tid, "validate.txt")) or "").splitlines()
        if not v or v[0] != f"HEAD: {head}":
            fails.append(f"head: validate.txt ran on `{(v[0] if v else '')[6:18]}`, not {head[:12]}")
    text = (read(os.path.join(tasks, tid, "pr.md")) or "").splitlines()
    same = lambda x, y: (x or "").replace("\r\n", "\n").strip() == (y or "").replace("\r\n", "\n").strip()
    if not text or pr.get("title") != text[0] or not same(pr.get("body"), "\n".join(text[2:])):
        fails.append("pr: the pull request's title or body isn't pr.md's: run open-pr.py")
    want = [f"{c['key']}: {c['text']}" for c in comments]
    have = [l.strip() for l in (read(os.path.join(tasks, tid, "comments.md")) or "").splitlines() if l.strip()]
    if have != want:
        fails.append("pr: comments.md isn't one line `<key>: <comment>` per comment of the round")
    changes = [l.rstrip() for l in (read(os.path.join(tasks, tid, "pr-changes.md")) or "").splitlines()]
    for w in want:
        if not any(l.startswith(f'- "{w}": ') and len(l) > len(w) + 6 for l in changes):
            fails.append(f"pr: pr-changes.md has no line for `{w[:40]}`: run write-pr's revise")
    s["pr"], s["gh"] = pr, gh
    return fails


def changed(skills, key, text, sha, skill, test):
    """A skill change: a commit of the skills repo, changing skills/<skill>/, citing its comment word for word."""
    code, full = git(skills, "rev-parse", "-q", "--verify", f"{sha}^{{commit}}")
    if code != 0:
        return [f"change: `{key}`'s Change {sha[:7]} isn't a commit of the skills repo"]
    full = full.strip()
    fails = []
    files = git(skills, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", full)[1].splitlines()
    if not any(f.startswith(f"skills/{skill}/") for f in files):
        fails.append(f"change: `{key}`'s commit {sha[:7]} changes nothing in skills/{skill}/")
    message = plain(git(skills, "log", "-1", "--format=%B", full)[1])
    if f'"{text}"' not in message:
        fails.append(f"change: `{key}`'s commit {sha[:7]} doesn't quote its comment word for word: \"{text[:50]}\"")
    if test:
        try:
            fails += prove(skills, full, test, key)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            fails.append(f"change: `{key}`'s Test `{test}` couldn't run: {e}")
    return fails


def skill_prs(a, s, proposed):
    """Each skill change a pull request on the skills repo for the owner to review, never a commit on its main:
    [(key, comment, commit, Reply)] -> FAILs."""
    skills, branch = a[11], skills_branch(a, s["r"])
    name = skills_github(skills)
    if name is None:
        return [f"change: the skills repo's origin isn't on GitHub, where its changes go as pull requests"]
    try:
        gs = GitHub(name)
        pr = skills_pr(gs, branch)
        if pr is None:
            return [f"change: `{k}`'s commit {sha[:7]} is on no pull request of {name} from {branch}: push the "
                    f"branch and run open-skills-pr.py" for k, _, sha, _ in proposed]
        commits = {x["sha"] for x in gs.pages(f"/pulls/{pr['number']}/commits")}
        owner = me()
        assigned = [u["login"] for u in (gs.get(f"/issues/{pr['number']}") or {}).get("assignees", [])]
        asked = any(e.get("event") == "review_requested" and (e.get("requested_reviewer") or {}).get("login") == owner
                    for e in gs.pages(f"/issues/{pr['number']}/events"))
    except GitHubError as e:
        return [f"change: can't read {name}'s pull request from {branch}: {e}"]
    fails, body, url = [], [l.rstrip() for l in (pr.get("body") or "").splitlines()], pr["html_url"]
    for k, text, sha, reply in proposed:
        full = git(skills, "rev-parse", f"{sha}^{{commit}}")[1].strip()
        if full not in commits:
            fails.append(f"change: `{k}`'s commit {sha[:7]} isn't one of {name} #{pr['number']}'s commits")
        if not pr.get("merged_at") and on_main(skills, full):
            fails.append(f"change: `{k}`'s commit {sha[:7]} is on the skills repo's main: a skill change goes to the "
                         f"owner as a pull request")
        if f"> {text}" not in body:
            fails.append(f"change: {name} #{pr['number']} doesn't quote `{k}`'s comment word for word")
        if url not in reply:
            fails.append(f"change: `{k}`'s Reply doesn't link the skills pull request {url}")
    if owner not in assigned:
        fails.append(f"change: {name} #{pr['number']} isn't assigned to {owner}")
    if gs.bot and not asked:
        fails.append(f"change: {owner}'s review of {name} #{pr['number']} isn't requested")
    s["skills_pr"] = url
    return fails


def posted(a, s):
    """The facts after posting: replies, later, checks."""
    gh, pr = s["gh"], s["pr"]
    fails = []
    lines, reviews, talk = gh.comments(pr["number"])
    got = replies_of(lines, talk)
    milestone = None
    for c in s["data"]["comments"]:
        k, b = c["key"], s["blocks"].get(c["key"], {})
        mine = got.get(k, [])
        if a[13]:  # a finding's reply is recorded in review.md, never posted; a later's issue is found by its marker
            if mine:
                fails.append(f"replies: `{k}`'s reply is on the pull request: a finding's reply stays in review.md")
            if b.get("Kind") == "later":
                n = staff_issue(gh, k)
                if n is None:
                    fails.append(f"later: `{k}` has no issue carrying its marker")
                    continue
                c["issue"] = n
                if milestone is None:
                    t = task_issue(a[0], a[1])
                    milestone = ((gh.get(f"/issues/{t}") or {}).get("milestone") or {}).get("number") if t else None
                if ((gh.get(f"/issues/{n}") or {}).get("milestone") or {}).get("number") != milestone:
                    fails.append(f"later: `{k}`'s issue #{n} isn't in the task issue's milestone")
            continue
        if len(mine) != 1:
            fails.append(f"replies: `{k}` has {len(mine)} replies, not one")
            continue
        kind, reply = mine[0]
        if c.get("thread") and (kind != "line" or reply.get("in_reply_to_id") != c["thread"]):
            fails.append(f"replies: `{k}`'s reply isn't in its thread")
        if not c.get("thread") and (kind != "talk" or not (reply.get("body") or "").startswith("> ")):
            fails.append(f"replies: `{k}`'s reply isn't a comment on the pull request quoting it")
        if gh.bot and (reply.get("user") or {}).get("login") != gh.bot:
            fails.append(f"replies: `{k}`'s reply is by {(reply.get('user') or {}).get('login')}, not the App")
        c["reply"] = reply.get("id")
        if b.get("Kind") == "later":
            m = re.search(r"#(\d+)\b", reply.get("body") or "")
            if not m:
                fails.append(f"later: `{k}`'s reply names no issue")
                continue
            if milestone is None:
                t = task_issue(a[0], a[1])
                milestone = ((gh.get(f"/issues/{t}") or {}).get("milestone") or {}).get("number") if t else None
            try:
                issue = gh.get(f"/issues/{m.group(1)}")
            except GitHubError:
                fails.append(f"later: `{k}`'s issue #{m.group(1)} isn't there")
                continue
            c["issue"] = int(m.group(1))
            if (issue.get("milestone") or {}).get("number") != milestone:
                fails.append(f"later: `{k}`'s issue #{m.group(1)} isn't in the task issue's milestone")
            if marker(k) not in (issue.get("body") or ""):
                fails.append(f"later: `{k}`'s issue #{m.group(1)} doesn't carry its marker")
    runs = (gh.get(f"/commits/{pr['head']['sha']}/check-runs") or {}).get("check_runs", [])
    if not runs:
        fails.append(f"checks: no checks on {pr['head']['sha'][:12]}")
    for x in runs:
        if x.get("status") != "completed":
            fails.append(f"checks: `{x.get('name')}` hasn't finished on {pr['head']['sha'][:12]}: run finish.py again")
        elif x.get("conclusion") not in GREEN:
            fails.append(f"checks: `{x.get('name')}` {x.get('conclusion')} on {pr['head']['sha'][:12]}")
    s["runs"] = runs
    return fails


def logged(a, s):
    tid, tasks = a[1], a[0]
    log = (read(os.path.join(tasks, "reviews.md")) or "").splitlines()
    fails = []
    for c in s["data"]["comments"]:
        b = s["blocks"].get(c["key"], {})
        pre = log_prefix(tid, s["data"]["pr"], s["r"], c["key"])
        mine = [l for l in log if l.startswith(pre)]
        if len(mine) != 1:
            fails.append(f"log: reviews.md has {len(mine)} lines for `{c['key']}`, not one")
            continue
        want = log_line(tid, s["data"]["pr"], s["r"], c, b, "")
        if not mine[0].startswith(want) or len(mine[0]) == len(want):
            fails.append(f"log: reviews.md's line for `{c['key']}` isn't `{want[:60]}…<result>`")
    return fails


def inputs(a, gh=None):
    rr = load("read_review", os.path.join(HERE, "read-review.py"))
    return rr.inputs(a, gh)


def check(a):
    missing = inputs(a)
    if missing:
        return [f"inputs: {l[len('Missing: '):]}" for l in missing]
    s = state(a)
    if s is None:
        return [f"inputs: no round in {given(a[0], a[1])}/: run read-review.py"]
    fails = pre_post(a, s)
    if "pr" not in s:
        return fails
    try:
        fails += posted(a, s)
    except GitHubError as e:
        fails.append(f"replies: can't read the pull request's comments: {e}")
    return fails + logged(a, s)


def args_of(argv):
    """The arguments: [12 positional, chat file or None, staff], or None for a usage error. With --staff there are
    eleven positional and no chat; the skills repo is the one these scripts sit in, read only."""
    a, chat = list(argv), None
    staff = "--staff" in a
    a = [x for x in a if x != "--staff"]
    if "--chat" in a:
        i = a.index("--chat")
        if i + 1 >= len(a) or staff:
            return None
        chat = a[i + 1]
        del a[i:i + 2]
    if staff:
        if len(a) != 11:
            return None
        a.append(os.path.abspath(os.path.join(SKILLS, "..")))
    if len(a) != 12 or not a[3].isdigit() or a[10].count("/") != 1 or not re.fullmatch(r"T\d+", a[1]):
        return None
    a[7] = a[7].rstrip("/") or "/"
    return a + [chat, staff]


def argv_of(a):
    """The command-line arguments a was read from, for another of these scripts."""
    if a[13]:
        return a[:11] + ["--staff"]
    return a[:12] + (["--chat", a[12]] if a[12] else [])


def main(argv):
    a = args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    fails = check(a)
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
