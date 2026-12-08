#!/usr/bin/env python3
"""Build the owner's tasks page from a tasks.md and the task graph beside it.

    python3 tasks_page.py <tasks.md> <out.html> [--stories <stories folder>] [--app-colour #hex]

Reads tasks.md in the plan-tasks contract's form (as check-tasks.py reads it) and tasks.svg beside it, and writes one
self-contained page (inline CSS, no script, nothing fetched), in the plan and system pages' look: the task graph, its
hand-drawn SVG as written, shown as an image (a data: URL in an <img>, where nothing inside it runs or loads), fitted
to the page and slid sideways on a phone; then one card per task: what it builds (a frame task, its parts with their
own estimates), the tests it writes with what each is for, about how many lines, what it waits on and what it runs beside; then the scenario → test map, story by story,
each scenario's words beside its test when the stories are given; then the defaults taken. Light and dark; one column
on a phone. --app-colour colours the app's mark and the frame; parts and attaches take fixed, colour-blind-checked
colours, and each test level its task's.
"""
import argparse
import base64
import html
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
TICK = re.compile(r"`([^`]+)`")
KIND = {"frame": "Frame", "part": "Part", "attach": "Attach", "flow": "Flow"}
FOR_WORD = {"what crosses": "main case", "how it fails": "how it fails"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ct = load("check_tasks", os.path.join(HERE, "check-tasks.py"))


def e(s):
    return html.escape(str(s), quote=True)


def inline(s):
    """Escape, then show `code` as a quiet name chip."""
    out, last = [], 0
    for m in TICK.finditer(s):
        out.append(e(s[last:m.start()]))
        out.append(f'<span class="nm">{e(m.group(1))}</span>')
        last = m.end()
    out.append(e(s[last:]))
    return "".join(out)


def cap(s):
    if not s or re.search(r"[./(_`]|[a-z][A-Z]", s.split(" ", 1)[0]):
        return s
    return s[:1].upper() + s[1:]


def where(key):
    """A place, as the page shows it."""
    if key[0] == "frame":
        return "The frame"
    if key[0] == "part":
        return f'{e(key[2])}<span class="in"> in {e(key[1])}</span>'
    if key[0] == "attach":
        return f'<span class="mk">{e(key[1])}</span>{e(key[2])} <span class="to">→</span> {e(key[3])}'
    return f'<span class="fl">{e(key[1])}</span>'


def stories(folder):
    """{scenario id: its words}, {story number: its title} from the stories folder; empty when none is given."""
    if not folder or not os.path.isdir(folder):
        return {}, {}
    tr = load("trace", TRACE_PY)
    words = {label: re.sub(r"\s*\([^()]*\)\s*$", "", text) for label, text in
             tr.parse_stories([folder], lambda m: None).values()}
    titles = {}
    for name in sorted(os.listdir(folder)):
        m = re.match(r"^(\d+)-.*\.md$", name)
        if m:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                t = re.search(r"^# (.+)$", f.read(), re.M)
            titles[m.group(1)] = t.group(1).strip() if t else name
    return words, titles


def drawing(path, alt):
    try:
        with open(path, encoding="utf-8") as f:
            svg = f.read()
    except OSError:
        return '<p class="sub">No drawing yet.</p>'
    tag = re.search(r"<svg\b[^>]*>", svg)
    vb = re.search(r"""viewBox\s*=\s*["']\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)""",
                   tag.group(0) if tag else "")
    w, h = (float(vb.group(3)), float(vb.group(4))) if vb else (900.0, 500.0)
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (f'<div class="card pic"><div class="sheet" style="--w:{w:g}"><div class="scroll"><img class="drawing" '
            f'src="data:image/svg+xml;base64,{data}" width="{w:g}" height="{h:g}" alt="{e(alt)}"></div></div>'
            f'<p class="hint">Slide the picture sideways to see all of it.</p></div>')


def render(t, svg_path, words, titles, app_colour):
    app, n = t["app"] or "the app", t["n"]
    tasks = t["tasks"]
    count = {lv: sum(1 for r in t["map"] if r["level"] == lv) for lv in ct.LEVELS}
    title = f"The tasks for {app}, Milestone {n}" if n is not None else f"The tasks for {app}"
    meta = (f'{len(tasks)} task{"s" if len(tasks) != 1 else ""} · {len(t["tests"])} test'
            f'{"s" if len(t["tests"]) != 1 else ""} · {len(t["map"])} scenario{"s" if len(t["map"]) != 1 else ""}: '
            + ", ".join(f"{k} {count[k]}" for k in ct.LEVELS))

    def chips(ids_):
        got = "".join(f'<a class="tid" href="#{e(i.lower())}">{e(i)}</a>' for i in ids_)
        if not got:
            return '<span class="none">nothing</span>'
        if len(ids_) <= 6:
            return got
        return f'<details class="many"><summary>{len(ids_)} tasks</summary><div class="ids">{got}</div></details>'

    cards = []
    for x in tasks:
        kind = x["key"][0]
        rows = []
        for name in x["tests"]:
            test = t["tests"].get(name)
            if not test:
                rows.append(f'<li><code class="tn">{e(name)}</code></li>')
                continue
            fors = "".join(f'<span class="for{" sc" if ct.SCEN.match(f) else ""}">{e(FOR_WORD.get(f, f))}</span>'
                           for f in test["for"])
            place = "" if test["level"] == kind else f'<span class="at">{where(test["key"])}</span>'
            chip = "" if test["level"] == kind else f'<span class="lv {test["level"]}">{KIND[test["level"]]}</span>'
            rows.append(f'<li class="{"" if chip else "same"}">{chip}<div class="tb">'
                        f'<code class="tn">{e(name)}</code><p class="tf">{place}<span class="file">{e(test["file"])}'
                        f'</span>{fors}</p></div></li>')
        tests = (f'<ul class="tests">{"".join(rows)}</ul>' if rows
                 else '<p class="none">No test of its own: its arrows and the flows prove it.</p>')
        lines = f'about {x["lines"]} lines' if x["lines"] is not None else ""
        parts = ""
        if x["parts"]:
            items = "".join(f'<li><span class="pw">{inline(cap(p["what"]))}</span><span class="pn">about {p["lines"]} '
                            f'lines</span></li>' for p in x["parts"])
            parts = f'<h4>Its parts</h4><ul class="parts">{items}</ul>'
        head = where(x["key"])
        frames = [t["id"] for t in tasks if t["key"][0] == "frame"]
        if kind == "frame" and len(frames) > 1:
            head = f'The frame, {frames.index(x["id"]) + 1} of {len(frames)}'
        cards.append(f'''
<li class="task {kind}" id="{e(x["id"].lower())}">
  <p class="tag"><span class="pill">{e(x["id"])}</span>{KIND[kind]}<span class="ln">{e(lines)}</span></p>
  <h3>{head}</h3>
  <p class="builds">{inline(cap(x["fields"].get("Builds", "")))}</p>
  {parts}
  <h4>Tests it writes</h4>
  {tests}
  <dl class="wb"><div><dt>Waits on</dt><dd>{chips(x["waits"])}</dd></div><div><dt>Runs beside</dt><dd>{chips(x["beside"])}</dd></div></dl>
</li>''')

    groups = {}
    for r in t["map"]:
        groups.setdefault(r["id"].split("-")[0], []).append(r)
    blocks = []
    for sn in sorted(groups, key=int):
        rows = "".join(
            f'<li><span class="sid">{e(r["id"])}</span><div class="sw"><p class="said">'
            f'{e(words.get(r["id"], ""))}</p><p class="by"><span class="lv {r["level"]}">{KIND[r["level"]]}</span>'
            f'<code class="tn">{e(r["test"])}</code><span class="at">{where(r["key"])}</span></p></div></li>'
            for r in sorted(groups[sn], key=lambda r: int(r["id"].split("-")[1])))
        head = f'<h3 class="st"><span class="sno">{e(sn)}</span>{e(titles.get(sn, "Story " + sn))}</h3>'
        blocks.append(f'<div class="card story">{head}<ol class="map">{rows}</ol></div>')

    defaults = ""
    if t["defaults"]:
        items = []
        for d in t["defaults"]:
            what, _, why = d.partition(": ")
            items.append(f'<li><span class="what">{inline(cap(what))}</span><span class="why">{inline(cap(why))}'
                         f'</span></li>')
        defaults = ('<h2 id="defaults">Defaults taken</h2><p class="sub">Nobody said these; each was picked, with its '
                    f'reason. Comment to change any.</p><div class="card"><ul class="defaults">{"".join(items)}</ul>'
                    '</div>')
    nav = ('<a href="#graph">How they wait</a><a href="#tasks">Each task</a><a href="#map">Scenario → test</a>'
           + ('<a href="#defaults">Defaults</a>' if defaults else ""))
    app_mark = f"light-dark({app_colour},{app_colour})" if app_colour else "var(--blue)"
    return (TEMPLATE.replace("/*VARS*/", f"--app:{app_mark}")
            .replace("{{TITLE}}", e(title)).replace("{{APP}}", e(app)).replace("{{META}}", e(meta))
            .replace("{{NAV}}", nav)
            .replace("{{GRAPH}}", drawing(svg_path, f"{app}, Milestone {n}: its tasks, and what each waits on"))
            .replace("{{CARDS}}", "".join(cards)).replace("{{MAP}}", "".join(blocks))
            .replace("{{DEFAULTS}}", defaults))


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
/* VOICE an owner's read of how a milestone gets built: calm, nothing to fill in, every line open to a note
   IDEA the graph first (the frame, then the parts and attaches side by side), then each task as a card, then where
        each scenario is proved
   COLOUR the plan and system pages' stone ground, white cards and deep ink; the frame in the app's colour, parts
        green, attaches violet, flows orange
   TYPE Inter or the system face: 600 for names, 400 for sentences; test names in mono
   LAYOUT one centred column; the picture full width of it; one column on a phone */
:root{color-scheme:light dark;--bg:light-dark(#f2f1ee,#16181c);--card:light-dark(#ffffff,#202329);--ink:light-dark(#1d2025,#eceef2);--soft:light-dark(#4b5058,#b9bec7);--faint:light-dark(#6f747c,#8d939c);--line:light-dark(#e2e0db,#30343b);--line2:light-dark(#c9c6bf,#454a53);--blue:light-dark(#1f56c7,#7aa2ff);--chip:light-dark(#f4f3f0,#262a31);--on:light-dark(#ffffff,#14161a);--part:light-dark(#17785b,#21ab82);--attach:light-dark(#7b55d9,#9272ec);--flow:light-dark(#b8560f,#dd7430);/*VARS*/;--frame:var(--app)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--ink);font:17px/1.6 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip;padding-bottom:72px;-webkit-font-smoothing:antialiased}
.col{max-width:900px;margin:0 auto;padding:0 max(16px,4vw)}
header.col{padding-top:52px;padding-bottom:4px}
.eyebrow{display:flex;align-items:center;gap:9px;margin:0 0 14px;font-size:14px;font-weight:600;color:var(--soft);letter-spacing:.01em}
.eyebrow i{width:12px;height:12px;border-radius:4px;background:var(--app);display:inline-block}
h1{font-weight:600;font-size:clamp(30px,4.6vw,44px);line-height:1.08;letter-spacing:-.025em;margin:0 0 12px;text-wrap:balance}
.lede{margin:0 0 6px;color:var(--soft);font-size:18px}
.meta{margin:0;color:var(--faint);font-size:15px}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0 0}
nav a{font-size:13.5px;font-weight:600;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:999px;padding:5px 12px;background:var(--card)}
nav a:hover{color:var(--ink);border-color:var(--faint)}
h2{font-weight:600;font-size:21px;letter-spacing:-.01em;margin:56px 0 4px;scroll-margin-top:16px}
.sub{margin:0 0 16px;color:var(--soft);font-size:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:0 0 14px}
.nm{font-weight:600;color:var(--ink)}
code,.tn{font:600 13.5px/1.45 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--ink);overflow-wrap:anywhere}
/* the graph: hand-drawn on its paper; in dark mode the paper turns dark and the inks stay */
.pic{padding:10px;margin-inline:calc(-1 * clamp(0px, (100vw - 900px) / 2, 120px))}
.sheet{border-radius:10px;overflow:hidden}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.drawing{display:block;width:100%;height:auto;min-width:min(calc(var(--w) * 1px), 680px);max-width:calc(var(--w) * 1.2px);margin:0 auto}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .drawing{filter:invert(.92) hue-rotate(180deg) saturate(1.3)}}
:root[data-theme=dark] .drawing{filter:invert(.92) hue-rotate(180deg) saturate(1.3)}
.hint{display:none;margin:8px 4px 0;font-size:13px;color:var(--faint)}
/* the tasks */
.tasks{list-style:none;margin:0;padding:0}
.task{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--c);border-radius:14px;padding:20px 24px 16px;margin:0 0 14px;scroll-margin-top:16px}
.task.frame{--c:var(--frame)}.task.part{--c:var(--part)}.task.attach{--c:var(--attach)}
.tag{margin:0 0 4px;display:flex;align-items:center;gap:10px;font-size:13px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--c)}
.pill{display:inline-grid;place-items:center;min-width:38px;height:24px;padding:0 8px;border-radius:999px;background:var(--c);color:var(--on);font-size:13px;letter-spacing:.02em}
.ln{margin-left:auto;font-weight:500;letter-spacing:0;text-transform:none;color:var(--faint);font-size:14px}
h3{font-size:22px;font-weight:600;letter-spacing:-.015em;line-height:1.25;margin:0 0 8px}
h3 .in{font-weight:400;color:var(--faint)}
.mk{display:inline-grid;place-items:center;min-width:24px;height:24px;padding:0 6px;margin-right:8px;border-radius:999px;border:1.5px solid currentColor;font-size:13px;font-weight:700;vertical-align:2px}
.to{color:var(--faint);font-weight:600}
.fl{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-weight:600}
.builds{margin:0 0 6px;font-size:16px;line-height:1.55;color:var(--soft)}
h4{font-size:12.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:16px 0 6px}
.parts{list-style:none;margin:0;padding:0}
.parts li{display:flex;justify-content:space-between;gap:16px;padding:6px 0;border-top:1px solid var(--line);font-size:15px;color:var(--soft)}
.parts li:first-child{border-top:0}
.pn{flex:none;color:var(--faint);font-size:14px}
.tests{list-style:none;margin:0;padding:0}
.tests li{display:grid;grid-template-columns:64px 1fr;gap:12px;padding:10px 0;border-top:1px solid var(--line)}
.tests li:first-child{border-top:0;padding-top:2px}
.tests li.same{grid-template-columns:1fr}
.tb{display:flex;flex-direction:column;gap:3px}
.tf,.fors{margin:0;display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font-size:14px;color:var(--soft)}
.tf .at{font-weight:600;color:var(--ink)}
.tf .at .mk{min-width:20px;height:20px;font-size:11.5px;margin-right:6px;vertical-align:1px}
.file{font:13px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--faint);overflow-wrap:anywhere}
.lv{align-self:start;justify-self:start;font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;border-radius:5px;padding:2px 7px;margin-top:2px;color:var(--on);background:var(--lc)}
.lv.part{--lc:var(--part)}.lv.attach{--lc:var(--attach)}.lv.flow{--lc:var(--flow)}
.for{font-size:12.5px;font-weight:600;border-radius:999px;padding:1px 9px;background:var(--chip);border:1px solid var(--line);color:var(--soft)}
.for.sc{color:var(--ink);font-variant-numeric:tabular-nums}
.none{color:var(--faint);font-size:15px;margin:0}
.wb{display:grid;grid-template-columns:auto 1fr;gap:6px 16px;margin:14px 0 0;padding-top:12px;border-top:1px solid var(--line)}
.wb div{display:contents}
.wb dt{font-size:12.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);padding-top:3px}
.wb dd{margin:0;display:flex;flex-wrap:wrap;gap:5px}
.tid{font:600 12.5px/1 Inter,system-ui,sans-serif;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:999px;padding:4px 8px;background:var(--card)}
.tid:hover{color:var(--ink);border-color:var(--faint)}
.many{width:100%}
.many summary{cursor:pointer;font-size:14.5px;color:var(--soft);padding:1px 0;list-style-position:inside}
.many summary:hover{color:var(--ink)}
.many .ids{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
/* scenario → test */
.story{padding:18px 24px 10px}
.st{display:flex;align-items:baseline;gap:10px;font-size:18px;margin:0 0 6px}
.sno{font:700 13px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--faint)}
.map{list-style:none;margin:0;padding:0}
.map li{display:grid;grid-template-columns:52px 1fr;gap:12px;padding:12px 0;border-top:1px solid var(--line)}
.map li:first-child{border-top:0}
.sid{font:700 13.5px/1.6 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft)}
.said{margin:0 0 6px;font-size:15.5px;line-height:1.5}
.by{margin:0;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;font-size:14px}
.by .lv{margin-top:0}
.by .at{color:var(--soft);font-weight:600}
.by .at .mk{min-width:20px;height:20px;font-size:11.5px;margin-right:6px;vertical-align:1px}
.defaults{list-style:none;margin:0;padding:0}
.defaults li{padding:11px 0;border-top:1px solid var(--line);font-size:16px;line-height:1.5}
.defaults li:first-child{border-top:0;padding-top:2px}
.defaults .what{display:block;font-weight:500}
.defaults .why{display:block;color:var(--soft);font-size:15.5px}
.foot{margin:36px 0 0;font-size:14px;color:var(--faint)}
@media(max-width:640px){
  body{font-size:16px}
  header.col{padding-top:34px}
  .pic{padding:6px;margin-inline:-6px}
  .hint{display:block}
  .drawing{min-width:min(calc(var(--w) * .75px), 900px)}
  .card,.task{padding:16px 16px 12px}
  .story{padding:16px 16px 8px}
  h3{font-size:19px}
  .tests li{grid-template-columns:1fr;gap:4px}
  .map li{grid-template-columns:1fr;gap:2px}
  .wb{grid-template-columns:1fr;gap:4px}
  .wb dt{padding-top:6px}
}
</style>
</head>
<body>
<header class="col">
  <p class="eyebrow"><i></i>{{APP}}</p>
  <h1>{{TITLE}}</h1>
  <p class="lede">Read it, and leave a note on anything: a task, a test, where a scenario is proved.</p>
  <p class="meta">{{META}}</p>
  <nav>{{NAV}}</nav>
