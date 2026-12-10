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
    dev = S.get("Development", "") or text
    for t in ("setup", "run", "validate", "lint", "build", "unit", "behavior", "e2e", "coverage"):
        if not re.search(r"task " + t + r"\b", dev):
            fails.append("`task %s` is not listed" % t)
    if "web/features" not in dev or "Gherkin" not in dev:
        fails.append("no word that behavior tests are Gherkin in web/features/")
    if "web/e2e" not in dev:
        fails.append("no word where the e2e tests live")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
