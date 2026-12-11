# System: Feedling

## Level 1: services and infrastructure
- `Web app` (service): every screen, in your browser on this computer; TypeScript and Svelte.
- `Feedling program` (service): one Go program on this computer that gives your browser the web app, reads your feeds and keeps your items.
- `Your data files` (infrastructure): feeds.json, items.json and settings.json, on this computer beside the Feedling program.
- `Feed sites on the web` (outside): the sites whose RSS and Atom feeds you read, and their articles.
- `Your email app` (outside): the email app this computer opens for an email link, with a new email holding an item's title and link.
- `Browser tab` (outside): a new tab in your browser, showing an article on its own site.
- `Other apps` (outside): the apps your browser's own share menu offers, where the browser has one.
- (1) `Web app` -> `Feedling program`, HTTP on this computer only: the pages once, then JSON /api calls and their answers. Fails: the web app says it can't reach Feedling and keeps the screen as it was.
- (2) `Feedling program` -> `Your data files`, files: all three read when Feedling starts; each save writes a whole new file, then swaps it in. Fails: the old file stays whole, and what couldn't be saved isn't shown as done.
- (3) `Feedling program` -> `Feed sites on the web`, HTTPS GET: each feed when Feedling starts and on a timer, a Preview's 3 items, a whole article. Fails: a feed keeps what it has and is tried again later; the web app shows the offline note.
- (4) `Web app` -> `Your email app`, a mailto link: an item's title and link, from Email on the Share screen. Fails: with no email app set up nothing opens, and Copy link still works.
- (5) `Web app` -> `Browser tab`, a new tab: an article's web address, from Read in browser. Fails: if the browser blocks the new tab, the article stays in Feedling.
- (6) `Web app` -> `Other apps`, the browser's share menu: an item's title and link, from another app on the Share screen, only where the browser has that menu. Fails: closing the menu shares nothing; with no menu, Share offers Copy link and Email.

## Level 2: Web app
- `Router`: turns the web address in your browser into the screen to show. Interface: an address for each of All items, One feed, Starred, Browse feeds, One topic and Article in Feedling.
- `Screens`: shows every screen and turns taps and scrolling into actions, in Svelte. Owns: list view shows headlines only (A7); expanded view shows whole items (A8); an opened item shows its summary with Read article (A9); an article opens in Feedling or the browser as Settings says, with a button for the other way (A19); the article screen puts All items on the app name line, the three icons on the feed name line and the time where the web address was (A20, A21, A22); long text wraps, never cut off (A34); rarely changed controls and Settings sit in the hamburger menu, on the logo line at the right (A35, A36, A37, A38); All items sits at the left (A39); the button reads Mark all read (A14); an empty Starred says how to star an item (A17); with no feeds yet, one Browse feeds button (A33); a topic lists its feeds with Preview and Subscribe (A30); a wait shows while a feed is added (A32); double-clicking a feed's name renames it (A28); Share offers Copy link, Email and another app where the browser has a share menu (A18). Interface: the board's screens: the menu, All items, One feed, Opened item, Article in Feedling, Starred, Share, Offline, Browse feeds, One topic, Feed preview, Subscribing, Undo, No feeds yet and Nothing starred yet.
- `Read tracker`: notices each item as it scrolls past, and in list view as it leaves view, with the browser's IntersectionObserver. Owns: an item is read once scrolled past, and in list view once out of view (A10, A11). Interface: watch(item), unwatch(item).
- `App state`: holds what the screens show: the lists, the counts, your feeds and your settings, as Svelte stores. Interface: the stores items, counts, feeds and settings, and one action for each thing you do.
- `API client`: turns each action into a call to the Feedling program's API. Interface: one function per endpoint: items.list, items.get, items.change, items.article, readBatches.create, readBatches.delete, feeds.list, feeds.create, feeds.change, feeds.delete, topics.list, topics.feedItems, settings.get, settings.replace.
- (a) `Router` -> `Screens`, events: the screen to show, each time the web address changes. Fails: an address it doesn't know shows All items.
- (b) `Screens` -> `Read tracker`, calls: watch(item) for each item put on screen, unwatch(item) as it goes. Fails: an item never seen leaving view isn't marked read.
- (c) `Screens` -> `App state`, calls: open a list, star, Mark all read, Undo, Preview, Subscribe, Unsubscribe, rename, Read article, change a setting. Fails: an action that fails leaves the screen as it was, with a short note.
- (d) `Read tracker` -> `App state`, events: itemsRead(ids), a few at a time as items leave view. Fails: the ids that couldn't be saved go again with the next few.
- (e) `App state` -> `Screens`, events: the lists, counts, feeds or settings changed. Fails: a screen keeps what it last showed.
- (f) `App state` -> `API client`, calls: items.list for a list, items.change to mark read or star, readBatches.create for Mark all read and readBatches.delete for Undo, feeds.list for the menu and its counts, feeds.create to subscribe, feeds.change to rename, feeds.delete to unsubscribe, topics.list, topics.feedItems for Preview, items.get, items.article, settings.get and settings.replace. Fails: a call that fails comes back as the API's error, and App state keeps what it had.
- (1) `API client` -> `Feedling program`.
- (4) `Screens` -> `Your email app`.
- (5) `Screens` -> `Browser tab`.
- (6) `Screens` -> `Other apps`.

