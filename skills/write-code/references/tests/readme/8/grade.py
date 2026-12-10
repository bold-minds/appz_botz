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
    how = S.get("How it works", "") or text
    for port, what in (("4480", "the program"), ("4421", "the site")):
        if port not in how:
            fails.append("%s's address is not in How it works" % what)
    if not re.search(r"\bcalls?\b", how):
        fails.append("How it works doesn't say what calls what")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
