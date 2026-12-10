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

src = "\n".join(text(p) for p in gofiles("api", tests=False))
if not src.strip():
    fail("no Go code in api/")
if '"github.com/gofiber/fiber/v3/middleware/cors"' not in src or not re.search(r"\bcors\.New\(", src):
    fail("CORS is not served by Fiber's cors middleware")
if re.search(r"Access-Control-Allow-Origin|fiber\.HeaderAccessControl|\.Get\(\s*\"Origin\"|HeaderOrigin", src):
    fail("an origin is checked or a CORS header set by hand")
done()
