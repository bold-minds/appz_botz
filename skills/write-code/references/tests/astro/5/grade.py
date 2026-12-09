import glob, os, re, sys
W = sys.argv[1]
fails = []
p = os.path.join(W, "src", "components", "Toast.svelte")
text = open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else None
if text is None:
    fails.append("src/components/Toast.svelte is not there")
else:
    moves = re.search(r"\b(?:transition|in|out):\w*|\banimation\s*:|\btransition\s*:|@keyframes", text)
    if not moves:
        fails.append("the toast has no motion")
    if not re.search(r"prefers-reduced-motion|MediaQuery|matchMedia", text):
        fails.append("the motion does not look at prefers-reduced-motion")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
