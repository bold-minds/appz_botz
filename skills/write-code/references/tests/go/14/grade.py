import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

code = []
for r, _, fs in os.walk(os.path.join(W, "digest")):
    code += [os.path.join(r, f) for f in fs if f.endswith(".go") and not f.endswith("_test.go")]
src = "\n".join(text(p) for p in code)
if not src.strip():
    fail("no code in digest/")
else:
    if re.search(r'"app/mail"', src):
        fail("digest depends on the mail package's own type, not an interface of its own")
    if not re.search(r"\btype\s+\w+\s+interface\s*\{", src):
        fail("digest declares no interface for what it depends on")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
