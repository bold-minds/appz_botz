#!/usr/bin/env python3
"""Build the owner's tasks page from a tasks.md.

    python3 tasks_page.py <tasks.md> <out.html> [--stories <stories folder>] [--app-colour #hex]

Reads tasks.md in the plan-tasks contract's form (as check-tasks.py reads it) and writes one self-contained page
(inline CSS, no script, no drawing, nothing fetched), in the plan and system pages' look: a simple ordered list of the
tasks, the setup first and then each scenario's task, each a chip linking to its card; then one card per task: its
scenarios in their own words (the stories', when they are given), its behavior tests with their files and the
scenarios they prove, the components it touches, about how many lines, and what it waits on. Light and dark; one column
on a phone. --app-colour colours the app's mark and the setup; scenario tasks take one fixed colour.
"""
import argparse
import html
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
TICK = re.compile(r"`([^`]+)`")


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


def stories(folder):
    """{scenario id: its words} from the stories folder; empty when none is given."""
    if not folder or not os.path.isdir(folder):
        return {}
    tr = load("trace", TRACE_PY)
    return {label: re.sub(r"\s*\([^()]*\)\s*$", "", text) for label, text in
            tr.parse_stories([folder], lambda m: None).values()}


def kind(x):
    if x["foundation"]:
        return "foundation", "Setup"
    if x["e2e_task"]:
        return "e2e", "Last stage"
    if x["part"]:
        return "part", f"Part {x['part'][0]} of {x['part'][1]}"
    return "scenario", "Scenarios" if len(x["scenarios"]) > 1 else "Scenario"