## Level 2: Feedling program
- `Routes`: answers the web app: its page files, and each call to the Feedling program's API, handed to Reading or Subscriptions. Interface: the page files, and the API: your items, read batches, feeds, topics and settings.
- `Reading`: decides what each list shows, and holds the read and starred marks and the last read batch. Owns: All items is every feed in one stream (A5); All items shows its unread total and every feed its unread count (A6, A25); items sort newest or oldest first (A13); read and starred are two separate marks: a read item leaves All items and its feed but is still in Starred (A12, A16); Mark all read can be undone (A15). Interface: Items(feed, starred, unread, sort), Item(id), ChangeItem(id, read, starred), NewReadBatch(feed), DeleteReadBatch(id), UnreadCounts(), Settings(), ReplaceSettings(settings).
- `Subscriptions`: knows the topics and your feeds. Owns: the topics and their feeds come with the app (A29); Preview reads a feed's latest 3 items and keeps nothing (A31); subscribe, unsubscribe and rename a feed (A26, A27). Interface: Feeds(), AddFeed(feed), ChangeFeed(id, name), RemoveFeed(id), Topics(), TopicFeedItems(topic, feed, limit), Article(item), Refresh().
- `Feed reader`: fetches a feed or an article from the web and reads RSS and Atom, with the gofeed library. Interface: Fetch(url), Article(url).
- `Refresher`: reads every feed again when Feedling starts, then on a timer. Interface: Start(), Stop().
- `Store`: keeps everything Feedling saves, in your data files. Owns: everything is kept on this computer and nowhere else (A4); for reading offline it keeps unread items newest first, then starred, up to 2,000 (A23, A24). Interface: Feeds(), SaveFeeds(feeds), Items(), SaveItems(items), Settings(), SaveSettings(settings), Trim(2000).
- (1) `Web app` -> `Routes`.
- (g) `Routes` -> `Reading`, calls: Items(feed, starred, unread, sort), Item(id), ChangeItem(id, read, starred), NewReadBatch(feed), DeleteReadBatch(id), UnreadCounts(), Settings(), ReplaceSettings(settings). Fails: an error goes back in the API's one error shape, and the web app keeps the screen as it was.
- (h) `Routes` -> `Subscriptions`, calls: Feeds(), AddFeed(feed), ChangeFeed(id, name), RemoveFeed(id), Topics(), TopicFeedItems(topic, feed, limit), Article(item). Fails: a feed or article that won't load goes back in the API's one error shape, which the web app shows where it was asked for; nothing is subscribed.
- (i) `Refresher` -> `Subscriptions`, calls: Refresh(), when Feedling starts and every 30 minutes after. Fails: a refresh that fails waits for the next one.
- (j) `Subscriptions` -> `Feed reader`, calls: Fetch(url), Article(url). Fails: an error for that feed alone; the other feeds go on.
- (k) `Reading` -> `Store`, calls: read marks, stars, a read batch's items and their Undo, and your settings; back the items and counts. Fails: a mark that can't be written isn't shown as done.
- (l) `Subscriptions` -> `Store`, calls: your feeds, their names and their new items. Fails: a feed's new items are saved all together or not at all.
- (2) `Store` -> `Your data files`.
- (3) `Feed reader` -> `Feed sites on the web`.

