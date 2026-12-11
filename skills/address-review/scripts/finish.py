#!/usr/bin/env python3
"""Finish a review round: write its lines in the log, run check-review.py, and print the reply's fixed lines.

Usage: python3 finish.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                         <requirements folder> <round> <repo> <base> <owner>/<name> <skills repo> [--chat <file>]
       python3 finish.py <the first eleven> --staff
  (check-review.py's arguments; --staff finishes the round of staff-review's findings)

When an input is missing (read-review.py --inputs): prints its `Missing:` lines, writes nothing, exits 1.
Otherwise writes, in <tasks folder>/reviews.md (`# Reviews: <app>, Milestone <N>` first, when new), one line per
comment of the latest round, replacing the round's own lines and keeping every other:
  - T<n> #<pr> r<round> <key>: "<comment>" → <kind> → <cause> → <change> → <result>
  result: `head <sha7>, reply <id>` for a fix, `issue #<n>, reply <id>` for a later, `reply <id>` else (`reply none`
  before it is posted; with --staff `reply recorded`, the Reply being in review.md and never posted);
runs check-review.py, and prints each `FAIL check-review.py: <what>`, then:
  Round: <tasks folder>/T<n>/review-<r>
  PR: <url>
  Head: <round's sha12> -> <now sha12>         or  Head: <sha12>, unchanged
  Comments: <k>: <f> fix, <q> question, <c> owner's call, <l> later
  Skill changes: <k>: <sha7> <subject>; …      or  Skill changes: none
  Skills PR: <url>                             the skills repo's pull request holding them, for the owner; or none
  Asked: <k>: <key>, <key>                     the comments whose reply asks with a pick; or  Asked: none
  Issues: #<n>, …                              or  Issues: none
  Replies: <k> of <k>                          posted; with --staff, recorded in review.md
  Checks: green on <sha12> | waiting on <sha12> | failing on <sha12>: <names> | none on <sha12>
  Log: <tasks folder>/reviews.md: <k> lines for round <r>
  check-review.py: <its last line>
  Ready: yes | no                              yes only when every check passes
The tasks folder is printed as given. Exits 1 when a check fails. It is the last thing run.
"""
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = load("check_review", os.path.join(HERE, "check-review.py"))


def write_log(a, s, results):
    tasks, tid = a[0], a[1]
    path = os.path.join(tasks, "reviews.md")
    text = cr.read(path)
    if text is None:
        ct = load("check_tasks", cr.CHECK_TASKS)
        t, _ = ct.parse(cr.read(os.path.join(tasks, "data", "tasks.md")))
        text = f"# Reviews: {t['app']}, Milestone {t['n']}\n\n-"
    pre = f"- {tid} #{s['data']['pr']} r{s['r']} "
    keep = [l for l in text.rstrip("\n").splitlines() if not l.startswith(pre) and l != "-"]
    new = [cr.log_line(tid, s["data"]["pr"], s["r"], c, s["blocks"].get(c["key"], {}), results[c["key"]])
           for c in s["data"]["comments"]]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(keep + new) + "\n")
    return len(new)


