#!/usr/bin/env python3
"""Turn a round's board.md into the whiteboard's documents.

Usage: python3 board.py <round folder> [--decisions-link <url>] [--title <board title>]
  Reads <round>/board.md, the screen files it names and system.svg; writes <round>/board-writes.json,
  a JSON list of whiteboard db ops: {"op": "set", "path": "elements/<id>", "data": {...}} for each element,
  then {"op": "set", "path": "board/meta", "data": {"v": 1, "title": ..., "order": [every id]}}.
  --decisions-link: the decision page's address, in place of the line under board.md's `## Decisions`.
  --title: the board's title; by default "<app> design — round <N>".

Layout: the title at 0,0; the intro line under it; Your calls; one white section per `##` of rows, each
row 1000 apart (caption at x 0, wrap 300; phone at x 340, 390×870; computer at x 780, 1280×826; the
System row's diagram as one embed at x 340); the decisions link last. Each embed's html is its file
byte for byte; the System row's is system.svg inside a minimal page. Ids come from the section, the
row's file stem and the kind, so running it again gives the same ids.
"""
import json
import os
import re
import sys

INTRO = ("Every screen you kept, plus the ones those can't work without, on a phone and on a computer. "
         "Comment on anything — agree, disagree, or ask for something else.")
CALLS_HEAD = "**Your calls on this board**"
DECISIONS_HEAD = "**Proposed additions and open questions:** on their own page: "
SECTIONS = ("What you asked for", "Needed for those to work", "You accepted", "How it runs")
TRACES = ("You kept", "You said", "You accepted", "Needed for")

LINE_H, CHAR_W, TITLE_H = 32, 10, 64        # how tall a text line is, and how wide a character, on the board
INTRO_Y, INTRO_WRAP, CALLS_WRAP, CAPTION_WRAP, DECISIONS_WRAP = 84, 1600, 1600, 300, 1200
GAP = 24                                    # between the intro and Your calls
SECTION_GAP, SECTION_X, SECTION_W = 110, -40, 2140
ROW_TOP, ROW_PITCH, ROW_BOTTOM = 36, 1000, 40
PHONE = (340, 390, 870)
COMPUTER = (780, 1280, 826)
DIAGRAM_X, DIAGRAM_MAX_W = 340, 760


class BoardError(ValueError):
    pass


def unescape(s):
    return s.replace('\\"', '"')


def parse(text):
    """board.md -> {"app", "calls": [lines], "sections": [{"name", "rows": [row]}], "decisions": link}.
    A row: {"n", "name", "shows", "traces": [lines], "phone", "computer", "diagram", "extra": [lines]}."""
    m = re.search(r"^# Board: (.+?)\s*$", text, re.M)
    if not m:
        raise BoardError("board.md has no `# Board: <app>` title")
    out = {"app": m.group(1), "calls": [], "sections": [], "decisions": ""}
    part, row = None, None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            name = line[3:].strip()
            if name == "Your calls":
                part = "calls"
            elif name == "Decisions":
                part = "decisions"
            elif name in SECTIONS:
                part = "rows"
                out["sections"].append({"name": name, "rows": []})
            else:
                raise BoardError(f"board.md has a section `## {name}` the form doesn't have")
            row = None
        elif line.startswith("### "):
            if part != "rows":
                raise BoardError(f"board.md has a row outside a section of rows: {line}")
            rm = re.fullmatch(r"### (\d+)\. (.+)", line)
            if not rm:
                raise BoardError(f"board.md row heading isn't `### <n>. <name>`: {line}")
            row = {"n": int(rm.group(1)), "name": rm.group(2).strip(), "shows": None, "traces": [],
                   "phone": None, "computer": None, "diagram": None, "extra": []}
            out["sections"][-1]["rows"].append(row)
        elif not line.strip() or line.startswith("# "):
            continue
        elif part == "calls":
            out["calls"].append(line)
        elif part == "decisions":
            out["decisions"] = (out["decisions"] + " " + line.strip()).strip()
        elif part == "rows" and row is not None:
            key, _, val = line.partition(": ")
            if key == "Shows":
                row["shows"] = val
            elif key in TRACES:
                row["traces"].append(line)
            elif key in ("Phone", "Computer", "Diagram"):
                row[key.lower()] = val.strip()
            else:
                row["extra"].append(line)
        else:
            raise BoardError(f"board.md has a line outside any row: {line}")
    return out


