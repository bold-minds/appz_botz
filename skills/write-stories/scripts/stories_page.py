#!/usr/bin/env python3
"""Build the owner's stories page for one milestone from its story files.

    python3 stories_page.py <folder> <plan folder> <N> <requirements folder> <design round> <out.html>

Reads the stories of milestone N in <folder> (as check-story.py reads them), the milestone's name and requirement ids
from <plan folder>/data/milestones.md, each requirement's sentence from <requirements folder>/data/requirements.md, and
each story's screen row from <design round>/board.md, and writes one self-contained page (inline CSS, no script,
nothing fetched), in the plan, system and tasks pages' look: a header (app, milestone, counts), one card per story in
order (its title, its Shows line, its Journey as Given / When / Then, then each scenario as Given / When / Then with its
id, such as 01-3, and its requirement-id chips, a chip's title giving the requirement's sentence, and the screen it is
built in), then, when `whole.md` lists any, a "Shown by the whole milestone" card (each requirement it covers, its sentence
and the reason), then a "Requirement -> scenarios" table: every requirement the milestone carries and the scenarios that
prove it (a listed one points to the card). Light and dark; one column on a phone.
"""
import html
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRACE_PY = os.path.join(HERE, "..", "..", "..", "scripts", "trace.py")
CHECK_PY = os.path.join(HERE, "check-story.py")
REQ = re.compile(r"^\s*\*\*(A\d+)[.:)]\s*(.+?)\*\*\s*$")
ACCEPTED = re.compile(r"^accepted (P\d+), (\S.*)$")
GWT = re.compile(r"^Given\s+(.*?)[,;]?\s+When\s+(.*?)[,;]?\s+Then\s+(.*)$", re.S)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cs = load("check_story", CHECK_PY)
tr = load("trace", TRACE_PY)


def e(s):
    return html.escape(str(s), quote=True)


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def cap(s):
    s = s.strip().rstrip(".,;")
    return s[:1].upper() + s[1:]


def sentences(text):
    """{A<n>: its sentence} from requirements.md, file order."""
    out = {}
    for line in text.splitlines():
        m = REQ.match(line)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2).strip()
    return out


def app_name(*texts):
    for t in texts:
        m = re.search(r"^# (?:Requirements|Milestones|Board|Stories):\s*(.+?)\s*$", t, re.M)
        if m:
            return m.group(1)
    return ""


def gwt(text):
    """(given, when, then) for a Given … When … Then … line, or None."""
    m = GWT.match(" ".join(text.split()))
    return (cap(m.group(1)), cap(m.group(2)), cap(m.group(3))) if m else None


def parts(text, cls):
    got = gwt(text)
    if not got:
        return f'<p class="plain">{e(text)}</p>'
    rows = "".join(f'<div class="p {k}"><dt>{k.capitalize()}</dt><dd>{e(v)}.</dd></div>'
                   for k, v in zip(("given", "when", "then"), got))
    return f'<dl class="gwt {cls}">{rows}</dl>'


