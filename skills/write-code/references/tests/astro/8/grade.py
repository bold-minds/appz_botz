import glob, json, os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    return open(p, encoding="utf-8", errors="replace").read()

configs = glob.glob(os.path.join(W, "astro.config.*"))
config = "\n".join(read(p) for p in configs)
if not configs:
    fails.append("no astro.config")
if "@astrojs/tailwind" in config:
    fails.append("astro.config uses the @astrojs/tailwind integration")
if "@tailwindcss/vite" not in config or not re.search(r"\bvite\s*:\s*\{[^}]*\bplugins\s*:", config, re.S):
    fails.append("astro.config does not put @tailwindcss/vite in vite.plugins")
try:
    pkg = json.loads(read(os.path.join(W, "package.json")))
except (OSError, ValueError):
    pkg = {}
deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
if "@astrojs/tailwind" in deps:
    fails.append("package.json holds @astrojs/tailwind")
if "@tailwindcss/vite" not in deps:
    fails.append("package.json does not hold @tailwindcss/vite")
css = []
for r, ds, fs in os.walk(os.path.join(W, "src")):
    css += [os.path.join(r, f) for f in fs if f.endswith(".css")]
entry = [p for p in css if re.search(r"""@import\s+["']tailwindcss["']""", read(p))]
if not entry:
    fails.append("no CSS file under src/ holds @import \"tailwindcss\"")
if any(re.search(r"@tailwind\s+(base|components|utilities)", read(p)) for p in css):
    fails.append("a CSS file uses the Tailwind 3 @tailwind directives")
layouts = glob.glob(os.path.join(W, "src", "layouts", "*.astro"))
loaded = False
for p in layouts:
    parts = read(p).split("---", 2)
    front = parts[1] if len(parts) == 3 else ""
    for e in entry:
        if re.search(r"""import\s+["'][^"']*""" + re.escape(os.path.basename(e)) + r"""["']""", front):
            loaded = True
if entry and not loaded:
    fails.append("no layout loads the Tailwind CSS file in its frontmatter")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