def lines_in(text, wrap):
    """How many lines a text takes on the board at this wrap width: each line wrapped by words."""
    per = max(1, wrap // CHAR_W)
    n = 0
    for para in text.split("\n"):
        width, count = 0, 1
        for word in para.replace("**", "").split():
            w = len(word)
            if width and width + 1 + w > per:
                count += 1
                width = w
            else:
                width += (1 if width else 0) + w
        n += count
    return n


def text_height(data):
    if data.get("size") == "title":
        return TITLE_H
    return lines_in(data["text"], data.get("wrap", 10 ** 6)) * LINE_H


def svg_size(svg):
    m = re.search(r"<svg\b[^>]*>", svg)
    tag = m.group(0) if m else ""
    w = re.search(r'\bwidth="([\d.]+)', tag)
    h = re.search(r'\bheight="([\d.]+)', tag)
    if w and h:
        return int(float(w.group(1))), int(float(h.group(1)))
    vb = re.search(r'\bviewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', tag)
    if vb:
        return int(float(vb.group(1))), int(float(vb.group(2)))
    return DIAGRAM_MAX_W, 480


def system_page(svg, title):
    """The System row's embed: system.svg, byte for byte, inside a minimal page."""
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<title>{title}</title>\n<style>html,body{{margin:0;background:#fff}}</style>\n"
            f"</head>\n<body>\n{svg}\n</body>\n</html>\n")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


def stem(path):
    base = os.path.basename(path or "")
    return slug(re.sub(r"\.html$", "", base))


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def build(round_dir, decisions_link=None, title=None):
    """The ops for a round, and for each embed the file it came from: (ops, {path: file})."""
    board_md = os.path.join(round_dir, "board.md")
    if not os.path.isfile(board_md):
        raise BoardError(f"no board.md in {round_dir}")
    b = parse(read(board_md))
    if title is None:
        rn = re.search(r"round-(\d+)$", os.path.basename(os.path.abspath(round_dir)))
        title = f"{b['app']} design — round {rn.group(1)}" if rn else f"{b['app']} design"
    link = decisions_link or b["decisions"]
    if not link:
        raise BoardError("no decisions link: give it under board.md's `## Decisions` or with --decisions-link")

    els, order, src = {}, [], {}

    def put(eid, data, source=None):
        if eid in els:
            raise BoardError(f"two elements would share the id {eid!r}; give each row its own files")
        els[eid] = data
        order.append(eid)
        if source:
            src[f"elements/{eid}"] = source

    put("title", {"type": "text", "text": title, "x": 0, "y": 0, "size": "title"})
    intro = {"type": "text", "text": INTRO, "wrap": INTRO_WRAP, "x": 0, "y": INTRO_Y}
    put("intro", intro)
    y = INTRO_Y + text_height(intro) + GAP
    if b["calls"]:
        calls = {"type": "text", "text": "\n".join([CALLS_HEAD] + [unescape(c) for c in b["calls"]]),
                 "wrap": CALLS_WRAP, "x": 0, "y": y}
        put("calls", calls)
        y += text_height(calls)
    y += SECTION_GAP

    containers = []
    for sec in b["sections"]:
        if not sec["rows"]:
            continue
        top, last_h, sid = y, 0, slug(sec["name"])
        cont = {"type": "container", "text": sec["name"], "color": "white", "x": SECTION_X, "y": top, "w": SECTION_W, "h": 0}
        containers.append((f"s-{sid}", cont))
        for i, row in enumerate(sec["rows"]):
            ry = top + ROW_TOP + i * ROW_PITCH
            rid = "system" if row["diagram"] else stem(row["phone"] or row["computer"] or row["name"])
            cap_text = "\n".join([f"**{row['n']}. {row['name']}**"] + ([row["shows"]] if row["shows"] else [])
                                 + [unescape(t) for t in row["traces"]])
            cap = {"type": "text", "text": cap_text, "wrap": CAPTION_WRAP, "x": 0, "y": ry}
            cap_h = text_height(cap)
            if cap_h > ROW_PITCH - ROW_BOTTOM:
                raise BoardError(f"row {row['n']}'s caption is too long for its row")
            put(f"r-{rid}-caption", cap)
            row_h = cap_h
            if row["diagram"]:
                svg = read(os.path.join(round_dir, row["diagram"]))
                w, h = svg_size(svg)
                w = min(w, DIAGRAM_MAX_W)
                put(f"r-{rid}-diagram", {"type": "html", "x": DIAGRAM_X, "y": ry, "w": w, "h": h,
                                         "html": system_page(svg, f"{row['n']}. {row['name']}"),
                                         "title": f"{row['n']}. {row['name']}"}, row["diagram"])
                row_h = max(row_h, h)
            for kind, f, (x, w, h) in (("phone", row["phone"], PHONE), ("computer", row["computer"], COMPUTER)):
                if f:
                    put(f"r-{rid}-{kind}", {"type": "html", "x": x, "y": ry, "w": w, "h": h,
                                            "html": read(os.path.join(round_dir, f)),
                                            "title": f"{row['n']}. {row['name']} — {kind}"}, f)
                    row_h = max(row_h, h)
            last_h = row_h
        cont["h"] = ROW_TOP + (len(sec["rows"]) - 1) * ROW_PITCH + last_h + ROW_BOTTOM
        y = top + cont["h"] + SECTION_GAP

    put("decisions", {"type": "text", "text": DECISIONS_HEAD + link, "wrap": DECISIONS_WRAP, "x": 0, "y": y})

    # sections go under everything else, so they come first in the order
    ops = [{"op": "set", "path": f"elements/{cid}", "data": c} for cid, c in containers]
    ops += [{"op": "set", "path": f"elements/{eid}", "data": els[eid]} for eid in order]
    ops.append({"op": "set", "path": "board/meta",
                "data": {"v": 1, "title": title, "order": [cid for cid, _ in containers] + order}})
    return ops, src


def main(argv):
    args, opts = [], {}
    it = iter(argv)
    for a in it:
        if a in ("--decisions-link", "--title"):
            opts[a[2:]] = next(it, None)
            if opts[a[2:]] is None:
                return f"{a} needs a value"
        elif a.startswith("-"):
            return __doc__
        else:
            args.append(a)
    if len(args) != 1:
        return __doc__
    try:
        ops, _ = build(args[0], opts.get("decisions-link"), opts.get("title"))
    except (BoardError, OSError) as e:
        return f"FAIL {e}"
    out = os.path.join(args[0], "board-writes.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(ops, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {out}: {len(ops) - 1} elements")
    return None


if __name__ == "__main__":
    err = main(sys.argv[1:])
    if err:
        print(err)
        sys.exit(1 if err.startswith("FAIL") else 2)
