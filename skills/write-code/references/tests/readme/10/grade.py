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
    ng = S.get("Non-goals", "")
    items = [l for l in ng.split("\n") if l.lstrip().startswith(("-", "*"))]
    if len(items) < 2:
        fails.append("fewer than two non-goals")
    for l in items:
        words = re.sub(r"[*_`]", "", l).strip("-* ").split()
        if len(words) < 6:
            fails.append("a non-goal with no reason: %r" % l.strip())
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
