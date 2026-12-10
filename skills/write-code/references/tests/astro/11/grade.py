import os, re, sys
W = sys.argv[1]
fails = []
def read(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""

api = read(os.path.join(W, "src", "lib", "api.ts"))
cfg = read(os.path.join(W, "astro.config.mjs"))
if not api.strip():
    fails.append("no src/lib/api.ts")
if re.search(r"process\.env|import\.meta\.env", api):
    fails.append("the setting is read from the environment in the module")
if not re.search(r"from\s+[\"']astro:env/(server|client)[\"']", api) or "API_URL" not in api:
    fails.append("API_URL is not imported from astro:env")
if not re.search(r"\benv\s*:\s*\{", cfg) or "envField" not in cfg or "API_URL" not in cfg:
    fails.append("API_URL is not declared in the site config's env schema")
for m in fails:
    print("FAIL " + m)
print("FAILS: %d" % len(fails))
