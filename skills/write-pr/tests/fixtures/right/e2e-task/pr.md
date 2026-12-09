M1 T4: add and show

This adds the one e2e test of the add-and-show flow, written last once every scenario works: a person adds cup twice and shows the counts, running the installed command each time. No app code changes.

## What it does
- `tally add cup`, twice, then `tally show` run from the installed command, as a person does.

## What's new
- **commands** (`flows/journey_test.go`): the e2e test runs the installed `tally` in a temporary home folder.

## Tests
0 behavior tests, 0 units.
- `TestAddTwiceThenShow` travels the flow add-and-show through 01-1 and 01-2; written after the code, so no red first; green.

## Size
{lines} changed lines, estimate about {estimate}, limit 400.
Left out of the count: nothing.

## Checks
`task validate` passed in {took}s; CI runs the same checks on every pull request.

## Not in this PR
- App code: it does not change.
