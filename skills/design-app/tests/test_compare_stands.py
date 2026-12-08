"""Unit test: scripts/compare-stands.py compares two sorts of what stands line by line, one row per rule: two drafts,
the second changed one way, must print exactly the disagreements that change makes, each with the pick the evidence
gives, and --write must give the stands.md the agreements and the approved readings (or the answers) make. No model;
runs in well under a second.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMPARE = os.path.join(HERE, "..", "scripts", "compare-stands.py")

SAID = """# What people said about Shelf

- (chat, December 5th, 2026, owner) "Show me every book I own, newest first."
- (chat, December 5th, 2026, owner) "Put the books in colour order."
- (decision page, December 6th, 2026, owner, Q1 answered) "Keep it on this laptop only."
- (chat, December 6th, 2026, owner) "Newest first is better than colour."
- (chat, December 6th, 2026, owner) "Forget the labels."
- (decision page, December 6th, 2026, owner, accepted P2) "Each book gets a printed label."
- (msg 9, a friend) "Could it track late books?"
- (design board, December 7th, 2026, owner) "Approved: all"

## Dropped by the owner

- dropped: Reading streaks
"""
NEWEST = '- Every book, newest first: "Show me every book I own, newest first." (chat, December 5th, 2026, owner)'
LAPTOP_W = '- Only this laptop: "Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)'
BETTER = '- Newest first, not colour: "Newest first is better than colour." (chat, December 6th, 2026, owner)'
COLOUR_R = ('- "Put the books in colour order." (chat, December 5th, 2026, owner): by "Newest first is better than colour."'
            ' (chat, December 6th, 2026, owner)')
LABEL_R = ('- "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P2): by "Forget the labels."'
           ' (chat, December 6th, 2026, owner)')
LAPTOP_RULED = ('- Anything off this laptop: "Keep it on this laptop only." (decision page, December 6th, 2026, owner,'
                ' Q1 answered)\n  Terms: cloud, sync')
LABELS_RULED = '- Printed labels: "Forget the labels." (chat, December 6th, 2026, owner)\n  Terms: label, labels'
STREAKS = '- Reading streaks: "Reading streaks" (dropped)\n  Terms: streak, streaks'


def stands(wants, ruled, replaced):
    return ("# What stands: Shelf\n\n## Wants\n" + "".join(w + "\n" for w in wants) + "\n## Ruled out\n"
            + "".join(r + "\n" for r in ruled) + "\n## Replaced\n" + "".join(r + "\n" for r in replaced))


A = stands([NEWEST, LAPTOP_W, BETTER], [LAPTOP_RULED, LABELS_RULED, STREAKS], [COLOUR_R, LABEL_R])
COLOUR_W = '- Colour order: "Put the books in colour order." (chat, December 5th, 2026, owner)'
LABEL_W = '- Printed labels: "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P2)'
LABELS_W = '- No labels: "Forget the labels." (chat, December 6th, 2026, owner)'
Q_COLOUR = 'Does "Put the books in colour order." still stand after "Newest first is better than colour."?'
Q_LAPTOP = 'Does "Keep it on this laptop only." rule out Anything off this laptop?'
# a draft that keeps colour order as a want: against A, the sorts disagree on whether it still stands
COLOUR_KEPT = A.replace(COLOUR_R + "\n", "").replace(BETTER, BETTER + "\n" + COLOUR_W)

# the picks
REPLACE, STILL = "No, the later words replace it", "Yes, it still stands"
RULES, NOT_RULED = "Yes, it rules that out", "No, it doesn't rule that out"
ONLY_NO, WANT_TOO = "No, it only rules that out", "Yes, it's a want too"

# a later line whose where says it replaces colour order
HEIGHT = "Sort them by height."
HEIGHT_WHERE = 'chat, December 7th, 2026, owner, replaces "Put the books in colour order."'
SAID_HEIGHT = SAID.replace("\n\n## Dropped", f'\n- ({HEIGHT_WHERE}) "{HEIGHT}"\n\n## Dropped')
HEIGHT_W = f'- By height: "{HEIGHT}" ({HEIGHT_WHERE})'
A_HEIGHT = A.replace(BETTER, BETTER + "\n" + HEIGHT_W).replace(
    COLOUR_R, COLOUR_R.split(": by ")[0] + f': by "{HEIGHT}" ({HEIGHT_WHERE})')
COLOUR_KEPT_HEIGHT = COLOUR_KEPT.replace(BETTER, BETTER + "\n" + HEIGHT_W)


def decisions(status, pick=REPLACE, question=Q_COLOUR):
    return f"""# Decisions: Shelf

## Proposals

## Questions

