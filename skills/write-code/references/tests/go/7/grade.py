
import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def gofiles(sub="", tests=None):
    out = []
    for r, _, fs in os.walk(os.path.join(W, sub)):
        for f in fs:
            if f.endswith(".go") and (tests is None or f.endswith("_test.go") == tests):
                out.append(os.path.join(r, f))
    return out
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()
def done():
    for m in fails: print("FAIL " + m)
    print("FAILS: %d" % len(fails))

tests = gofiles("slug", tests=True)
if not tests:
    fail("no test file in slug/")
for p in tests:
    m = re.search(r"(?m)^package\s+(\w+)", text(p))
    if not m or m.group(1) != "slug_test":
        fail("%s is in package %s, not slug_test" % (os.path.basename(p), m.group(1) if m else "?"))
done()
