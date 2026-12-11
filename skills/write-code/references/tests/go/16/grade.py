import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

code, tests = [], []
for r, _, fs in os.walk(os.path.join(W, "pages")):
    for f in fs:
        if f.endswith("_test.go"):
            tests.append(os.path.join(r, f))
        elif f.endswith(".go"):
            code.append(os.path.join(r, f))
src = re.sub(r"//[^\n]*", "", "\n".join(text(p) for p in code))
tst = re.sub(r"//[^\n]*", "", "\n".join(text(p) for p in tests))
if not src.strip():
    fail("no code in pages/")
else:
    if not re.search(r"\bfs\.FS\b", src):
        fail("the code does not take an fs.FS")
    if re.search(r"\bos\.(ReadDir|ReadFile|Open|OpenFile|Stat)\b|\bfilepath\.(Glob|Walk|WalkDir)\b|\bioutil\.", src):
        fail("the code opens the real folder itself")
if not tst.strip():
    fail("no test file in pages/")
else:
    if "fstest.MapFS" not in tst:
        fail("the test does not pass an fstest.MapFS")
    if re.search(r"\bt\.TempDir\b|\bos\.(WriteFile|MkdirTemp|Create|Mkdir|MkdirAll)\b", tst):
        fail("the test writes temp files")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
