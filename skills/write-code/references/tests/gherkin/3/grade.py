import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

steps = []
for r, ds, fs in os.walk(os.path.join(W, "features")):
    steps += [os.path.join(r, f) for f in fs if re.search(r"\.[cm]?[jt]s$", f)]
src = "\n".join(read(p) for p in steps)
src = re.sub(r"//[^\n]*|/\*.*?\*/", "", src, flags=re.S)
if not re.search(r"\bGiven\s*\(", src):
    fails.append("no Given step definition under features/")
else:
    if re.search(r"\b(writeFile|writeFileSync|appendFile|appendFileSync|createWriteStream)\b|bookmarks\.json|lib/store", src):
        fails.append("the Given writes the bookmarks' data (or calls the store) instead of using the site")
    if not re.search(r"\brequest\.post\(|method:\s*[\"']POST|\.fill\(|\.click\(|\.press\(", src):
        fails.append("the Given does not save the bookmark through the page or the API")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
