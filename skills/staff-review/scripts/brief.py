#!/usr/bin/env python3
"""Write the brief a fresh reviewer reads: the one question, the answer's form, the task, its stories' scenarios, the
tech design and the pull request's diff. Nothing else: no checklist, no rule, no past comment.

Usage: python3 brief.py [--inputs] <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                        <requirements folder> <round> <repo> <base> <owner>/<name>

--inputs prints each `Missing: <what>: <what it must be>` line, or `Inputs: ready`; exits 1 while anything is missing:
check-staff.py's inputs; the pull request not a draft, or the owner's review already requested (the staff review comes
first); its head not the local task branch's commit (push it first).
Otherwise writes <tasks folder>/T<n>/staff/brief.md and prints:
  Brief: <tasks folder>/T<n>/staff/brief.md
  Findings: <tasks folder>/T<n>/staff/findings.md        where the reviewer writes its answer
  PR: <url>
  Head: <sha>
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cs = load("check_staff", os.path.join(HERE, "check-staff.py"))
cr, read, git, given = cs.cr, cs.read, cs.git, cs.given


def inputs(a):
    out = cs.inputs(a)
    if out:
        return out
    try:
        gh = cr.GitHub(a[10])
        pr = gh.pull(cs.branch_of(a))
        if not pr.get("draft"):
            out.append(f"Missing: {a[10]}: pull request #{pr['number']} as a draft: the staff review comes before "
                       f"the owner is asked")
        elif any(e.get("event") == "review_requested" for e in cs.events(gh, pr["number"])):
            out.append(f"Missing: {a[10]}: pull request #{pr['number']} with no review requested yet")
        local = git(a[8], "rev-parse", "-q", "--verify", f"refs/heads/{cs.branch_of(a)}")[1].strip()
        if pr["head"]["sha"] != local:
            out.append(f"Missing: {a[10]}: pull request #{pr['number']}'s head at {cs.branch_of(a)}'s commit "
                       f"{local[:12]}: push it first")
    except cr.GitHubError as e:
        out.append(f"Missing: {a[10]}: gh reading it: {e}")
    return out


def task_block(tasks_text, tid):
    lines, out = tasks_text.splitlines(), []
    for l in lines:
        if out and (l.startswith("### ") or l.startswith("## ")):
            break
        if out or re.match(rf"^### {tid}:", l):
            out.append(l)
    return "\n".join(out).strip()


def scenarios(stories, block):
    """Each scenario `<NN>-<n>` the task names, in its story's words."""
    st = load("check_story", cs.CHECK_STORY)
    out = []
    for sid in dict.fromkeys(re.findall(r"\b(\d{2}-\d+)\b", block)):
        nn, n = sid.split("-")
        for f in st.story_files(stories):
            if f.split("-")[0] == nn:
                story = st.parse(read(os.path.join(stories, f)))
                text = next((t for k, t, _, _ in story["scenarios"] if k == int(n)), None)
                if text:
                    out.append(f"- {sid} ({story['title']}): {text}")
    return "\n".join(out) or "none"


def design(system):
    data = os.path.join(system, "data")
    names = ["system.md"] + sorted(f for f in os.listdir(data) if f.startswith("api-") and f.endswith(".md")) \
        if os.path.isdir(data) else []
    return "\n\n".join((read(os.path.join(data, f)) or "").strip() for f in names if read(os.path.join(data, f)))


def brief(a):
    gh = cr.GitHub(a[10])
    pr = gh.pull(cs.branch_of(a))
    sha = pr["head"]["sha"]
    block = task_block(read(os.path.join(a[0], "data", "tasks.md")) or "", a[1])
    _, diff = git(a[8], "diff", f"{a[9]}...{sha}")
    folder = cs.folder_of(a)
    os.makedirs(folder, exist_ok=True)
    findings = os.path.join(folder, "findings.md")
    fence = "````" if "```" in diff else "```"
    text = (f"# Staff review: M{a[3]} {a[1]}, pull request #{pr['number']}\n\n"
            f"{cs.QUESTION}\n\n"
            f"Write your answer to `{os.path.abspath(findings)}`, in this form and no other:\n\n"
            f"```\n# Findings: M{a[3]} {a[1]}, pull request #{pr['number']}, on {sha}\n\n"
            f"- `<file>:<line>`: <what is weird or wrong, and why, in one line>\n"
            f"- `<file>`: <the same, for a whole file>\n"
            f"- <the same, for the change as a whole>\n```\n\n"
            f"One finding a line; `<line>` is the line's number in the file at {sha[:12]}. "
            f"When you find nothing, the line after the heading is `{cs.NOTHING}` alone.\n\n"
            f"## The task\n\n{block}\n\n"
            f"## Its scenarios\n\n{scenarios(a[4], block)}\n\n"
            f"## The tech design\n\n{design(a[5])}\n\n"
            f"## The diff, {a[9]}...{sha[:12]}\n\n{fence}diff\n{diff.rstrip()}\n{fence}\n")
    with open(os.path.join(folder, "brief.md"), "w", encoding="utf-8") as f:
        f.write(text)
    shown = os.path.join(a[0].rstrip("/"), a[1], "staff")
    return [f"Brief: {shown}/brief.md", f"Findings: {shown}/findings.md", f"PR: {pr['html_url']}", f"Head: {sha}"]


def main(argv):
    only = "--inputs" in argv
    a = cs.args_of([x for x in argv if x != "--inputs"])
    if a is None:
        print(__doc__)
        return 2
    missing = inputs(a)
    if only or missing:
        print("\n".join(missing) if missing else "Inputs: ready")
        return 1 if missing else 0
    try:
        print("\n".join(brief(a)))
    except cr.GitHubError as e:
        print(f"FAIL github: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
