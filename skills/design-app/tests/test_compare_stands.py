"""Unit test: scripts/compare-stands.py compares two sorts of what stands line by line, one row per rule: two drafts,
the second changed one way, must print exactly the disagreements that change makes, and --write must give the
stands.md the agreements and picks make. No model; runs in well under a second.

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


def decisions(status):
    return f"""# Decisions: Shelf

## Proposals

## Questions

### Q2
Question: {Q_COLOUR}
Blocks: what stands
Pick: No, the later words replace it
Why: One sort kept it as a want; the other read the later words as replacing it.
Status: {status}
"""


# (row, draft b, {extra files}, the disagreement lines printed (Question lines and Asked lines), what stands.md holds
# that A doesn't, what it lacks that A has)
ROWS = [
    ("agree", A, {}, [], [], []),
    ("other words for what each entry is, and shorter quotes of the same lines",
     A.replace("Every book, newest first:", "All my books:").replace("Printed labels: ", "Labels: ")
      .replace('"Show me every book I own, newest first."', '"every book I own"'), {}, [], [], []),
    ("a Replaced line replaced by another later line",
     A.replace(LABEL_R, LABEL_R.replace('"Forget the labels." (chat', '"Newest first is better than colour." (chat')), {}, [], [], []),
    ("only the Terms differ: not compared, unioned",
     A.replace("Terms: cloud, sync", "Terms: cloud, servers"), {}, [], ["Terms: cloud, sync, servers"], ["Terms: cloud, sync\n"]),
    ("Wants against Replaced: still stand?, Replaced picked",
     A.replace(COLOUR_R + "\n", "").replace(BETTER, BETTER + "\n" + COLOUR_W), {},
     [f"Question: {Q_COLOUR}"], [], []),
    ("ruled out against not: rule out?, ruled out picked",
     A.replace(LAPTOP_RULED + "\n", ""), {}, [f"Question: {Q_LAPTOP}"], [], []),
    ("Wants against Ruled out alone: ask for anything?, Ruled out alone picked",
     A.replace(BETTER, BETTER + "\n" + LABELS_W), {},
     ['Question: Does "Forget the labels." ask for anything besides ruling out Printed labels?'], [], []),
    ("Replaced against Ruled out alone: still stand?, Replaced picked, its Ruled out entry gone",
     A.replace(LABELS_RULED + "\n", "").replace(
         LABEL_R, LABEL_R + '\n- "Forget the labels." (chat, December 6th, 2026, owner): by "Newest first is better than colour." (chat, December 6th, 2026, owner)'), {},
     ['Question: Does "Forget the labels." still stand after "Newest first is better than colour."?'],
     ['- "Forget the labels." (chat'], [LABELS_RULED]),
    ("a question already asked, still open: printed with the question's id",
     A.replace(COLOUR_R + "\n", "").replace(BETTER, BETTER + "\n" + COLOUR_W), {"round-1/decisions.md": decisions("open")},
     [f"Question: {Q_COLOUR}", "Asked: Q2"], [], []),
    ("a question answered with the pick: not printed, the pick stands",
     A.replace(COLOUR_R + "\n", "").replace(BETTER, BETTER + "\n" + COLOUR_W),
     {"round-1/decisions.md": decisions("answered: No, the later words replace it")}, [], [], []),
    ("a question answered otherwise: not printed, the other reading stands",
     A.replace(COLOUR_R + "\n", "").replace(BETTER, BETTER + "\n" + COLOUR_W),
     {"round-1/decisions.md": decisions("answered: Both, colour within each day")}, [], [COLOUR_W], [COLOUR_R]),
    ("the answer's line in said.md isn't sorted",
     A, {"said.md": SAID + '- (decision page, December 8th, 2026, owner, Q2 picked) "No, the later words replace it"\n',
         "round-1/decisions.md": decisions("answered: No, the later words replace it")}, [], [], []),
    ("someone else's line placed by one sort only: kept as placed",
     A.replace(BETTER, BETTER + '\n- Late books: "Could it track late books?" (msg 9, a friend)'), {}, [],
     ['- Late books: "Could it track late books?" (msg 9, a friend)'], []),
    ("someone else's line placed apart by both sorts: asked",
     A.replace(BETTER, BETTER + '\n- Late books: "Could it track late books?" (msg 9, a friend)'),
     {"round-1/stands-a.md": A.replace("## Replaced\n", '## Replaced\n- "Could it track late books?" (msg 9, a friend): by "Forget the labels." (chat, December 6th, 2026, owner)\n')},
     ['Question: Does "Could it track late books?" still stand after "Forget the labels."?'],
     ['- "Could it track late books?" (msg 9, a friend): by'], []),
    ("the earlier round's Terms kept with --keep",
     A, {"round-0/stands.md": A.replace("Terms: label, labels", "Terms: label, labels, sticker")}, [], ["Terms: label, labels, sticker"],
     ["Terms: label, labels\n"]),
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
    if "round-0/stands.md" in extra:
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
        for row, b, extra, printed, has, lacks in ROWS:
            with self.subTest(row), tempfile.TemporaryDirectory() as root:
                p, merged = run(root, b, extra)
                lines = p.stdout.splitlines()
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                n = sum(l.startswith("DISAGREE ") for l in lines)
                self.assertEqual(lines[-1], f"DISAGREEMENTS: {n}")
                self.assertEqual([l for l in lines if l.startswith(("Question: ", "Asked: "))], printed, p.stdout)
                self.assertEqual(n, sum(l.startswith("Question: ") for l in printed))
                for l in lines:
                    if l.startswith("Pick: "):
                        self.assertIn(l[6:], ("No, the later words replace it", "Yes, it rules that out",
                                              "No, it only rules that out"))
                # the merge: A as it is, less what it lacks and with what it has; a disagreement at its pick is A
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

    def test_usage(self):
        p = subprocess.run([sys.executable, COMPARE, "one.md"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
