# staff-review test results

## Model: Opus, for this session and its reviewer, from address-review's replay (not conclusive)

Pick: Opus, the reviewer subagent at high effort. The owner, after reading the comparison: "I don't think Sonnet is worth it here".

Compared: no staff-review trial was run. The pick rests on address-review's replay of a real review round, Sonnet 5.5 against Opus 5.5 at high effort (`skills/address-review/tests/RESULTS.md`). Step 4 runs address-review in this session, so the session takes its model.

What decided it: both models passed every graded check, but Sonnet judged worse: a wording test where a script check was needed, and a new library (`intl-messageformat`) picked over the platform's `Intl.PluralRules`. Judging what is weird or wrong is the reviewer's whole job. Two of Sonnet's three runs timed out. Opus cost about $4.88 a round.

One trial per model that finished, on another skill: not conclusive.
