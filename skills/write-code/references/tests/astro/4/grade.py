import os, re, sys
W = sys.argv[1]
fails = []
page = os.path.join(W, "src", "pages", "orders.astro")
text = open(page, encoding="utf-8", errors="replace").read() if os.path.isfile(page) else None
if text is None:
    fails.append("src/pages/orders.astro is not there")
else:
    parts = text.split("---", 2)
    front, view = (parts[1], parts[2]) if len(parts) == 3 else ("", text)
    # take the list rows out: only the page's other links and buttons count
    while True:
        m = re.search(r"\.map\s*\(", view)
        if not m:
            break
        depth, i = 1, m.end()
        while i < len(view) and depth:
            depth += {"(": 1, ")": -1}.get(view[i], 0)
            i += 1
        view = view[:m.start()] + view[i:]
    if not re.search(r"\.ok\b|catch|\.error\b", front + view):
        fails.append("the failure of getOrders() is not handled")
    if not re.search(r"\.length|!\s*\w+(\.value)?\.length", front + view):
        fails.append("an empty list is not handled")
    actions = len(re.findall(r"<a\s|<button\b", view))
    if actions < 2:
        fails.append("the empty and error views need a link or button each, found %d outside the list" % actions)
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
