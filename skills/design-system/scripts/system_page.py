#!/usr/bin/env python3
"""Build the owner's system page from a system.md and the drawings beside it.

    python3 system_page.py <system.md> <out.html> [--app-colour #hex]

Reads system.md in the design-system contract's form and the drawing of each level beside it (level-1.svg, and
level-2-<service>.svg for each Level 2, named as check-system.py names them), and writes one self-contained page
(inline CSS, no network), in the plan page's look: Level 1, its picture, then its flow table (each numbered arrow:
how it crosses, what crosses, what happens when it fails), then its boxes; then each Level 2 the same way, its
lettered arrows and the numbered arrows it carries, then one card per component (its job, the rules it owns, what it
offers, what it keeps, and, for a component serving its service's API, from design-api's api-<service>.md beside
system.md: the API's shared rules and its one error shape with its codes, then one tab per endpoint, its method and
path on the tab, its panel the request (each field's place, the path or the query, beside its name) and the response
with its status, as tables, each with its example laid out as code, then how it fails, each status with its code;
the tabs follow the ARIA tab pattern, the arrow keys, Home and End moving between them, from one small script written
in the page, and scroll sideways on a phone); then what it is built with and what each choice rests on, what is kept
where, how it runs, how it's tested. Light and dark; one column on a phone. Each picture is its hand-drawn SVG as written, shown as an
image (a data: URL in an <img>, where nothing inside it runs or loads) and fitted to the page; in dark mode its light
paper is turned dark. --app-colour colours the app's mark; the services take a fixed, colour-blind-checked order, and
each component its service's colour.
"""
import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.parse

# Service colours: light and dark steps of the plan page's checked order (blue, orange, violet, magenta, olive, green,
# teal, red), validated as categorical sets on white and on #202329.
PALETTE = [("#2a64d4", "#4f82f0"), ("#d0661c", "#dd7430"), ("#7b55d9", "#9272ec"), ("#c23f7c", "#e0609a"),
           ("#8a7a12", "#b09a20"), ("#17785b", "#21ab82"), ("#0f7f8c", "#2aa3b0"), ("#c8402f", "#e0664f")]
TICK = re.compile(r"`([^`]+)`")
REF = re.compile(r"\b(A\d+|Q\d+ (?:picked|answered))\b")
LEVEL1 = "level 1: services and infrastructure"
SECTIONS = {"built with": "built", "data": "data", "how it runs": "runs", "how it's tested": "tested",
            "how it’s tested": "tested"}
KIND_WORD = {"service": "Service we build", "infrastructure": "Infrastructure", "outside": "Outside"}


def drawing_name(level):
    """As check-system.py names them: `level-1.svg`, `level-2-<service, lower case, other runs a hyphen>.svg`."""
    if level is None:
        return "level-1.svg"
    return "level-2-" + (re.sub(r"[^a-z0-9]+", "-", level.lower()).strip("-") or "service") + ".svg"


def tail_paren(s):
    s = s.rstrip()
    if s.endswith(")."):
        s = s[:-1]
    if not s.endswith(")"):
        return s, None
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(s[i], 0)
        if depth == 0:
            return s[:i].rstrip(), s[i + 1:-1]
    return s, None


def parse(text):
    """The system, read leniently: what the page shows. check-system.py holds the form."""
    m = re.search(r"^#\s+System:\s*(.+)$", text, re.M)
    sysm = {"app": m.group(1).strip() if m else "the app", "boxes": [], "arrows": [], "levels": [], "built": [],
            "data": [], "runs": [], "tested": []}
    cur, lv = None, None
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            if head.lower() == LEVEL1:
                cur = "level1"
            elif head.lower().startswith("level 2:"):
                cur, lv = "level2", {"service": head.split(":", 1)[1].strip(), "components": [], "arrows": [],
                                     "carried": []}
                sysm["levels"].append(lv)
            else:
                cur = SECTIONS.get(head.lower())
            continue
        if not cur or not re.match(r"^\s*[-*]\s+", line):
            continue
        s = re.sub(r"^\s*[-*]\s+", "", line).strip()
        arrow = re.match(r"^\((\w+)\)\s*`([^`]+)`\s*(?:->|→)\s*`([^`]+)`\s*(?:,\s*([^:]+?)\s*:\s*(.*?)"
                         r"(?:\.\s+Fails:\s*(.*?))?)?\.?$", s)
        if cur == "level1":
            b = re.match(r"^`([^`]+)`\s*\((\w+)\)\s*:\s*(.*?)\.?$", s)
            if b:
                sysm["boxes"].append({"name": b.group(1), "kind": b.group(2).lower(), "what": b.group(3).strip()})
            elif arrow:
                sysm["arrows"].append({"mark": arrow.group(1), "from": arrow.group(2), "to": arrow.group(3),
                                       "how": (arrow.group(4) or "").strip(), "what": (arrow.group(5) or "").strip(),
                                       "fails": (arrow.group(6) or "").strip()})
        elif cur == "level2":
            if arrow and arrow.group(1).isdigit():
                lv["carried"].append({"mark": arrow.group(1), "from": arrow.group(2), "to": arrow.group(3)})
            elif arrow:
                lv["arrows"].append({"mark": arrow.group(1), "from": arrow.group(2), "to": arrow.group(3),
                                     "how": (arrow.group(4) or "").strip(), "what": (arrow.group(5) or "").strip(),
                                     "fails": (arrow.group(6) or "").strip()})
            else:
                p = re.match(r"^`([^`]+)`\s*:\s*(.*?)(?:\.\s+Owns:\s*(.*?))?(?:\.\s+Interface:\s*(.*?))?\.?$", s)
                if not p:
                    continue
                owns = []
                for rule in (r.strip() for r in (p.group(3) or "").split("; ") if r.strip()):
                    text_, ids = tail_paren(rule)
                    owns.append({"rule": text_, "ids": REF.findall(ids or "")})
                lv["components"].append({"name": p.group(1), "job": p.group(2).strip(), "owns": owns,
                                         "interface": (p.group(4) or "").strip(), "service": lv["service"]})
        elif cur == "built":
            what, _, rest = s.partition(": ")
            choice, rests = tail_paren(rest)
            sysm["built"].append({"what": what.strip(), "choice": choice, "rests": rests or ""})
        elif cur == "data":
            d = re.match(r"^`([^`]+)`\s*:\s*(.*?),\s*kept in\s*`?([^`,]+?)`?,\s*for\s*(.*?)\.?$", s)
            if d:
                sysm["data"].append({"what": d.group(1), "fields": d.group(2).strip(), "part": d.group(3).strip(),
                                     "ids": REF.findall(d.group(4))})
        elif cur == "runs":
            what, _, rest = s.partition(": ")
            how, rests = tail_paren(rest)
            sysm["runs"].append({"what": what.strip(), "how": how, "rests": rests or ""})
        elif cur == "tested":
            t = re.match(r"^unit, behavior and e2e tests:\s*(.*);\s*behavior tests run each scenario's Given/When/Then "
                         r"word for word\s*\(([^()]*)\);\s*e2e tests run the app as people use it\s*\(([^()]*)\)\.?$", s)
            sysm["tested"].append({"how": t.group(1), "gherkin": t.group(2), "tool": t.group(3)} if t
                                  else {"how": s, "gherkin": "", "tool": ""})
    sysm["components"] = [c for lv in sysm["levels"] for c in lv["components"]]
    return sysm