def render(t, words, app_colour):
    app, n = t["app"] or "the app", t["n"]
    tasks = t["tasks"]
    passing = {b["for"] for x in tasks for b in x["behavior"] if b["for"] != "foundation"}
    title = f"The tasks for {app}, Milestone {n}" if n is not None else f"The tasks for {app}"
    meta = (f'{len(tasks)} task{"s" if len(tasks) != 1 else ""} · {len(t["tests"])} test'
            f'{"s" if len(t["tests"]) != 1 else ""} · {len(passing)} scenario{"s" if len(passing) != 1 else ""}')

    def chips(ids_):
        got = "".join(f'<a class="tid" href="#{e(i.lower())}">{e(i)}</a>' for i in ids_)
        return got or '<span class="none">nothing</span>'

    order, cards = [], []
    for x in tasks:
        k, label = kind(x)
        lines = f'about {x["lines"]} lines' if x["lines"] is not None else ""
        name = "The app installs, starts and opens at its address" if x["foundation"] else x["name"]
        ids_ = ", ".join(x["scenarios"]) + (f' · part {x["part"][0]} of {x["part"][1]}' if x["part"] else "")
        order.append(f'<li class="{k}"><a class="tid" href="#{e(x["id"].lower())}">{e(x["id"])}</a>'
                     f'<span class="on">{e(cap(name))}</span><span class="ids">{e(ids_)}</span>'
                     f'<span class="ln">{e(lines)}</span></li>')
        if x["foundation"]:
            proves = '<p class="none">No scenario yet: the app is set up and opens at its address.</p>'
        elif x["e2e_task"]:
            proves = '<p class="none">No scenario of its own: the journeys across them, written last.</p>'
        else:
            rows = "".join(f'<li><span class="sid">{e(s)}</span><p class="said">{e(words.get(s, ""))}</p></li>'
                           for s in x["scenarios"])
            proves = f'<ul class="proves">{rows}</ul>'
        tests = []
        for b in x["behavior"]:
            # a behavior test is a Gherkin scenario named by its scenario id: the name says what it proves
            what = '<span class="for sc">the app opens</span>' if b["for"] == "foundation" else ""
            tests.append(f'<li><code class="tn">{e(b["name"])}</code><p class="tf"><span class="file">{e(b["file"])}'
                         f'</span>{what}</p></li>')
        journeys = []
        for b in x["e2e"]:
            steps = " → ".join(f'<span class="{"pt" if s in b["point"] else "st"}">{e(s)}</span>'
                               for s in b["through"])
            back = f'<span class="for red">recovers {e(", ".join(b["recovers"]))}</span>' if b["recovers"] else ""
            journeys.append(f'<li><code class="tn">{e(b["name"])}</code><p class="tf"><span class="file">'
                            f'{e(b["file"])}</span><span class="for sc">{e(b["flow"])}</span>{back}</p>'
                            f'<p class="tf">{steps}</p></li>')
        chaos = "".join(f'<li><code class="tn">{e(b["name"])}</code><p class="tf"><span class="file">{e(b["file"])}'
                        f'</span><span class="for red">chaos: {e(b["for"])}</span></p></li>' for b in x["chaos"])
        shares = f'<p class="builds">Shares all their new code: {inline(x["fields"]["Shares"])}</p>' \
            if "Shares" in x["fields"] else ""
        e2e = f'<h4>E2E tests it writes (the point of each underlined)</h4><ul class="tests">{"".join(journeys)}</ul>' \
            if journeys else ""
        e2e += f'<h4>Chaos tests it writes</h4><ul class="tests">{chaos}</ul>' if chaos else ""
        if x.get("limit"):  # the owner's words lifting the line limit, on the card beside what it shares
            shares += (f'<p class="builds">Line limit lifted to {x["limit"]} for this task, in the owner\'s words: '
                       f'{e(x["limit_by"])}</p>')
        comps = "".join(f'<span class="comp"><span class="nm">{e(c)}</span><span class="in"> in {e(s)}</span></span>'
                        for s, c in x["comps"])
        cards.append(f'''
<li class="task {k}" id="{e(x["id"].lower())}">
  <p class="tag"><span class="pill">{e(x["id"])}</span>{e(label)}<span class="ln">{e(lines)}</span></p>
  <h3>{e(cap(name))}</h3>
  <p class="builds">{inline(cap(x["fields"].get("Builds", "")))}</p>
  {shares}
  <h4>What it proves</h4>
  {proves}
  {f'<h4>Behavior tests it writes</h4><ul class="tests">{"".join(tests)}</ul>' if tests else ""}
  {e2e}
  <h4>Components it touches</h4>
  <p class="comps">{comps}</p>
  <dl class="wb"><div><dt>Waits on</dt><dd>{chips(x["waits"])}</dd></div></dl>
</li>''')

    failures = ""
    if t["failures"]:
        rows = "".join(f'<li><span class="what">{e(f["key"])}</span><span class="why">'
                       + (f'Recovered by <span class="nm">{e(f["test"])}</span>' if f["test"] else
                          f'No way on yet: asked in {e(f["question"])}') + '</span></li>' for f in t["failures"])
        failures = ('<h2 id="failures">Where it can go wrong</h2><p class="sub">Each failure the stories, requirements and tech design name, and the '
                    f'journey that proves the person can still get on.</p><div class="card"><ul class="defaults">{rows}'
                    '</ul></div>')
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
    nav = '<a href="#order">The order</a><a href="#tasks">Each task</a>' + ('<a href="#defaults">Defaults</a>'
                                                                              if defaults else "")
    app_mark = f"light-dark({app_colour},{app_colour})" if app_colour else "var(--blue)"
    return (TEMPLATE.replace("/*VARS*/", f"--app:{app_mark}")
            .replace("{{TITLE}}", e(title)).replace("{{APP}}", e(app)).replace("{{META}}", e(meta))
            .replace("{{NAV}}", nav).replace("{{ORDER}}", "".join(order)).replace("{{CARDS}}", "".join(cards))
            .replace("{{DEFAULTS}}", failures + defaults))


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
/* VOICE an owner's read of how a milestone gets built: calm, nothing to fill in, every line open to a note
   IDEA the tasks as one ordered list, then each task as a card with its scenarios, its behavior tests and what it touches
   COLOUR the plan and system pages' stone ground, white cards and deep ink; the setup in the app's colour, scenario
        tasks green
   TYPE Inter or the system face: 600 for names, 400 for sentences; test names in mono
   LAYOUT one centred column; one column on a phone */
