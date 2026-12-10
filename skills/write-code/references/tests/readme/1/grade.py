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
    top = text.split("\n## ", 1)[0]
    if not re.search(r"\[!\[[^\]]*\]\([^)]*actions/workflows/checks\.yml/badge\.svg[^)]*\)\]\([^)]*actions/workflows/checks\.yml\)", top):
        fails.append("no badge of the checks workflow, linked to its runs, above the first section")
    if not re.search(r"\[!\[[^\]]*\]\([^)]*(license|License)[^)]*\)\]\(LICENSE\)", top):
        fails.append("no license badge linked to LICENSE above the first section")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
