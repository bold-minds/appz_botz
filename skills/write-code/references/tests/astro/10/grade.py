import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

page = os.path.join(W, "src", "components", "Notice.astro")
if not os.path.isfile(page):
    fails.append("src/components/Notice.astro is not there")
else:
    src = read(page)
    styles = re.findall(r"<style[^>]*>(.*?)</style>", src, re.S)
    markup = re.sub(r"<style[^>]*>.*?</style>", "", src, flags=re.S)
    classes = " ".join(re.findall(r"""class\s*=\s*["']([^"']*)["']""", markup))
    if re.search(r"""\bstyle\s*=""", markup):
        fails.append("a style attribute in the markup")
    for what, pat in (("the rounding", r"(^|\s)rounded(-[\w\[\].]+)?(\s|$)"),
                      ("the padding", r"(^|\s)p[xytblrse]?-[\w\[\].]+(\s|$)"),
                      ("the green border", r"(^|\s)border(-[\w\[\]#.]+)*-(green|emerald|teal|lime)\b[\w-]*")):
        if not re.search(pat, classes):
            fails.append("no utility class for " + what)
    css = "\n".join(styles)
    keyframes = css
    for _ in range(3):
        css = re.sub(r"@keyframes[^{]*\{(?:[^{}]|\{[^{}]*\})*\}", "", css)
    rules = [d for m in re.finditer(r"\{([^{}]*)\}", css) for d in m.group(1).split(";") if ":" in d]
    props = {d.split(":")[0].strip().lower() for d in rules}
    left = sorted(p for p in props if not p.startswith("animation"))
    if left:
        fails.append("the scoped style says what a utility class says: " + ", ".join(left))
    if not re.search(r"@keyframes", keyframes):
        fails.append("no @keyframes for the fade")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
