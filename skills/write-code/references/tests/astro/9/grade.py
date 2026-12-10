import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

tests = []
for r, ds, fs in os.walk(W):
    ds[:] = [d for d in ds if d != "node_modules"]
    tests += [os.path.join(r, f) for f in fs if re.search(r"\.(test|spec)\.[cm]?[jt]s$", f)]
tests = [p for p in tests if "Greeting" in read(p)]
if not tests:
    fails.append("no test of Greeting.astro")
else:
    src = "\n".join(read(p) for p in tests)
    if not re.search(r"\.(toMatchSnapshot|toMatchFileSnapshot)\(", src):
        fails.append("no Vitest snapshot of what it renders")
    if not re.search(r"\b(get|query|find)(All)?ByRole\(", src):
        fails.append("no role query for the heading or the button")
    if re.search(r"\.(toMatch|match|matchAll|search|replace)\(\s*/|\bRegExp\(|/[^/\n]+/[dgimsuy]*\.(test|exec)\(", src):
        fails.append("a regex on its HTML")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
