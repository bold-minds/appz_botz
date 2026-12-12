# address-review test results

## Model: Opus, from one replay of a real review round (not conclusive)

Pick: Opus. The owner, after reading the comparison: "I don't think Sonnet is worth it here".

Compared: Sonnet 5.5 and Opus 5.5, both at high effort, replaying the owner's second review round of a Feedling task (three line comments), graded against what Opus wrote in the real round. The case, runner and grader were in pull request #8, closed unmerged; none of it is in this repo.

What decided it: both passed every graded check (sort, cause, skill change, reply form), but Sonnet judged worse. Its skill rule was held by a wording test where a script check was needed, and its fix for a pluralisation comment picked a new library (`intl-messageformat`) where the platform's own `Intl.PluralRules` does it. Two of Sonnet's three runs timed out at 20 minutes, inside the unit-suite step. Cost: the real round ran on Opus for $4.88; in the replay, Sonnet's finished trial cost $0.67 and Opus's about $3 (estimated from its tokens, not recorded).

One trial per model that finished: not conclusive.
