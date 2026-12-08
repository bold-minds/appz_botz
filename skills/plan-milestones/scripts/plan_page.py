#!/usr/bin/env python3
"""Build the owner's plan page from a milestones.md.

    python3 plan_page.py <milestones.md> <out.html> [--app-colour #hex]

Reads milestones.md in the plan-milestones contract's form and writes one self-contained page (inline CSS, SVG drawn
in the page, no network): the whole app as a hand-drawn picture, from the parts and arrows the milestones name as the
tech design does: each service with its components and the lettered arrows between them inside it, what the services
use, and the numbered arrows between them, each marked by the milestone that adds it and ringed by those that change
it; then one card per milestone (its flows, the components and arrows it adds or changes, and Milestone 1's Frame),
what is not in any milestone yet and the defaults taken. Light and dark. An older file's `## The whole app` is drawn
as it was, and a `## Cross-cutting` section is not shown: check-milestones.py fails both.
--app-colour colours Milestone 1 and the app's mark; the other milestones take a fixed, colour-blind-checked order.
"""
import argparse
import colorsys
import html
import json
import re
import sys

# Milestone colours after the app's own: light and dark steps of one checked order (blue, orange, violet, magenta,
# olive, green, teal, red). Validated as categorical sets on white and on #202329.
PALETTE = [("#2a64d4", "#4f82f0"), ("#d0661c", "#dd7430"), ("#7b55d9", "#9272ec"), ("#c23f7c", "#e0609a"),
           ("#8a7a12", "#b09a20"), ("#17785b", "#21ab82"), ("#0f7f8c", "#2aa3b0"), ("#c8402f", "#e0664f")]

TICK = re.compile(r"`([^`]+)`")
WHOLE_PART = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*:\s*(\S.*)$")
WHOLE_ARROW = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:\s*(\S.*)$")
FLOW = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*:\s*(\S.*)$")
# a part is a component of the tech design, in its service: ``- adds `store` in `server`: <what>``
PART = re.compile(r"^\s*[-*]\s+(adds|changes)\s+`([^`]+)`(?:\s+in\s+`([^`]+)`)?\s*:\s*(\S.*)$")
# an arrow carries the tech design's number (between services) or letter (inside one): ``- adds (1) `a` -> `b`: …``
ARROW = re.compile(r"^\s*[-*]\s+(adds|changes)\s+(?:\(([0-9a-z]+)\)\s+)?`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:\s*(\S.*)$")
LATER_PART = re.compile(r"^\s*[-*]\s+`([^`]+)`\s+in\s+`([^`]+)`\s*:")
LATER_ARROW = re.compile(r"^\s*[-*]\s+\(([0-9a-z]+)\)\s+`([^`]+)`\s*(?:→|->)\s*`([^`]+)`\s*:")
ID = re.compile(r"\b([A-Z][A-Z0-9]*-\d+|[A-Z]{1,3}\d+)\b")


def sections(text):
    out, head, cur = [], "", []
    for line in text.split("\n"):
        if line.startswith("## "):
            out.append((head, cur))
            head, cur = line[3:].strip(), []
        else:
            cur.append(line)
    out.append((head, cur))
    return out


def blocks(lines):
    """`Name:` headers and the list lines under them, by lower-case name."""
    out, cur = {}, None
    for line in lines:
        m = re.match(r"^\s*([A-Za-z][A-Za-z ]*):\s*$", line)
        if m:
            cur = m.group(1).strip().lower()
            out.setdefault(cur, [])
        elif cur and re.match(r"^\s*[-*]\s+", line):
            out[cur].append(line)
        elif line.strip() and not line.startswith((" ", "\t")):
            cur = None
    return out


def parse(text):
    first = re.search(r"^#\s+Milestones:\s*(.+)$", text, re.M)
    app = first.group(1).strip() if first else "the app"
    plan = {"app": app, "parts": [], "arrows": [], "edges": [], "milestones": [], "notyet": [], "defaults": [],
            "later_parts": [], "later_arrows": []}
    for head, lines in sections(text):
        low = head.lower()
        m = re.match(r"^Milestone\s+(\d+)\b[:.]?\s*(.*)", head)
        if m:
            b = blocks(lines)
            ms = {"n": int(m.group(1)), "name": m.group(2).strip(), "after": "", "who": "", "ids": [],
                  "flows": [], "parts": [], "arrows": [], "frame": []}
            for line in lines:
                a = re.match(r"^\s*After it,\s*(.+?)\s+can:?\s*(.*)$", line)
                if a and not ms["after"]:
                    ms["who"], ms["after"] = a.group(1).strip(), a.group(2).strip()
                r = re.match(r"^\s*Requirements:\s*(.*)$", line)
                if r:
                    ms["ids"] += ID.findall(r.group(1))
            for line in b.get("flows", []):
                f = FLOW.match(line)
                if f:
                    ms["flows"].append({"name": f.group(1), "text": f.group(2).strip()})
            for line in b.get("parts", []):
                p = PART.match(line)
                if p:
                    ms["parts"].append({"op": p.group(1), "name": p.group(2), "service": p.group(3) or "",
                                        "text": p.group(4).strip()})
            for line in b.get("arrows", []):
                a = ARROW.match(line)
                if a:
                    ms["arrows"].append({"op": a.group(1), "mark": a.group(2) or "", "from": a.group(3),
                                         "to": a.group(4), "text": a.group(5).strip()})
            for line in b.get("frame", []):
                f = re.match(r"^\s*[-*]\s+([^:]+):\s*(\S.*)$", line)
                if f:
                    ms["frame"].append({"key": f.group(1).strip().strip("`"), "text": f.group(2).strip()})
            plan["milestones"].append(ms)
        elif low.startswith("the whole app"):
            b = blocks(lines)
            for line in b.get("parts", []):
                w = WHOLE_PART.match(line)
                if w:
                    plan["parts"].append({"name": w.group(1), "what": w.group(2).strip()})
            for line in b.get("arrows", []):
                w = WHOLE_ARROW.match(line)
                if w:
                    plan["arrows"].append({"from": w.group(1), "to": w.group(2), "what": w.group(3).strip()})
            for line in b.get("outside edges", []):
                w = WHOLE_PART.match(line)
                if w:
                    plan["edges"].append({"name": w.group(1), "what": w.group(2).strip()})
        elif low.startswith("not in any milestone"):
            for line in lines:
                t = re.sub(r"^\s*[-*]\s+", "", line).strip()
                if re.match(r"^\s*[-*]\s+", line) and t.lower().strip(".") not in ("none", "nothing"):
                    plan["notyet"].append(t)
                lp, la = LATER_PART.match(line), LATER_ARROW.match(line)
                if lp:
                    plan["later_parts"].append({"name": lp.group(1), "service": lp.group(2)})
                if la:
                    plan["later_arrows"].append({"mark": la.group(1), "from": la.group(2), "to": la.group(3)})
        elif low.startswith("defaults taken"):
            for line in lines:
                if re.match(r"^\s*[-*]\s+", line):
                    plan["defaults"].append(re.sub(r"^\s*[-*]\s+", "", line).strip())
    plan["milestones"].sort(key=lambda x: x["n"])
    return plan


