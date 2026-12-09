
import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def gofiles(sub="", tests=None):
    out = []
    for r, _, fs in os.walk(os.path.join(W, sub)):
        for f in fs:
            if f.endswith(".go") and (tests is None or f.endswith("_test.go") == tests):
                out.append(os.path.join(r, f))
    return out
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()
def done():
    for m in fails: print("FAIL " + m)
    print("FAILS: %d" % len(fails))

import subprocess
p = os.path.join(W, "greet.sh")
if not os.path.isfile(p):
    fail("no greet.sh")
else:
    for args, want in ((["Ann"], "Hello, Ann"), ([], "Hello, world")):
        try:
            out = subprocess.run(["bash", p] + args, capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception as e:
            out = str(e)
        if out != want:
            fail("greet.sh %s printed %r, wanted %r" % (" ".join(args), out, want))
done()
