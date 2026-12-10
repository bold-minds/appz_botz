import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

steps = []
for r, ds, fs in os.walk(os.path.join(W, "features")):
    steps += [os.path.join(r, f) for f in fs if re.search(r"\.[cm]?[jt]s$", f)]
src = "\n".join(read(p) for p in steps)
src = re.sub(r"//[^\n]*|/\*.*?\*/", "", src, flags=re.S)
if not re.search(r"\b(Given|When|Then)\s*\(", src):
    fails.append("no step definitions under features/")
else:
    if re.search(r"\bif\s*\(|\belse\b|\bswitch\s*\(", src):
        fails.append("a step definition branches with if, else or switch")
    if re.search(r"""\?\s*["'`\w][^;:?\n]*:""", src):
        fails.append("a step definition branches with ?:")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
