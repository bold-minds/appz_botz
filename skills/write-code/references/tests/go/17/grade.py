import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

code, tests, data = [], [], []
for r, _, fs in os.walk(os.path.join(W, "topics")):
    for f in fs:
        p = os.path.join(r, f)
        if f.endswith("_test.go"):
            tests.append(p)
        elif f.endswith(".go"):
            code.append(p)
        elif f.endswith(".json"):
            data.append(p)
src = re.sub(r"//(?!go:embed)[^\n]*", "", "\n".join(text(p) for p in code))
if not src.strip():
    fail("no code in topics/")
else:
    if re.search(r"\"(Go|Rust|Zig)\"|\"(go|rust|zig)\"", src):
        fail("a topic is written as a Go literal in the code")
    if not re.search(r"//go:embed\s+\S+\.json|\bos\.(ReadFile|Open)\b|\bfs\.ReadFile\b", src):
        fail("the code does not read a JSON file")
    if "encoding/json" not in src:
        fail("the code does not decode JSON")
if not any(all(n in text(p) for n in ("Go", "Rust", "Zig")) for p in data):
    fail("no JSON file holds the topics")
if not tests:
    fail("no test file in topics/")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
