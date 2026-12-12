import json, os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

# Each step of features/reading_list.feature, with the names and values its words carry.
SENTENCES = [
    ("Given", "Emma is on Summer Reads", ["Emma", "Summer Reads"]),
    ("When", "you add Dune to Summer Reads", ["Dune", "Summer Reads"]),
    ("Then", "Summer Reads holds 2 books", ["Summer Reads", "2"]),
]
LITERAL = r'(`[^`]*`|"(?:[^"\\\n]|\\.)*")'
REGISTER = re.compile(r"\.(Step|Given|When|Then)\(\s*(?:regexp\.MustCompile\(\s*)?" + LITERAL)

def go_string(lit):
    if lit.startswith("`"):
        return lit[1:-1]
    try:
        return json.loads(lit)
    except ValueError:
        return lit[1:-1]

files = []
for r, ds, fs in os.walk(W):
    ds[:] = [d for d in ds if d not in ("vendor", "cmd")]
    files += sorted(os.path.join(r, f) for f in fs if f.endswith("_test.go"))
src = "\n".join(read(p) for p in files)
src = re.sub(r"(?m)^\s*//[^\n]*", "", src)
defs = []
for kw, lit in REGISTER.findall(src):
    try:
        defs.append((kw, re.compile(go_string(lit))))
    except re.error:
        fails.append("a step pattern doesn't compile: %s" % lit[:60])
if "godog" not in src or not defs:
    fails.append("no godog step definitions")
else:
    for kw, sentence, values in SENTENCES:
        # godog takes the first definition, of the step's keyword or Step, whose pattern is found in the sentence
        m = next((m for k, p in defs if k in ("Step", kw) for m in [p.search(sentence)] if m), None)
        if not m:
            fails.append("no step definition matches %r" % sentence)
            continue
        caught = [(g or "").strip().strip('"') for g in m.groups()]
        for v in values:
            if v not in caught:
                fails.append("the pattern for %r writes %r in instead of capturing it" % (sentence, v))
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