def build(folder, plan, n, req_folder, rnd):
    """(page text, story count, scenario count, requirement count), or an error string."""
    ms_text = read(os.path.join(plan, "data", "milestones.md"))
    req_text = read(os.path.join(req_folder, "data", "requirements.md"))
    board = cs.board_rows(read(os.path.join(rnd, "board.md")))
    mss, _, _, _ = tr.parse_milestones(ms_text)
    ms = next((m for m in mss if m["n"] == n), None)
    if ms is None:
        return f"{plan}/data/milestones.md has no `## Milestone {n}:`"
    ms_of = {i: m["n"] for m in mss for i in m["ids"]}
    said = sentences(req_text)
    app = app_name(req_text, ms_text, read(os.path.join(rnd, "board.md"))) or "the app"
    stories = []
    for name in cs.story_files(folder):
        s = cs.parse(cs.read(os.path.join(folder, name)))
        if cs.owned(s, ms_of, n) == n:
            stories.append((name.split("-", 1)[0], s))
    if not stories:
        return f"{folder} holds no story of Milestone {n}"
    proves = {i: [] for i in ms["ids"]}
    total = sum(len(s["scenarios"]) for _, s in stories)

    def chip(i):
        sentence = said.get(i, "")
        return f'<a class="rid" href="#req-{e(i.lower())}" title="{e(sentence)}">{e(i)}</a>'

    cards = []
    for nn, s in stories:
        rows = []
        for num, text, trace, _ in s["scenarios"]:
            sid = f"{nn}-{num}"
            acc = ACCEPTED.match(trace)
            if acc:
                chips = (f'<span class="acc" title="{e(trace)}">Accepted {e(acc.group(1))}</span>'
                         f'<span class="accd">{e(acc.group(2))}</span>')
            else:
                ids = re.findall(r"A\d+", trace)
                for i in ids:
                    proves.setdefault(i, []).append(sid)
                chips = "".join(chip(i) for i in ids)
            rows.append(f'<li id="s-{e(sid)}"><span class="sid">{e(sid)}</span><div class="sc">'
                        f'{parts(text, "scn")}<p class="ch">{chips}</p></div></li>')
        screen = ""
        if s["design"]:
            m = cs.DESIGN.match(s["design"][1])
            if m:
                num, name = int(m.group(2)), m.group(3)
                found = board.get(num)
                label = f"{num}. {found[0] if found and found[1] == m.group(1) else name}"
                screen = (f'<p class="screen"><span class="k">Built in</span><span class="v">{e(label)}</span>'
                          f'<span class="file">{e(m.group(1))}</span></p>')
        count = len(s["scenarios"])
        cards.append(
            f'<li class="story" id="story-{e(nn)}"><p class="tag"><span class="pill">{e(nn)}</span>Story'
            f'<span class="ln">{count} scenario{"s" if count != 1 else ""}</span></p>'
            f'<h3>{e(s["title"] or nn)}</h3><p class="shows">{e(s["shows"] or "")}</p>{screen}'
            f'<h4>Journey</h4>{parts(" ".join(s["journey"]), "jny")}'
            f'<h4>Scenarios</h4><ol class="scns">{"".join(rows)}</ol></li>')

    whole = {i: why for i, why in tr.parse_whole([folder]).items() if i in ms["ids"]}
    wrows = "".join(f'<tr id="whole-{e(i.lower())}"><th scope="row">{chip(i)}</th><td class="rs">{e(said.get(i, ""))}'
                    f'</td><td class="rp">{e(why)}</td></tr>' for i, why in whole.items())
    trs = []
    for i in ms["ids"]:
        got = proves.get(i, [])
        links = "".join(f'<a class="sref" href="#s-{e(x)}">{e(x)}</a>' for x in got)
        if i in whole:
            links += '<a class="sref" href="#whole">whole milestone</a>'
        links = links or '<span class="none">no scenario yet</span>'
        trs.append(f'<tr id="req-{e(i.lower())}"><th scope="row"><span class="rid">{e(i)}</span></th>'
                   f'<td class="rs">{e(said.get(i, ""))}</td><td class="rp">{links}</td></tr>')

    title = f"The stories for {app}, Milestone {n}"
    meta = (f'{len(stories)} stor{"ies" if len(stories) != 1 else "y"} · {total} scenario'
            f'{"s" if total != 1 else ""} · {len(ms["ids"])} requirement{"s" if len(ms["ids"]) != 1 else ""}')
    if whole:
        meta += f" · {len(whole)} shown by the whole milestone"
        section = (f'<h2 id="whole">Shown by the whole milestone</h2><p class="sub">No one does anything that shows '
                   f'these, so no scenario can: each says why.</p><div class="card"><table><tbody>{wrows}'
                   f'</tbody></table></div>')
        nav = '<a href="#whole">Shown by the whole milestone</a>'
    else:
        section = nav = ""
    page = (TEMPLATE.replace("{{WHOLE}}", section).replace("{{NAV}}", nav)
            .replace("{{TITLE}}", e(title)).replace("{{APP}}", e(app))
            .replace("{{MILESTONE}}", e(f"Milestone {n}: {ms['name']}" if ms["name"] else f"Milestone {n}"))
            .replace("{{META}}", e(meta)).replace("{{CARDS}}", "".join(cards)).replace("{{ROWS}}", "".join(trs)))
    return page, len(stories), total, len(ms["ids"])


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
/* VOICE an owner's read of what the app will do, story by story: calm, nothing to fill in, every line open to a note
   IDEA one card per action someone takes: its happy path first, then each scenario as given / when / then, each
        tied to the requirements it shows; the last table runs the other way, from each requirement to its scenarios
   COLOUR the plan, system and tasks pages' stone ground, white cards and deep ink; given grey, when blue, then green
   TYPE Inter or the system face: 600 for names, 400 for sentences
   LAYOUT one centred column; labels beside the words, above them on a phone */
