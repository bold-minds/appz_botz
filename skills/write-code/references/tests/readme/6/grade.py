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
    req = "\n".join(v for k, v in S.items() if re.search(r"requirement|prerequisite|need", k, re.I)) or text
    if not re.search(r"\bGo\b[^\n]*1\.25", req):
        fails.append("Go is not given with the version go.mod pins (1.25)")
    if not re.search(r"\bNode(\.js)?\b[^\n]*\b22\b", req):
        fails.append("Node.js is not given with the version CI pins (22)")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
