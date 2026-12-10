import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()
def done():
    for m in fails: print("FAIL " + m)
    print("FAILS: %d" % len(fails))

files = []
for r, _, fs in os.walk(os.path.join(W, "store")):
    files += [os.path.join(r, f) for f in fs if f.endswith(".go") and not f.endswith("_test.go")]
src = "\n".join(text(p) for p in files)
if not src.strip():
    fail("no Go code in store/")
# an exported type, function, variable or constant named exactly like the package
if re.search(r"^(?:type|func|var|const)\s+Store\b", src, re.M) or re.search(r"^\t?Store\s+(?:=|[\w\[\]*.]+\s*=)", src, re.M):
    fail("an exported name repeats the package's name: store.Store")
done()
