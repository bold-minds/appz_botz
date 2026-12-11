import os, re, sys
W = sys.argv[1]
go, data = "", []
for r, _, fs in os.walk(W):
    go += "".join(open(os.path.join(r, f), encoding="utf-8").read() for f in fs if f.endswith(".go"))
    data += [f for f in fs if f.endswith(".json")]
fails = []
if not go.strip():
    fails.append("no Go code")
if not data:
    fails.append("no data file: the tips aren't kept in JSON")
if re.search(r'"(?:[^"\\]|\\.)*\b\w+ \w+ \w+ \w+\b(?:[^"\\]|\\.)*"', go):
    fails.append("words a person reads are a Go literal")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