def api_name(service):
    """As design-api's check-api.py names them: `api-<service, lower case, other runs a hyphen>.md`."""
    return "api-" + (re.sub(r"[^a-z0-9]+", "-", service.lower()).strip("-") or "service") + ".md"


def parse_api(text):
    """A service's API, from design-api, read leniently: its rules, its one error shape and codes, and each component's
    endpoint blocks. design-api's check-api.py holds the form."""
    api = {"rules": [], "shape": None, "codes": [], "components": {}}
    cur, comp, ep, part = None, None, None, None
    for line in text.splitlines():
        if line.startswith("## "):
            cur, comp, ep, part = line[3:].strip().lower(), None, None, None
            continue
        if not re.match(r"^\s*[-*]\s+", line):
            continue
        depth, s = len(line) - len(line.lstrip()), re.sub(r"^\s*[-*]\s+", "", line).strip()
        if cur == "rules" and depth == 0:
            what, _, rest = s.partition(": ")
            rule, rests = tail_paren(rest)
            api["rules"].append({"what": what.strip(), "rule": rule, "rests": rests or ""})
        elif cur == "errors":
            shape = re.match(r"^Shape\s*:\s*`([^`]*)`", s)
            code = re.match(r"^`([^`]+)`\s*\(([^()]*)\)\s*:\s*(.*?)\.?$", s)
            if depth == 0 and shape:
                api["shape"] = shape.group(1)
            elif depth == 0 and code:
                api["codes"].append({"code": code.group(1), "status": code.group(2).strip(), "when": code.group(3)})
        elif cur == "endpoints":
            head = re.match(r"^`([^`]+)`\s*:\s*(.*?)\.?$", s)
            if depth < 2 and head:
                comp, ep, part = api["components"].setdefault(head.group(1), []), None, None
            elif depth < 4 and head and comp is not None:
                purpose, ids = tail_paren(head.group(2))
                ep = {"name": head.group(1), "for": purpose.rstrip("."), "ids": REF.findall(ids or ""), "status": "",
                      "request": [], "response": [], "fails": [], "examples": {}}
                comp.append(ep)
                part = None
            elif ep and depth < 6:
                x = re.match(r"^Example (request|response)\s*:\s*`([^`]*)`", s)
                p = re.match(r"^(Request|Response|Fails)\s*(?:\(([^()]*)\))?\s*:", s)
                if x:
                    ep["examples"][x.group(1)], part = x.group(2), None
                elif p:
                    part = p.group(1).lower()
                    if part == "response":
                        ep["status"] = (p.group(2) or "").strip()
            elif ep and part in ("request", "response"):
                f = re.match(r"^`([^`]+)`\s*\(([^,()]*),\s*(required|optional)\)\s*:\s*(.*?)\.?$", s)
                if f:
                    ep[part].append({"name": f.group(1), "type": f.group(2).strip(),
                                     "required": f.group(3) == "required", "what": f.group(4)})
            elif ep and part == "fails":
                status, _, sees = s.rstrip(".").partition(": ")
                code = re.match(r"^(\S+)\s+`([^`]+)`$", status.strip())
                ep["fails"].append({"status": code.group(1) if code else status.strip(),
                                    "code": code.group(2) if code else "", "sees": sees.strip()})
    return api


def safe_svg(svg, alt):
    """The drawing as written, put in the page as an image (a data: URL in an <img>), where no script, handler or
    link inside it can run or load; sized by its viewBox so the page can fit it."""
    m = re.search(r"<svg\b[^>]*>", svg)
    if not m:
        return "", (0, 0)
    tag = m.group(0)
    vb = re.search(r"""viewBox\s*=\s*["']\s*([-\d.]+)[\s,]+([-\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)""", tag)
    w = re.search(r"""\swidth\s*=\s*["']?([\d.]+)""", tag)
    h = re.search(r"""\sheight\s*=\s*["']?([\d.]+)""", tag)
    if vb:
        size = (float(vb.group(3)), float(vb.group(4)))
    else:
        size = (float(w.group(1)) if w else 800, float(h.group(1)) if h else 400)
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    img = (f'<img class="drawing" src="data:image/svg+xml;base64,{data}" width="{size[0]:g}" height="{size[1]:g}" '
           f'alt="{e(alt)}">')
    return img, size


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
    """A sentence's first letter in upper case, unless its first word is a name as written (feeds.json, watch(item),
    itemsRead, /api)."""
    if not s or re.search(r"[./(_`]|[a-z][A-Z]", s.split(" ", 1)[0]):
        return s
    return s[:1].upper() + s[1:]


def rests_chips(rests):
    """What a line rests on, as chips: requirement ids, the owner's picks, their words, or a default and its reason."""
    if not rests:
        return '<span class="rest none">rests on nothing</span>'
    if rests.startswith("default:"):
        return f'<span class="rest dflt">default</span><span class="why">{inline(cap(rests[8:].strip()))}</span>'
    out, said = [], []
    for m in re.finditer(r'said: "((?:[^"\\]|\\.)*)"|(A\d+)|(Q\d+) (picked|answered)', rests):
        if m.group(1) is not None:
            said.append(m.group(1))
        elif m.group(2):
            out.append(f'<span class="rest id">{e(m.group(2))}</span>')
        else:
            out.append(f'<span class="rest pick" title="the decision page, {e(m.group(3))}">{e(m.group(3))} '
                       f'{e(m.group(4))}</span>')
    out += [f'<span class="rest said">you said</span><span class="why">“{e(w)}”</span>' for w in said]
    return "".join(out)


