# Milestones: Feedling

## The whole app
Parts:
- `Feedling`: the website in your browser, on a computer or a phone: the hamburger menu, All items, each feed, Starred, Browse feeds, Settings and the article
- `Saved on this device`: your feeds, their items, what you've read and starred, and your settings, kept on this device only
Arrows:
- `Feedling` -> `Saved on this device`: feeds, items, read marks, stars and settings, kept and read back
- `Feedling` -> `Feeds on the web`: each feed's latest items, previews and whole articles
Outside edges:
- `Feeds on the web`: the sites you follow; Feedling reads their feeds

## Milestone 1: Follow feeds and read them
After it, you can: open Feedling, tap Browse feeds, pick a topic, Subscribe to a feed, and read every feed in All items, opening a headline to see its summary and Read article.
Requirements: A1, A2, A3, A4, A5, A6, A7, A9, A11, A25, A29, A30, A32, A33, A34, A38, A39
Flows:
- `first-feed`: With no feeds yet, tap Browse feeds, pick a topic, tap Subscribe, wait while it is added, and its items arrive in All items.
- `read-all-items`: Open All items and scroll the headlines; each one that scrolls out of view counts as read, and the unread counts fall.
- `open-a-headline`: Tap a headline to open it in place with its summary; Read article opens the whole article.
Parts:
- adds `Feedling`: the hamburger menu on the logo line with All items and each feed's unread count, All items in list view, Browse feeds, a topic, Subscribing, No feeds yet and the opened item
- adds `Saved on this device`: your feeds, their items and what you've read
Arrows:
- adds `Feedling` -> `Saved on this device`: feeds, items and read marks
- adds `Feedling` -> `Feeds on the web`: each subscribed feed's latest items
Frame:
- open: go to Feedling's page in the browser, on a computer or a phone (A2)
- update: the new version takes over the next time you open Feedling; what each device saved stays on it (A4)

## Milestone 2: Star, share and catch up
After it, you can: star an item and find it in Starred after it's read, Share it, and Mark all read with Undo.
Requirements: A12, A14, A15, A16, A17, A18
Flows:
- `star-and-keep`: Star an opened item; once read it leaves All items but stays in Starred, and an empty Starred says how to star one.
- `share-an-item`: Tap Share on an opened item and send it by Copy link, Email or another app.
- `mark-all-read-and-undo`: Tap Mark all read at the right of the title line, then Undo to bring the items back.
Parts:
- changes `Feedling`: star and Share on the opened item, Starred, Mark all read and Undo
- changes `Saved on this device`: keeps stars, read or not
Arrows:
- changes `Feedling` -> `Saved on this device`: stars too

## Milestone 3: Read your way
After it, you can: open Settings in the hamburger menu to pick View, Sort and Open articles in, read the expanded view, and read an article in Feedling or the browser, with a button for the other way.
Requirements: A8, A10, A13, A19, A20, A21, A22, A35, A36, A37
Flows:
- `choose-settings`: Open Settings in the hamburger menu and pick View (List or Expanded), Sort (Newest or Oldest) and Open articles in (Feedling or Browser).
- `read-expanded`: In expanded view, read each item's summary with Read article; each is marked read as you scroll past.
- `read-in-feedling`: Tap Read article to read the whole article inside Feedling, with a button to open it in the browser instead, or the other way round.
Parts:
- changes `Feedling`: Settings in the hamburger menu, expanded view, oldest first, and the article in Feedling
- changes `Saved on this device`: keeps your settings
Arrows:
- changes `Feedling` -> `Saved on this device`: settings too
- changes `Feedling` -> `Feeds on the web`: the whole article, to read it in Feedling

## Milestone 4: Preview and tidy your feeds
After it, you can: open one feed, Preview a feed's 3 latest items before you Subscribe, rename a feed by double-clicking its name, and unsubscribe from it.
Requirements: A26, A27, A28, A31
Flows:
- `read-one-feed`: Tap a feed in the hamburger menu to read only its items, with Mark all read just below its name.
- `preview-then-subscribe`: On a topic, tap Preview to see a feed's 3 latest items without subscribing, then Subscribe beside it.
- `rename-a-feed`: Double-click a feed's name (double-tap on a phone) and type its new name.
- `unsubscribe`: Tap the unsubscribe icon at the right of a feed's name and the feed leaves the hamburger menu.
Parts:
- changes `Feedling`: One feed, Preview on a topic, renaming a feed, and the unsubscribe icon
- changes `Saved on this device`: keeps a feed's new name and lets an unsubscribed feed go
Arrows:
- changes `Feedling` -> `Feeds on the web`: a feed's 3 latest items, without subscribing
- changes `Feedling` -> `Saved on this device`: new names and unsubscribes

## Milestone 5: Read offline
After it, you can: read with no connection: All items says you're offline and shows the items saved on this device, up to 2,000.
Requirements: A23, A24
Flows:
- `read-offline`: With no connection, open Feedling and read the saved items, unread newest first, then starred, up to 2,000.
Parts:
- changes `Feedling`: says you're offline above the saved items
- changes `Saved on this device`: keeps up to 2,000 items to read offline, unread newest first, then starred
Arrows:
- changes `Feedling` -> `Saved on this device`: up to 2,000 items for offline

## Not in any milestone yet

## Defaults taken
- Reading comes first, then starring and Mark all read, then Settings, then feed tidying, then offline: nobody gave an order; each milestone adds to the daily read in the order you'd miss it.
- Offline comes last: what is saved offline is unread, then starred (A24), so stars must exist first.
- Until Milestone 3, items show newest first and a headline's Read article opens the whole article in the browser: reading it inside Feedling and the sort order arrive with the Settings choice (A13, A19).
- Until Milestone 4, a topic's feeds show Subscribe only: Preview arrives with A31.
- One feed comes with renaming and unsubscribing in Milestone 4: its screen holds the rename, Mark all read and the unsubscribe icon together (A26, A28).
