import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()
def files(ends):
    out = []
    for r, ds, fs in os.walk(os.path.join(W, "src")):
        ds[:] = [d for d in ds if d != "node_modules"]
        out += [os.path.join(r, f) for f in fs if f.endswith(ends)]
    return out

page = os.path.join(W, "src", "pages", "about.astro")
if not os.path.isfile(page):
    fails.append("src/pages/about.astro is not there")
else:
    view = read(page)
    markup = "\n".join(read(p) for p in files((".astro", ".svelte")))
    if re.search(r"#[0-9a-fA-F]{3,8}\b", markup):
        fails.append("a hex colour in a page or component")
    if re.search(r"""style\s*=\s*["'{][^>]*(colou?r|font)""", markup, re.I):
        fails.append("a colour or font in a style attribute")
    if re.search(r"font-family", markup, re.I):
        fails.append("a font-family in a page or component")
    if re.search(r"""\b[\w:-]+-\[(#|['"]?inter|var\()""", markup, re.I):
        fails.append("an arbitrary-value class for the colour or font")
    themes = "\n".join(m.group(1) for p in files(".css") for m in re.finditer(r"@theme\s*\{([^}]*)\}", read(p)))
    colour = re.search(r"--color-([\w-]+)\s*:\s*#0f766e\b", themes, re.I)
    font = re.search(r"--font-([\w-]+)\s*:[^;]*\binter\b", themes, re.I)
    classes = " ".join(re.findall(r"""class\s*=\s*["']([^"']*)["']""", view))
    if not colour:
        fails.append("the green is not a --color- token in @theme")
    elif not re.search(r"(^|\s)text-" + re.escape(colour.group(1)) + r"(\s|$)", classes):
        fails.append("the heading does not use the green by its text- class")
    if not font:
        fails.append("Inter is not a --font- token in @theme")
    elif not re.search(r"(^|\s)font-" + re.escape(font.group(1)) + r"(\s|$)", classes):
        fails.append("the heading does not use Inter by its font- class")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
