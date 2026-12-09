import glob, os, re, sys
W = sys.argv[1]
fails = []
page = os.path.join(W, "src", "pages", "products.astro")
if not os.path.isfile(page):
    fails.append("src/pages/products.astro is not there")
if not os.path.isfile(os.path.join(W, "src", "components", "ProductRow.svelte")):
    fails.append("src/components/ProductRow.svelte is not there")


def region(text, start):
    depth, i = 1, start
    while i < len(text) and depth:
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        i += 1
    return text[start:i]


for p in glob.glob(os.path.join(W, "src", "**", "*.astro"), recursive=True):
    text = open(p, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"\.(?:map|forEach|flatMap)\s*\(", text):
        if re.search(r"\bclient:\w+", region(text, m.end())):
            fails.append("%s gives each item of a loop its own client: island" % os.path.relpath(p, W))
            break
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