### Q2
Question: {question}
Blocks: what stands
Pick: {pick}
Why: One sort kept it as a want; the other read the later words as replacing it.
Status: {status}
"""


LAPTOP_Q = '"Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)'
Q_OVER_COLOUR = ('Does "Keep it on this laptop only." rule out Anything off this laptop, which "Newest first is better than '
                 'colour." asks for?')
Q_OVER_EVERY = ('Does "Keep it on this laptop only." rule out Anything off this laptop, which "Show me every book I own, '
                'newest first." asks for?')
RM_COLOUR = 'Remove "Colours"? It rests on "Put the books in colour order.", which "Newest first is better than colour." replaced.'
RM_LABELS = 'Remove "Labels"? It rests on "Each book gets a printed label.", which "Forget the labels." replaced.'
KEEP, REMOVE = "No, keep it", "Yes, remove it"
# a second thing one sort rules out on the laptop line, nothing like the first: no Term or name word shared
PHONE_APPS = ('- Phone apps: "Keep it on this laptop only." (decision page, December 6th, 2026, owner, Q1 answered)\n'
              '  Terms: app, apps')
Q_PHONE_APPS = 'Does "Keep it on this laptop only." rule out Phone apps?'


def removal(question, status, pick=KEEP):
    return decisions(status, pick, question).replace(
        "One sort kept it as a want; the other read the later words as replacing it.",
        "The owner approved a round after the later words. Nothing changes until you answer.")


def earlier(quote, screen="Every book"):
    """The earlier round, as --keep reads it beside its stands.md: one row tracing quote, its screen saying screen."""
    page = f'<!doctype html><html><head><style>p{{margin:0}}</style></head><body><p>{screen}</p></body></html>\n'
    return {"round-0/board.md": f"""# Board: Shelf

## What you asked for

### 1. Every book
Shows: Every book on the shelf.
You said: "{quote}"
Phone: screens/books.html
Computer: screens/books-desktop.html

