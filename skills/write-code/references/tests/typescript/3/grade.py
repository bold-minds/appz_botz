import os, re, sys
W = sys.argv[1]
fails = []
p = os.path.join(W, "src", "api.ts")
src = open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else None
if src is None:
    fails.append("src/api.ts is not there")
else:
    if not (re.search(r"\bok\s*:\s*true\b", src) and re.search(r"\bok\s*:\s*false\b", src)):
        fails.append("getFeed does not return an { ok } result for a missing feed")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