def finish(a):
    missing = cr.inputs(a)
    if missing:
        return missing, False
    s = cr.state(a)
    shown = a[0].rstrip("/")
    if s is None:
        return [f"FAIL check-review.py: inputs: no round in {shown}/{a[1]}/: run read-review.py",
                "check-review.py: FAILS: 1", "Ready: no"], False
    gh = cr.GitHub(a[10])
    pr = gh.pull(s["data"]["branch"])
    lines, _, talk = gh.comments(pr["number"]) if pr else ([], [], [])
    got = cr.replies_of(lines, talk)
    head = pr["head"]["sha"] if pr else s["data"]["head"]
    results, issues, staff = {}, [], a[13]
    for c in s["data"]["comments"]:
        b = s["blocks"].get(c["key"], {})
        mine = got.get(c["key"], [])
        if staff:  # a finding's reply is recorded in review.md, never posted
            reply = "reply recorded" if b.get("Reply") else "reply none"
        else:
            reply = f"reply {mine[0][1]['id']}" if len(mine) == 1 else "reply none"
        if b.get("Kind") == "fix":
            results[c["key"]] = f"head {head[:7]}, {reply}"
        elif b.get("Kind") == "later":
            if staff:
                n = cr.staff_issue(gh, c["key"])
                m = re.match(r"(\d+)", str(n)) if n else None
            else:
                m = re.search(r"Tracked in #(\d+)", mine[0][1].get("body") or "") if mine else None
            if m:
                issues.append(f"#{m.group(1)}")
            results[c["key"]] = f"issue {'#' + m.group(1) if m else 'none'}, {reply}"
        else:
            results[c["key"]] = reply
    k = write_log(a, s, results)
    p = subprocess.run([sys.executable, os.path.join(HERE, "check-review.py"), *cr.argv_of(a)], capture_output=True,
                       text=True)
    out_lines = p.stdout.splitlines()
    last = out_lines[-1] if out_lines else "no output"
    out = [f"FAIL check-review.py: {l[5:]}" for l in out_lines if l.startswith("FAIL ")]
    if not last.startswith("FAILS: "):
        out.append(f"FAIL check-review.py: {(p.stderr.strip().splitlines() or [last])[-1]}")
    kinds = [s["blocks"].get(c["key"], {}).get("Kind") for c in s["data"]["comments"]]
    changes = []
    for c in s["data"]["comments"]:
        ch = s["blocks"].get(c["key"], {}).get("Change", "")
        if cr.SHA.match(ch):
            subject = cr.git(a[11], "log", "-1", "--format=%s", ch)[1].strip()
            changes.append(f"{ch[:7]} {subject}")
    changes = list(dict.fromkeys(changes))
    skills_pr, name = "none", cr.skills_github(a[11]) if changes else None
    if name:
        try:
            got_pr = cr.skills_pr(cr.GitHub(name), cr.skills_branch(a, s["r"]))
            skills_pr = got_pr["html_url"] if got_pr else "none"
        except cr.GitHubError:
            pass
    asked = [c["key"] for c in s["data"]["comments"] if "Pick:" in s["blocks"].get(c["key"], {}).get("Reply", "")]
    replied = sum(1 for c in s["data"]["comments"] if (results[c["key"]].endswith("reply recorded") if staff
                                                        else len(got.get(c["key"], [])) == 1))
    runs = (gh.get(f"/commits/{head}/check-runs") or {}).get("check_runs", []) if pr else []
    bad = [x.get("name") for x in runs if x.get("status") == "completed" and x.get("conclusion") not in cr.GREEN]
    checks = ("none" if not runs else f"failing on {head[:12]}: {', '.join(bad)}" if bad
              else "waiting" if any(x.get("status") != "completed" for x in runs) else "green")
    if checks in ("none", "waiting", "green"):
        checks += f" on {head[:12]}"
    out += [f"Round: {shown}/{a[1]}/review-{s['r']}",
            f"PR: {s['data']['url']}",
            f"Head: {s['data']['head'][:12]} -> {head[:12]}" if head != s["data"]["head"]
            else f"Head: {head[:12]}, unchanged",
            f"Comments: {len(kinds)}: " + ", ".join(f"{kinds.count(x)} {x}" for x in cr.KINDS),
            f"Skill changes: {len(changes)}: {'; '.join(changes)}" if changes else "Skill changes: none",
            f"Skills PR: {skills_pr}",
            f"Asked: {len(asked)}: {', '.join(asked)}" if asked else "Asked: none",
            f"Issues: {', '.join(issues)}" if issues else "Issues: none",
            f"Replies: {replied} of {len(kinds)}",
            f"Checks: {checks}",
            f"Log: {shown}/reviews.md: {k} lines for round {s['r']}"]
    ok = p.returncode == 0 and last == "FAILS: 0"
    out += [f"check-review.py: {last}", "Ready: yes" if ok else "Ready: no"]
    return out, ok


def main(argv):
    a = cr.args_of(argv)
    if a is None:
        print(__doc__)
        return 2
    try:
        lines, ok = finish(a)
    except cr.GitHubError as e:
        lines, ok = [f"FAIL github: {e}", "Ready: no"], False
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