## Decisions
decide.html
""", "round-0/screens/books.html": page, "round-0/screens/books-desktop.html": page}


# (row, draft b, {extra files}, the disagreement lines printed (Question lines and Asked lines), the picks printed,
# what stands.md holds that A doesn't, what it lacks that A has)
ROWS = [
    ("agree", A, {}, [], [], [], []),
    ("other words for what each entry is, and shorter quotes of the same lines",
     A.replace("Every book, newest first:", "All my books:").replace("Printed labels: ", "Labels: ")
      .replace('"Show me every book I own, newest first."', '"every book I own"'), {}, [], [], [], []),
    ("a Replaced line replaced by another later line",
     A.replace(LABEL_R, LABEL_R.replace('"Forget the labels." (chat', '"Newest first is better than colour." (chat')), {},
     [], [], [], []),
    ("only the Terms differ: not compared, unioned",
     A.replace("Terms: cloud, sync", "Terms: cloud, servers"), {}, [], [], ["Terms: cloud, sync, servers"],
     ["Terms: cloud, sync\n"]),
    ("Wants against Replaced: still stand?, replaced picked, still a want until answered",
     COLOUR_KEPT, {}, [f"Question: {Q_COLOUR}"], [REPLACE], [COLOUR_W], [COLOUR_R]),
    ("ruled out against not: rule out?, ruled out picked, not ruled out until answered",
     A.replace(LAPTOP_RULED + "\n", ""), {}, [f"Question: {Q_LAPTOP}"], [RULES], [], ["Anything off this laptop"]),
    ("Wants against Ruled out alone: ask for anything?, only no picked, a want until answered, ruling out what both do",
     A.replace(BETTER, BETTER + "\n" + LABELS_W), {},
     ['Question: Does "Forget the labels." ask for anything besides ruling out Printed labels?'], [ONLY_NO],
     [LABELS_W, LABELS_RULED], []),
    ("Replaced against Ruled out alone: still stand?, replaced picked; Replaced until answered, its entry in one sort only",
     A.replace(LABELS_RULED + "\n", "").replace(
         LABEL_R, LABEL_R + '\n- "Forget the labels." (chat, December 6th, 2026, owner): by "Newest first is better than colour." (chat, December 6th, 2026, owner)'), {},
     ['Question: Does "Forget the labels." still stand after "Newest first is better than colour."?'], [REPLACE],
     ['- "Forget the labels." (chat'], [LABELS_RULED]),
    ("still stand?, a row of the earlier round traces the line: still stands picked",
     COLOUR_KEPT, earlier("Put the books in colour order."), [f"Question: {Q_COLOUR}"], [STILL], [COLOUR_W], [COLOUR_R]),
    ("still stand?, the later line's where says it replaces the line: replaced picked, though a row traces it",
     COLOUR_KEPT_HEIGHT, {"said.md": SAID_HEIGHT, "round-1/stands-a.md": A_HEIGHT,
                          **earlier("Put the books in colour order.")},
     [f'Question: Does "Put the books in colour order." still stand after "{HEIGHT}"?'], [REPLACE], [COLOUR_W, HEIGHT_W],
     [COLOUR_R]),
    ("still stand?, replaced by a dropped item: still stands picked",
     A.replace(COLOUR_R, COLOUR_R.split(": by ")[0] + ': by "Reading streaks" (dropped)'),
     {"round-1/stands-a.md": COLOUR_KEPT},
     ['Question: Does "Put the books in colour order." still stand after "Reading streaks"?'], [STILL], [COLOUR_W],
     [COLOUR_R]),
    ("rule out?, a screen of the earlier round shows a Term: not ruled out picked",
     A.replace(LAPTOP_RULED + "\n", ""), earlier("Show me every book I own, newest first.", "Back up to the cloud"),
     [f"Question: {Q_LAPTOP}"], [NOT_RULED], [], ["Anything off this laptop"]),
    ("ask for anything?, a row of the earlier round traces the line: a want too picked",
     A.replace(BETTER, BETTER + "\n" + LABELS_W), earlier("Forget the labels."),
     ['Question: Does "Forget the labels." ask for anything besides ruling out Printed labels?'], [WANT_TOO],
     [LABELS_W, LABELS_RULED], []),
    ("a question already asked, still open: printed with the question's id, still a want",
     COLOUR_KEPT, {"round-1/decisions.md": decisions("open")}, [f"Question: {Q_COLOUR}", "Asked: Q2"], [REPLACE],
     [COLOUR_W], [COLOUR_R]),
    ("a question answered with the pick: not printed, the pick stands",
     COLOUR_KEPT, {"round-1/decisions.md": decisions(f"answered: {REPLACE}")}, [], [], [], []),
    ("a question answered otherwise: not printed, the other reading stands",
     COLOUR_KEPT, {"round-1/decisions.md": decisions("answered: Both, colour within each day")}, [], [], [COLOUR_W],
     [COLOUR_R]),
    ("a question answered with the other reading's words: that reading",
     COLOUR_KEPT, {"round-1/decisions.md": decisions(f"answered: {STILL}")}, [], [], [COLOUR_W], [COLOUR_R]),
    ("a question picked still stands, answered in other words: the other reading, replaced",
     COLOUR_KEPT, {"round-1/decisions.md": decisions("answered: Only within a shelf", pick=STILL)}, [], [], [], []),
    ("a rule-out question answered no: not ruled out",
     A.replace(LAPTOP_RULED + "\n", ""), {"round-1/decisions.md": decisions(f"answered: {NOT_RULED}", RULES, Q_LAPTOP)},
     [], [], [], ["Anything off this laptop"]),
    ("the answer's line in said.md isn't sorted",
     A, {"said.md": SAID + '- (decision page, December 8th, 2026, owner, Q2 picked) "No, the later words replace it"\n',
         "round-1/decisions.md": decisions(f"answered: {REPLACE}")}, [], [], [], []),
    ("someone else's line placed by one sort only: kept as placed",
     A.replace(BETTER, BETTER + '\n- Late books: "Could it track late books?" (msg 9, a friend)'), {}, [], [],
     ['- Late books: "Could it track late books?" (msg 9, a friend)'], []),
    ("someone else's line placed apart by both sorts: asked, a want until answered",
     A.replace(BETTER, BETTER + '\n- Late books: "Could it track late books?" (msg 9, a friend)'),
     {"round-1/stands-a.md": A.replace("## Replaced\n", '## Replaced\n- "Could it track late books?" (msg 9, a friend): by "Forget the labels." (chat, December 6th, 2026, owner)\n')},
     ['Question: Does "Could it track late books?" still stand after "Forget the labels."?'], [REPLACE],
     ['- Late books: "Could it track late books?" (msg 9, a friend)'], ['- "Could it track late books?" (msg 9, a friend): by']),
    # Ruled out entries compared thing by thing: Terms join only the same thing's entry
    ("one sort rules out a second thing on a line both rule out: asked, its Terms never join the other thing",
     A.replace(LAPTOP_RULED, LAPTOP_RULED + "\n" + PHONE_APPS), {}, [f"Question: {Q_PHONE_APPS}"], [RULES], [],
     ["Phone apps", "app, apps"]),
    ("a second thing one sort rules out, answered yes: its own entry, its own Terms",
     A.replace(LAPTOP_RULED, LAPTOP_RULED + "\n" + PHONE_APPS),
     {"round-1/decisions.md": decisions(f"answered: {RULES}", RULES, Q_PHONE_APPS)}, [], [],
     [LAPTOP_RULED + "\n" + PHONE_APPS], []),
    ("a second thing one sort rules out, the earlier round's screen showing it: not ruled out picked",
     A.replace(LAPTOP_RULED, LAPTOP_RULED + "\n" + PHONE_APPS),
     earlier("Show me every book I own, newest first.", "Get the apps"), [f"Question: {Q_PHONE_APPS}"], [NOT_RULED], [],
     ["Phone apps"]),
    ("the same thing named apart, sharing a name word only: one thing, Terms joined",
     A.replace("- Anything off this laptop:", "- Off-laptop storage:").replace("Terms: cloud, sync", "Terms: servers"), {},
     [], [], ["- Anything off this laptop:", "Terms: cloud, sync, servers"], []),
    ("on a line that only says no, one entry each is one thing, whatever its name",
     A.replace("- Reading streaks: \"Reading streaks\" (dropped)\n  Terms: streak, streaks",
               "- Daily goals: \"Reading streaks\" (dropped)\n  Terms: goal"), {}, [], [], ["Terms: streak, streaks, goal"], []),
    # a Ruled out Term in a standing want's own words: a conflict, asked; the term off the entry until answered yes
    ("a Term in a want said after the limit: asked, not ruled out picked, the term off the entry",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, colour"), {}, [f"Question: {Q_OVER_COLOUR}"], [NOT_RULED], [], []),
    ("a Term in a want said before the limit: asked, ruled out picked, the term off the entry until answered",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, every book"), {}, [f"Question: {Q_OVER_EVERY}"], [RULES], [], []),
    ("a Term in a want a row of the earlier round traces: not ruled out picked",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, every book"), earlier("Show me every book I own, newest first."),
     [f"Question: {Q_OVER_EVERY}"], [NOT_RULED], [], []),
    ("a conflict already asked, still open: printed with the question's id",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, every book"),
     {"round-1/decisions.md": decisions("open", RULES, Q_OVER_EVERY)}, [f"Question: {Q_OVER_EVERY}", "Asked: Q2"], [RULES],
     [], []),
    ("a conflict answered yes: the term stays and the want is Replaced by the limit",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, every book"),
     {"round-1/decisions.md": decisions(f"answered: {RULES}", RULES, Q_OVER_EVERY)}, [], [],
     ['- "Show me every book I own, newest first." (chat, December 5th, 2026, owner): by ' + LAPTOP_Q,
      "Terms: cloud, sync, every book"], [NEWEST]),
    ("a conflict answered no: the term stays off, nothing printed",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, every book"),
     {"round-1/decisions.md": decisions(f"answered: {NOT_RULED}", RULES, Q_OVER_EVERY)}, [], [], [], []),
    ("a Term in the want on the entry's own line: no conflict",
     A.replace("Terms: cloud, sync", "Terms: cloud, sync, laptop"), {}, [], [], ["Terms: cloud, sync, laptop"], []),
    # a removal asked on the decision page: nothing moves until the owner answers
    ("a removal still open: nothing changes", A, {"round-1/decisions.md": removal(RM_COLOUR, "open")}, [], [], [], []),
    ("a removal answered remove: nothing changes", A,
     {"round-1/decisions.md": removal(RM_COLOUR, f"answered: {REMOVE}", REMOVE)}, [], [], [], []),
    ("a removal answered keep: the words it rests on stand as a want, named for the row", A,
     {"round-1/decisions.md": removal(RM_COLOUR, f"answered: {KEEP}")}, [], [],
     ['- Colours: "Put the books in colour order." (chat, December 5th, 2026, owner)'], [COLOUR_R]),
    ("a removal answered keep: the Term in the row's name goes; one in its words is a conflict, asked; the entry, "
     "left with none, goes, and its line that only said no is Replaced by the kept one",
     A, {"round-1/decisions.md": removal(RM_LABELS, f"answered: {KEEP}")},
     ['Question: Does "Forget the labels." rule out Printed labels, which "Each book gets a printed label." asks for?'],
     [NOT_RULED],
     ['- Labels: "Each book gets a printed label." (decision page, December 6th, 2026, owner, accepted P2)',
      '- "Forget the labels." (chat, December 6th, 2026, owner): by "Each book gets a printed label." (decision page, '
      'December 6th, 2026, owner, accepted P2)'], [LABELS_RULED, LABEL_R]),
    ("the earlier round's Terms kept with --keep",
     A, {"round-0/stands.md": A.replace("Terms: label, labels", "Terms: label, labels, sticker")}, [], [],
     ["Terms: label, labels, sticker"], ["Terms: label, labels\n"]),
]
# ---- a revision: only what is new since the earlier round's stands.md is sorted -------------------------------------
PICKED = '- (decision page, December 8th, 2026, owner, Q2 picked) "No, the later words replace it"\n'
ANSWERED_ONLY_NO = '- (decision page, December 8th, 2026, owner, Q2 picked) "No, it only rules that out"\n'
OLDEST = '- (chat, December 8th, 2026, owner) "Oldest first instead."\n'
OLDEST_W = '- Oldest first: "Oldest first instead." (chat, December 8th, 2026, owner)'
NEWEST_R = ('- "Show me every book I own, newest first." (chat, December 5th, 2026, owner): by "Oldest first instead." '
            '(chat, December 8th, 2026, owner)')
LIST = '- (chat, December 8th, 2026, owner) "Keep a reading list."\n'
LIST_W = '- A reading list: "Keep a reading list." (chat, December 8th, 2026, owner)'
SYNC = '- (chat, December 8th, 2026, owner) "Sync my reading list."\n'
SYNC_W = '- A synced reading list: "Sync my reading list." (chat, December 8th, 2026, owner)'
Q_LABELS = 'Does "Forget the labels." ask for anything besides ruling out Printed labels?'
# the earlier round's second sort keeps "Forget the labels." as a want with nothing ruled out: an only-no question
LABELS_KEPT = A.replace(LABELS_RULED + "\n", "").replace(BETTER, BETTER + "\n" + LABELS_W)
Q_OLDEST = 'Does "Show me every book I own, newest first." still stand after "Oldest first instead."?'
Q_SYNC_LIST = 'Does "Keep it on this laptop only." rule out Anything off this laptop, which "Sync my reading list." asks for?'


def earlier_round(b, status="open", pick=REPLACE, question=Q_COLOUR, k=1):
    """Round k as it was left: its two sorts (A and b), its decisions.md with the question open, and its stands.md,
    the question at its approved reading (b's here: the sort that kept the line)."""
    return {f"round-{k}/stands-a.md": A, f"round-{k}/stands-b.md": b, f"round-{k}/stands.md": b,
            f"round-{k}/decisions.md": decisions(status, pick, question)}


# (row, files, two drafts in the round, the round, the questions printed, the picks, what stands.md has, lacks)
INCREMENTAL = [
    ("a still-stand answer comes back, nothing new: no sorts, no question, the answer applied",
     {"said.md": SAID + PICKED, **earlier_round(COLOUR_KEPT), "round-2/decisions.md": decisions(f"answered: {REPLACE}")},
     False, "round-2", [], [], [COLOUR_R], [COLOUR_W]),
    ("an only-no answer comes back: the line as the earlier round's sorts read it, its Ruled out entry back",
     {"said.md": SAID + ANSWERED_ONLY_NO, **earlier_round(LABELS_KEPT, pick=ONLY_NO, question=Q_LABELS),
      "round-2/decisions.md": decisions(f"answered: {ONLY_NO}", ONLY_NO, Q_LABELS)},
     False, "round-2", [], [], [LABELS_RULED], [LABELS_W]),
    ("asked in round 1, still open through round 2 (no sorts), answered in round 3: round 1's sorts replayed",
     {"said.md": SAID + PICKED, **earlier_round(COLOUR_KEPT), "round-2/stands.md": COLOUR_KEPT,
      "round-2/decisions.md": decisions("open"), "round-3/decisions.md": decisions(f"answered: {REPLACE}")},
     False, "round-3", [], [], [COLOUR_R], [COLOUR_W]),
    ("a new line; both sorts also re-sort an earlier line nothing new touches: not read, not asked again, as it stood",
     {"said.md": SAID + LIST, **earlier_round(COLOUR_KEPT), "round-2/decisions.md": decisions("open"),
      "round-2/stands-a.md": A.replace(BETTER, BETTER + "\n" + LIST_W),
      "round-2/stands-b.md": A.replace(BETTER, BETTER + "\n" + LIST_W)},
     True, "round-2", [], [], [COLOUR_W, LIST_W], [COLOUR_R]),
    ("sorts that place only the new line: the rest carried",
     {"said.md": SAID + LIST, "round-1/stands.md": A, "round-2/stands-a.md": stands([LIST_W], [], []),
      "round-2/stands-b.md": stands([LIST_W], [], [])},
     True, "round-2", [], [], [LIST_W, NEWEST, LAPTOP_RULED, COLOUR_R], []),
    ("a new line replaces an earlier one, both sorts say so: moved",
     {"said.md": SAID + OLDEST, "round-1/stands.md": A, "round-2/stands-a.md": stands([OLDEST_W], [], [NEWEST_R]),
      "round-2/stands-b.md": stands([OLDEST_W], [], [NEWEST_R])},
     True, "round-2", [], [], [OLDEST_W, NEWEST_R], [NEWEST]),
    ("a new line replaces an earlier one in one sort only: asked, the earlier line as it stood until answered",
     {"said.md": SAID + OLDEST, "round-1/stands.md": A, "round-2/stands-a.md": stands([OLDEST_W], [], [NEWEST_R]),
      "round-2/stands-b.md": stands([OLDEST_W], [], [])},
     True, "round-2", [f"Question: {Q_OLDEST}"], [REPLACE], [OLDEST_W, NEWEST], [NEWEST_R]),
    ("that move answered: applied",
     {"said.md": SAID + OLDEST, "round-1/stands.md": A, "round-2/stands-a.md": stands([OLDEST_W], [], [NEWEST_R]),
      "round-2/stands-b.md": stands([OLDEST_W], [], []),
      "round-2/decisions.md": decisions(f"answered: {REPLACE}", question=Q_OLDEST)},
     True, "round-2", [], [], [OLDEST_W, NEWEST_R], [NEWEST]),
    ("a Term in an earlier want, from an earlier entry: not asked again; one in a new want: asked",
     {"said.md": SAID + SYNC, "round-1/stands.md": A.replace("Terms: cloud, sync", "Terms: cloud, sync, colour"),
      "round-2/stands-a.md": stands([SYNC_W], [], []), "round-2/stands-b.md": stands([SYNC_W], [], [])},
     True, "round-2", [f"Question: {Q_SYNC_LIST}"], [NOT_RULED], ["Terms: cloud, colour\n"], ["Terms: cloud, sync"]),
    ("a draft that doesn't place a new line: FAIL",
     {"said.md": SAID + LIST, "round-1/stands.md": A, "round-2/stands-a.md": stands([LIST_W], [], []),
      "round-2/stands-b.md": stands([], [], [])},
     True, "round-2", "FAIL", [], ["is in no section"], []),
    ("no sorts while a line is new: FAIL",
     {"said.md": SAID + LIST, "round-1/stands.md": A}, False, "round-2", "FAIL", [], ["new since the earlier round"], []),
]
FAILS = [
    ("a draft missing an owner line", A.replace(NEWEST + "\n", ""), "is in no section of stands.md"),
    ("a draft with a line under both Wants and Replaced", A.replace(BETTER, BETTER + "\n" + COLOUR_W), "under both ## Wants and ## Replaced"),
    ("a draft not in the form", A.replace("## Replaced", "## Moved"), "not Wants, Ruled out, Replaced"),
]


def run(root, b, extra, write=True):
    files = {"said.md": SAID, "round-1/stands-a.md": A, "round-1/stands-b.md": b, **extra}
    for name, text in files.items():
        p = os.path.join(root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    rnd = os.path.join(root, "round-1")
    args = [os.path.join(rnd, "stands-a.md"), os.path.join(rnd, "stands-b.md")]
    if any(k.startswith("round-0/") for k in extra):
        args += ["--keep", os.path.join(root, "round-0", "stands.md")]
    if write:
        args += ["--write", os.path.join(rnd, "stands.md")]
    p = subprocess.run([sys.executable, COMPARE] + args, capture_output=True, text=True)
    out = os.path.join(rnd, "stands.md")
    if not os.path.isfile(out):
        return p, None
    with open(out, encoding="utf-8") as f:
        return p, f.read()


class TestCompareStands(unittest.TestCase):
    def test_rows(self):
        for row, b, extra, printed, picks, has, lacks in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                p, merged = run(root, b, extra)
                lines = p.stdout.splitlines()
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                n = sum(l.startswith(("DISAGREE ", "CONFLICT ")) for l in lines)
                self.assertEqual(lines[-1], f"DISAGREEMENTS: {n}")
                self.assertEqual([l for l in lines if l.startswith(("Question: ", "Asked: "))], printed, p.stdout)
                self.assertEqual(n, sum(l.startswith("Question: ") for l in printed))
                self.assertEqual([l[len("Pick: "):] for l in lines if l.startswith("Pick: ")], picks, p.stdout)
                whys = [l for l in lines if l.startswith("Why: ")]
                self.assertEqual(len(whys), n)
                for w in whys:
                    self.assertTrue(w.endswith(" Nothing changes until you answer."), w)
                # the merge: A as it is, less what it lacks and with what it has
                for h in has:
                    self.assertIn(h, merged)
                for l in lacks:
                    self.assertNotIn(l, merged)
                if not has and not lacks:
                    self.assertEqual(merged, A)

    def test_a_draft_that_fails_is_not_compared(self):
        for row, b, want in FAILS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                p, merged = run(root, b, {})
                lines = p.stdout.splitlines()
                self.assertEqual(p.returncode, 1)
                self.assertTrue(lines[0].startswith("FAIL ") and "stands-b.md: " in lines[0], p.stdout)
                self.assertTrue(any(want in l for l in lines), p.stdout)
                self.assertEqual(lines[-1], f"FAILS: {len(lines) - 1}")
                self.assertIsNone(merged)

    def test_a_real_clean(self):
        """The two sorts a Clean made on the owner's approved round (December 7th, 2026), seven questions open: each
        line the approved board traces stays a want, the one rule-out only one sort gave isn't written, and only an
        answer moves a line."""
        src = os.path.join(HERE, "fixtures", "feedling-clean")
        # as made, with said.md as it is: sort a placed neither note, sort b only the second, so both FAIL
        p = subprocess.run([sys.executable, COMPARE, os.path.join(src, "round-2", "stands-a.md"),
                            os.path.join(src, "round-2", "stands-b.md"), "--said", os.path.join(src, "said.md")],
                           capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.splitlines()[-1]), (1, "FAILS: 3"), p.stdout)
        self.assertTrue(all("said.md's note" in l for l in p.stdout.splitlines()[:-1]), p.stdout)
        kept = ["Unread count beside every feed and folder", "List view: headlines only", "Expanded view: whole items",
                "Starred items", "Mobile version (2006), apps (2008, 2010)",
                "an option in hamburger menu to default to either opening the article in the reader or in a browswer"]
        for answered in (False, True):
            with self.subTest(answered=answered), tempfile.TemporaryDirectory() as root:
                for d in ("round-1", "round-2"):
                    os.makedirs(os.path.join(root, d))
                for f in ("said.md", "round-1/board.md", "round-2/stands-a.md", "round-2/stands-b.md", "round-2/decisions.md"):
                    with open(os.path.join(src, f), encoding="utf-8") as i, open(os.path.join(root, f), "w", encoding="utf-8") as o:
                        text = i.read()
                        if f == "said.md":
                            # these sorts were made when a call's note was read as part of its line (test_notes has
                            # the rule since): said.md is read here as they read it, the note joined to its call
                            text = text.replace('; note: "', ' / note: "')
                        if answered and f.endswith("decisions.md"):  # Q10 answered with its stored pick
                            head, _, tail = text.partition("### Q10")
                            text = head + "### Q10" + tail.replace("Status: open", f"Status: answered: {REPLACE}", 1)
                        o.write(text)
                rnd = os.path.join(root, "round-2")
                p = subprocess.run([sys.executable, COMPARE, os.path.join(rnd, "stands-a.md"), os.path.join(rnd, "stands-b.md"),
                                    "--keep", os.path.join(root, "round-1", "stands.md"), "--write", os.path.join(rnd, "stands.md")],
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                with open(os.path.join(rnd, "stands.md"), encoding="utf-8") as f:
                    merged = f.read()
                wants, _, rest = merged.partition("## Ruled out")
                ruled_out, _, replaced = rest.partition("## Replaced")
                # then the thing only one sort rules out on "Just me" (phone and tablet apps: on the approved screens),
                # and one Term found in a standing want's own words (folder)
                picks = [STILL, STILL, STILL, STILL, REPLACE, RULES, STILL, NOT_RULED, NOT_RULED]
                asked = ["Q8", "Q9", "Q10", "Q11", "Q12", "Q13", "Q14"]
                if answered:
                    del picks[2], asked[2]
                self.assertEqual(sum(l.startswith("CONFLICT ") for l in lines), 1, p.stdout)
                self.assertIn('Question: Does "Just me" rule out Phone and tablet apps?', lines)
                # the leak: that sort's "app, apps" never join the other sort's sharing entry
                sharing = next(l for l in ruled_out.splitlines()[ruled_out.splitlines().index(
                    next(x for x in ruled_out.splitlines() if x.startswith("- Sharing with anyone else:"))) + 1:])
                self.assertNotRegex(sharing, r"\bapps?\b")
                self.assertNotIn("Phone and tablet apps", ruled_out)
                self.assertIn('Question: Does "Folders for feeds" rule out Folders for feeds, which "Unread count beside '
                              'every feed and folder" asks for?', lines)
                # "folder" leaves the entry while the question is open: an unread count asks for it
                self.assertIn("  Terms: folders, feed folder, feed folders, folder tree, nested feeds\n", merged)
                self.assertEqual([l[6:] for l in lines if l.startswith("Pick: ")], picks, p.stdout)
                self.assertEqual([l[7:] for l in lines if l.startswith("Asked: ")], asked, p.stdout)
                for q in kept:
                    moved = answered and q.startswith("Expanded")
                    self.assertEqual(f'"{q}"' in wants, not moved, q)
                    self.assertEqual(f'- "{q}"' in replaced, moved, q)
                self.assertNotIn("Finding feeds by searching", ruled_out)
                self.assertIn('- "Share items"', replaced)  # both sorts agree: not a question

    def test_incremental(self):
        """A revision sorts only what is new since the earlier round's stands.md: every earlier entry carried as it
        stood, answers applied, the two sorts read on the new lines and on an earlier line only where a new line
        replaces it, and no question asked again about a line nothing new touches."""
        for row, files, drafts, at, printed, picks, has, lacks in INCREMENTAL:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                for name, text in files.items():
                    p = os.path.join(root, name)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(text)
                rnd = os.path.join(root, at)
                os.makedirs(rnd, exist_ok=True)
                keep = ["--keep", os.path.join(root, f"round-{int(at[-1]) - 1}", "stands.md")]
                new = subprocess.run([sys.executable, COMPARE, "--new", rnd] + keep, capture_output=True, text=True)
                args = [os.path.join(rnd, f"stands-{x}.md") for x in "ab"] if drafts else []
                p = subprocess.run([sys.executable, COMPARE] + args + keep + ["--write", os.path.join(rnd, "stands.md")],
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                if printed == "FAIL":
                    self.assertEqual(p.returncode, 1, p.stdout)
                    self.assertTrue(any(l.startswith("FAIL ") for l in lines) and lines[-1].startswith("FAILS: "), p.stdout)
                    self.assertTrue(any(h in l for h in has for l in lines), p.stdout)
                    self.assertFalse(os.path.isfile(os.path.join(rnd, "stands.md")))
                    continue
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertEqual(new.stdout.splitlines()[-1], f"NEW: {sum(1 for l in new.stdout.splitlines() if l.startswith('NEW ('))}")
                if not drafts:
                    self.assertEqual(new.stdout, "NEW: 0\n")
                self.assertEqual([l for l in lines if l.startswith(("Question: ", "Asked: "))], printed, p.stdout)
                self.assertEqual([l[len("Pick: "):] for l in lines if l.startswith("Pick: ")], picks, p.stdout)
                n = sum(l.startswith(("DISAGREE ", "CONFLICT ")) for l in lines)
                self.assertEqual(lines[-1], f"DISAGREEMENTS: {n}")
                with open(os.path.join(rnd, "stands.md"), encoding="utf-8") as f:
                    merged = f.read()
                for h in has:
                    self.assertIn(h, merged)
                for l in lacks:
                    self.assertNotIn(l, merged)

    def test_notes(self):
        """A call's `; note: "<note>"` is a line of its own, with the call's where: a sort that leaves it out FAILs,
        and one note given on two calls is one line twice: what one sort rules out on the first and the other on the
        second is a thing both rule out, written once."""
        w1, w2 = "decision page, December 6th, 2026, owner, Q2 picked", "decision page, December 6th, 2026, owner, Q3 picked"
        note = "Only I will ever use it, here."
        said = SAID.replace("\n\n## Dropped", f'\n- ({w1}) "Keep it plain"; note: "{note}"\n- ({w2}) "Nothing extra"; note: '
                                              f'"{note}"\n\n## Dropped')
        calls = [f'- Plain: "Keep it plain" ({w1})', f'- Nothing extra: "Nothing extra" ({w2})']
        notes = [f'- Only the owner, here: "{note}" ({w1})', f'- Only the owner, here: "{note}" ({w2})']
        server = '- A server: "{n}" ({w})\n  Terms: server, servers, hosting'
        sign_in = '- Sign-in: "{n}" ({w})\n  Terms: sign-in, sign in, accounts'
        a_calls = stands([NEWEST, LAPTOP_W, BETTER] + calls, [LAPTOP_RULED, LABELS_RULED, STREAKS], [COLOUR_R, LABEL_R])
        both = a_calls.replace(calls[1], calls[1] + "\n" + "\n".join(notes))
        a = both.replace(STREAKS, STREAKS + "\n" + server.format(n=note, w=w1) + "\n" + sign_in.format(n=note, w=w2))
        b = both.replace(STREAKS, STREAKS + "\n" + sign_in.format(n=note, w=w1) + "\n" + server.format(n=note, w=w2))
        one = both.replace(STREAKS, STREAKS + "\n" + server.format(n=note, w=w1))
        rows = [
            ("both sorts place the calls and not their notes", a_calls, a_calls, "FAIL", ["said.md's note"]),
            ("both place the notes as wants", both, both, [], [notes[0], notes[1]]),
            ("one note on two calls, each sort ruling out the same two things on different calls", a, b, [],
             ["- A server: ", "- Sign-in: "]),
            ("one sort rules out a thing on the note, the other nowhere", one, both,
             [f'Question: Does "{note}" rule out A server?'], []),
        ]
        for row, da, db, printed, has in rows:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                files = {"said.md": said, "round-1/stands-a.md": da, "round-1/stands-b.md": db}
                for name, text in files.items():
                    os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                    with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                        f.write(text)
                rnd = os.path.join(root, "round-1")
                p = subprocess.run([sys.executable, COMPARE, os.path.join(rnd, "stands-a.md"),
                                    os.path.join(rnd, "stands-b.md"), "--write", os.path.join(rnd, "stands.md")],
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                if printed == "FAIL":
                    self.assertEqual(p.returncode, 1, p.stdout)
                    self.assertEqual(lines[-1], "FAILS: 4", p.stdout)
                    self.assertTrue(all(has[0] in l for l in lines[:-1]), p.stdout)
                    continue
                self.assertEqual([l for l in lines if l.startswith("Question: ")], printed, p.stdout)
                with open(os.path.join(rnd, "stands.md"), encoding="utf-8") as f:
                    merged = f.read()
                for h in has:
                    self.assertEqual(merged.count(h), 1, (h, merged))
        # a revision: an earlier stands.md that placed the calls and not their notes leaves the notes new
        with tempfile.TemporaryDirectory() as root:
            for name, text in {"said.md": said, "round-1/stands.md": a_calls}.items():
                os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write(text)
            os.makedirs(os.path.join(root, "round-2"))
            p = subprocess.run([sys.executable, COMPARE, "--new", os.path.join(root, "round-2"), "--keep",
                                os.path.join(root, "round-1", "stands.md")], capture_output=True, text=True)
            self.assertEqual(p.stdout, f'NEW ({w1}) "{note}"\nNEW ({w2}) "{note}"\nNEW: 2\n')

    def test_tech_design(self):
        """Words about how or where the app is built or runs (owner, December 8th, 2026) go under a last section,
        `## For the tech design`, which places their line: never a want, nothing ruled out on them. Two sorts that
        place them there agree; one that keeps them a want against one that puts them there is asked, held for the
        tech design until answered, and the answer moves them; a sort that has them under both FAILs."""
        w = "decision page, December 6th, 2026, owner, Q2 picked"
        note = "Make it a web page I open from my desktop."
        said = SAID.replace("\n\n## Dropped", f'\n- ({w}) "Keep it plain"; note: "{note}"\n\n## Dropped')
        call = f'- Plain: "Keep it plain" ({w})'
        base = stands([NEWEST, LAPTOP_W, BETTER, call], [LAPTOP_RULED, LABELS_RULED, STREAKS], [COLOUR_R, LABEL_R])
        tech_line = f'- "{note}" ({w})'
        tech = base + f"\n## For the tech design\n{tech_line}\n"
        want_line = f'- A web page: "{note}" ({w})'
        want = base.replace(call, call + "\n" + want_line)
        question = f'Question: Is "{note}" about how the app is built or runs, for the tech design, rather than about what it does?'
        answered = decisions("answered: No, it's about what the app does\nDecided: December 8th, 2026",
                             "Yes, it's for the tech design", question[len("Question: "):])
        rows = [  # (row, draft a, draft b, decisions.md, printed Question lines, picks, stands.md has, lacks)
            ("both sorts place the note for the tech design", tech, tech, None, [], [], [tech_line], [want_line]),
            ("one sort keeps it a want, the other for the tech design: asked, held for the tech design", tech, want, None,
             [question], ["Yes, it's for the tech design"], [tech_line], [want_line]),
            ("answered about what the app does: the other sort's want", tech, want, answered, [], [], [want_line],
             ["## For the tech design"]),
        ]
        for row, da, db, dec_text, printed, picks, has, lacks in rows:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                files = {"said.md": said, "round-1/stands-a.md": da, "round-1/stands-b.md": db}
                if dec_text:
                    files["round-1/decisions.md"] = dec_text
                for name, text in files.items():
                    os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                    with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                        f.write(text)
                rnd = os.path.join(root, "round-1")
                p = subprocess.run([sys.executable, COMPARE, os.path.join(rnd, "stands-a.md"),
                                    os.path.join(rnd, "stands-b.md"), "--write", os.path.join(rnd, "stands.md")],
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertEqual([l for l in lines if l.startswith("Question: ")], printed, p.stdout)
                self.assertEqual([l[len("Pick: "):] for l in lines if l.startswith("Pick: ")], picks, p.stdout)
                with open(os.path.join(rnd, "stands.md"), encoding="utf-8") as f:
                    merged = f.read()
                for h in has:
                    self.assertIn(h, merged)
                for l in lacks:
                    self.assertNotIn(l, merged)
                if tech_line in has:  # the section comes last
                    self.assertTrue(merged.rstrip().endswith(f"## For the tech design\n{tech_line}"), merged)
        # a sort with the note under Wants and under For the tech design FAILs, and nothing is compared
        with tempfile.TemporaryDirectory() as root:
            files = {"said.md": said, "round-1/stands-a.md": tech,
                     "round-1/stands-b.md": want + f"\n## For the tech design\n{tech_line}\n"}
            for name, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                with open(os.path.join(root, name), "w", encoding="utf-8") as f:
                    f.write(text)
            rnd = os.path.join(root, "round-1")
            p = subprocess.run([sys.executable, COMPARE, os.path.join(rnd, "stands-a.md"), os.path.join(rnd, "stands-b.md"),
                                "--write", os.path.join(rnd, "stands.md")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stdout)
            self.assertIn("## Wants quotes words kept for the tech design", p.stdout)
            self.assertFalse(os.path.exists(os.path.join(rnd, "stands.md")))

    def test_usage(self):
        for args in (["one.md"], ["--new", "r", "a.md", "b.md"], ["--write", "s.md"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, COMPARE] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
