#!/usr/bin/env python3
"""Finish a staff review: run check-staff.py's check, and print the reply's fixed lines. Writes nothing.

Usage: python3 finish.py <tasks folder> T<n> <plan folder> <N> <stories folder> <system folder>
                         <requirements folder> <round> <repo> <base> <owner>/<name>

When an input is missing: prints check-staff.py's inputs as `Missing:` lines, exits 1. Otherwise prints each
`FAIL check-staff.py: <what>`, then:
  PR: <url>
  Findings: <tasks folder>/T<n>/staff/findings.md: <k> findings      or  …: nothing found   or  Findings: none
  Round: <tasks folder>/T<n>/review-<r>: <f> fix, <q> question, <c> owner's call, <l> later
                                                       or  Round: none (nothing found)  or  Round: none
  Replies: <k> of <k> recorded                 in review.md; none is posted
  Summary: <the description's staff line>      or  Summary: none
  Ask: <key>: <the question, with its Pick:>   one line per question for the owner, to ask in chat; or  Ask: none
  Head: <findings.md's sha12> -> <now sha12>   or  Head: <sha12>, unchanged
  Draft: yes | no
  Reviewer: <login> | none
  check-staff.py: <its last line>
  Ready: yes | no                              yes only when every check passes
The tasks folder is printed as given. Exits 1 when a check fails. It is the last thing run.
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


def finish(a):
    missing = cs.inputs(a)
    if missing:
        return missing, False
    s = {}
    try:
        fails = cs.check(a, s)
    except cr.GitHubError as e:
        fails = [f"github: {e}"]
    out = [f"FAIL check-staff.py: {f}" for f in fails]
    pr, head, found = s.get("pr"), s.get("head"), s.get("findings") or []
    shown = a[0].rstrip("/")
    out.append(f"PR: {pr['html_url'] if pr else 'none'}")
    if head:
        out.append(f"Findings: {shown}/{a[1]}/staff/findings.md: " +
                   (f"{len(found)} finding{'' if len(found) == 1 else 's'}" if found else "nothing found"))
    else:
        out.append("Findings: none")
    if s.get("round"):
        blocks, _, _ = cr.parse_review(cs.read(os.path.join(s["round"][1], "review.md")))
        kinds = [b.get("Kind") for b in blocks.values()]
        out.append(f"Round: {shown}/{a[1]}/review-{s['round'][0]}: " +
                   ", ".join(f"{kinds.count(k)} {k}" for k in cr.KINDS))
    else:
        out.append("Round: none (nothing found)" if head and not found else "Round: none")
    out.append(f"Replies: {s.get('replied', 0)} of {len(found)} recorded")
    out.append(f"Summary: {s.get('summary') or 'none'}")
    out += [f"Ask: {k}: {q}" for k, q in s.get("asks", [])] or ["Ask: none"]
    was, now = (head or {}).get("sha") or "", pr["head"]["sha"] if pr else ""
    out.append(f"Head: {was[:12]} -> {now[:12]}" if was and was != now else f"Head: {now[:12]}, unchanged")
    out.append(f"Draft: {'yes' if pr and pr.get('draft') else 'no'}")
    out.append(f"Reviewer: {s['owner'] if s.get('asked') else 'none'}")
    ok = not fails
    out += [f"check-staff.py: FAILS: {len(fails)}", "Ready: yes" if ok else "Ready: no"]
    return out, ok


def main(argv):
    a = cs.args_of(argv)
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