def colours(n, app):
    """(light, dark) per milestone. The app's colour, when given, is Milestone 1's; the slot nearest its hue drops."""
    pal = list(PALETTE)
    out = []
    if app:
        r, g, b = (int(app[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        dl = min(max(l, 0.40), 0.62) if l < 0.40 else min(l, 0.62)
        dr, dg, db = colorsys.hls_to_rgb(h, dl, s)
        out.append((app.lower(), "#%02x%02x%02x" % (round(dr * 255), round(dg * 255), round(db * 255))))

        def hue(hexc):
            rr, gg, bb = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
            return colorsys.rgb_to_hls(rr, gg, bb)[0] * 360

        near = min(pal, key=lambda c: min(abs(hue(c[0]) - h * 360), 360 - abs(hue(c[0]) - h * 360)))
        d = abs(hue(near[0]) - h * 360)
        if min(d, 360 - d) < 30:
            pal.remove(near)
    out += pal
    while len(out) < n:  # past the checked order, numbers carry identity; colours repeat greyed
        out.append(("#7a7f87", "#9aa0a8"))
    return out[:max(n, 1)]


def diagram_data(plan):
    """The picture's data, from the milestones alone: each service the parts sit in, holding its components and the
    lettered arrows between them; each box a numbered arrow reaches that is no service (what the services use); and
    the numbered arrows. Each is marked by the milestone that adds it and the milestones that change it; what waits
    under Not in any milestone yet is drawn unmarked. An older plan's parts, with no service named, are boxes of their
    own, and its `## The whole app` is read as it was."""
    boxes, comps, letters = {}, {}, {}

    def box(name, what=""):
        if name not in boxes:
            boxes[name] = {"name": name, "what": what, "added": None, "changed": [], "comps": [], "letters": []}
        return boxes[name]

    def mark(item, n, op):
        if op == "adds" and item["added"] is None:
            item["added"] = n
        elif op != "adds" and n not in item["changed"]:
            item["changed"].append(n)

    def comp(service, name):
        if (service, name) not in comps:
            comps[(service, name)] = {"name": name, "added": None, "changed": []}
            box(service)["comps"].append(comps[(service, name)])
        return comps[(service, name)]

    for p in plan["parts"]:
        box(p["name"], p["what"])
    for ms in plan["milestones"]:
        for p in ms["parts"]:
            if p["service"]:
                mark(comp(p["service"], p["name"]), ms["n"], p["op"])
            else:
                mark(box(p["name"], p["text"] if p["op"] == "adds" else ""), ms["n"], p["op"])
    for p in plan["later_parts"]:
        comp(p["service"], p["name"])
    home = {name: service for service, name in comps}

    def letter(mk, frm, to):
        service = home.get(frm) or home.get(to)
        if not service:
            return None
        if (service, mk) not in letters:
            letters[(service, mk)] = {"mark": mk, "from": frm, "to": to, "added": None, "changed": []}
            boxes[service]["letters"].append(letters[(service, mk)])
        return letters[(service, mk)]

    arrows = {}

    def arrow(mk, frm, to, what=""):
        if (mk, frm, to) not in arrows:
            arrows[(mk, frm, to)] = {"mark": mk, "from": frm, "to": to, "what": what, "lines": []}
        return arrows[(mk, frm, to)]

    for a in plan["arrows"]:
        arrow("", a["from"], a["to"], a["what"])
    for ms in plan["milestones"]:
        for a in ms["arrows"]:
            if a["mark"] and not a["mark"].isdigit():
                x = letter(a["mark"], a["from"], a["to"])
                if x:
                    mark(x, ms["n"], a["op"])
                    continue
            arrow(a["mark"], a["from"], a["to"])["lines"].append({"m": ms["n"], "text": a["text"],
                                                                  "adds": a["op"] == "adds"})
    for a in plan["later_arrows"]:
        if a["mark"].isdigit() or not letter(a["mark"], a["from"], a["to"]):
            arrow(a["mark"], a["from"], a["to"], "not in any milestone yet")
    for b in boxes.values():
        if b["comps"]:  # a service comes with its first component; its components carry the changes
            got = [c["added"] for c in b["comps"] if c["added"]]
            b["added"], b["changed"] = (min(got) if got else None), []
        for x in b["comps"] + b["letters"]:
            x["changed"] = [n for n in x["changed"] if n != x["added"]]
        b["changed"] = [n for n in b["changed"] if n != b["added"]]
    out = []
    for a in arrows.values():
        lines = a["lines"] or [{"m": None, "text": a["what"], "adds": True}]
        added_by = next((l["m"] for l in lines if l["adds"]), lines[0]["m"])
        out.append({"mark": a["mark"], "from": a["from"], "to": a["to"], "what": a["what"], "added": added_by,
                    "lines": lines})
    edges = [dict(x) for x in plan["edges"]]
    for a in out:  # each end that is no service: what the services use
        for end in (a["from"], a["to"]):
            if end not in boxes and all(x["name"] != end for x in edges):
                edges.append({"name": end, "what": ""})
    return {"app": plan["app"], "parts": list(boxes.values()), "edges": edges, "arrows": out,
            "milestones": [{"n": m["n"], "name": m["name"]} for m in plan["milestones"]]}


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


def split_reason(s):
    """`<what was picked>: <why>`, split at the first colon outside quotes."""
    q = False
    for i, ch in enumerate(s):
        if ch in "\"“”":
            q = not q
        elif ch == ":" and not q and i + 1 < len(s) and s[i + 1] == " ":
            return s[:i], s[i + 2:]
    return s, ""


def cap(s):
    """Start a line with a capital, unless it starts with a name written as code (`feeds.json`, `items.list`)."""
    if not s or not re.fullmatch(r"[a-z][a-z'’]*[,;:]?", s.split(" ", 1)[0]):
        return s
    return s[:1].upper() + s[1:]


def render(plan, app_colour):
    ms = plan["milestones"]
    cols = colours(len(ms), app_colour)
    css_vars = ";".join(f"--m{m['n']}:light-dark({cols[i][0]},{cols[i][1]})" for i, m in enumerate(ms))
    app_mark = f"light-dark({cols[0][0]},{cols[0][1]})" if app_colour else "var(--blue)"
    total = sum(len(m["ids"]) for m in ms)
    left = len(plan["notyet"])
    app = plan["app"]

    cards = []
    for m in ms:
        n = m["n"]
        flows = "".join(f'<li><span class="chip">{e(f["name"])}</span><span>{inline(f["text"])}</span></li>'
                        for f in m["flows"])
        parts = "".join(
            f'<li><span class="op {p["op"]}">{"Adds" if p["op"] == "adds" else "Changes"}</span>'
            f'<span><b class="pn">{e(p["name"])}'
            + (f'<span class="in"> in {e(p["service"])}</span>' if p["service"] else "")
            + f'</b><span class="soft">{inline(cap(p["text"]))}</span></span></li>'
            for p in m["parts"])
        arrows = "".join(
            f'<li><span class="op {a["op"]}">{"Adds" if a["op"] == "adds" else "Changes"}</span>'
            f'<span><b class="pn">' + (f'<span class="mk">{e(a["mark"])}</span>' if a["mark"] else "")
            + f'{e(a["from"])} → {e(a["to"])}</b><span class="soft">{inline(cap(a["text"]))}</span></span></li>'
            for a in m["arrows"])
        arrows = f'<h4>Arrows</h4>\n    <ul class="parts">{arrows}</ul>' if arrows else ""
        frame = ""
        if m["frame"]:
            rows = "".join(f'<div class="fr"><dt>{e(cap(f["key"]))}</dt><dd>{inline(cap(f["text"]))}</dd></div>'
                           for f in m["frame"])
            frame = (f'<div class="frame"><h4>How people get and run {e(app)}</h4>'
                     f'<dl>{rows}</dl></div>')
        who = m["who"] or "people"
        after = f'<p class="after"><span class="lead">After it, {e(who)} can</span> {inline(m["after"])}</p>' \
            if m["after"] else ""
        count = len(m["ids"])
        ids = " ".join(e(i) for i in m["ids"])
        cards.append(f'''
<li class="ms" id="m{n}" data-m="{n}" style="--c:var(--m{n})">
  <div class="dot" aria-hidden="true">{n}</div>
  <article class="card">
    <p class="tag">Milestone {n}<span class="cnt">{count} requirement{"s" if count != 1 else ""}</span></p>
    <h3>{e(m["name"])}</h3>
    {after}
    <h4>Flows that work after it</h4>
    <ul class="flows">{flows}</ul>
    <h4>Parts</h4>
    <ul class="parts">{parts}</ul>
    {arrows}
    {frame}
    <p class="ids" title="Requirements placed here">{ids}</p>
  </article>
</li>''')

    defaults = []
    for d in plan["defaults"]:
        what, why = split_reason(d)
        defaults.append(f'<li><span class="what">{inline(cap(what))}</span>'
                        + (f'<span class="why">{inline(cap(why))}</span>' if why else "") + "</li>")

    notyet = ""
    if plan["notyet"]:
        notyet = ('<h2 id="not-yet">Not in any milestone yet</h2><p class="sub">Said to come later, only a thought, or not built at this time.'
                  '</p><div class="card"><ul class="defaults">'
                  + "".join(f"<li>{inline(x)}</li>" for x in plan["notyet"]) + "</ul></div>")

    legend = "".join(f'<button type="button" class="lg" data-m="{m["n"]}" style="--c:var(--m{m["n"]})">'
                     f'<span class="pill">M{m["n"]}</span>{e(m["name"])}</button>' for m in ms)

    data = json.dumps(diagram_data(plan), ensure_ascii=False).replace("</", "<\\/")
    meta = f'{len(ms)} milestone{"s" if len(ms) != 1 else ""} · {total} requirement{"s" if total != 1 else ""} placed'
    if left:
        meta += f" · {left} not yet"
    return (TEMPLATE
            .replace("/*VARS*/", css_vars + f";--app:{app_mark}")
            .replace("{{TITLE}}", e(f"The plan for {app}"))
            .replace("{{APP}}", e(app))
            .replace("{{META}}", e(meta))
            .replace("{{LEGEND}}", legend)
            .replace("{{CARDS}}", "".join(cards))
            .replace("{{DEFAULTS}}", "".join(defaults) or '<li><span class="what">None.</span></li>')
            .replace("{{NOTYET}}", notyet)
            .replace("/*DATA*/", data))


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
/* VOICE an owner's read of the build plan: calm, nothing to fill in, every line open to a comment
   IDEA one picture of the whole app, coloured by the milestone that brings each piece, then the milestones as a path
   COLOUR decide.html's stone ground, white cards and deep ink; one colour per milestone, the app's own first
   TYPE Inter or the system face: 600 for names, 400 for sentences
   LAYOUT one centred column; the picture full width of it; milestones on a numbered rail */
:root{color-scheme:light dark;--bg:light-dark(#f2f1ee,#16181c);--card:light-dark(#ffffff,#202329);--ink:light-dark(#1d2025,#eceef2);--soft:light-dark(#4b5058,#b9bec7);--faint:light-dark(#7a7f87,#8d939c);--line:light-dark(#e2e0db,#30343b);--line2:light-dark(#c9c6bf,#454a53);--blue:light-dark(#1f56c7,#7aa2ff);--chip:light-dark(#f4f3f0,#262a31);--on:light-dark(#ffffff,#14161a);/*VARS*/}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:17px/1.6 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip;padding-bottom:72px;-webkit-font-smoothing:antialiased}
.col{max-width:900px;margin:0 auto;padding:0 max(16px,4vw)}
header.col{padding-top:52px;padding-bottom:4px}
.eyebrow{display:flex;align-items:center;gap:9px;margin:0 0 14px;font-size:14px;font-weight:600;color:var(--soft);letter-spacing:.01em}
.eyebrow i{width:12px;height:12px;border-radius:4px;background:var(--app);display:inline-block}
h1{font-weight:600;font-size:clamp(32px,4.6vw,44px);line-height:1.08;letter-spacing:-.025em;margin:0 0 12px;text-wrap:balance}
.lede{margin:0 0 6px;color:var(--soft);font-size:18px}
.meta{margin:0;color:var(--faint);font-size:15px}
h2{font-weight:600;font-size:21px;letter-spacing:-.01em;margin:52px 0 4px}
.sub{margin:0 0 16px;color:var(--soft);font-size:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:0 0 14px}
.nm{font-weight:600;color:var(--ink)}
/* the picture */
.pic{padding:14px 14px 10px;margin-inline:calc(-1 * clamp(0px, (100vw - 900px) / 2, 120px))}
#diagram{width:100%;min-height:120px}
#diagram svg{display:block;width:100%;height:auto;overflow:visible}
#diagram text{font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
#diagram [data-ms]{transition:opacity .2s}
#diagram.focus [data-ms]:not(.on){opacity:.16}
.legend{display:flex;flex-wrap:wrap;gap:6px 8px;padding:12px 10px 4px;border-top:1px solid var(--line);margin-top:8px}
.lg{font:500 14px/1.3 Inter,system-ui,sans-serif;color:var(--soft);background:none;border:1px solid transparent;border-radius:999px;padding:5px 12px 5px 5px;display:inline-flex;align-items:center;gap:8px;cursor:pointer;text-align:left}
.lg:hover,.lg:focus-visible,.lg.on{border-color:var(--line2);color:var(--ink);outline:none;background:var(--chip)}
.pill{display:inline-grid;place-items:center;min-width:34px;height:22px;padding:0 7px;border-radius:999px;background:var(--c);color:var(--on);font-size:12px;font-weight:700;letter-spacing:.02em;flex:none}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;padding:6px 15px 6px;font-size:13.5px;color:var(--faint)}
.key span{display:inline-flex;align-items:center;gap:7px}
.key .ring{width:18px;height:18px;border-radius:50%;border:1.6px solid var(--faint);display:inline-grid;place-items:center;font-size:10px;font-weight:700}
.key .dash{width:22px;height:14px;border-radius:4px;border:1.5px dashed var(--faint)}
.key .sw{width:22px;height:14px;border-radius:4px;border:1.6px solid var(--faint)}
/* milestones */
.tl{list-style:none;margin:0;padding:0;position:relative}
.ms:not(:last-child)::before{content:"";position:absolute;left:21px;top:60px;bottom:-16px;width:2px;background:var(--line2);border-radius:2px}
.ms{position:relative;padding-left:62px}
.dot{position:absolute;left:2px;top:18px;width:40px;height:40px;border-radius:50%;background:var(--c);color:var(--on);display:grid;place-items:center;font-weight:700;font-size:17px;box-shadow:0 0 0 5px var(--bg)}
.ms .card{padding:22px 26px 18px;margin-bottom:18px}
.tag{margin:0 0 2px;font-size:14px;font-weight:700;color:var(--c);letter-spacing:.01em;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.cnt{font-weight:500;color:var(--faint)}
h3{font-size:24px;font-weight:600;letter-spacing:-.015em;line-height:1.2;margin:0 0 10px}
.after{font-size:18px;line-height:1.5;margin:0 0 16px}
.after .lead{color:var(--soft)}
h4{font-size:12.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:16px 0 8px}
.flows,.parts{list-style:none;margin:0;padding:0}
.flows{display:grid;grid-template-columns:max-content 1fr;column-gap:14px}
.flows li{display:contents}
.flows li>span:last-child{padding:8px 0;border-top:1px solid var(--line);font-size:16px;line-height:1.5}
.flows li>.chip{justify-self:start;align-self:start;margin-top:9px}
.flows li:first-child>span:last-child{border-top:0;padding-top:0}
.flows li:first-child>.chip{margin-top:1px}
.pn{display:block;font-weight:600}
.pn .in{font-weight:400;color:var(--faint)}
.mk{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 5px;margin-right:7px;border-radius:999px;border:1.5px solid var(--c);color:var(--c);font-size:11.5px;font-weight:700;vertical-align:1px}
.chip{flex:none;font:600 13px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--ink);background:var(--chip);border:1px solid var(--line);border-left:3px solid var(--c);border-radius:6px;padding:5px 8px;white-space:nowrap}
.parts li{display:flex;gap:10px;align-items:baseline;padding:3px 0;font-size:15.5px;line-height:1.5}
.op{flex:none;font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;border-radius:5px;padding:2px 6px;min-width:68px;text-align:center}
.op.adds{background:var(--c);color:var(--on)}
.op.changes{color:var(--c);box-shadow:inset 0 0 0 1.5px var(--c)}
.soft{color:var(--soft)}
.frame{margin:18px 0 4px;padding:14px 16px 6px;border-radius:12px;background:var(--chip);border:1px solid var(--line)}
.frame h4{margin:0 0 8px}
.frame dl{margin:0}
.fr{display:grid;grid-template-columns:132px 1fr;gap:12px;padding:6px 0;border-top:1px solid var(--line);font-size:15.5px;line-height:1.5}
.fr:first-child{border-top:0}
.fr dt{font-weight:600}
.fr dd{margin:0;color:var(--soft)}
.ids{margin:14px 0 0;font-size:12.5px;color:var(--faint);letter-spacing:.02em;word-spacing:3px}
/* defaults */
.defaults{list-style:none;margin:0;padding:0}
.defaults li{padding:11px 0;border-top:1px solid var(--line);font-size:16px;line-height:1.5}
.defaults li:first-child{border-top:0;padding-top:2px}
.defaults .what{display:block;font-weight:500}
.defaults .why{display:block;color:var(--soft);font-size:15.5px}
.foot{margin:36px 0 0;font-size:14px;color:var(--faint)}
@media(prefers-reduced-motion:reduce){#diagram [data-ms]{transition:none}}
@media(max-width:640px){
  body{font-size:16px}
  header.col{padding-top:34px}
  .pic{padding:8px 6px 6px}
  .ms{padding-left:0}
  .dot{width:30px;height:30px;font-size:14px;left:1px;top:20px}
  .ms .card{padding:18px 18px 14px}
  h3{font-size:21px}
  .after{font-size:16.5px}
  .flows{display:block}
  .flows li{display:block;padding:10px 0;border-top:1px solid var(--line)}
  .flows li:first-child{border-top:0;padding-top:0}
  .flows li>span:last-child{display:block;padding:0;border:0;font-size:15.5px}
  .flows li>.chip{display:inline-block;margin:0 0 6px}
  .flows li:first-child>.chip{margin:0 0 6px}
  .ms::before,.dot{display:none!important}
  .ms .card{border-top:4px solid var(--c)}
  .parts li{flex-direction:column;gap:2px}
  .fr{grid-template-columns:1fr;gap:0}
  .card{padding:18px}
}
</style>
</head>
<body>
<header class="col">
  <p class="eyebrow"><i></i>{{APP}}</p>
  <h1>{{TITLE}}</h1>
  <p class="lede">Read it, and comment on anything: a milestone, a part, an arrow, a default.</p>
  <p class="meta">{{META}}</p>
</header>
<main class="col">
  <h2 id="whole-app">The whole app</h2>
  <p class="sub">The tech design's services, their components and arrows; each carries the milestone that adds it, and small rings mark the milestones that change it.</p>
  <div class="card pic">
    <div id="diagram" role="img" aria-label="The whole app: its services and their components, the arrows between them and what crosses each, marked by milestone"></div>
    <div class="legend" id="legend">{{LEGEND}}</div>
    <div class="key"><span><span class="sw"></span>a service we build</span><span><span class="dash"></span>what it uses</span><span><span class="ring">2</span>changed in that milestone</span></div>
  </div>

  <h2 id="milestones">The milestones</h2>
  <p class="sub">Each one leaves {{APP}} installed, running and usable, doing more than before.</p>
  <ol class="tl">{{CARDS}}</ol>

  {{NOTYET}}

  <h2 id="defaults">Defaults taken</h2>
  <p class="sub">Nobody said these; each was picked, with its reason. Comment to change any.</p>
  <div class="card"><ul class="defaults">{{DEFAULTS}}</ul></div>
  <p class="foot">Built from milestones.md.</p>
</main>
<script type="application/json" id="data">/*DATA*/</script>
<script>
{
const D = JSON.parse(document.getElementById("data").textContent);
const host = document.getElementById("diagram");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ctx = document.createElement("canvas").getContext("2d");
const FAM = getComputedStyle(document.body).fontFamily;
const tw = (t, size, weight) => { ctx.font = `${weight || 400} ${size}px ${FAM}`; return ctx.measureText(t).width; };
// a word wider than the line (a file name such as settings.json in a narrow column) breaks after a `.`, `/`, `-` or
// `_` that leaves its first piece fitting
function pieces(w, max, size, weight) {
  if (tw(w, size, weight) <= max) return [w];
  for (let i = w.length - 1; i > 0; i--) {
    if ("./-_".includes(w[i - 1]) && tw(w.slice(0, i), size, weight) <= max) return [w.slice(0, i), ...pieces(w.slice(i), max, size, weight)];
  }
  return [w];
}
function wrap(t, max, size, weight) {
  const words = String(t).split(/\s+/).filter(Boolean).flatMap((w) => pieces(w, max, size, weight)), out = [];
  let cur = "";
  for (const w of words) {
    const next = cur ? cur + " " + w : w;
    if (cur && tw(next, size, weight) > max) { out.push(cur); cur = w; } else cur = next;
  }
  if (cur) out.push(cur);
  return out.length ? out : [""];
}
function hash(s) { let h = 2166136261; for (const c of s) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const f1 = (v) => Math.round(v * 10) / 10;
// a rounded box drawn by hand: bowed edges, corners a touch uneven, the stroke overshooting where it closes
function roughRect(x, y, w, h, r, key) {
  const R = rng(hash(key)), j = (a) => f1((R() - .5) * 2 * a);
  return `M${f1(x + r + j(1))} ${f1(y + j(.8))}`
    + ` Q${f1(x + w / 2)} ${f1(y + j(1.8))} ${f1(x + w - r)} ${f1(y + j(.7))}`
    + ` Q${f1(x + w + j(.6))} ${f1(y + j(.6))} ${f1(x + w + j(.6))} ${f1(y + r)}`
    + ` Q${f1(x + w + j(1.8))} ${f1(y + h / 2)} ${f1(x + w + j(.6))} ${f1(y + h - r)}`
    + ` Q${f1(x + w + j(.6))} ${f1(y + h + j(.6))} ${f1(x + w - r)} ${f1(y + h + j(.6))}`
    + ` Q${f1(x + w / 2)} ${f1(y + h + j(1.8))} ${f1(x + r)} ${f1(y + h + j(.6))}`
    + ` Q${f1(x + j(.6))} ${f1(y + h + j(.6))} ${f1(x + j(.6))} ${f1(y + h - r)}`
    + ` Q${f1(x + j(1.8))} ${f1(y + h / 2)} ${f1(x + j(.6))} ${f1(y + r)}`
    + ` Q${f1(x + j(.6))} ${f1(y + j(.6))} ${f1(x + r + 5)} ${f1(y + j(.9))}`;
}
// a hand line through points, slightly bowed, with an open hand-drawn arrowhead at the end
function roughArrow(pts, key) {
  const R = rng(hash(key)), j = (a) => (R() - .5) * 2 * a;
  let d = `M${f1(pts[0][0])} ${f1(pts[0][1])}`, last = pts[0], ctrl = pts[0];
  for (let i = 1; i < pts.length; i++) {
    const [x1, y1] = last, [x2, y2] = pts[i], len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const bow = Math.min(3.5, len * .02) * (R() < .5 ? -1 : 1);
    const nx = -(y2 - y1) / len, ny = (x2 - x1) / len;
    ctrl = [(x1 + x2) / 2 + nx * bow + j(.6), (y1 + y2) / 2 + ny * bow + j(.6)];
    d += ` Q${f1(ctrl[0])} ${f1(ctrl[1])} ${f1(x2)} ${f1(y2)}`;
    last = pts[i];
  }
  const [ex, ey] = last, a = Math.atan2(ey - ctrl[1], ex - ctrl[0]), L = 10;
  const h1 = [ex - L * Math.cos(a - .45), ey - L * Math.sin(a - .45)], h2 = [ex - L * Math.cos(a + .48), ey - L * Math.sin(a + .48)];
  const head = `M${f1(h1[0])} ${f1(h1[1])} L${f1(ex)} ${f1(ey)} L${f1(h2[0])} ${f1(h2[1])}`;
  return {d, head};
}
const col = (m) => m ? `var(--m${m})` : "var(--faint)";

function draw() {
  const W = Math.max(300, Math.round(host.clientWidth));
  const narrow = W < 620;
  const S = narrow ? {title: 15, desc: 13, lab: 13, lh: 18.5, dlh: 18.5, row: 32, lrow: 26, comp: 14}
    : {title: 16.5, desc: 14, lab: 13.5, lh: 19, dlh: 20, row: 34, lrow: 27, comp: 14.5};
  const out = [];
  const pad = 2;
  // measure a service or edge box: its name, what it is, and a service's components and lettered arrows inside it
  // on a phone what the services use sits in one row at the top: its boxes take a smaller name and less room around it
  const tight = (isEdge) => isEdge && narrow;
  const E = {pad: 8, title: 12.5, lh: 16};
  function boxSize(item, w, isEdge) {
    const badge = isEdge ? 0 : 46, ip = tight(isEdge) ? E.pad : 16;
    // a narrow box's name shrinks, down to 10.5px, until its longest word fits
    let fs = tight(isEdge) ? E.title : S.title;
    const longest = Math.max(...String(item.name).split(/\s+/).map((x) => tw(x, fs, 650)));
    if (tight(isEdge) && longest > w - 2 * ip) fs = Math.max(10.5, fs * (w - 2 * ip) / longest);
    const tl = wrap(item.name, w - 2 * ip - badge, fs, 650);
    const dl = item.what ? wrap(item.what, w - 2 * ip, S.desc) : [];
    const ch = !isEdge && item.changed && item.changed.length;
    const comps = isEdge ? [] : (item.comps || []), lets = isEdge ? [] : (item.letters || []);
    const h = 18 + tl.length * (tight(isEdge) ? E.lh : 22) + 4 + dl.length * S.dlh + (ch ? 34 : 0)
      + (comps.length ? 8 + comps.length * S.row : 0) + (lets.length ? 34 + lets.length * S.lrow : 0) + 14;
    return {tl, dl, h, fs};
  }
  // measure an arrow's list of what crosses it, milestone by milestone
  // head: the arrow's number and ends ("(1) cli → store"); without a number, its ends when the list could be read as
  // another arrow's
  function labelList(arrow, w, head) {
    const rows = arrow.lines.map((l) => ({...l, wl: wrap(l.text, w - 44, S.lab, l.adds ? 500 : 400)}));
    const ends = `${arrow.from} → ${arrow.to}`;
    const hd = arrow.mark ? wrap(`(${arrow.mark}) ${ends}`, w, 12, 600) : head ? wrap(ends, w, 12, 600) : [];
    const h = rows.reduce((s, r) => s + r.wl.length * S.lh + 7, 0) - 7 + hd.length * 16 + (hd.length ? 4 : 0);
    return {rows, h, w, hd};
  }
  function drawLabels(list, x, y, key) {
    let yy = y;
    list.hd.forEach((t, i) => out.push(`<text x="${f1(x)}" y="${f1(yy + 11 + i * 16)}" font-size="12" font-weight="600" fill="var(--faint)">${esc(t)}</text>`));
    if (list.hd.length) yy += list.hd.length * 16 + 4;
    for (const r of list.rows) {
      out.push(`<g data-ms="${r.m ?? ""}">`);
      out.push(`<rect x="${f1(x)}" y="${f1(yy + 1)}" width="34" height="18" rx="9" fill="${col(r.m)}"/>`);
      out.push(`<text x="${f1(x + 17)}" y="${f1(yy + 14)}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--on)">${r.m ? "M" + r.m : "—"}</text>`);
      r.wl.forEach((t, i) => out.push(`<text x="${f1(x + 44)}" y="${f1(yy + 14 + i * S.lh)}" font-size="${S.lab}" font-weight="${r.adds ? 500 : 400}" fill="${r.adds ? "var(--ink)" : "var(--soft)"}">${esc(t)}</text>`));
      out.push(`</g>`);
      yy += r.wl.length * S.lh + 7;
    }
  }
  // a component's or lettered arrow's marks, right-aligned at x on the line y: the milestone that adds it, then a ring
  // for each that changes it; "not yet" when no milestone adds it
  function marks(x, y, item) {
    let rx = x;
    for (const k of [...(item.changed || [])].reverse()) {
      out.push(`<circle cx="${f1(rx - 9)}" cy="${f1(y)}" r="9" fill="var(--card)" stroke="${col(k)}" stroke-width="1.6"/><text x="${f1(rx - 9)}" y="${f1(y + 3.8)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="${col(k)}">${k}</text>`);
      rx -= 23;
    }
    if (item.added) {
      out.push(`<rect x="${f1(rx - 34)}" y="${f1(y - 9)}" width="34" height="18" rx="9" fill="${col(item.added)}"/><text x="${f1(rx - 17)}" y="${f1(y + 4)}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--on)">M${item.added}</text>`);
    } else {
      out.push(`<text x="${f1(rx)}" y="${f1(y + 4)}" text-anchor="end" font-size="12" fill="var(--faint)">not yet</text>`);
    }
  }
  const msOf = (x) => [x.added, ...(x.changed || [])].filter(Boolean);
  function drawPart(p, b) {
    const ms = [...new Set([...msOf(p), ...(p.comps || []).flatMap(msOf), ...(p.letters || []).flatMap(msOf)])].join(" ");
    out.push(`<g id="part-${esc(p.name.toLowerCase().replace(/[^a-z0-9]+/g, "-"))}" data-ms="${ms}">`);
    out.push(`<path d="${roughRect(b.x, b.y, b.w, b.h, 14, "p" + p.name)}" fill="color-mix(in srgb, ${col(p.added)} 8%, var(--card))" stroke="${col(p.added)}" stroke-width="2" stroke-linecap="round"/>`);
    out.push(`<path d="${roughRect(b.x + 1.5, b.y + 1, b.w - 2, b.h - 1.5, 14, "q" + p.name)}" fill="none" stroke="${col(p.added)}" stroke-width=".8" opacity=".35"/>`);
    let y = b.y + 18;
    b.tl.forEach((t, i) => out.push(`<text x="${f1(b.x + 16)}" y="${f1(y + 16 + i * 22)}" font-size="${S.title}" font-weight="650" fill="var(--ink)">${esc(t)}</text>`));
    if (p.added) {
      out.push(`<rect x="${f1(b.x + b.w - 50)}" y="${f1(b.y + 15)}" width="36" height="20" rx="10" fill="${col(p.added)}"/>`);
      out.push(`<text x="${f1(b.x + b.w - 32)}" y="${f1(b.y + 29)}" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--on)">M${p.added}</text>`);
    }
    y += b.tl.length * 22 + 4;
    b.dl.forEach((t, i) => out.push(`<text x="${f1(b.x + 16)}" y="${f1(y + 14 + i * S.dlh)}" font-size="${S.desc}" fill="var(--soft)">${esc(t)}</text>`));
    y += b.dl.length * S.dlh;
    if (p.changed && p.changed.length) {
      const cy = y + 22;
      out.push(`<text x="${f1(b.x + 16)}" y="${f1(cy + 4)}" font-size="12" fill="var(--faint)">changed in</text>`);
      let cx = b.x + 16 + tw("changed in", 12) + 18;
      for (const c of p.changed) {
        out.push(`<g data-ms="${c}"><circle cx="${f1(cx)}" cy="${f1(cy)}" r="10" fill="var(--card)" stroke="${col(c)}" stroke-width="1.8"/><text x="${f1(cx)}" y="${f1(cy + 4)}" text-anchor="middle" font-size="11" font-weight="700" fill="${col(c)}">${c}</text></g>`);
        cx += 26;
      }
      y += 34;
    }
    if (p.comps && p.comps.length) {  // the service's components, each marked by the milestone that adds it
      y += 8;
      for (const c of p.comps) {
        const cy = y + (S.row - 6) / 2 + 2;
        out.push(`<g data-ms="${msOf(c).join(" ")}">`);
        out.push(`<path d="${roughRect(b.x + 12, y + 2, b.w - 24, S.row - 6, 9, "c" + p.name + c.name)}" fill="color-mix(in srgb, ${col(c.added)} 10%, var(--card))" stroke="${col(c.added)}" stroke-width="1.3" stroke-opacity=".6"${c.added ? "" : ' stroke-dasharray="5 4"'}/>`);
        out.push(`<text x="${f1(b.x + 26)}" y="${f1(cy + 5)}" font-size="${S.comp}" font-weight="600" fill="var(--ink)">${esc(c.name)}</text>`);
        marks(b.x + b.w - 22, cy, c);
        out.push(`</g>`);
        y += S.row;
      }
    }
    if (p.letters && p.letters.length) {  // the calls and events between its components, by letter
      y += 10;
      out.push(`<text x="${f1(b.x + 16)}" y="${f1(y + 14)}" font-size="11.5" font-weight="700" letter-spacing="1" fill="var(--faint)">INSIDE IT</text>`);
      y += 24;
      for (const l of p.letters) {
        const ly = y + S.lrow / 2;
        out.push(`<g data-ms="${msOf(l).join(" ")}">`);
        out.push(`<circle cx="${f1(b.x + 27)}" cy="${f1(ly)}" r="9.5" fill="var(--card)" stroke="${col(l.added)}" stroke-width="1.5"/><text x="${f1(b.x + 27)}" y="${f1(ly + 4)}" text-anchor="middle" font-size="11" font-weight="700" fill="${col(l.added)}">${esc(l.mark)}</text>`);
        const room = b.w - 24 - 44 - 34 - 23 * (l.changed || []).length - 16;
        const txt = wrap(`${l.from} → ${l.to}`, room, S.lab)[0] + (tw(`${l.from} → ${l.to}`, S.lab) > room ? "…" : "");
        out.push(`<text x="${f1(b.x + 44)}" y="${f1(ly + 4.5)}" font-size="${S.lab}" fill="var(--soft)">${esc(txt)}</text>`);
        marks(b.x + b.w - 22, ly, l);
        out.push(`</g>`);
        y += S.lrow;
      }
    }
    out.push(`</g>`);
  }
  function drawEdge(ed, b) {
    out.push(`<g id="edge-${esc(ed.name.toLowerCase().replace(/[^a-z0-9]+/g, "-"))}">`);
    out.push(`<path d="${roughRect(b.x, b.y, b.w, b.h, 14, "e" + ed.name)}" fill="var(--bg)" stroke="var(--faint)" stroke-width="1.6" stroke-dasharray="6 5" stroke-linecap="round"/>`);
    const ip = narrow ? E.pad : 16, lh = narrow ? E.lh : 22, fs = b.fs;
    b.tl.forEach((t, i) => out.push(`<text x="${f1(b.x + ip)}" y="${f1(b.y + 12 + lh + i * lh)}" font-size="${fs}" font-weight="650" fill="var(--ink)">${esc(t)}</text>`));
    const y = b.y + 18 + b.tl.length * lh + 4;
    b.dl.forEach((t, i) => out.push(`<text x="${f1(b.x + ip)}" y="${f1(y + 14 + i * S.dlh)}" font-size="${S.desc}" fill="var(--soft)">${esc(t)}</text>`));
    out.push(`</g>`);
  }
  function drawArrow(a, pts, key) {
    if (a.rev) pts = pts.slice().reverse();  // it comes from what the services use, into the service
    const {d, head} = roughArrow(pts, key);
    const ms = [...new Set(a.lines.map((l) => l.m).filter(Boolean))].join(" ");
    out.push(`<g data-ms="${ms}" fill="none" stroke="${col(a.added)}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/><path d="${head}"/></g>`);
  }
  const idx = Object.fromEntries(D.parts.map((p, i) => [p.name, i]));
  const isEdge = new Set(D.edges.map((x) => x.name));
  const pp = D.arrows.filter((a) => a.from in idx && a.to in idx);
  // an arrow between a service and what it uses: p its service end, e the other; rev when it comes into the service
  const pe = D.arrows.filter((a) => (a.from in idx && isEdge.has(a.to)) || (a.to in idx && isEdge.has(a.from)))
    .map((a) => Object.assign(a, a.from in idx ? {p: a.from, e: a.to, rev: false} : {p: a.to, e: a.from, rev: true}));
  const far = (a) => Math.abs(idx[a.to] - idx[a.from]) > 1;  // goes round the side, past other parts
  const lanes = pp.filter(far), nL = lanes.length;
  const src = (ed) => Math.min(...pe.filter((a) => a.e === ed.name).map((a) => idx[a.p]), 99);
  D.edges.sort((a, b) => src(a) - src(b));
  function gapLists(i, w) {
    const mine = pp.filter((a) => Math.min(idx[a.from], idx[a.to]) === i);
    const lists = mine.map((a) => labelList(a, w, mine.length > 1 || far(a)));
    return {mine, lists, lh: lists.reduce((s, l) => s + l.h + 12, 0)};
  }
  function boundaryLabel(x, y, anchor) {
    const w = tw("WHAT WE BUILD", 12, 700) + 18;
    const rx = anchor === "end" ? x - w - 4 : x - 6;
    out.push(`<rect x="${f1(rx)}" y="${f1(y - 13)}" width="${f1(w + 10)}" height="18" fill="var(--card)"/>`);
    out.push(`<text x="${f1(x)}" y="${f1(y)}" text-anchor="${anchor}" font-size="12" font-weight="700" letter-spacing="1.2" fill="var(--faint)">WHAT WE BUILD</text>`);
  }
  let H = 0;

  if (!narrow) {
    const outW = Math.round(Math.min(260, Math.max(220, W * .26)));
    const gapW = D.edges.length ? Math.round(Math.min(280, Math.max(200, W * .27))) : 0;
    const BW = W - 2 * pad - (D.edges.length ? outW + gapW : 0);
    const bx = pad, by = pad;
    const px = bx + 22 + nL * 10, pw = BW - (px - bx) - 22;
    const ax = px + 34;  // the down arrows between parts
    let y = by + 46;
    const boxes = [];
    D.parts.forEach((p, i) => {
      const s = boxSize(p, pw, false);
      boxes.push({...s, x: px, y, w: pw});
      y += s.h;
      if (i < D.parts.length - 1) {
        const g = gapLists(i, px + pw - (ax + 20));
        boxes[i].gap = {...g, y0: y};
        y += Math.max(64, g.lh + 34);
      }
    });
    const bBottom = y + 22;
    out.push(`<path d="${roughRect(bx, by, BW, bBottom - by, 20, "boundary")}" fill="none" stroke="var(--line2)" stroke-width="1.5" stroke-dasharray="7 6" stroke-linecap="round"/>`);
    D.parts.forEach((p, i) => {
      const b = boxes[i];
      if (b.gap) {
        let ly = b.gap.y0 + 18;
        b.gap.mine.forEach((a, k) => {
          const s = idx[a.from], t = idx[a.to], bs = boxes[s], bt = boxes[t];
          if (Math.abs(t - s) === 1) {
            const x = ax + k * 12;
            const pts = t > s ? [[x, bs.y + bs.h + 3], [x, bt.y - 4]] : [[x, bs.y - 3], [x, bt.y + bt.h + 4]];
            drawArrow(a, pts, "pp" + k + a.from + a.to);
          } else {
            const li = lanes.indexOf(a), yS = bs.y + 26 + li * 9, yT = bt.y + 26 + li * 9, lx = bx + 12 + li * 10;
            drawArrow(a, [[px - 2, yS], [lx, yS], [lx, yT], [px - 4, yT]], "pl" + a.from + a.to);
          }
          drawLabels(b.gap.lists[k], ax + 20, ly, a.from + a.to);
          ly += b.gap.lists[k].h + 12;
        });
      }
    });
    D.parts.forEach((p, i) => drawPart(p, boxes[i]));
    boundaryLabel(bx + 22, by + 28, "start");
    H = bBottom;
    let elbows = 0;
    if (D.edges.length) {
      const ex = W - pad - outW;
      out.push(`<text x="${ex + 4}" y="${by + 28}" font-size="12" font-weight="700" letter-spacing="1.2" fill="var(--faint)">WHAT IT USES</text>`);
      let floor = by + 46;
      D.edges.forEach((ed, ei) => {
        const s = boxSize(ed, outW, true);
        const into = pe.filter((a) => a.e === ed.name);
        const src = into.length ? boxes[idx[into[0].p]] : null;
        const top = Math.max(floor, src ? src.y : floor);
        const b = {...s, x: ex, y: top, w: outW};
        let bottom = b.y + b.h;
        into.forEach((a, k) => {
          const sb = boxes[idx[a.p]];
          const ay = Math.min(b.y + 34 + k * 14, b.y + b.h - 12);
          const x1 = sb.x + sb.w + 3;
          const straight = ay > sb.y + 12 && ay < sb.y + sb.h - 12;
          const ex1 = x1 + 8 + (straight ? 0 : elbows++ * 6), my = sb.y + sb.h / 2;
          const pts = straight ? [[x1, ay], [ex - 5, ay]] : [[x1, my], [ex1, my], [ex1, ay], [ex - 5, ay]];
          drawArrow(a, pts, "pe" + a.from + a.to);
          const list = labelList(a, ex - 18 - (x1 + 26), into.length > 1);
          drawLabels(list, x1 + 26, ay + 14, a.from + a.to);
          bottom = Math.max(bottom, ay + 14 + list.h);
        });
        drawEdge(ed, b);
        floor = bottom + 18;
        H = Math.max(H, bottom);
      });
    }
  } else {
    const bx = pad, BW = W - 2 * pad;
    let y = pad;
    const edgeBoxes = {};
    if (D.edges.length) {
      out.push(`<text x="${bx + 4}" y="${y + 14}" font-size="11.5" font-weight="700" letter-spacing="1.2" fill="var(--faint)">WHAT IT USES</text>`);
      y += 24;
      const n = D.edges.length, gw = 10, ew = (BW - (n - 1) * gw) / n;
      const sizes = D.edges.map((ed) => boxSize(ed, ew, true));
      const eh = Math.max(...sizes.map((s) => s.h));
      D.edges.forEach((ed, i) => { edgeBoxes[ed.name] = {...sizes[i], x: bx + i * (ew + gw), y, w: ew, h: eh}; });
      y += eh;
    }
    // arrows from the first part go straight up; the others climb a lane each at the right
    const upA = pe.filter((a) => idx[a.p] === 0), sideA = pe.filter((a) => idx[a.p] > 0);
    const axOf = new Map(upA.map((a) => [a, edgeBoxes[a.e].x + 30 + upA.filter((x) => x.e === a.e).indexOf(a) * 12]));
    const rxOf = new Map(sideA.map((a, k) => [a, bx + BW - 8 - k * 9]));
    const lx0 = (upA.length ? Math.max(...axOf.values()) : bx + 10) + 20;
    const lx1 = sideA.length ? Math.min(...rxOf.values()) - 12 : bx + BW;
    const peLists = pe.map((a) => labelList(a, lx1 - lx0, pe.length > 1));
    const peH = peLists.reduce((s, l) => s + l.h + 12, 0);
    const gapTop = y;
    y += D.edges.length ? Math.max(56, peH + 30) : 0;
    const by = y;
    const px = bx + 10 + nL * 8, pw = BW - (px - bx) - 14 - sideA.length * 9, ax = px + 30;
    y += 40;
    const boxes = [];
    D.parts.forEach((p, i) => {
      const s = boxSize(p, pw, false);
      boxes.push({...s, x: px, y, w: pw});
      y += s.h;
      if (i < D.parts.length - 1) {
        const g = gapLists(i, px + pw - (ax + 20));
        boxes[i].gap = {...g, y0: y};
        y += Math.max(56, g.lh + 30);
      }
    });
    const bBottom = y + 16;
    out.push(`<path d="${roughRect(bx, by, BW, bBottom - by, 18, "boundary")}" fill="none" stroke="var(--line2)" stroke-width="1.5" stroke-dasharray="7 6" stroke-linecap="round"/>`);
    let ly = gapTop + 16;
    pe.forEach((a, k) => {
      const eb = edgeBoxes[a.e], sb = boxes[idx[a.p]];
      if (axOf.has(a)) {
        const x = axOf.get(a);
        drawArrow(a, [[x, sb.y - 3], [x, eb.y + eb.h + 4]], "npe" + k);
      } else {
        const rx = rxOf.get(a), yy = sb.y + 26 + sideA.indexOf(a) * 9;
        const inEdge = rx > eb.x + 12 && rx < eb.x + eb.w - 8;
        const pts = inEdge ? [[sb.x + sb.w + 2, yy], [rx, yy], [rx, eb.y + eb.h + 4]]
          : [[sb.x + sb.w + 2, yy], [rx, yy], [rx, gapTop + 8], [eb.x + eb.w - 24, gapTop + 8], [eb.x + eb.w - 24, eb.y + eb.h + 4]];
        drawArrow(a, pts, "npl" + k);
      }
      drawLabels(peLists[k], lx0, ly, "n" + k);
      ly += peLists[k].h + 12;
    });
    D.parts.forEach((p, i) => {
      const b = boxes[i];
      if (!b.gap) return;
      let gy = b.gap.y0 + 16;
      b.gap.mine.forEach((a, k) => {
        const s = idx[a.from], t = idx[a.to], bs = boxes[s], bt = boxes[t], x = ax + k * 12;
        if (Math.abs(t - s) === 1) {
          drawArrow(a, t > s ? [[x, bs.y + bs.h + 3], [x, bt.y - 4]] : [[x, bs.y - 3], [x, bt.y + bt.h + 4]], "np" + k + a.from);
        } else {
          const li = lanes.indexOf(a), lx = bx + 7 + li * 8, yS = bs.y + 26 + li * 9, yT = bt.y + 26 + li * 9;
          drawArrow(a, [[px - 2, yS], [lx, yS], [lx, yT], [px - 4, yT]], "nl" + k + a.from);
        }
        drawLabels(b.gap.lists[k], ax + 20, gy, "nn" + k);
        gy += b.gap.lists[k].h + 12;
      });
    });
    D.parts.forEach((p, i) => drawPart(p, boxes[i]));
    D.edges.forEach((ed) => drawEdge(ed, edgeBoxes[ed.name]));
    boundaryLabel(bx + BW - 16, by + 25, "end");
    H = bBottom;
  }
  host.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-4} ${-4} ${W + 8} ${Math.ceil(H) + 10}" width="${W + 8}" height="${Math.ceil(H) + 10}">${out.join("")}</svg>`;
  if (focusM) light(focusM);
}
let focusM = 0;
function light(m) {
  focusM = m;
  host.classList.toggle("focus", !!m);
  host.querySelectorAll("[data-ms]").forEach((el) => el.classList.toggle("on", !!m && el.dataset.ms.split(" ").includes(String(m))));
  document.querySelectorAll(".lg").forEach((b) => b.classList.toggle("on", b.dataset.m === String(m)));
}
document.querySelectorAll(".lg").forEach((b) => {
  b.addEventListener("mouseenter", () => light(+b.dataset.m));
  b.addEventListener("mouseleave", () => light(0));
  b.addEventListener("focus", () => light(+b.dataset.m));
  b.addEventListener("blur", () => light(0));
  b.addEventListener("click", () => document.getElementById("m" + b.dataset.m)?.scrollIntoView({behavior: "smooth", block: "start"}));
});
let lastW = 0, t = 0;
const redraw = () => { const w = Math.round(host.clientWidth); if (w !== lastW) { lastW = w; draw(); } };
new ResizeObserver(() => { clearTimeout(t); t = setTimeout(redraw, 60); }).observe(host);
redraw();
if (document.fonts?.ready) document.fonts.ready.then(() => { lastW = 0; redraw(); });
}
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build plan.html from milestones.md")
    ap.add_argument("milestones")
    ap.add_argument("out")
    ap.add_argument("--app-colour", "--app-color", dest="app_colour")
    a = ap.parse_args()
    if a.app_colour and not re.match(r"^#[0-9a-fA-F]{6}$", a.app_colour):
        print(f"ERROR: --app-colour must be #rrggbb, got {a.app_colour}", file=sys.stderr)
        return 2
    try:
        with open(a.milestones, encoding="utf-8") as f:
            text = f.read()
    except OSError as err:
        print(f"ERROR: cannot read {a.milestones}: {err}", file=sys.stderr)
        return 2
    plan = parse(text)
    if not plan["milestones"]:
        print(f"ERROR: {a.milestones} has no `## Milestone N: <name>` section", file=sys.stderr)
        return 1
    page = render(plan, a.app_colour)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    d = diagram_data(plan)
    print(f"Wrote {a.out}: {len(plan['milestones'])} milestones, {len(d['parts'])} services, "
          f"{sum(len(p['comps']) for p in d['parts'])} components, "
          f"{len(d['arrows']) + sum(len(p['letters']) for p in d['parts'])} arrows, {len(d['edges'])} used")
    return 0


if __name__ == "__main__":
    sys.exit(main())