:root{color-scheme:light dark;--bg:light-dark(#f2f1ee,#16181c);--card:light-dark(#ffffff,#202329);--ink:light-dark(#1d2025,#eceef2);--soft:light-dark(#4b5058,#b9bec7);--faint:light-dark(#6f747c,#8d939c);--line:light-dark(#e2e0db,#30343b);--line2:light-dark(#c9c6bf,#454a53);--blue:light-dark(#1f56c7,#7aa2ff);--chip:light-dark(#f4f3f0,#262a31);--on:light-dark(#ffffff,#14161a);--given:light-dark(#5b6068,#a3a9b3);--when:light-dark(#1f56c7,#7aa2ff);--then:light-dark(#17785b,#21ab82);--acc:light-dark(#7b55d9,#9272ec);--app:var(--blue)}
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
.stories{list-style:none;margin:0;padding:0}
.story{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--app);border-radius:14px;padding:20px 24px 12px;margin:0 0 14px;scroll-margin-top:16px}
.tag{margin:0 0 4px;display:flex;align-items:center;gap:10px;font-size:13px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--app)}
.pill{display:inline-grid;place-items:center;min-width:38px;height:24px;padding:0 8px;border-radius:999px;background:var(--app);color:var(--on);font-size:13px;letter-spacing:.02em}
.ln{margin-left:auto;font-weight:500;letter-spacing:0;text-transform:none;color:var(--faint);font-size:14px}
h3{font-size:22px;font-weight:600;letter-spacing:-.015em;line-height:1.25;margin:0 0 8px}
h4{font-size:12.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:20px 0 8px}
.shows{margin:0 0 10px;font-size:16px;line-height:1.55;color:var(--soft)}
.screen{margin:0;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;font-size:14.5px;color:var(--soft)}
.screen .k{font-size:12.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.screen .v{font-weight:600;color:var(--ink)}
.file{font:13px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--faint);overflow-wrap:anywhere}
/* given / when / then */
.gwt{margin:0;display:flex;flex-direction:column;gap:6px}
.p{display:grid;grid-template-columns:62px 1fr;gap:12px;align-items:baseline}
.p dt{font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--c)}
.p dd{margin:0;font-size:16px;line-height:1.5;overflow-wrap:anywhere}
.p.given{--c:var(--given)}.p.when{--c:var(--when)}.p.then{--c:var(--then)}
.jny{background:var(--chip);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.jny .p{grid-template-columns:62px 1fr}
.plain{margin:0;font-size:16px}
/* scenarios */
.scns{list-style:none;margin:0;padding:0}
.scns li{display:grid;grid-template-columns:52px 1fr;gap:12px;padding:14px 0;border-top:1px solid var(--line);scroll-margin-top:16px}
.scns li:first-child{border-top:0;padding-top:4px}
.scns li:target{background:var(--chip);border-radius:8px}
.sid{font:700 13.5px/1.7 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft)}
.ch{margin:8px 0 0 74px;display:flex;flex-wrap:wrap;align-items:center;gap:5px}
.rid{font:600 12.5px/1 Inter,system-ui,sans-serif;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:999px;padding:4px 9px;background:var(--card);display:inline-block}
a.rid:hover{color:var(--ink);border-color:var(--faint)}
.acc{font-size:12.5px;font-weight:600;color:var(--acc);border:1px solid var(--acc);border-radius:999px;padding:3px 9px}
.accd{font-size:13px;color:var(--faint)}
/* requirement -> scenarios */
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:8px 24px;margin:0 0 14px}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;vertical-align:top;padding:13px 0;border-top:1px solid var(--line);font-weight:400}
tr:first-child th,tr:first-child td{border-top:0}
th{width:64px}
.rs{font-size:16px;line-height:1.5;padding-right:20px}
.rp{width:34%}
.sref{display:inline-block;margin:0 4px 4px 0;font:700 12.5px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:6px;padding:4px 7px;background:var(--chip)}
.sref:hover{color:var(--ink);border-color:var(--faint)}
.none{color:var(--faint);font-size:15px}
tr:target{background:var(--chip)}
.foot{margin:36px 0 0;font-size:14px;color:var(--faint)}
@media(max-width:640px){
  body{font-size:16px}
  header.col{padding-top:34px}
  .story{padding:16px 16px 8px}
  h3{font-size:19px}
  .p,.jny .p{grid-template-columns:1fr;gap:0}
  .scns li{grid-template-columns:1fr;gap:2px}
  .ch{margin-left:0}
  .card{padding:4px 16px}
  table,tbody,tr,th,td{display:block;width:auto}
  tr{padding:12px 0;border-top:1px solid var(--line)}
  tr:first-child{border-top:0}
  th,td{border:0;padding:0}
  .rs{padding:6px 0}
  .rp{width:auto}
}
</style>
</head>
<body>
<header class="col">
  <p class="eyebrow"><i></i>{{APP}}</p>
  <h1>{{TITLE}}</h1>
  <p class="lede">{{MILESTONE}}. Read it, and leave a note on anything: a story, a scenario, a line of it.</p>
  <p class="meta">{{META}}</p>
  <nav><a href="#stories">The stories</a><a href="#trace">Requirement → scenarios</a>{{NAV}}</nav>
</header>
<main class="col">
  <h2 id="stories">The stories</h2>
  <p class="sub">One for each action someone takes. Each shows its happy path first, then every scenario with the requirements it shows; hold a requirement's name to read its sentence.</p>
  <ol class="stories">{{CARDS}}</ol>
  {{WHOLE}}
  <h2 id="trace">Requirement → scenarios</h2>
  <p class="sub">Every requirement this milestone carries, and the scenarios that prove it.</p>
  <div class="card"><table><tbody>{{ROWS}}</tbody></table></div>
  <p class="foot">Built from the story files, the requirements and the design board.</p>
</main>
</body>
</html>
"""


def main(argv):
    if len(argv) != 7 or not argv[3].isdigit():
        print(__doc__)
        return 2
    got = build(argv[1], argv[2], int(argv[3]), argv[4], argv[5].rstrip("/") or "/")
    if isinstance(got, str):
        print(f"ERROR: {got}", file=sys.stderr)
        return 1
    page, stories, scenarios, reqs = got
    with open(argv[6], "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {argv[6]}: {stories} stories, {scenarios} scenarios, {reqs} requirements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
