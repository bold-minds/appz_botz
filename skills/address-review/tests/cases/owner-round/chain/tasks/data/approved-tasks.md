# Tasks: Feedling, Milestone 1: Follow feeds and read them

## Tasks

### T1: foundation
Builds: the Feedling program and the Feedling site install and start as the tech design says (one Go program at its own address, Astro's program answering at the site's address), the behavior-test setup ready (playwright-bdd on a headless browser, Playwright's webServer starting both programs), and one behavior test that opens the app at its address
Behavior tests:
- `foundation` in `web/features/foundation.feature`: foundation
Components: `Routes` in `Feedling program`, `Router` in `Web app`
Lines: about 180
Waits on: nothing

### T2: 01-1: the first screen
Builds: the godog runner for what the Feedling program alone serves (it starts the program on throwaway data files, and later tasks' program behavior tests use it), Store reads feeds.json when Feedling starts (none the first time), Subscriptions answers Feeds(), and Routes answers GET /api/feeds with your feeds and the unread total, and turns away a call that doesn't come from the site's address; the web app's feeds.list call and the feeds held in App state, the address of All items (an address it doesn't know shows All items), and the No feeds yet screen: "Welcome to Feedling", "Pick a few feeds to start reading." and one Browse feeds button
Behavior tests:
- `01-1` in `web/features/01-1-first-screen.feature`: 01-1
Components: `Routes` in `Feedling program`, `Subscriptions` in `Feedling program`, `Store` in `Feedling program`, `Router` in `Web app`, `Screens` in `Web app`, `App state` in `Web app`, `API client` in `Web app`
Lines: about 750
Waits on: T1

### T3: 01-2: the topics
Builds: the six topics and their feeds that come with the app (with the counts the story shows, each feed with its name, one line and web address), and GET /api/topics with whether you have each feed; the web app's topics.list call and the topics held in App state, the address of Browse feeds and its screen showing each topic with its feed count, opened by the first screen's Browse feeds button
Behavior tests:
- `01-2` in `web/features/01-2-topics.feature`: 01-2
Components: `Subscriptions` in `Feedling program`, `Routes` in `Feedling program`, `Router` in `Web app`, `Screens` in `Web app`, `App state` in `Web app`, `API client` in `Web app`
Lines: about 680
Waits on: T1, T2

### T4: 01-3, 01-4: a topic's feeds, and a feed you have already
Builds: the address of a topic and its screen: each feed with its name, its one line wrapping onto several lines instead of being cut off, and a Subscribe button; a feed you have shows "Subscribed" in place of Subscribe; and the way for tests to start Feedling with throwaway feeds.json and items.json already holding feeds
Behavior tests:
- `01-3` in `web/features/01-3-topic-feeds.feature`: 01-3
- `01-4` in `web/features/01-3-topic-feeds.feature`: 01-4
Components: `Router` in `Web app`, `Screens` in `Web app`, `App state` in `Web app`
Lines: about 520
Waits on: T1, T2, T3

### T5: 01-5: subscribe and wait, part 1 of 3
Builds: Feed reader fetches a feed's web address and reads its RSS or Atom into items (title, summary, link, time), a setting that points the program at a local copy of feed sites for tests, and that local copy (mmock in Docker Compose, its mocks answering with saved feed files by host and path, slowly, not at all, or with half a feed)
Behavior tests:
- `01-5, part 1 of 3` in `internal/behavior/01-5-feed-reader.feature`: 01-5
Components: `Feed reader` in `Feedling program`
Lines: about 430
Waits on: T1, T2

### T6: 01-5: subscribe and wait, part 2 of 3
Builds: Store saves feeds and items, each file written whole to a new file that then takes the old one's place, and reads items.json when Feedling starts; Subscriptions adds a topic's feed (fetching it first, then saving the feed and its items together) and Routes answers POST /api/feeds with 201 and the items it brought, 409 when you have it and 422 for a feed not in the topics
Behavior tests:
- `01-5, part 2 of 3` in `internal/behavior/01-5-subscribe-call.feature`: 01-5
Components: `Store` in `Feedling program`, `Subscriptions` in `Feedling program`, `Routes` in `Feedling program`
Lines: about 640
Waits on: T1, T2, T3, T5

### T7: 01-5: subscribe and wait, part 3 of 3
Builds: the web app's feeds.create call, Subscribe as an action in App state, and the Subscribing wait ("Subscribing to The Go Blog", "Fetching its items from go.dev") shown from the tap on Subscribe until the answer
Behavior tests:
- `01-5` in `web/features/01-5-subscribe-wait.feature`: 01-5
Components: `Screens` in `Web app`, `App state` in `Web app`, `API client` in `Web app`
Lines: about 370
Waits on: T1, T2, T3, T4, T5, T6

### T8: 01-6: items arrive and stay, part 1 of 2
Builds: Reading puts every feed's items in one stream, newest first, and counts each feed's unread items and the total, Store keeps them, and Routes answers GET /api/items and GET /api/feeds with the counts
Behavior tests:
- `01-6, part 1 of 2` in `internal/behavior/01-6-items-call.feature`: 01-6
Components: `Reading` in `Feedling program`, `Routes` in `Feedling program`, `Store` in `Feedling program`
Lines: about 415
Waits on: T1, T2, T6

### T9: 01-6: items arrive and stay, part 2 of 2
Builds: the web app's items.list call, the items and counts held in App state, All items in list view (each headline with its feed name), and the hamburger menu on the logo line, at the right, listing each feed with its unread count; the items arrive in All items when the wait ends
Behavior tests:
- `01-6` in `web/features/01-6-items-arrive.feature`: 01-6
Components: `Screens` in `Web app`, `App state` in `Web app`, `API client` in `Web app`
Lines: about 410
Waits on: T1, T2, T7, T8

### T10: 01-7, 01-8: items stay, and a feed that can't be fetched
Builds: 01-7 builds nothing 01-6 doesn't (the feeds and items 01-6 saves are the ones read back when Feedling starts, and the same stream and counts show them); Feed reader and Subscriptions turn a feed that won't load into an error for that feed alone and save nothing; Routes answers 502 `site_unreachable` and 500 `not_saved` in the one error shape; the Subscribing screen says the feed couldn't be fetched and goes back to the topic, with the feed not added
Behavior tests:
- `01-7` in `web/features/01-7-items-stay-and-feed-cant-be-fetched.feature`: 01-7
- `01-8` in `web/features/01-7-items-stay-and-feed-cant-be-fetched.feature`: 01-8
Components: `Routes` in `Feedling program`, `Subscriptions` in `Feedling program`, `Feed reader` in `Feedling program`, `Screens` in `Web app`, `App state` in `Web app`
Lines: about 410
Waits on: T1, T5, T6, T7, T9

### T11: 02-1, 02-2: all feeds in one stream, and the menu's counts
Builds: each headline in All items shows its age ("1 hour ago"), and a headline longer than the line wraps onto several lines instead of being cut off; the hamburger menu shows All items at the left with the unread total beside it, above each feed with its count
Behavior tests:
- `02-1` in `web/features/02-1-all-feeds.feature`: 02-1
- `02-2` in `web/features/02-1-all-feeds.feature`: 02-2
Components: `Screens` in `Web app`, `App state` in `Web app`
Lines: about 360
Waits on: T1, T4, T9

### T12: 02-3: read as it scrolls out of view, part 1 of 2
Builds: Reading marks an item read (ChangeItem), the counts fall, Store saves the mark, and Routes answers PATCH /api/items/{id} with 200, 404, 422 and 500 `not_saved`
Behavior tests:
- `02-3, part 1 of 2` in `internal/behavior/02-3-read-call.feature`: 02-3
Components: `Reading` in `Feedling program`, `Routes` in `Feedling program`, `Store` in `Feedling program`
Lines: about 370
Waits on: T1, T8

### T13: 02-3: read as it scrolls out of view, part 2 of 2
Builds: Read tracker watches each headline and tells App state when it has left view, App state sends the read marks a few at a time (sending again those that failed), the web app's items.change call, and the menu's counts falling
Behavior tests:
- `02-3` in `web/features/02-3-read-on-scroll.feature`: 02-3
Components: `Read tracker` in `Web app`, `App state` in `Web app`, `API client` in `Web app`, `Screens` in `Web app`
Lines: about 425
Waits on: T1, T9, T11, T12

### T14: 02-4, 02-5, 02-6: read marks kept, no items yet, scrolling back
Builds: 02-4 builds nothing 02-3 doesn't (the read mark 02-3 saves is the one read back when Feedling starts); Refresher reads every feed again when Feedling starts and every 30 minutes (a refresh that fails waits for the next one), Subscriptions refreshes each feed on its own, and a feed with no items yet adds no headlines to All items; Read tracker stops watching a headline once it counted as read, so coming back into view marks nothing and the counts do not change
Behavior tests:
- `02-4` in `web/features/02-4-kept-no-items-scroll-back.feature`: 02-4
- `02-5` in `web/features/02-4-kept-no-items-scroll-back.feature`: 02-5
- `02-6` in `web/features/02-4-kept-no-items-scroll-back.feature`: 02-6
Components: `Refresher` in `Feedling program`, `Subscriptions` in `Feedling program`, `Read tracker` in `Web app`, `Screens` in `Web app`
Lines: about 480
Waits on: T1, T6, T9, T13

### T15: 03-1, 03-2, 03-3, 03-4: open a headline, Read article, close and hand over
Builds: tapping a headline opens it in place showing its summary (wrapping instead of being cut off) and Read article, the other headlines staying headlines only; App state holds which headline is open; Read article opens the item's web address in a new browser tab, and where the browser blocks the tab the item stays open in Feedling; tapping the open headline again closes it back to its headline, and tapping another headline closes the open one and opens that one (one change to which headline is open: a tap clears it when it is the open one, and replaces it when it is another)
Behavior tests:
- `03-1` in `web/features/03-1-open-a-headline.feature`: 03-1
- `03-2` in `web/features/03-1-open-a-headline.feature`: 03-2
- `03-3` in `web/features/03-1-open-a-headline.feature`: 03-3
- `03-4` in `web/features/03-1-open-a-headline.feature`: 03-4
Components: `Screens` in `Web app`, `App state` in `Web app`
Lines: about 550
Waits on: T1, T9

### T16: e2e: first-feed
Builds: the `first-feed` journeys, written last once the code exists: the first subscription, a feed you already have, the feed kept after closing and opening, a feed that can't be fetched, and Feedling that can't be reached, with the one chaos test
E2E tests:
- `first-feed goes from no feeds to the first items` in `web/e2e/journeys-first-feed.spec.ts`: `first-feed` through 01-1, 01-2, 01-3, 01-5, 01-6; point 01-1, 01-2, 01-3, 01-6
- `first-feed shows Subscribed on a feed you have, even one added in another tab` in `web/e2e/journeys-first-feed.spec.ts`: `first-feed` through 01-3, 01-4; point 01-4; recovers `already_subscribed`
- `first-feed keeps the feed and its items after closing and opening` in `web/e2e/journeys-first-feed.spec.ts`: `first-feed` through 01-5, 01-6, 01-7; point 01-7
- `first-feed gets on after a feed can't be fetched` in `web/e2e/journeys-first-feed.spec.ts`: `first-feed` through 01-3, 01-8, 01-5, 01-6; point 01-8; recovers 01-8, (3), (g), (h), (j), (l), `site_unreachable`
- `first-feed gets on after Feedling can't be reached` in `web/e2e/journeys-first-feed.spec.ts`: `first-feed` through 01-3, 01-5, 01-6; point 01-5; recovers (1), (c), (e), (f)
Chaos tests:
- `chaos: the feed site cuts off its answer while subscribing, "the feed can't be fetched"` in `web/e2e/chaos-first-feed.spec.ts`: 01-8
Components: `Screens` in `Web app`, `Routes` in `Feedling program`, `Subscriptions` in `Feedling program`
Lines: about 370
Waits on: T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15

### T17: e2e: read-all-items, open-a-headline
Builds: the `read-all-items` and `open-a-headline` journeys, written last once the code exists, with the recoveries: an address Feedling doesn't know, a read mark that can't be saved, a refresh that fails, a blocked new tab, and a headline that has gone
E2E tests:
- `read-all-items lands on All items from an address Feedling doesn't know` in `web/e2e/journeys-reading.spec.ts`: `read-all-items` through 02-1, 02-2; point 02-1, 02-2; recovers (a), `invalid`
- `read-all-items marks headlines read as they scroll out of view and one not yet scrolled past is still not read` in `web/e2e/journeys-reading.spec.ts`: `read-all-items` through 02-2, 02-3; point 02-3; recovers (b)
- `read-all-items sends a read mark again after a save fails and keeps it after closing and opening` in `web/e2e/journeys-reading.spec.ts`: `read-all-items` through 02-3, 02-4; point 02-4; recovers (2), (d), (k), `not_saved`
- `read-all-items leaves a read headline read when you scroll back` in `web/e2e/journeys-reading.spec.ts`: `read-all-items` through 02-3, 02-6; point 02-6
- `read-all-items shows headlines for a feed once its next refresh works` in `web/e2e/journeys-reading.spec.ts`: `read-all-items` through 02-1, 02-5; point 02-5; recovers (i)
- `open-a-headline opens its summary and then the whole article` in `web/e2e/journeys-open.spec.ts`: `open-a-headline` through 03-1, 03-2; point 03-1
- `open-a-headline gets on when the browser blocks the new tab` in `web/e2e/journeys-open.spec.ts`: `open-a-headline` through 03-1, 03-2; point 03-2; recovers (5)
- `open-a-headline closes by tapping it again` in `web/e2e/journeys-open.spec.ts`: `open-a-headline` through 03-1, 03-3; point 03-3
- `open-a-headline hands over to another headline and gets on when one has gone` in `web/e2e/journeys-open.spec.ts`: `open-a-headline` through 03-1, 03-4; point 03-4; recovers `not_found`
Components: `Screens` in `Web app`, `Read tracker` in `Web app`, `Reading` in `Feedling program`
Lines: about 450
Waits on: T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15

## Failures
- 01-8: recovered by `first-feed gets on after a feed can't be fetched`
- (1): recovered by `first-feed gets on after Feedling can't be reached`
- (2): recovered by `read-all-items sends a read mark again after a save fails and keeps it after closing and opening`
- (3): recovered by `first-feed gets on after a feed can't be fetched`
- (5): recovered by `open-a-headline gets on when the browser blocks the new tab`
- (a): recovered by `read-all-items lands on All items from an address Feedling doesn't know`
- (b): recovered by `read-all-items marks headlines read as they scroll out of view and one not yet scrolled past is still not read`
- (c): recovered by `first-feed gets on after Feedling can't be reached`
- (d): recovered by `read-all-items sends a read mark again after a save fails and keeps it after closing and opening`
- (e): recovered by `first-feed gets on after Feedling can't be reached`
- (f): recovered by `first-feed gets on after Feedling can't be reached`
- (g): recovered by `first-feed gets on after a feed can't be fetched`
- (h): recovered by `first-feed gets on after a feed can't be fetched`
- (i): recovered by `read-all-items shows headlines for a feed once its next refresh works`
- (j): recovered by `first-feed gets on after a feed can't be fetched`
- (k): recovered by `read-all-items sends a read mark again after a save fails and keeps it after closing and opening`
- (l): recovered by `first-feed gets on after a feed can't be fetched`
- `already_subscribed`: recovered by `first-feed shows Subscribed on a feed you have, even one added in another tab`
- `invalid`: recovered by `read-all-items lands on All items from an address Feedling doesn't know`
- `not_found`: recovered by `open-a-headline hands over to another headline and gets on when one has gone`
- `not_saved`: recovered by `read-all-items sends a read mark again after a save fails and keeps it after closing and opening`
- `site_unreachable`: recovered by `first-feed gets on after a feed can't be fetched`

## Defaults taken
- T1 sized at about 180: the standard now ships its own checks, so the foundation holds the install and start, the playwright-bdd setup and its one test
- where the tests live: the site's behavior tests are under `web/features/` and its e2e specs under `web/e2e/`, and the Feedling program's godog behavior tests have their feature files beside the runner in `internal/behavior/`: the tech design names the tools, not their places
- the godog runner is built in T2: it is the first task that proves what the program alone serves, and later tasks' program behavior tests use it; T1 only opens the app
- T2 is one task of about 750 lines, its measured 746 (a program side, a site side and the godog runner): it fits the 750 line limit, so it has no `Limit:` line
- sizes after T2: the earlier cut's per-scenario estimates multiplied by about 1.6, the measured ratio of T2 (746 against 470; T1 was 387 against 180), tests about half of each task; the first-time setup of the godog runner and playwright-bdd is already in T1 and T2
- grouping: neighbouring scenarios of one story share a task toward about 600 lines, never past 750, in story order; the groups are 01-3 and 01-4 (520), 01-7 and 01-8 (410), 02-1 and 02-2 (360), 02-4 to 02-6 (480) and 03-1 to 03-4 (550); each keeps its own behavior test and the task's one feature file
- split scenarios stay split and never share a task: 01-5 in three parts (about 1440 lines in all), 01-6 in two (about 825) and 02-3 in two (about 795); 01-7 and 02-4 build nothing their split scenario does not, so each joins the next scenarios of its story
- 01-2 stays a task of its own (680): the next scenario, 01-3, would take it past 750
- the small groups stay under about 600: the next scenario in each story is a split scenario, which is never grouped, or the story ends
- how the program is pointed at the local copy of feed sites: a setting the tests give the program, so it asks the local copy for each feed by its host and path; the tech design names the local copy and no way to reach it
- the local copy of feed sites and the way to start Feedling on throwaway data files are built in the first tasks that need them (T4, T5): T1 only opens the app
- the six topics' feeds beyond the ones the stories name, and every feed's web address, are made up for the list that ships with the app: the stories fix only the counts and the names they show
- behavior tests of a program part are Gherkin scenarios run by godog against its API from the site's address, and of a site part Gherkin scenarios run by playwright-bdd: these are the tech design's behavior tests
- All items' age and wrapping are built in 02-1 and its total in 02-2, though 01-6 shows the list and menu first: 01-6 shows a headline with its feed name and the menu with each feed's count
- Refresher is built with 02-5: it is the first scenario whose feed has no items yet
- the way on for the API's invalid is the address Feedling doesn't know, which shows All items: no screen of this milestone sends a value the API refuses
