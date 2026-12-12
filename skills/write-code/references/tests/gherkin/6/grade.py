import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

def code_only(s):
    """The source with comments dropped and each string's contents blanked, quotes kept."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c in "'\"`":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" else 1
            out.append(c + " " * (min(j, n) - i - 1) + c)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)

def calls(code, name):
    """The text of each `name(...)` call, its parentheses balanced."""
    for m in re.finditer(r"\b" + name + r"\s*\(", code):
        depth, j = 0, m.end() - 1
        while j < len(code):
            depth += {"(": 1, ")": -1}.get(code[j], 0)
            if depth == 0:
                break
            j += 1
        yield code[m.start():j + 1]

steps = []
for r, ds, fs in os.walk(os.path.join(W, "features")):
    steps += sorted(os.path.join(r, f) for f in fs if re.search(r"\.[cm]?[jt]s$", f))
code = "\n".join(code_only(read(p)) for p in steps)
thens = list(calls(code, "Then"))
if not thens:
    fails.append("no definition for the Then step")
else:
    then = "\n".join(thens)
    if re.search(r"\.(text|body)\(\s*\)|JSON\.stringify\(", code):
        fails.append("the answer is read as text (text(), body() or JSON.stringify)")
    if not re.search(r"\.json\(\s*\)", code):
        fails.append("the answer is never decoded with json()")
    if not re.search(r"\.(toEqual|toStrictEqual|toMatchObject|toHaveProperty|toBe)\(", then):
        fails.append("the Then compares no field of the answer (toEqual, toMatchObject, ...)")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
