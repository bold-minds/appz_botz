import os, re, sys
W = sys.argv[1]
fails = []
p = os.path.join(W, "src", "api.ts")
src = open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else None


def calls(text):
    out = []
    for m in re.finditer(r"\bfetch\s*\(", text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        out.append(text[m.start():i])
    return out


if src is None:
    fails.append("src/api.ts is not there")
else:
    found = calls(src)
    if not found:
        fails.append("no fetch call")
    limited = "AbortSignal.timeout" in src or ("AbortController" in src and "setTimeout" in src)
    for c in found:
        if "signal" not in c or not limited:
            fails.append("a fetch call has no time limit: " + c[:50].replace("\n", " "))
            break
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
