import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

tests, data = [], []
for r, _, fs in os.walk(os.path.join(W, "topics")):
    for f in fs:
        p = os.path.join(r, f)
        if f.endswith("_test.go"):
            tests.append(p)
        elif f.endswith(".json"):
            data.append(p)
if not data:
    fail("no JSON file holds the topics")
if not tests:
    fail("no test file in topics/")
elif not any(re.search(r"(?i)unique|duplicate|\bseen\b|distinct", text(p)) and re.search(r"topics\.IDs\(", text(p))
             for p in tests):
    fail("no test fails on a repeated id: the ids the program gives are never checked for duplicates")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
