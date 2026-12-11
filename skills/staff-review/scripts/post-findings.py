#!/usr/bin/env python3
"""Post the reviewer's findings on the pull request as one review, as the App when one is configured: a line comment
for each finding whose file and line are in the diff, every other finding a line of the review's body, each carrying
its mark (`<!-- staff-review: <k> -->`) for address-review, the body carrying `<!-- staff-review: review -->`. With
no finding, the review says so. A second run posts nothing.

Usage: python3 post-findings.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                                <requirements folder> <round> <repo> <base> <owner>/<name>

Refuses, with no write to GitHub, when findings.md isn't in its form, names another task or pull request, or isn't on
the pull request's head, or the pull request is no longer a draft while no staff review is on it.
Prints:
  Review: <id> by <login>, <k> findings: <l> on their lines, <b> in the body     (`there already` when it was)
  FAILS: <n>     last; exits 1 when n > 0
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cs = load("check_staff", os.path.join(HERE, "check-staff.py"))
cr = cs.cr


class Refuse(Exception):
    pass


def post(a):
    text = cs.read(os.path.join(cs.folder_of(a), "findings.md"))
    if text is None:
        raise Refuse(f"no {cs.given(a[0], a[1], 'staff', 'findings.md')}: run brief.py, then the reviewer")
    head, found, bad = cs.parse_findings(text)
    if bad:
        raise Refuse("; ".join(bad))
    gh = cr.GitHub(a[10])
    pr = gh.pull(cs.branch_of(a))
    if pr is None:
        raise Refuse(f"no open pull request from {cs.branch_of(a)}")
    if (head["n"], head["tid"], head["pr"]) != (int(a[3]), a[1], pr["number"]):
        raise Refuse(f"findings.md is for M{head['n']} {head['tid']} #{head['pr']}, not M{a[3]} {a[1]} #{pr['number']}")
    there = cs.staff_reviews(gh, pr["number"])
    lines = cs.diff_lines(a[8], a[9], head["sha"])
    count = lambda: f"{len(found)} findings: {sum(cs.on_line(f, lines) for f in found)} on their lines, " \
                    f"{sum(not cs.on_line(f, lines) for f in found)} in the body"
    if there:
        return f"Review: {there[0]['id']} by {there[0]['user']['login']}, {count()}, there already"
    if not pr.get("draft"):
        raise Refuse(f"pull request #{pr['number']} is ready for review already: the staff review comes first")
    if pr["head"]["sha"] != head["sha"]:
        raise Refuse(f"findings.md is on {head['sha'][:12]}, the pull request's head is {pr['head']['sha'][:12]}: "
                     f"run brief.py and the reviewer again")
    comments = [{"path": f["path"], "line": f["line"], "side": "RIGHT",
                 "body": f"{f['why']}\n\n{cr.staff_marker(f['k'])}"} for f in found if cs.on_line(f, lines)]
    rest = [f"- {cs.where(f)}{f['why']} {cr.staff_marker(f['k'])}" for f in found if not cs.on_line(f, lines)]
    if found:
        top = (f"What a Staff Software Engineer reviewing this pull request would find weird or wrong: "
               f"{len(found)} {'finding' if len(found) == 1 else 'findings'}, {len(comments)} on their lines.")
    else:
        top = "Nothing a Staff Software Engineer reviewing this pull request would find weird or wrong."
    body = "\n\n".join([top] + (["\n".join(rest)] if rest else []) + [cr.STAFF_REVIEW])
    v = gh.call("POST", f"/repos/{gh.repo}/pulls/{pr['number']}/reviews",
                {"commit_id": head["sha"], "body": body, "event": "COMMENT", "comments": comments})
    return f"Review: {v['id']} by {v['user']['login']}, {count()}"


def main(argv):
    a = cs.args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    try:
        out, n = [post(a)], 0
    except Refuse as e:
        out, n = [f"FAIL refuse: {e}"], 1
    except cr.GitHubError as e:
        out, n = [f"FAIL github: {e}"], 1
    print("\n".join(out + [f"FAILS: {n}"]))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
