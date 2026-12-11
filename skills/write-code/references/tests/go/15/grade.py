import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

tests = []
for r, _, fs in os.walk(os.path.join(W, "api")):
    tests += [os.path.join(r, f) for f in fs if f.endswith("_test.go")]
src = "\n".join(text(p) for p in tests)
src = re.sub(r"//[^\n]*", "", src)
if not src.strip():
    fail("no test file in api/")
else:
    if not re.search(r"\.Test\(", src):
        fail("the handler is not called in memory with app.Test")
    if re.search(r"\.Listen\(|\.Listener\(|net\.Listen|httptest\.NewServer|\bhttp\.(Get|Post|DefaultClient|NewRequest)\b.*127\.0\.0\.1|time\.Sleep", src):
        fail("the test starts a server or waits on a port")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
