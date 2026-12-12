# Review: M1 T4, pull request #32, round 1

PR: https://github.com/bold-minds/feedling/pull/32
Head: 9970c9ed8131e9b48b60efe3b4bd0395a2640bbf
State: commented by bold-minds-claude[bot]

## staff-1
Comment: "`2>/dev/null` hides every `cp` failure (a seed that can't be read or written), so a broken seed shows up only as a baffling "Subscribe" where "Subscribed" was expected; it also overrides the image's ENTRYPOINT with a shell wrapper in the program's start path, against line 5's "the app has no hook for tests"."
Where: `compose.yaml:23`, thread line-4892911124
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the entry point now stops with the copy's own error (`set -e`, no `2>/dev/null`); it stays a wrapper because a seed has to be copied before the program starts, and compose.yaml says so. Slip, one-off.

## staff-2
Comment: "the shared program image now creates `/seed` for every build, though compose.yaml:19 says "/seed is not in the app"; a test-only folder sits in the image that would ship."
Where: `Dockerfile:13`, thread line-4892911140
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: /seed is out of the Dockerfile and compose adds it as a volume only the tests use, so the image has no test folder. Slip, one-off.

## staff-3
Comment: "`compose.yaml:4`: the "empty start" recipe (restart, then up --no-recreate) no longer empties anything once `/seed` holds files; `internal/behavior/behavior_test.go:30` and `web/playwright.config.ts:6` still use that recipe without clearing `/seed`, so only the web hooks keep the empty start true, and the README line "each scenario ... on empty data" holds only by their After hook."
Where: the review, commented
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: startWith empties the seed once the program has started, so the empty-start recipe empties on every other restart, the Go test's and the config's included; compose.yaml and the README say so. Slip, one-off.

## staff-4
Comment: "After(clearSeed) is a second `docker compose exec` per scenario that Before already makes (line 13); and the program keeps serving the seeded feeds from `/data` until the next restart, so "no throwaway file is left" is only true of `/seed`."
Where: `web/features/steps/hooks.ts:7`, thread line-4892911150
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the After hook is gone and startWith empties the seed itself (one exec before, one after, only in the scenario that seeds); the README no longer claims more than the seed's. Slip, one-off.

## staff-5
Comment: "startWith runs three `docker compose` calls plus a restart after Before already restarted once (two restarts for 01-4), and it types `feeds` and `items` as `object[]`, so a wrong shape (no web address, no last-read time as the design's feed has) is only found when the program reads it."
Where: `web/features/program.ts:41`, thread line-4892911164
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed in part: feeds are typed as the store's feed (`SeedFeed`) and the seed is one exec, a restart and one exec; the second restart in 01-4 stays, since Before restarts before the Given can seed. Slip, one-off.

## staff-6
Comment: "seeds `items.json`, which the program at this commit never reads (`internal/store/store.go` opens feeds.json alone), so the second seed file and its `items: []` are untested ceremony."
Where: `web/features/program.ts:42`, thread line-4892911172
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: items.json is no longer seeded; the task that reads items adds it. Slip, one-off.

## staff-7
Comment: "the 390 px viewport is set inside the Then, after the page loaded, and neither scenario names a width; the wrap claim holds only at a number the story never says."
Where: `web/features/steps/01-3-topic-feeds.ts:28`, thread line-4892911186
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the behavior project runs at 390 px in playwright.config.ts (the app is phone-first, the stories name no width), not inside a step. Slip, one-off.

## staff-8
Comment: "the `1` for The Go Blog is vacuous (any row is at least one line), and the `cut` check (scrollWidth > clientWidth, ellipsis) at lines 44-50 can't fail for a block element with normal wrapping, so only the Go Weekly and Dave Cheney line counts do any checking."
Where: `web/features/steps/01-3-topic-feeds.ts:31`, thread line-4892911201
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the Go Blog's count and the cut check are gone; the two long descriptions' several-line check is what proves the wrap. Slip, one-off.

## staff-9
Comment: "the prop `topic` (an id) is renamed `id` while line 6 names the found object `topic`, so `topic` means the id in the page and the object in the component."
Where: `web/src/components/TopicFeeds.svelte:5`, thread line-4892911215
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the prop is `id` and `topic` is the topic found, in the page and the component. Slip, one-off.

## staff-10
Comment: "Subscribe is a live button that does nothing (no handler, no `type`), and all 19 buttons share one accessible name with no feed in it, so a screen-reader user can't tell which feed one subscribes to."
Where: `web/src/components/TopicFeeds.svelte:43`, thread line-4892911227
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: Subscribe has `type="button"` and the name "Subscribe to <feed>"; it still does nothing, as the story and README say, until the task that subscribes. Slip, one-off.

## staff-11
Comment: "a topic address Feedling doesn't have shows a "Feedling doesn't have that topic." screen with a 200, but the Router's (a) and the README say an unknown address shows All items; the same change that adds `/browse/<id>` also quietly narrows the catch-all."
Where: `web/src/components/TopicFeeds.svelte:11`, thread line-4892911236
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: an address Feedling doesn't have now shows All items, as the Router's (a) says; the topic-not-found screen is gone and the unit test says so. Slip, one-off.

## staff-12
Comment: "the wrap test asserts class names (`wrap-break-word`, no `truncate`), which is the implementation and not the wrapping; the real check is in the browser-driven behavior test, and the first test's whole-DOM snapshot (line 20 of it) repeats its explicit assertions and breaks on any class change."
Where: `web/src/components/TopicFeeds.test.ts:68`, thread line-4892911248
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed in part: the class-name wrap test is gone (the 01-3 behavior test checks the wrapping); the snapshot stays, since astro.md R8 asks for one of what a component renders. Slip, one-off.

## staff-13
Comment: "`topic ?? ""` is a branch that can't happen for a `[topic]` route, and the page title is the fixed "Topic" rather than the topic's name."
Where: `web/src/pages/browse/[topic].astro:10`, thread line-4892911263
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed in part: `topic ?? ""` is gone; the title stays "Topic", since the topic's name comes from the program and the page has it only in the browser. Slip, one-off.

## staff-14
Comment: "only checks that some island loads TopicFeeds.svelte, so a page that passes `topic=""` or the wrong param still passes; the comment on line 20 defers the param to the behavior test."
Where: `web/tests/pages/browse/[topic].test.ts:22`, thread line-4892911276
Kind: fix
Cause: slip: write-code one-off
Change: none
Reply: Fixed: the test now gives the island a client renderer and checks its props hold the address's topic id. Slip, one-off.
