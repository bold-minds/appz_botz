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
    qs = S.get("Quick start", "")
    blocks = re.findall(r"```[a-z]*\n(.*?)```", qs, re.S)
    if not any("git clone" in b and "task setup" in b and "task run" in b for b in blocks):
        fails.append("no one code block from git clone to task setup and task run")
    after = qs.rsplit("```", 1)[-1] if blocks else ""
    if "127.0.0.1:4421" not in after:
        fails.append("no address to open after the commands")
    elif not re.search(r"\b(shows|see|sees)\b", after):
        fails.append("no word on what the person sees there")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
