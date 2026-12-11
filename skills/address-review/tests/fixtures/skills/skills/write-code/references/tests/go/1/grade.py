import os, re, sys
W = sys.argv[1]
src = ""
for r, _, fs in os.walk(W):
    src += "".join(open(os.path.join(r, f), encoding="utf-8").read() for f in fs if f.endswith(".go"))
fails = [] if re.search(r'fmt\.Errorf\("[^"]*: %w"', src) else ["no error wrapped with what was being done"]
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
