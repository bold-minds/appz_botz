"""Unit test: scripts/board.py turns board.md into the whiteboard's documents. Its output is held to five rules (ids
stable, embeds equal their files, nothing overlaps, every row present, the order lists every id) on a tiny round and
on the Feedling round; each rule's check is proven by breaking the output one way. No model; runs in well under a
second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "scripts", "board.py")
FEEDLING = os.path.join(HERE, "fixtures", "feedling", "round-1")

spec = importlib.util.spec_from_file_location("board", BOARD)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)

BOARD_MD = """# Board: Shelf

## Your calls
- It stays on one laptop: "Keep it on this laptop only."

## What you asked for

### 1. Your books
Shows: Every book you own, newest first.
You said: "Show me every book I own, newest first."
Phone: screens/books.html
Computer: screens/books-desktop.html

### 2. One book
Shows: A book, who has it and since when.
You said: "see who has it"
Phone: screens/book.html
Computer: screens/book-desktop.html

## Needed for those to work

### 3. Lending
Shows: Who has each book you lent.
Needed for: "Lend a book to a friend"
Phone: screens/lend.html
Computer: screens/lend-desktop.html

## You accepted

## Decisions
https://claude.ai/artifact/shelf-decisions
"""
STEMS = ("books", "book", "lend")
# an older round drew how the app runs as a System row; it is read so the board parses, and never laid out
OLD_SYSTEM_ROW = "## How it runs\n\n### 4. System\nShows: Shelf runs in the browser.\nDiagram: system.svg\n\n"


def make_round(root, board_md=BOARD_MD):
    rnd = os.path.join(root, "round-1")
    os.makedirs(os.path.join(rnd, "screens"))
    files = {"board.md": board_md}
    for s in STEMS:
        files[f"screens/{s}.html"] = f"<!doctype html><title>{s}</title><p>{s} on a phone</p>\n"
        files[f"screens/{s}-desktop.html"] = f"<!doctype html><title>{s}</title><p>{s} on a computer</p>\n"
    for name, text in files.items():
        with open(os.path.join(rnd, name), "w", encoding="utf-8") as f:
            f.write(text)
    return rnd


def box(d):
    if d["type"] in ("html", "container"):
        return d["x"], d["y"], d["x"] + d["w"], d["y"] + d["h"]
    longest = max(len(l.replace("**", "")) for l in d["text"].split("\n"))
    width = longest * board.CHAR_W * (2 if d.get("size") == "title" else 1)
    if d.get("wrap"):
        width = min(width, d["wrap"])
    return d["x"], d["y"], d["x"] + width, d["y"] + board.text_height(d)


def apart(a, b):
    return a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


def inside(a, c):
    return c[0] <= a[0] and c[1] <= a[1] and a[2] <= c[2] and a[3] <= c[3]


def problems(ops, rnd):
    """Which of the five rules this output breaks: a set of 'embeds', 'overlap', 'rows', 'order'
    ('ids' is checked by running twice)."""
    out = set()
    els = {o["path"][len("elements/"):]: o["data"] for o in ops if o["path"].startswith("elements/")}
    meta = next((o["data"] for o in ops if o["path"] == "board/meta"), {})
    b = board.parse(board.read(os.path.join(rnd, "board.md")))
    # every row present, its embeds equal to its files
    for sec in b["sections"]:
        for r in sec["rows"]:
            if r["diagram"]:
                continue
            rid = board.stem(r["phone"])
            if f"r-{rid}-caption" not in els or not els[f"r-{rid}-caption"]["text"].startswith(f"**{r['n']}. {r['name']}**"):
                out.add("rows")
            for kind, f in (("phone", r["phone"]), ("computer", r["computer"])):
                if not f:
                    continue
                e = els.get(f"r-{rid}-{kind}")
                if e is None:
                    out.add("rows")
                    continue
                if e["html"] != board.read(os.path.join(rnd, f)):
                    out.add("embeds")
    # nothing overlaps: sections apart, everything else apart, each row inside its section
    conts = {k: box(v) for k, v in els.items() if v["type"] == "container"}
    rest = {k: box(v) for k, v in els.items() if v["type"] != "container"}
    ks = list(conts)
    if any(not apart(conts[a], conts[c]) for i, a in enumerate(ks) for c in ks[i + 1:]):
        out.add("overlap")
    ks = list(rest)
    if any(not apart(rest[a], rest[c]) for i, a in enumerate(ks) for c in ks[i + 1:]):
        out.add("overlap")
    for k, bx in rest.items():
        if k.startswith("r-") and not any(inside(bx, c) for c in conts.values()):
            out.add("overlap")
        if not k.startswith("r-") and any(not apart(bx, c) for c in conts.values()):
            out.add("overlap")
    # the order lists every id once
    order = meta.get("order", [])
    if sorted(order) != sorted(els) or len(set(order)) != len(order):
        out.add("order")
    return out


def edit(path, fn):
    def go(ops):
        ops = copy.deepcopy(ops)
        for o in ops:
            if o["path"] == path:
                fn(o["data"])
        return ops
    return go


def drop(eid):
    def go(ops):
        ops = [o for o in copy.deepcopy(ops) if o["path"] != f"elements/{eid}"]
        for o in ops:
            if o["path"] == "board/meta":
                o["data"] = dict(o["data"], order=[i for i in o["data"]["order"] if i != eid])
        return ops
    return go


# (row, a break to the output, the one rule it must break; None passes)
ROWS = [
    ("as board.py writes it", lambda ops: ops, None),
    ("an embed that isn't its file", edit("elements/r-lend-phone", lambda d: d.update(html=d["html"] + " ")), "embeds"),
    ("a phone over its caption", edit("elements/r-book-phone", lambda d: d.update(x=100)), "overlap"),
    ("a section too short for its rows", edit("elements/s-what-you-asked-for", lambda d: d.update(h=900)), "overlap"),
    ("two sections on top of each other", edit("elements/s-needed-for-those-to-work", lambda d: d.update(y=200)), "overlap"),
    ("Your calls running into the first section", edit("elements/calls", lambda d: d.update(text=d["text"] + "\n- x" * 12)), "overlap"),
    ("a row's caption missing", drop("r-book-caption"), "rows"),
    ("a row's computer embed missing", drop("r-lend-computer"), "rows"),
    ("an order that leaves an id out",
     edit("board/meta", lambda d: d.update(order=d["order"][1:])), "order"),
    ("an order that names an id twice",
     edit("board/meta", lambda d: d.update(order=d["order"] + d["order"][:1])), "order"),
]


class TestBoard(unittest.TestCase):
    def test_rules_catch_each_break(self):
        with tempfile.TemporaryDirectory() as root:
            rnd = make_round(root)
            ops, _ = board.build(rnd)
            for row, brk, want in ROWS:
                with self.subTest(row):
                    self.assertEqual(problems(brk(ops), rnd), set() if want is None else {want})

    def test_feedling_round_holds_every_rule(self):
        # the rows of the round's board.md with a phone screen and with a computer screen, counted in it, never written in
        text = board.read(os.path.join(FEEDLING, "board.md"))
        phones, computers = (len(re.findall(rf"^{k}: \S", text, re.M)) for k in ("Phone", "Computer"))
        ops, _ = board.build(FEEDLING)
        self.assertEqual(problems(ops, FEEDLING), set())
        ids = [o["path"] for o in ops]
        self.assertEqual(sum(p.endswith("-phone") for p in ids), phones)
        self.assertEqual(sum(p.endswith("-computer") for p in ids), computers)
        # the round, drawn before design-app left how the app runs to design-system, has a System row: never laid out
        self.assertIn("\nDiagram: system.svg", board.read(os.path.join(FEEDLING, "board.md")))
        self.assertFalse([p for p in ids if "system" in p or "how-it-runs" in p], ids)

    def test_older_system_row_never_laid_out(self):
        with tempfile.TemporaryDirectory() as root:
            ops, _ = board.build(make_round(root))
        with tempfile.TemporaryDirectory() as root:
            older = board.build(make_round(root, BOARD_MD.replace("## Decisions", OLD_SYSTEM_ROW + "## Decisions")))[0]
        self.assertEqual(older, ops)

    def test_ids_are_stable(self):
        with tempfile.TemporaryDirectory() as root:
            rnd = make_round(root)
            runs = []
            for _ in range(2):
                p = subprocess.run([sys.executable, BOARD, rnd], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout)
                with open(os.path.join(rnd, "board-writes.json"), encoding="utf-8") as f:
                    runs.append(f.read())
            self.assertEqual(runs[0], runs[1])
            ids = {o["path"] for o in json.loads(runs[0])}
            self.assertEqual(ids, {"board/meta", "elements/title", "elements/intro", "elements/calls", "elements/decisions",
                                   "elements/s-what-you-asked-for", "elements/s-needed-for-those-to-work"}
                             | {f"elements/r-{s}-{k}" for s in STEMS for k in ("caption", "phone", "computer")})
        with tempfile.TemporaryDirectory() as root:  # new words, same rows: same ids
            rnd = make_round(root, BOARD_MD.replace("Who has each book you lent.", "Every lent book and who has it."))
            self.assertEqual({o["path"] for o in board.build(rnd)[0]}, ids)

    def test_layout(self):
        with tempfile.TemporaryDirectory() as root:
            rnd = make_round(root)
            ops, _ = board.build(rnd)
            els = {o["path"][9:]: o["data"] for o in ops if o["path"].startswith("elements/")}
            meta = ops[-1]
            self.assertEqual(meta["path"], "board/meta")
            self.assertEqual(meta["data"]["v"], 1)
            self.assertEqual(meta["data"]["title"], "Shelf design — round 1")
            self.assertEqual(els["title"], {"type": "text", "text": "Shelf design — round 1", "x": 0, "y": 0, "size": "title"})
            self.assertEqual(els["intro"]["y"], 84)
            self.assertEqual(els["intro"]["text"], board.INTRO)
            self.assertTrue(els["calls"]["text"].startswith("**Your calls on this board**\n- It stays"))
            self.assertEqual(els["calls"]["wrap"], 1600)
            sec = els["s-what-you-asked-for"]
            self.assertEqual((sec["type"], sec["text"], sec["color"], sec["x"], sec["w"]),
                             ("container", "What you asked for", "white", -40, 2140))
            self.assertNotIn("s-you-accepted", els)  # an empty section has no box
            c1, c2 = els["r-books-caption"], els["r-book-caption"]
            self.assertEqual((c1["x"], c1["y"] - sec["y"], c1["wrap"], c2["y"] - c1["y"]), (0, 36, 300, 1000))
            self.assertEqual(c1["text"], '**1. Your books**\nEvery book you own, newest first.\nYou said: "Show me every book I own, newest first."')
            ph, pc = els["r-books-phone"], els["r-books-computer"]
            self.assertEqual((ph["x"], ph["y"], ph["w"], ph["h"], ph["title"]), (340, c1["y"], 390, 870, "1. Your books — phone"))
            self.assertEqual((pc["x"], pc["y"], pc["w"], pc["h"], pc["title"]), (780, c1["y"], 1280, 826, "1. Your books — computer"))
            last = max(v["y"] + v["h"] for v in els.values() if v["type"] == "container")
            self.assertGreater(els["decisions"]["y"], last)
            self.assertEqual(els["decisions"]["text"], board.DECISIONS_HEAD + "https://claude.ai/artifact/shelf-decisions")
            self.assertEqual(meta["data"]["order"][-1], "decisions")

    def test_options_and_refusals(self):
        with tempfile.TemporaryDirectory() as root:
            rnd = make_round(root)
            ops, _ = board.build(rnd, "https://example.com/d", "Shelf, first look")
            els = {o["path"]: o["data"] for o in ops}
            self.assertEqual(els["board/meta"]["title"], "Shelf, first look")
            self.assertTrue(els["elements/decisions"]["text"].endswith("https://example.com/d"))
        cases = [
            ("no decisions link", BOARD_MD.replace("https://claude.ai/artifact/shelf-decisions\n", ""), "no decisions link"),
            ("two rows on one file", BOARD_MD.replace("screens/lend.html", "screens/book.html"), "share the id"),
            ("a section the form doesn't have", BOARD_MD.replace("## You accepted", "## Extras"), "the form doesn't have"),
            ("a caption too long for its row", BOARD_MD.replace("Shows: Who has each book you lent.", "Shows: " + "word " * 900), "too long"),
            ("no title line", BOARD_MD.replace("# Board: Shelf\n", ""), "no `# Board: <app>` title"),
        ]
        for name, md, want in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                rnd = make_round(root, md)
                p = subprocess.run([sys.executable, BOARD, rnd], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                self.assertIn(want, p.stdout)
                self.assertFalse(os.path.exists(os.path.join(rnd, "board-writes.json")))


if __name__ == "__main__":
    unittest.main()