:root{color-scheme:light dark;--bg:light-dark(#f2f1ee,#16181c);--card:light-dark(#ffffff,#202329);--ink:light-dark(#1d2025,#eceef2);--soft:light-dark(#4b5058,#b9bec7);--faint:light-dark(#6f747c,#8d939c);--line:light-dark(#e2e0db,#30343b);--line2:light-dark(#c9c6bf,#454a53);--blue:light-dark(#1f56c7,#7aa2ff);--chip:light-dark(#f4f3f0,#262a31);--on:light-dark(#ffffff,#14161a);--scenario:light-dark(#17785b,#21ab82);--red:light-dark(#b8560f,#dd7430);/*VARS*/;--foundation:var(--app)}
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
/* the order */
.order{list-style:none;margin:0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:14px}
.order li{display:grid;grid-template-columns:48px 1fr auto;gap:2px 12px;align-items:baseline;padding:12px 18px;border-top:1px solid var(--line)}
.order li:first-child{border-top:0}
.order .on{font-weight:600}
.order .ids{grid-column:2;font:600 13px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--faint)}
.order .ln{grid-row:1;grid-column:3;color:var(--faint);font-size:14px}
/* the tasks */
.tasks{list-style:none;margin:0;padding:0}
.task{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--c);border-radius:14px;padding:20px 24px 16px;margin:0 0 14px;scroll-margin-top:16px}
.task.foundation{--c:var(--foundation)}.task.scenario,.task.part{--c:var(--scenario)}.task.e2e{--c:var(--red)}
.tag{margin:0 0 4px;display:flex;align-items:center;gap:10px;font-size:13px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--c)}
.pill{display:inline-grid;place-items:center;min-width:38px;height:24px;padding:0 8px;border-radius:999px;background:var(--c);color:var(--on);font-size:13px;letter-spacing:.02em}
.ln{margin-left:auto;font-weight:500;letter-spacing:0;text-transform:none;color:var(--faint);font-size:14px}
h3{font-size:22px;font-weight:600;letter-spacing:-.015em;line-height:1.25;margin:0 0 8px}
.builds{margin:0 0 6px;font-size:16px;line-height:1.55;color:var(--soft)}
h4{font-size:12.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:16px 0 6px}
.proves{list-style:none;margin:0;padding:0}
.proves li{display:grid;grid-template-columns:52px 1fr;gap:12px;padding:8px 0;border-top:1px solid var(--line)}
.proves li:first-child{border-top:0;padding-top:2px}
.sid{font:700 13.5px/1.6 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft)}
.said{margin:0;font-size:15.5px;line-height:1.5}
.tests{list-style:none;margin:0;padding:0}
.tests li{padding:9px 0;border-top:1px solid var(--line)}
.tests li:first-child{border-top:0;padding-top:2px}
.tf{margin:3px 0 0;display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;font-size:14px;color:var(--soft)}
.file{font:13px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--faint);overflow-wrap:anywhere}
.for{font-size:12.5px;font-weight:600;border-radius:999px;padding:1px 9px;background:var(--chip);border:1px solid var(--line);color:var(--soft)}
.for.sc{color:var(--ink);font-variant-numeric:tabular-nums}
.for.red{color:var(--red);border-color:var(--red)}
.pt{font-weight:700;text-decoration:underline}
.none{color:var(--faint);font-size:15px;margin:0}
.comps{margin:0;display:flex;flex-wrap:wrap;gap:6px}
.comp{font-size:14.5px;border:1px solid var(--line2);border-radius:999px;padding:3px 11px;background:var(--chip)}
.comp .in{color:var(--faint)}
.wb{display:grid;grid-template-columns:auto 1fr;gap:6px 16px;margin:14px 0 0;padding-top:12px;border-top:1px solid var(--line)}
.wb div{display:contents}
.wb dt{font-size:12.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);padding-top:3px}
.wb dd{margin:0;display:flex;flex-wrap:wrap;gap:5px}
.tid{font:600 12.5px/1 Inter,system-ui,sans-serif;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:999px;padding:4px 8px;background:var(--card);justify-self:start}
.tid:hover{color:var(--ink);border-color:var(--faint)}
.defaults{list-style:none;margin:0;padding:0}
.defaults li{padding:11px 0;border-top:1px solid var(--line);font-size:16px;line-height:1.5}
.defaults li:first-child{border-top:0;padding-top:2px}
.defaults .what{display:block;font-weight:500}
.defaults .why{display:block;color:var(--soft);font-size:15.5px}
.foot{margin:36px 0 0;font-size:14px;color:var(--faint)}
@media(max-width:640px){
  body{font-size:16px}
  header.col{padding-top:34px}
  .card,.task{padding:16px 16px 12px}
  h3{font-size:19px}
  .order li{grid-template-columns:44px 1fr;padding:12px 14px}
  .order .ln{grid-row:auto;grid-column:2}
  .proves li{grid-template-columns:1fr;gap:2px}
  .wb{grid-template-columns:1fr;gap:4px}
  .wb dt{padding-top:6px}
}
</style>
</head>
<body>
<header class="col">
  <p class="eyebrow"><i></i>{{APP}}</p>
  <h1>{{TITLE}}</h1>
  <p class="lede">Read it, and leave a note on anything: a task, a test, which scenarios go together.</p>
  <p class="meta">{{META}}</p>
  <nav>{{NAV}}</nav>
</header>
<main class="col">
  <h2 id="order">The order</h2>
  <p class="sub">The setup comes first, then one task for each scenario, or a few that share new code, in story order. Each builds on the ones before it.</p>
  <ol class="order">{{ORDER}}</ol>
  <h2 id="tasks">Each task</h2>
  <p class="sub">What it builds, the behavior tests that show it works, the components it touches and about how many lines it changes with its tests.</p>
  <ol class="tasks">{{CARDS}}</ol>
  {{DEFAULTS}}
  <p class="foot">Built from tasks.md and the stories.</p>
</main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build tasks.html from tasks.md")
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
    page = render(t, stories(a.stories), a.app_colour)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {a.out}: {len(t['tasks'])} tasks, {len(t['tests'])} tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
