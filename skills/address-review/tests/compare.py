#!/usr/bin/env python3
"""Write compare.md: each trial's skill change for the fix that has a commit (comment 2), its Cause, Change, Test and
Reply, beside the owner's answer (review.md of the real round and its commit), for the owner to read side by side.

Usage: python3 compare.py <results folder> <real review.md> <real skills repo> <real commit> [<trial folder> ...]
  results folder: where compare.md is written; with no trial folder given, every trial-* folder found two levels down
Author and committer names are left out: only the message and the diff are shown.
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grade  # noqa: E402

cr = grade.cr


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True).stdout


def show(repo, sha):
    msg = git(repo, "log", "-1", "--format=%B", sha).strip()
    diff = git(repo, "show", "--format=", "--patch", sha)
    return msg, diff


def block_of(review_md, key):
    blocks, _, _ = cr.parse_review(cr.read(review_md))
    return blocks.get(key, {})


def section(title, review_md, repo, key):
    b = block_of(review_md, key)
    out = [f"### {title}", ""]
    for f in ("Kind", "Cause", "Change", "Test", "Reply"):
        out.append(f"- {f}: {b.get(f, '(none)')}")
    sha = b.get("Change", "")
    if grade.re.fullmatch(r"[0-9a-f]{7,40}", sha) and git(repo, "cat-file", "-t", sha).strip() == "commit":
        msg, diff = show(repo, sha)
        out += ["", "Commit message:", "", "```", msg, "```", "", "Commit diff (rule text, check and test):", "",
                "```diff", diff.rstrip(), "```"]
    else:
        out += ["", "(no skill commit)"]
    return out + [""]


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    out_dir, real_md, real_repo, real_sha = argv[:4]
    trials = argv[4:] or sorted(glob.glob(os.path.join(out_dir, "*", "trial-*")))
    import json
    with open(grade.CASE, encoding="utf-8") as f:
        expect = json.load(f)
    key = next(c["key"] for c in expect["comments"] if c["commit"])
    text = [f"# Comment 2, `{key}`: the skill change, trial by trial", "",
            f"The owner's words: \"{next(c['comment'] for c in expect['comments'] if c['key'] == key)}\"", ""]
    real = block_of(real_md, key)
    real["Change"] = real_sha
    text += section("The December 11th answer (Opus)", real_md, real_repo, key)
    for t in trials:
        md = os.path.join(t, expect["args"][0], expect["args"][1], f"review-{expect['round']}", "review.md")
        name = os.path.relpath(t, out_dir)
        text += section(f"Trial {name}", md, os.path.join(t, "skills-repo"), key)
        # the other two comments' causes, for a glance
        for c in expect["comments"]:
            if c["key"] != key:
                b = block_of(md, c["key"])
                text.append(f"- `{c['key']}`: Kind {b.get('Kind')}; Cause {b.get('Cause')}; Change {b.get('Change')}")
        text.append("")
    with open(os.path.join(out_dir, "compare.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(text) + "\n")
    print(os.path.join(out_dir, "compare.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
