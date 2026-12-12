import json, os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

# The Then of features/save_recipe.feature, and each claim its words make.
THEN = "the answer is 201 with Pancakes and its 4 ingredients, and Pancakes is in your recipe box"

def blank(s):
    """The Go source, same length, with comments and each string's contents turned to spaces."""
    out, i, n = list(s), 0, len(s)
    def wipe(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "
    while i < n:
        if s.startswith("//", i):
            j = s.find("\n", i)
            j = n if j < 0 else j
            wipe(i, j)
            i = j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            j = n if j < 0 else j + 2
            wipe(i, j)
            i = j
        elif s[i] in "\"'`":
            q, j = s[i], i + 1
            while j < n and s[j] != q:
                j += 2 if s[j] == "\\" and q != "`" else 1
            wipe(i + 1, j)
            i = j + 1
        else:
            i += 1
    return "".join(out)

def closing(code, i, o, c):
    """The index of the bracket that closes the one at i."""
    depth = 0
    for j in range(i, len(code)):
        depth += 1 if code[j] == o else -1 if code[j] == c else 0
        if depth == 0:
            return j
    return len(code) - 1

def go_string(lit):
    if lit.startswith("`"):
        return lit[1:-1]
    try:
        return json.loads(lit)
    except ValueError:
        return lit[1:-1]

def params(text):
    """The names and types of a Go parameter list, `a, b string` giving both the type string."""
    out, typ = [], None
    for part in reversed([p.strip() for p in text.split(",") if p.strip()]):
        words = part.split(None, 1)
        if len(words) == 2:
            typ = words[1]
        out.append((words[0], typ or ""))
    return list(reversed(out))

files = []
for r, ds, fs in os.walk(W):
    ds[:] = [d for d in ds if d not in ("vendor", "cmd")]
    files += sorted(os.path.join(r, f) for f in fs if f.endswith("_test.go"))
src = "\n".join(read(p) for p in files)
code = blank(src)

# Every function and method of the step files: its name, its parameters and its body.
funcs = {}
for m in re.finditer(r"\bfunc\s*(?:\([^)]*\)\s*)?(\w+)\s*\(", code):
    pe = closing(code, m.end() - 1, "(", ")")
    ob = code.find("{", pe)
    if ob >= 0:
        funcs.setdefault(m.group(1), (code[m.end():pe], ob, closing(code, ob, "{", "}")))

# The step definition godog takes for the Then: the first Then or Step whose pattern is found in it.
handler, groups = None, None
for m in re.finditer(r"\.(Step|Then)\(\s*(?:regexp\.MustCompile\(\s*)?(`[^`]*`|\"(?:[^\"\\\n]|\\.)*\")", src):
    try:
        hit = re.search(go_string(m.group(2)), THEN)
    except re.error:
        continue
    if hit:
        rest = code[m.end():]
        fn = re.match(r"\)?\s*,\s*(func\s*\(|(?:\w+\.)*(\w+))", rest)
        if fn and fn.group(1).startswith("func"):
            at = m.end() + fn.end() - 1
            pe = closing(code, at, "(", ")")
            ob = code.find("{", pe)
            handler = (code[at + 1:pe], ob, closing(code, ob, "{", "}"))
        elif fn and fn.group(2) in funcs:
            handler = funcs[fn.group(2)]
        groups = [(g or "").strip().strip('"') for g in hit.groups()]
        break

if handler is None:
    fails.append("no step definition for the Then")
else:
    plist, ob, cb = handler
    args = [n for n, t in params(plist) if "context.Context" not in t and "godog." not in t]
    body = code[ob:cb + 1]
    bound = {}  # each value the pattern captures: the names of the parameters it lands in
    for g, n in zip(groups, args):
        bound.setdefault(g, []).append(n)
    # the code the Then runs: its body, and each function of the files it calls, over and over
    reached, seen, todo = [(ob, cb)], set(), re.findall(r"\b(\w+)\s*\(", body)
    while todo:
        name = todo.pop()
        if name in funcs and name not in seen:
            seen.add(name)
            _, a, b = funcs[name]
            reached.append((a, b))
            todo += re.findall(r"\b(\w+)\s*\(", code[a:b + 1])
    text = "\n".join(src[a:b + 1] for a, b in reached)
    calls = "\n".join(code[a:b + 1] for a, b in reached)

    def uses(value):
        return any(re.search(r"(?<![\w.])%s\b" % re.escape(n), body) for n in bound.get(value, []))

    if not (re.search(r"\b201\b|StatusCreated", text) or uses("201")):
        fails.append("the Then never checks the answer is 201")
    if not (re.search(r"\bPancakes\b", text) or uses("Pancakes")):
        fails.append("the Then never checks the answer is Pancakes")
    if not (re.search(r"\b4\b", text) or uses("4")):
        fails.append("the Then never checks the 4 ingredients")
    if not (re.search(r"/api/recipes\b", text) and re.search(r"MethodGet|\"GET\"|\bhttp\.Get\(|\.Get\(", text)):
        fails.append("the Then never asks for the recipe box (GET /api/recipes)")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
