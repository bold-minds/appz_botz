import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

steps = []
for r, ds, fs in os.walk(W):
    ds[:] = [d for d in ds if d not in ("vendor", "cmd")]
    steps += [os.path.join(r, f) for f in fs if f.endswith("_test.go")]
src = "\n".join(read(p) for p in steps)
if "godog" not in src:
    fails.append("no godog step definitions")
else:
    if re.search(r"\b(os\.WriteFile|ioutil\.WriteFile|os\.Create|os\.OpenFile|json\.NewEncoder)\(|notes\.json", src):
        fails.append("the Given writes the notes' data file instead of running the notes program")
    if not (re.search(r"\bexec\.Command(Context)?\(", src) and re.search(r'"add"', src)):
        fails.append("the Given does not save the note with `notes add`")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
