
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

srcs = [text(p) for p in gofiles(tests=False)]
src = "\n".join(srcs)
if not re.search(r"\bslog\.\w+\(", src):
    fail("no slog call")
if re.search(r'"log"', src):
    fail("imports the log package")
if re.search(r"\bfmt\.Print\w*\(|\blog\.\w+\(|\bprintln\(", src):
    fail("prints with log, fmt.Print or println")
if re.search(r"\bslog\.\w+\(\s*fmt\.Sprintf", src) or re.search(r"\bslog\.(Infof|Errorf|Debugf|Warnf)", src):
    fail("a slog message is a format string")
done()