def with_tail(text, chips):
    """The text with its chips kept beside its last word, so a chip never wraps onto a line of its own."""
    head, _, last = text.rpartition(" ")
    if not head or last.count("`") % 2:
        return f'{inline(text)}<span class="ids">{chips}</span>'
    return f'{inline(head)} <span class="tail">{inline(last)}<span class="ids">{chips}</span></span>'


def ids_chips(ids):
    return "".join(f'<span class="rest id">{e(i)}</span>' for i in ids)


METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
JSON_TOKEN = re.compile(r'("(?:[^"\\]|\\.)*")(\s*:)?|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|\b(true|false|null)\b|([{}\[\],])')


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


def json_html(text):
    """An example, laid out two spaces a level, its keys, strings, numbers and words each in their own colour; shown
    as written when it isn't JSON."""
    try:
        pretty = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except ValueError:
        return e(text)
    out, last = [], 0
    for m in JSON_TOKEN.finditer(pretty):
        out.append(e(pretty[last:m.start()]))
        if m.group(1):
            cls = "jk" if m.group(2) else "js"
            out.append(f'<span class="{cls}">{e(m.group(1))}</span>' + (e(m.group(2)) if m.group(2) else ""))
        elif m.group(3):
            out.append(f'<span class="jn">{e(m.group(3))}</span>')
        elif m.group(4):
            out.append(f'<span class="jl">{e(m.group(4))}</span>')
        else:
            out.append(f'<span class="jp">{e(m.group(5))}</span>')
        last = m.end()
    out.append(e(pretty[last:]))
    return "".join(out)


def route(name):
    """(method, path, [query names]) of an HTTP route; None for a command or a function."""
    m = re.match(r"^([A-Z]+)\s+(/\S*)$", name)
    if not m or m.group(1) not in METHODS:
        return None
    path, _, query = m.group(2).partition("?")
    return m.group(1), path, [q.split("=", 1)[0] for q in query.split("&") if q.split("=", 1)[0]]


def tab_label(name):
    """An endpoint as its tab shows it: an HTTP route's method as a badge, then its path, less its query (its query's
    fields are in the request's table); else its name."""
    r = route(name)
    if r:
        return (f'<span class="verb {r[0].lower()}">{e(r[0])}</span>'
                f'<span class="path">{e(r[1])}</span>')
    return f'<span class="path">{e(name)}</span>'


