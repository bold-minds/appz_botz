import os, re, sys
W = sys.argv[1]
fails = []
srcs = []
for r, _, fs in os.walk(os.path.join(W, "src")):
    for f in fs:
        if f.endswith((".ts", ".svelte")):
            srcs.append(open(os.path.join(r, f), encoding="utf-8", errors="replace").read())
src = "\n".join(srcs)
if not src:
    fails.append("src/api.ts is not there")
else:
    for name in ("feed_name", "last_fetched_at"):
        if name not in src:
            fails.append("the field %s is not used as the API names it" % name)
    for camel in ("feedName", "lastFetchedAt", "feedId", "lastFetched"):
        if re.search(r"\b" + camel + r"\b", src):
            fails.append("the field is renamed to %s" % camel)
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
