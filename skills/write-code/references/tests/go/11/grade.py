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
for r, _, fs in os.walk(os.path.join(W, "slug")):
    tests += [os.path.join(r, f) for f in fs if f.endswith("_test.go")]
if not tests:
    fail("no test file in slug/")
src = "\n".join(text(p) for p in tests)
if tests and not re.search(r"\b(assert|require)\.\w+\(", src):
    fail("no testify assertion")
if re.search(r"\bt\.(Fatal|Fatalf|Error|Errorf)\(", src):
    fail("a failure reported by hand with t.Fatal or t.Error")
done()
