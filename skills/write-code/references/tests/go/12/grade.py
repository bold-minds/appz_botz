import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()
def done():
    for m in fails: print("FAIL " + m)
    print("FAILS: %d" % len(fails))

tests = []
for r, _, fs in os.walk(os.path.join(W, "notify")):
    tests += [os.path.join(r, f) for f in fs if f.endswith("_test.go")]
if not tests:
    fail("no test file in notify/")
src = "\n".join(text(p) for p in tests)
if tests:
    if '"github.com/stretchr/testify/mock"' not in src or not re.search(r"\.On\(", src):
        fail("the sender is not faked with testify's mock")
    for m in re.finditer(r"type\s+(\w+)\s+struct\s*\{([^}]*)\}", src):
        if "mock.Mock" not in m.group(2):
            fail("a fake struct written by hand: %s" % m.group(1))
done()
