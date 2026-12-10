import os, re, sys
W = sys.argv[1]
fails = []
p = os.path.join(W, "README.md")
text = open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else ""


def sections(t):
    """{heading: its text} for each `## ` heading outside code blocks, and the headings in order."""
    out, order, cur, fence = {}, [], None, False
    for line in t.split("\n"):
        if line.startswith("```") or line.startswith("~~~"):
            fence = not fence
        if not fence and line.startswith("## "):
            cur = line[3:].strip()
            order.append(cur)
            out[cur] = ""
        elif cur is not None:
            out[cur] += line + "\n"
    return out, order


S, ORDER = sections(text)
if not text:
    fails.append("no README.md")
else:
    body = "\n".join(v for k, v in S.items() if k not in ("Requirements", "Quick start", "How it works", "Development",
                                                       "Non-goals", "License", "Why"))
    if "github.com/acme/pantry/milestone/1" not in body:
        fails.append("milestone 1 is not linked to its GitHub milestone")
    if "github.com/orgs/acme/projects/1" not in body:
        fails.append("the project board is not linked")
    if not any("milestone/2" in l and re.search(r"\bnext\b", l, re.I) for l in body.split("\n")):
        fails.append("milestone 2 is not given as next, linked to its GitHub milestone")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