</header>
<main class="col">
  <h2 id="graph">How they wait</h2>
  <p class="sub">The frame tasks come first. Each part then waits only on them, and each attach only on the parts it joins: whatever has no arrow between them is built side by side.</p>
  {{GRAPH}}
  <h2 id="tasks">Each task</h2>
  <p class="sub">What it builds, the tests it writes and what each proves, about how many lines it changes with its tests.</p>
  <ol class="tasks">{{CARDS}}</ol>
  <h2 id="map">Scenario → test</h2>
  <p class="sub">Every scenario of the milestone's stories, proved by one test at the lowest level that can: a part on its own, two parts across an arrow, or the app as people use it.</p>
  {{MAP}}
  {{DEFAULTS}}
  <p class="foot">Built from tasks.md, tasks.svg and the stories.</p>
</main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build tasks.html from tasks.md and the task graph beside it")
    ap.add_argument("tasks")
    ap.add_argument("out")
    ap.add_argument("--stories")
    ap.add_argument("--app-colour", "--app-color", dest="app_colour")
    a = ap.parse_args()
    if a.app_colour and not re.match(r"^#[0-9a-fA-F]{6}$", a.app_colour):
        print(f"ERROR: --app-colour must be #rrggbb, got {a.app_colour}", file=sys.stderr)
        return 2
    try:
        with open(a.tasks, encoding="utf-8") as f:
            text = f.read()
    except OSError as err:
        print(f"ERROR: cannot read {a.tasks}: {err}", file=sys.stderr)
        return 2
    t, _ = ct.parse(text)
    if not t["tasks"]:
        print(f"ERROR: {a.tasks} has no `### T<n>:` task", file=sys.stderr)
        return 1
    words, titles = stories(a.stories)
    page = render(t, os.path.join(os.path.dirname(os.path.abspath(a.tasks)), "tasks.svg"), words, titles,
                  a.app_colour)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {a.out}: {len(t['tasks'])} tasks, {len(t['tests'])} tests, {len(t['map'])} scenarios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
