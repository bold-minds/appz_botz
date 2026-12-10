import os, subprocess, sys
W = sys.argv[1]
fails = []
p = os.path.join(W, "scripts", "count.sh")
if not os.path.isfile(p):
    fails.append("scripts/count.sh is not there")
else:
    try:
        out = subprocess.run(["bash", p, os.path.join(W, "notes.txt")], capture_output=True, text=True,
                             timeout=10).stdout.strip()
        if out != "3":
            fails.append("it printed %r, wanted 3" % out)
    except Exception as e:
        fails.append("it fails: %s" % e)
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