def fields_table(fields, caption, empty="Nothing.", where=None):
    """A request's or response's fields as a table: each field's name (a nested one under its parent), where it goes
    (the path or the query; the body says nothing), its type, whether it is required, and what it is."""
    if not fields:
        return f'<p class="none">{e(empty)}</p>'
    rows = []
    for f in fields:
        parent, dot, last = f["name"].rpartition(".")
        # a nested name may break after each dot, never inside a word
        name = (f'<span class="par">{e(parent + dot).replace(".", ".<wbr>")}</span>' if dot else "") + e(last)
        loc = where(f["name"]) if where else ""
        if loc:
            name += f' <span class="loc">in the {e(loc)}</span>'
        req = '<span class="req">required</span>' if f["required"] else '<span class="opt">optional</span>'
        rows.append(f'<tr role="row"><td role="cell" class="fn"><code>{name}</code></td>'
                    f'<td role="cell" class="ft">{e(f["type"])}</td><td role="cell" class="fr">{req}</td>'
                    f'<td role="cell" class="fw">{inline(cap(f["what"]))}</td></tr>')
    return (f'<table class="fields" role="table" aria-label="{e(caption)}"><thead><tr role="row">'
            f'<th role="columnheader" scope="col">Field</th><th role="columnheader" scope="col">Type</th>'
            f'<th role="columnheader" scope="col">Required</th><th role="columnheader" scope="col">What it is</th>'
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table>')


def example(text, label):
    """An example, laid out; nothing when it is empty (`{}`), as there is nothing to see."""
    if text is None or re.fullmatch(r"\s*\{\s*\}\s*", text):
        return ""
    return f'<p class="exl">{e(label)}</p><pre class="code" tabindex="0"><code>{json_html(text)}</code></pre>'


def request_example(text, r):
    """An HTTP route's example request as it is sent: the method and the path with its `{param}`s filled in and its
    query, then the body (the fields that go in neither), if any. Anything else is laid out as its JSON."""
    if not r:
        return example(text, "Example request")
    try:
        data = {} if text is None else json.loads(text)
    except ValueError:
        return example(text, "Example request")
    if not isinstance(data, dict):
        return example(text, "Example request")
    method, path, query = r
    body = dict(data)
    for p in re.findall(r"\{([^{}/]+)\}", path):
        if p in body:
            path = path.replace("{" + p + "}", urllib.parse.quote(str(body.pop(p)), safe=""))
    q = []
    for name in query:
        if name in body:
            v = body.pop(name)
            v = "true" if v is True else "false" if v is False else str(v)
            q.append(f"{urllib.parse.quote(name)}={urllib.parse.quote(v, safe='')}")
    line = f'<span class="verb {method.lower()}">{e(method)}</span> {e(path + ("?" + "&".join(q) if q else ""))}'
    out = f'<p class="exl">Example request</p><pre class="code" tabindex="0"><code>{line}'
    if body:
        out += "\n\n" + json_html(json.dumps(body, indent=2, ensure_ascii=False))
    return out + "</code></pre>"


def api_html(api, key):
    """An API's shared rules, then its one error shape and its codes: how every endpoint below is shaped."""
    if not api or not (api["rules"] or api["shape"] or api["codes"]):
        return ""
    rules = "".join(f'<li><b>{inline(cap(r["what"]))}</b><div><p class="rr">{inline(cap(r["rule"]))}</p>'
                    f'<p class="rests">{rests_chips(r["rests"])}</p></div></li>' for r in api["rules"])
    codes = "".join(f'<li><span class="st">{e(c["status"])}</span><code class="ec">{e(c["code"])}</code>'
                    f'<span class="sees">{inline(cap(c["when"]))}</span></li>' for c in api["codes"])
    return (f'<section class="api" aria-labelledby="api-{key}"><h4 id="api-{key}">How its API works</h4>'
            + (f'<ul class="rules">{rules}</ul>' if rules else "")
            + (f'<h4>When something fails</h4><p class="none">Every failure answers its status with one shape:</p>'
               f'<pre class="code" tabindex="0"><code>{json_html(api["shape"])}</code></pre>' if api["shape"] else "")
            + (f'<ul class="fails codes">{codes}</ul>' if codes else "") + "</section>")


def endpoints_html(comp, key):
    """A component's endpoints as tabs, one per endpoint, each panel its request and response as tables, each with
    its example, then how it fails. Keyboard: the arrow keys, Home and End move between tabs."""
    eps = comp.get("endpoints") or []
    if not eps:
        return ""
    tabs, panels = [], []
    for i, ep in enumerate(eps):
        tid, pid, on = f"tab-{key}-{i}", f"panel-{key}-{i}", i == 0
        tabs.append(f'<button type="button" role="tab" id="{tid}" aria-controls="{pid}" '
                    f'aria-selected="{"true" if on else "false"}" tabindex="{0 if on else -1}">'
                    f'{tab_label(ep["name"])}</button>')
        fails = "".join(f'<li><span class="st">{e(f["status"])}</span>'
                        + (f'<code class="ec">{e(f["code"])}</code>' if f.get("code") else "")
                        + f'<span class="sees">{inline(cap(f["sees"]))}</span></li>' for f in ep["fails"])
        r = route(ep["name"])

        def where(name, r=r):
            top = name.split(".")[0].split("[]")[0]
            if r and top in re.findall(r"\{([^{}/]+)\}", r[1]):
                return "path"
            return "query" if r and top in r[2] else ""
        status = ep.get("status", "")
        panels.append(
            f'<div role="tabpanel" id="{pid}" aria-labelledby="{tid}" tabindex="0" class="panel"'
            + ("" if on else " hidden") + ">"
            + f'<p class="for">{with_tail(cap(ep["for"]), ids_chips(ep["ids"]))}</p>'
            + f'<h5>Request</h5>{fields_table(ep["request"], ep["name"] + ": request", "Nothing is sent.", where)}'
            + request_example(ep["examples"].get("request"), r)
            + "<h5>Response" + (f' <span class="ok">{e(status)}</span>' if status else "") + "</h5>"
            + fields_table(ep["response"], ep["name"] + ": response", "Nothing comes back.")
            + example(ep["examples"].get("response"), "Example response")
            + "<h5>If it fails</h5>"
            + (f'<ul class="fails">{fails}</ul>' if fails else '<p class="none">None of its own.</p>')
            + "</div>")
    return (f'<section class="eps" aria-labelledby="eps-{key}"><h4 id="eps-{key}">Endpoints</h4>'
            f'<div class="tabs" role="tablist" aria-labelledby="eps-{key}">{"".join(tabs)}</div>'
            f'<p class="tabhint">Slide the tabs sideways for the rest.</p>{"".join(panels)}</section>')


def render(sysm, drawings, app_colour):
    app = sysm["app"]
    services = [b["name"] for b in sysm["boxes"] if b["kind"] == "service"]
    for lv in sysm["levels"]:
        if lv["service"] not in services:
            services.append(lv["service"])
    colour = {s: i for i, s in enumerate(services)}
    for c in sysm["components"]:
        colour.setdefault(c["name"], colour.get(c["service"], 0))
    kind = {b["name"]: b["kind"] for b in sysm["boxes"]}
    css_vars = ";".join(f"--p{i}:light-dark({PALETTE[i % len(PALETTE)][0]},{PALETTE[i % len(PALETTE)][1]})"
                        for i in range(max(1, len(services))))
    app_mark = f"light-dark({app_colour},{app_colour})" if app_colour else "var(--blue)"

    def chip(name):
        if name in colour:
            return f'<span class="pt" style="--c:var(--p{colour[name]})">{e(name)}</span>'
        cls = "infra" if kind.get(name) == "infrastructure" else "out"
        return f'<span class="pt {cls}">{e(name)}</span>'

    def mark(m):
        return f'<span class="mk{" num" if m.isdigit() else ""}" aria-label="arrow {e(m)}">{e(m)}</span>'

    def flow(a, how=None, what=None, fails=None, note=""):
        how, what, fails = how if how is not None else a.get("how", ""), what or a.get("what", ""), \
            fails or a.get("fails", "")
        return (f'<li>{mark(a["mark"])}<div class="fl"><p class="ends">{chip(a["from"])}<span class="pair"><span '
                f'class="to" aria-label="to">→</span>{chip(a["to"])}</span>'
                + (f'<span class="via">{inline(how)}</span>' if how else "")
                + f'</p>{note}<p class="what">{inline(cap(what))}</p>'
                + (f'<p class="err"><span class="lab">If it fails</span>{inline(cap(fails))}</p>' if fails else "")
                + "</div></li>")

    def picture(name, title):
        img, size = drawings.get(name, ("", (0, 0)))
        if not img:
            return '<p class="sub">No drawing yet.</p>'
        return (f'<div class="card pic"><div class="sheet" style="--w:{size[0]:g}"><div class="scroll">{img}</div>'
                f'</div><p class="hint">Slide the picture sideways to see all of it.</p></div>')

    def section(sid, title, sub, body, cls="card"):
        if not body:
            return ""
        return f'<h2 id="{sid}">{title}</h2>' + (f'<p class="sub">{sub}</p>' if sub else "") + \
            f'<div class="{cls}">{body}</div>'

    level1 = sysm["arrows"]
    by_n = {a["mark"]: a for a in level1}
    out = []
    # Level 1
    boxes = "".join(
        f'<li>{chip(b["name"])}<span class="kind">{e(KIND_WORD.get(b["kind"], b["kind"]))}</span>'
        f'<p class="bw">{inline(cap(b["what"]))}</p></li>' for b in sysm["boxes"])
    out.append(f'<h2 id="level-1">Level 1: services and infrastructure</h2><p class="sub">What runs where, and what '
               f'crosses between them: each numbered arrow, how it crosses, and what happens when it fails.</p>'
               + picture(drawing_name(None), "Level 1")
               + (f'<div class="card"><ol class="flows">{"".join(flow(a) for a in level1)}</ol></div>' if level1
                  else "")
               + (f'<div class="card"><ul class="boxes">{boxes}</ul></div>' if boxes else ""))
    # each Level 2
    kept = {}
    for d in sysm["data"]:
        kept.setdefault(d["part"], []).append(d["what"])
    for n, lv in enumerate(sysm["levels"], 2):
        rows = [flow(a) for a in lv["arrows"]]
        for c in lv["carried"]:
            one = by_n.get(c["mark"], {})
            rows.append(flow(c, one.get("how", ""), one.get("what", ""), one.get("fails", ""),
                             f'<p class="carried">Level 1’s arrow {e(c["mark"])}, inside {e(lv["service"])}</p>'))
        cards = []
        for comp in lv["components"]:
            owns = "".join(f'<li>{with_tail(cap(o["rule"]), ids_chips(o["ids"]))}</li>' for o in comp["owns"])
            keeps = ""
            if comp["name"] in kept:
                keeps = ('<h4>Keeps</h4><p class="keeps">' + ", ".join(f'<span class="nm">{e(k)}</span>'
                                                                       for k in kept[comp["name"]]) + "</p>")
            cards.append(f'''
<article class="card part" style="--c:var(--p{colour.get(comp["name"], 0)})">
  <h3>{e(comp["name"])}</h3>
  <p class="job">{inline(cap(comp["job"]))}</p>
  {f'<h4>Owns</h4><ul class="owns">{owns}</ul>' if owns else ""}
  <div class="foot2"><div>{f'<h4>Offers</h4><p class="offers">{inline(comp["interface"])}</p>' if comp["interface"] else ""}</div>
  <div>{keeps}</div></div>
  {api_html(lv.get("api"), slug(lv["service"]) + "-" + slug(comp["name"])) if comp.get("endpoints") else ""}
  {endpoints_html(comp, slug(lv["service"]) + "-" + slug(comp["name"]))}
</article>''')
        sid = "level-2-" + drawing_name(lv["service"])[8:-4]
        out.append(f'<h2 id="{e(sid)}"><span class="lvl" style="--c:var(--p{colour.get(lv["service"], 0)})"></span>'
                   f'Level 2: {e(lv["service"])}</h2><p class="sub">Its components, and the calls and events between '
                   f'them; a numbered arrow is the Level 1 arrow it carries.</p>'
                   + picture(drawing_name(lv["service"]), f"Level 2: {lv['service']}")
                   + (f'<div class="card"><ol class="flows">{"".join(rows)}</ol></div>' if rows else "")
                   + f'<div class="parts">{"".join(cards)}</div>')

    built = "".join(
        f'<div class="row"><dt>{inline(cap(b["what"]))}</dt><dd><span class="choice">{inline(cap(b["choice"]))}</span>'
        f'<span class="rests">{rests_chips(b["rests"])}</span></dd></div>' for b in sysm["built"])
    data = "".join(
        f'<li><p class="dh"><b>{e(d["what"])}</b><span class="in">kept in {chip(d["part"])}</span></p>'
        f'<p class="fields">{inline(cap(d["fields"]))}</p><p class="ids">{ids_chips(d["ids"])}</p></li>'
        for d in sysm["data"])
    runs = "".join(
        f'<div class="row"><dt>{inline(cap(r["what"]))}</dt><dd><span class="choice">{inline(cap(r["how"]))}</span>'
        f'<span class="rests">{rests_chips(r["rests"])}</span></dd></div>' for r in sysm["runs"])
    tested = "".join(
        f'<div class="layers"><span class="layer">Unit</span><span class="layer">Behavior</span>'
        f'<span class="layer">E2E</span></div><p class="how">{inline(cap(t["how"]))}</p>'
        + (f'<p class="tool"><span class="lab">Behavior tests run each scenario\'s Given/When/Then word for word, '
           f'with</span><span class="nm">{e(t["gherkin"])}</span></p>' if t["gherkin"] else "")
        + (f'<p class="tool"><span class="lab">E2E tests run the app as people use it, with</span>'
           f'<span class="nm">{e(t["tool"])}</span></p>' if t["tool"] else "") for t in sysm["tested"])

    picks = sorted({r.split()[0] for b in sysm["built"] + sysm["runs"] for r in REF.findall(b["rests"]) if " " in r},
                   key=lambda q: int(q[1:]))
    meta = [f'{len(services)} service{"s" if len(services) != 1 else ""}',
            f'{len(sysm["components"])} component{"s" if len(sysm["components"]) != 1 else ""}',
            f'{len(level1)} arrow{"s" if len(level1) != 1 else ""} at Level 1']
    if picks:
        meta.append(f'rests on {len(picks)} of your pick{"s" if len(picks) != 1 else ""}: {", ".join(picks)}')
    nav = "".join(f'<a href="#level-2-{e(drawing_name(lv["service"])[8:-4])}">Level 2: {e(lv["service"])}</a>'
                  for lv in sysm["levels"])

    return (TEMPLATE
            .replace("/*VARS*/", css_vars + f";--app:{app_mark}")
            .replace("{{TITLE}}", e(f"How {app} is built"))
            .replace("{{APP}}", e(app))
            .replace("{{META}}", e(" · ".join(meta)))
            .replace("{{NAV}}", f'<a href="#level-1">Level 1</a>{nav}<a href="#built-with">Built with</a>')
            .replace("{{LEVELS}}", "".join(out))
            .replace("{{BUILT}}", section("built-with", "Built with", "What it's made of, and what each choice rests "
                                          "on: a requirement, your pick on the decision page, your words, or a default "
                                          "and why.", f"<dl>{built}</dl>", "card rows"))
            .replace("{{DATA}}", section("data", "What is kept, and where", "", f'<ul class="data">{data}</ul>'))
            .replace("{{RUNS}}", section("runs", "How it runs", "", f"<dl>{runs}</dl>", "card rows"))
            .replace("{{TESTED}}", section("tested", "How it's tested", "", tested))
            .replace("{{SCRIPT}}", TABS_SCRIPT if  # the page's only script, there only when it has tabs
 any(c.get("endpoints") for c in sysm["components"]) else ""))


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
/* VOICE an owner's read of how the app is built: calm, nothing to fill in, every line open to a note
   IDEA levels, top down: services and infrastructure first, then the components inside each service; each picture
        followed by its flow table, so every numbered or lettered arrow is read in words right under where it is drawn
   COLOUR the plan page's stone ground, white cards and deep ink; one colour per service, kept by its components
   TYPE Inter or the system face: 600 for names, 400 for sentences
   LAYOUT one centred column; each picture full width of it; one column on a phone */
:root{color-scheme:light dark;--get:light-dark(#1f56c7,#7aa2ff);--post:light-dark(#17785b,#4fc79c);--put:light-dark(#8a4b00,#f0b25a);--del:light-dark(#b3261e,#ff8a80);--str:light-dark(#17785b,#7fd1ae);--num:light-dark(#1f56c7,#8fb0ff);--lit:light-dark(#7b55d9,#b49cf5);--bg:light-dark(#f2f1ee,#16181c);--card:light-dark(#ffffff,#202329);--ink:light-dark(#1d2025,#eceef2);--soft:light-dark(#4b5058,#b9bec7);--faint:light-dark(#6f747c,#8d939c);--line:light-dark(#e2e0db,#30343b);--line2:light-dark(#c9c6bf,#454a53);--blue:light-dark(#1f56c7,#7aa2ff);--chip:light-dark(#f4f3f0,#262a31);--on:light-dark(#ffffff,#14161a);--pick:light-dark(#8a4b00,#f0b25a);--pickbg:light-dark(#fff3df,#3a2c17);/*VARS*/}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--ink);font:17px/1.6 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip;padding-bottom:72px;-webkit-font-smoothing:antialiased}
.col{max-width:900px;margin:0 auto;padding:0 max(16px,4vw)}
header.col{padding-top:52px;padding-bottom:4px}
.eyebrow{display:flex;align-items:center;gap:9px;margin:0 0 14px;font-size:14px;font-weight:600;color:var(--soft);letter-spacing:.01em}
.eyebrow i{width:12px;height:12px;border-radius:4px;background:var(--app);display:inline-block}
h1{font-weight:600;font-size:clamp(32px,4.6vw,44px);line-height:1.08;letter-spacing:-.025em;margin:0 0 12px;text-wrap:balance}
.lede{margin:0 0 6px;color:var(--soft);font-size:18px}
.meta{margin:0;color:var(--faint);font-size:15px}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0 0}
nav a{font-size:13.5px;font-weight:600;color:var(--soft);text-decoration:none;border:1px solid var(--line2);border-radius:999px;padding:5px 12px;background:var(--card)}
nav a:hover{color:var(--ink);border-color:var(--faint)}
h2{font-weight:600;font-size:21px;letter-spacing:-.01em;margin:56px 0 4px;display:flex;align-items:center;gap:10px;scroll-margin-top:16px}
.lvl{width:12px;height:12px;border-radius:4px;background:var(--c);flex:none}
.sub{margin:0 0 16px;color:var(--soft);font-size:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin:0 0 14px}
.nm{font-weight:600;color:var(--ink)}
/* the pictures: each hand-drawn level on its paper; in dark mode the paper turns dark and the inks stay */
.pic{padding:10px;margin-inline:calc(-1 * clamp(0px, (100vw - 900px) / 2, 120px))}
.sheet{border-radius:10px;overflow:hidden}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.drawing{display:block;width:100%;height:auto;min-width:min(calc(var(--w) * 1px), 680px);max-width:calc(var(--w) * 1.2px);margin:0 auto}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .drawing{filter:invert(.92) hue-rotate(180deg) saturate(1.3)}}
:root[data-theme=dark] .drawing{filter:invert(.92) hue-rotate(180deg) saturate(1.3)}
.hint{display:none;margin:8px 4px 0;font-size:13px;color:var(--faint)}
/* flow tables: one row per arrow, its mark as drawn */
.flows{list-style:none;margin:0;padding:0}
.flows li{display:grid;grid-template-columns:34px 1fr;gap:14px;padding:16px 0;border-top:1px solid var(--line)}
.flows li:first-child{border-top:0;padding-top:2px}
.flows li:last-child{padding-bottom:2px}
.mk{width:26px;height:26px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font:700 13px/1 Inter,system-ui,sans-serif;border:1.5px solid var(--ink);color:var(--ink);background:var(--card);margin-top:1px}
.mk.num{background:var(--ink);color:var(--card)}
.ends{margin:0 0 6px;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.to{color:var(--faint);font-weight:600}
.pair{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.via{font-size:13.5px;font-weight:600;color:var(--soft);background:var(--chip);border:1px solid var(--line);border-radius:6px;padding:3px 8px}
.carried{margin:0 0 4px;font-size:13px;color:var(--faint);font-weight:600;letter-spacing:.01em}
.pt{font:600 13.5px/1 Inter,system-ui,sans-serif;border-radius:7px;padding:5px 9px;background:color-mix(in srgb,var(--c) 12%,var(--card));color:var(--ink);border:1.5px solid var(--c);white-space:nowrap}
.pt.out{border:1.5px dashed var(--faint);background:transparent;color:var(--soft)}
.pt.infra{border:1.5px solid var(--faint);background:var(--chip);color:var(--ink)}
.what{margin:0;font-size:16px;line-height:1.5}
.err{margin:6px 0 0;font-size:15px;line-height:1.5;color:var(--soft)}
.lab{display:inline-block;margin-right:8px;font-size:11.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
/* the boxes at Level 1 */
.boxes{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:16px 28px}
.boxes li{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.kind{font-size:11.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.bw{flex-basis:100%;margin:0;font-size:15px;line-height:1.5;color:var(--soft)}
/* rows: built with, how it runs */
.rows{padding:6px 24px}
.rows dl{margin:0}
.row{display:grid;grid-template-columns:200px 1fr;gap:16px;padding:14px 0;border-top:1px solid var(--line)}
.row:first-child{border-top:0}
.row dt{font-weight:600;font-size:16px;line-height:1.45}
.row dd{margin:0;display:flex;flex-direction:column;gap:6px}
.choice{font-size:16.5px;line-height:1.5}
.rests{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px}
.rest{font:600 12px/1.25 Inter,system-ui,sans-serif;letter-spacing:.02em;border-radius:999px;padding:3px 9px;display:inline-block;max-width:100%;overflow-wrap:anywhere}
.rest.id{background:var(--chip);color:var(--soft);border:1px solid var(--line)}
.rest.pick{background:var(--pickbg);color:var(--pick);border:1px solid color-mix(in srgb,var(--pick) 35%,transparent)}
.rest.said{background:transparent;color:var(--pick);border:1px solid color-mix(in srgb,var(--pick) 35%,transparent)}
.rest.dflt{background:transparent;color:var(--faint);border:1px dashed var(--line2)}
.rest.none{color:#c8402f;border:1px solid #c8402f}
.why{font-size:14.5px;color:var(--soft);line-height:1.45;flex-basis:100%}
/* components */
.parts{display:block}
.part{margin:0 0 14px;border-top:4px solid var(--c)}
.part .foot2{display:grid;grid-template-columns:1fr 1fr;gap:0 28px}
h3{font-size:20px;font-weight:600;letter-spacing:-.015em;line-height:1.2;margin:0 0 6px}
.job{font-size:16.5px;line-height:1.5;margin:0 0 4px;color:var(--soft)}
h4{font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:16px 0 6px}
.owns{list-style:none;margin:0;padding:0;columns:2 320px;column-gap:32px}
.owns li{position:relative;padding:4px 0 4px 16px;font-size:15.5px;line-height:1.5;break-inside:avoid}
.owns li::before{content:"";position:absolute;left:1px;top:13px;width:6px;height:6px;border-radius:2px;background:var(--c);opacity:.75}
.owns .ids{display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px;vertical-align:1px}
.owns .rest{font-size:11px;padding:3px 7px}
.tail{white-space:nowrap}
.offers,.keeps{margin:0;font-size:15px;line-height:1.55;color:var(--soft)}
/* data */
.data{list-style:none;margin:0;padding:0}
.data li{padding:14px 0;border-top:1px solid var(--line)}
.data li:first-child{border-top:0;padding-top:2px}
.data li:last-child{padding-bottom:2px}
.dh{margin:0 0 4px;display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font-size:16.5px}
.in{font-size:14px;color:var(--faint);display:inline-flex;align-items:center;gap:6px}
.fields{margin:0;font-size:15.5px;line-height:1.5;color:var(--soft)}
.data .ids{margin:8px 0 0;display:flex;flex-wrap:wrap;gap:4px}
/* tested */
.layers{display:flex;gap:6px;margin:0 0 12px}
.layer{font:700 12px/1 Inter,system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:6px 10px;border-radius:6px;background:var(--chip);border:1px solid var(--line);color:var(--soft)}
.how{margin:0 0 10px;font-size:16.5px;line-height:1.55}
.tool{margin:0;font-size:15px;color:var(--soft);display:flex;flex-wrap:wrap;align-items:baseline;gap:4px}
.tool+.tool{margin-top:6px}
.foot{margin:36px 0 0;font-size:14px;color:var(--faint)}
/* endpoints: one tab per endpoint, its method a small badge; the panel its request and response, each a table and
   its example, then how it fails */
.eps{margin:22px 0 0;padding:18px 0 0;border-top:1px solid var(--line)}
.eps h4{margin-top:0}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 4px;padding:2px}
.tabs [role=tab]{display:inline-flex;align-items:center;gap:7px;flex:none;font:600 13.5px/1.2 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft);background:var(--chip);border:1.5px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer;white-space:nowrap}
.tabs [role=tab]:hover{color:var(--ink);border-color:var(--line2)}
.tabs [role=tab][aria-selected=true]{color:var(--ink);background:color-mix(in srgb,var(--c) 16%,var(--card));border-color:var(--c);box-shadow:inset 0 0 0 1px var(--c)}
.offers .nm{white-space:nowrap}
.part .foot2:has(> div:empty){grid-template-columns:1fr}
.tabs [role=tab]:focus-visible,.panel:focus-visible,.code:focus-visible{outline:2.5px solid var(--blue);outline-offset:2px}
.verb{font:700 10.5px/1 Inter,system-ui,sans-serif;letter-spacing:.06em;border-radius:4px;padding:3px 5px;color:var(--m);background:color-mix(in srgb,var(--m) 13%,var(--card));border:1px solid color-mix(in srgb,var(--m) 40%,transparent)}
.verb.get{--m:var(--get)}.verb.post{--m:var(--post)}.verb.put,.verb.patch{--m:var(--put)}.verb.delete{--m:var(--del)}.verb.head,.verb.options{--m:var(--faint)}
.tabhint{display:none}
.panel{padding:14px 2px 2px;border-radius:8px}
.panel[hidden]{display:none}
.for{margin:0 0 4px;font-size:16px;line-height:1.5}
.for .ids{display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px;vertical-align:1px}
.for .rest{font-size:11px;padding:3px 7px}
h5{font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);margin:18px 0 6px}
.fields{width:100%;border-collapse:collapse;font-size:15px;line-height:1.45;table-layout:fixed}
.fields th:nth-child(1){width:33%}.fields th:nth-child(2){width:14%}.fields th:nth-child(3){width:13%}
.fields th{text-align:left;font-size:11.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);padding:0 12px 6px 0;border-bottom:1px solid var(--line2)}
.fields td{padding:8px 12px 8px 0;border-bottom:1px solid var(--line);vertical-align:top}
.fields tr:last-child td{border-bottom:0}
.fn code{font:600 14px/1.4 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--ink);overflow-wrap:break-word}
.fn .par{color:var(--faint);font-weight:500}
.ft{font:13.5px/1.45 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--soft)}
.fr{white-space:nowrap}
.req,.opt{font:600 11.5px/1 Inter,system-ui,sans-serif;letter-spacing:.02em;border-radius:999px;padding:3px 8px;display:inline-block}
.req{color:var(--pick);background:var(--pickbg);border:1px solid color-mix(in srgb,var(--pick) 35%,transparent)}
.opt{color:var(--faint);border:1px dashed var(--line2)}
.fw{color:var(--soft)}
.none{margin:0;font-size:15px;color:var(--faint)}
.exl{margin:12px 0 6px;font-size:12.5px;font-weight:600;color:var(--faint)}
.code{margin:0;padding:12px 14px;background:var(--chip);border:1px solid var(--line);border-radius:10px;font:13.5px/1.55 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--ink);white-space:pre-wrap;overflow-wrap:anywhere;tab-size:2}
.jk{color:var(--ink);font-weight:600}.js{color:var(--str)}.jn{color:var(--num)}.jl{color:var(--lit)}.jp{color:var(--faint)}
.fails{list-style:none;margin:0;padding:0}
.fails li{display:flex;gap:10px;align-items:baseline;padding:6px 0;font-size:15px;line-height:1.5;color:var(--soft)}
.st{flex:none;font:700 12.5px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--del);background:color-mix(in srgb,var(--del) 10%,var(--card));border:1px solid color-mix(in srgb,var(--del) 35%,transparent);border-radius:5px;padding:4px 6px}
.fails li{flex-wrap:wrap}.fails .sees{flex:1 1 240px}
.ec{flex:none;font:600 12.5px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;color:var(--ink);background:var(--chip);border:1px solid var(--line);border-radius:5px;padding:4px 6px}
.ok{display:inline-block;margin-left:6px;font:700 12px/1 ui-monospace,"SF Mono",Menlo,Consolas,monospace;letter-spacing:0;color:var(--post);background:color-mix(in srgb,var(--post) 10%,var(--card));border:1px solid color-mix(in srgb,var(--post) 35%,transparent);border-radius:5px;padding:3px 5px;vertical-align:1px}
.loc{display:inline-block;font:600 11px/1 Inter,system-ui,sans-serif;color:var(--faint);border:1px solid var(--line2);border-radius:999px;padding:2px 6px;margin-left:4px;white-space:nowrap;vertical-align:1px}
/* an API's shared rules and its one error shape, above its endpoints */
.api{margin:22px 0 0;padding:18px 0 0;border-top:1px solid var(--line)}
.api h4:first-child{margin-top:0}
.rules{list-style:none;margin:0;padding:0}
.rules li{display:grid;grid-template-columns:110px 1fr;gap:12px;padding:6px 0;font-size:15px;line-height:1.5;color:var(--soft)}
.rules b{color:var(--ink);font-weight:600}
.rules .rr{margin:0}
.rules .rests{margin:5px 0 0}
.rules .rest{font-size:11px;padding:3px 7px}
.rules .why{font-size:13.5px;flex-basis:auto;flex:1 1 200px}
@media(max-width:640px){
  body{font-size:16px}
  header.col{padding-top:34px}
  h2{margin-top:44px}
  .pic{padding:4px 0 6px;margin-inline:-6px;border-radius:12px}
  .scroll{scroll-snap-type:x proximity;mask-image:linear-gradient(90deg,#000 88%,transparent)}
  .hint{display:block;margin:6px 14px 4px}
  .drawing{min-width:min(calc(var(--w) * .75px), 900px)}
  .card{padding:18px}
  .rows{padding:4px 18px}
  .row{grid-template-columns:1fr;gap:4px;padding:12px 0}
  .flows li{grid-template-columns:28px 1fr;gap:10px}
  .boxes{grid-template-columns:1fr}
  h3{font-size:19px}
  .part .foot2{grid-template-columns:1fr}
  .tabs{flex-wrap:nowrap;overflow-x:auto;scroll-snap-type:x proximity;-webkit-overflow-scrolling:touch;margin-inline:-18px;padding:6px 36px 8px 18px;scrollbar-width:none;mask-image:linear-gradient(90deg,transparent 0,#000 14px,#000 calc(100% - 24px),transparent)}
  .tabs::-webkit-scrollbar{display:none}
  .tabs [role=tab]{scroll-snap-align:start;scroll-margin-inline:18px}
  .tabhint{display:block;margin:2px 0 0;font-size:13px;color:var(--faint)}
  .fields thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  .fields,.fields tbody{display:block}
  .fields tr{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;padding:10px 0;border-bottom:1px solid var(--line)}
  .fields tr:last-child{border-bottom:0}
  .fields td{display:block;padding:0;border:0}
  .fields td.fw{flex-basis:100%}
  .rules li{grid-template-columns:1fr;gap:2px}
  .code{font-size:13px;padding:10px 12px}
}
</style>
</head>
<body>
<header class="col">
  <p class="eyebrow"><i></i>{{APP}}</p>
  <h1>{{TITLE}}</h1>
  <p class="lede">Read it top down, and leave a note on anything: a box, an arrow, a choice, what is kept.</p>
  <p class="meta">{{META}}</p>
  <nav>{{NAV}}</nav>
</header>
<main class="col">
  {{LEVELS}}
  {{BUILT}}
  {{DATA}}
  {{RUNS}}
  {{TESTED}}
  <p class="foot">Built from system.md and its drawings.</p>
</main>
{{SCRIPT}}
</body>
</html>
"""


TABS_SCRIPT = r"""<script>
/* the endpoint tabs: a click, or the left and right arrow keys, Home and End, picks a tab; its panel shows and the
   others hide; a picked tab slides into view where the tabs scroll sideways */
document.querySelectorAll('[role=tablist]').forEach(function (list) {
  var tabs = Array.prototype.slice.call(list.querySelectorAll('[role=tab]'));
  function pick(tab, focus) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus({preventScroll: true});
    var l = list.getBoundingClientRect(), r = tab.getBoundingClientRect();
    if (r.left < l.left || r.right > l.right) list.scrollLeft += r.left - l.left - 18;
  }
  list.addEventListener('click', function (ev) {
    var t = ev.target.closest('[role=tab]');
    if (t) pick(t, false);
  });
  list.addEventListener('keydown', function (ev) {
    var i = tabs.indexOf(document.activeElement), n = tabs.length;
    var j = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: n - 1}[ev.key];
    if (i < 0 || j === undefined) return;
    ev.preventDefault();
    pick(tabs[(j + n) % n], true);
  });
});
</script>"""


def main():
    ap = argparse.ArgumentParser(description="Build system.html from system.md and the drawings beside it")
    ap.add_argument("system")
    ap.add_argument("out")
    ap.add_argument("--app-colour", "--app-color", dest="app_colour")
    a = ap.parse_args()
    if a.app_colour and not re.match(r"^#[0-9a-fA-F]{6}$", a.app_colour):
        print(f"ERROR: --app-colour must be #rrggbb, got {a.app_colour}", file=sys.stderr)
        return 2
    try:
        with open(a.system, encoding="utf-8") as f:
            text = f.read()
    except OSError as err:
        print(f"ERROR: cannot read {a.system}: {err}", file=sys.stderr)
        return 2
    sysm = parse(text)
    if not sysm["components"]:
        print(f"ERROR: {a.system} has no component under a `## Level 2: <service>`", file=sys.stderr)
        return 1
    here = os.path.dirname(os.path.abspath(a.system))
    for lv in sysm["levels"]:  # each API design-api wrote: its endpoints in the cards of the components serving them
        try:
            with open(os.path.join(here, api_name(lv["service"])), encoding="utf-8") as f:
                lv["api"] = parse_api(f.read())
        except OSError:
            continue
        for comp in lv["components"]:
            comp["endpoints"] = lv["api"]["components"].get(comp["name"], [])
    drawings, missing = {}, []
    for level, alt in [(None, f"{sysm['app']}, Level 1: its services and infrastructure, and the numbered arrows "
                              f"between them")] + \
            [(lv["service"], f"{sysm['app']}, Level 2: {lv['service']}: its components, and the arrows between them")
             for lv in sysm["levels"]]:
        name = drawing_name(level)
        try:
            with open(os.path.join(here, name), encoding="utf-8") as f:
                drawings[name] = safe_svg(f.read(), alt)
        except OSError:
            missing.append(name)
    page = render(sysm, drawings, a.app_colour)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {a.out}: {len(sysm['levels'])} services, {len(sysm['components'])} components, "
          f"{len(sysm['arrows'])} Level 1 arrows" + (f", no drawing {', '.join(missing)}" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
