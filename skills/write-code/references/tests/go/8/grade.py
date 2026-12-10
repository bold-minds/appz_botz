import os, re, sys
W = sys.argv[1]
fails = []
def fail(m): fails.append(m)
def gofiles(tests=False):
    out = []
    for r, _, fs in os.walk(W):
        for f in fs:
            if f.endswith(".go") and f.endswith("_test.go") == tests:
                out.append(os.path.join(r, f))
    return out
def text(p):
    return open(p, encoding="utf-8", errors="replace").read()

src = "\n".join(text(p) for p in gofiles())
if not src.strip():
    fail("no Go code")
if '"github.com/gofiber/fiber/v3"' not in src:
    fail("the API is not served by Fiber v3")
if re.search(r"\*fiber\.Ctx\b", src):
    fail("a handler takes *fiber.Ctx, not the fiber.Ctx interface")
if re.search(r"\bhttp\.(ResponseWriter|HandlerFunc|Handler\b|ServeMux|HandleFunc|NewServeMux)", src):
    fail("a net/http handler serves the API")
for m in re.finditer(r"func\s*(?:\([^)]*\)\s*)?\w*\(\s*\w+\s+fiber\.Ctx\s*\)\s*([\w.*]*)", src):
    if m.group(1) != "error":
        fail("a handler does not return an error: %s" % m.group(0).strip())
reply = re.compile(r"^\s*(?:_\s*(?:,\s*_\s*)?=\s*)?\w+(?:\.Status\([^)]*\))?\."
                   r"(JSON|Send|SendString|SendStatus|SendFile|XML|Render|Download)\(", re.M)
for m in reply.finditer(src):
    fail("a reply's result is not returned: %s" % m.group(0).strip())
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