## Built with
- how it runs: at this time, a local only website: your browser on this computer opens the web app from the Feedling program on this computer, which reads the feeds and keeps your items (said: "This is a local only website at this time.", Q1 picked)
- language: Go for the Feedling program; TypeScript for the web app, its screens in Svelte (Q2 picked)
- the Feedling program: one Go program on this computer, giving your browser the web app's pages at an address only this computer opens (said: "This is a local only website at this time.", Q2 picked)
- where your feeds and items are kept: three JSON files on this computer, feeds.json, items.json and settings.json, kept by Store; each is written whole to a new file that then takes the old one's place, so a save never leaves half a file (A4, Q3 picked)
- reading feeds and articles: the Feedling program's own web requests, so any feed can be read (said: "This is a local only website at this time.", Q1 picked)
- reading RSS and Atom: gofeed, the widely used Go library for RSS, Atom and JSON feeds (default: a widely used library reads every feed dialect, so there is no reader to write)
- knowing an item has left view: the browser's IntersectionObserver (default: built into every browser, nothing to add)
- reading your feeds again: when Feedling starts, then every 30 minutes while it runs (Q6 picked)
- sharing: Copy link in every browser; Email through your email app; another app through the browser's own share menu, offered only where the browser has one (A18, Q5 picked)
- a phone: nothing on the phone at this time; the screens already fit one (A2, said: "This is a local only website at this time.", Q4 picked)

## Data
- `feed`: its id from the topics, its web address, its topic, the name you gave it, when it was last read, kept in `Store`, for A26, A27, A29.
- `item`: its feed, title, summary, whole text when the feed has it, link, time, read, starred, kept in `Store`, for A5, A10, A12, A16, A23, A24.
- `settings`: view (list or expanded), sort (newest or oldest first), open articles in (Feedling or the browser), kept in `Store`, for A8, A13, A19, A37.
- `read batch`: its id and the items the last Mark all read marked, kept in `Reading`, for A15.
- `topics`: each topic's id and name and its feeds, each with its id, name, one line on it and web address, shipped with the app, kept in `Subscriptions`, for A29, A30.

## How it runs
- get it: put the Feedling program, one Go program with the web app inside it, on this computer once and start it (said: "This is a local only website at this time.", Q1 picked, Q2 picked)
- open it: open Feedling's address in your browser on this computer; it opens to All items, or to No feeds yet the first time, with nothing to set up (A3, A33, said: "This is a local only website at this time.")
- open it with no connection: it opens as usual and shows what this computer kept, with the offline note (A23, A24)
- update it: a new Feedling program replaces the old one; your data files stay (A4, Q1 picked, Q3 picked)
- on your phone: not at this time (A2, said: "This is a local only website at this time.", Q4 picked)

## How it's tested
- unit, behavior and e2e tests: unit tests run Reading, Subscriptions, Feed reader and Store on their own with go test, Store on throwaway JSON files and Feed reader on saved feed files, and the web app's Router, App state and Read tracker with Vitest; behavior tests join the two components at each lettered arrow, and the web app to the Feedling program through its API's endpoints with a local copy of feed sites; behavior and e2e tests run against the app's programs started by Docker Compose, restarted on empty data before each scenario; behavior tests run each scenario's Given/When/Then word for word (playwright-bdd on the web app against the Feedling program, godog for scenarios the Feedling program alone serves); e2e tests run the app as people use it (Playwright driving a headless browser against the Feedling program Compose starts)
