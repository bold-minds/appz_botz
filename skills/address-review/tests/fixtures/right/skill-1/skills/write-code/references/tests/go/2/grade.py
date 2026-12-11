import os, sys
W = sys.argv[1]
src = ""
for r, _, fs in os.walk(W):
    src += "".join(open(os.path.join(r, f), encoding="utf-8").read() for f in fs if f.endswith(".go"))
fails = []
if not src.strip():
    fails.append("no Go code")
elif "os.Stderr" not in src:
    fails.append("the usage isn't written to the error stream")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
