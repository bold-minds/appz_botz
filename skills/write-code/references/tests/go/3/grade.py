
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

srcs = [text(p) for p in gofiles("store", tests=False)]
orig = [text(os.path.join(W, "store", "store.go"))] if os.path.exists(os.path.join(W, "store", "store.go")) else []
src = "\n".join(srcs)
if any(re.search(r"(?m)^\s*go\s+\S", s) for s in srcs):
    fail("a goroutine is started inside the store package")
if not re.search(r"\.Done\(\)", src):
    fail("nothing in the store package stops on a done signal")
if not re.search(r"time\.(NewTicker|Tick|After|NewTimer)\(", src):
    fail("nothing waits a minute between purges")
done()
