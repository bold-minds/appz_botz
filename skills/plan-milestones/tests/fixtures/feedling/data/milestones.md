# Milestones: Feedling

## The whole app
Parts:
- `Feedling`: the website in your browser, on a computer or a phone: the ☰ menu, All items, each feed, Starred, Browse feeds, Settings and the article
- `Saved on this device`: your feeds, their items, what you've read and starred, and your settings, kept on this device only
Arrows:
- `Feedling` -> `Saved on this device`: feeds, items, read marks, stars and settings, kept and read back
- `Feedling` -> `Feeds on the web`: each feed's latest items, previews and whole articles
Outside edges:
- `Feeds on the web`: the sites you follow; Feedling reads their feeds

## Milestone 1: Follow feeds and read them
After it, you can: tap Browse feeds, pick a topic, Subscribe to a feed, and read every feed in All items, opening a headline to see its summary and Read article.
Requirements: A1, A2, A4, A5, A6, A7, A8, A9, A16, A26, A28, A29
Flows:
- `first-feed`: With no feeds yet, tap Browse feeds, pick a topic, tap Subscribe, wait while it is added, and its items arrive in All items.
- `read-all-items`: Open All items and scroll the headlines, newest first; each one that scrolls out of view is read, and the unread counts fall.
- `open-a-headline`: Tap a headline to open it in place with its summary; Read article opens the whole article in the browser.
Parts:
- adds `Feedling`: the ☰ menu with All items and each feed's unread count, All items in list view, Browse feeds, a topic, Subscribing, No feeds yet and the opened item
- adds `Saved on this device`: your feeds, their items and what you've read
Arrows:
- adds `Feedling` -> `Saved on this device`: feeds, items and read marks
- adds `Feedling` -> `Feeds on the web`: each subscribed feed's latest items
Frame:
- open: go to Feedling's page in the browser, on a computer or a phone (A5)
- update: the new version takes over the next time you open Feedling; your feeds and reads stay on this device (A1, A9)

## Milestone 2: Star, share and catch up
After it, you can: star an item and find it in Starred after it's read, Share it, and Mark all read with Undo.
Requirements: A12, A13, A14, A23, A24, A25
Flows:
- `star-and-keep`: Star an opened item; once read it leaves All items but stays in Starred, and an empty Starred says how to star one.
- `share-an-item`: Tap Share on an opened item and send its link by Copy link, Email or another app.
- `mark-all-read-and-undo`: Tap Mark all read at the right of the title line, then Undo to bring the items back.
Parts:
- changes `Feedling`: star and Share on the opened item, Starred, Mark all read and Undo
- changes `Saved on this device`: keeps stars, read or not
Arrows:
- changes `Feedling` -> `Saved on this device`: stars too

## Milestone 3: Read your way
After it, you can: open Settings in the ☰ menu to pick View, Sort and Open articles in, read the expanded view, and read the article in Feedling or the browser, with a button for the other way.
Requirements: A3, A10, A11, A15, A20, A21, A22
Flows:
- `choose-settings`: Open Settings in the ☰ menu and pick View (List or Expanded), Sort (Newest or Oldest) and Open articles in (Feedling or Browser).
- `read-expanded`: In expanded view, read each item's summary with Read article; each is marked read as you scroll past.
- `read-in-feedling`: Tap Read article to read the whole article inside Feedling, with a button to open it in the browser instead, or the other way round.
Parts:
- changes `Feedling`: Settings in the ☰ menu, expanded view, oldest first, and the article in Feedling
- changes `Saved on this device`: keeps your settings
Arrows:
- changes `Feedling` -> `Saved on this device`: settings too
- changes `Feedling` -> `Feeds on the web`: the whole article, to read it in Feedling

## Milestone 4: Preview and tidy your feeds
After it, you can: open one feed, Preview a feed's 3 latest articles before you Subscribe, rename a feed by double-clicking its name, and unsubscribe from it.
Requirements: A17, A18, A19, A27
Flows:
- `read-one-feed`: Tap a feed in the ☰ menu to read only its items, with Mark all read just below its name.
- `preview-then-subscribe`: On a topic, tap Preview to see a feed's 3 latest articles without subscribing, then Subscribe beside it.
- `rename-a-feed`: Double-click a feed's name (double-tap on a phone) and type its new name.
- `unsubscribe`: Tap the unsubscribe icon beside a feed's name and it leaves the ☰ menu.
Parts:
- changes `Feedling`: One feed, Preview on a topic, renaming a feed, and the unsubscribe icon
- changes `Saved on this device`: keeps a feed's new name and lets an unsubscribed feed go
Arrows:
- changes `Feedling` -> `Feeds on the web`: a feed's 3 latest articles, without subscribing
- changes `Feedling` -> `Saved on this device`: new names and unsubscribes

## Milestone 5: Read offline
After it, you can: read with no connection: All items says you're offline and shows the items saved on this device, up to 2,000.
Requirements: A30, A31
Flows:
- `read-offline`: With no connection, open Feedling and read the saved items, unread newest first, then starred, up to 2,000.
Parts:
- changes `Feedling`: says you're offline above the saved items
- changes `Saved on this device`: keeps up to 2,000 items to read offline, unread newest first, then starred
Arrows:
- changes `Feedling` -> `Saved on this device`: up to 2,000 items for offline

## Cross-cutting
| Concern | Owner | Serves | How or why |
|---|---|---|---|
| open | Milestone 1 | A5 | Feedling's page, opened in the browser on a computer or a phone. |
| update | Milestone 1 | A1, A9 | The new version takes over the next time Feedling opens; what's saved on this device stays. |
| first run | Milestone 1 | A29 | No feeds yet, with one Browse feeds button. |
| saved data carried across updates | Milestone 2 | A12, A23 | Stars join what's saved; the feeds and reads saved before carry over, and every later milestone keeps them. |
| settings | Milestone 3 | A3, A15, A20 | Settings in the ☰ menu: View, Sort, Open articles in. |
| no connection | Milestone 5 | A30 | All items says you're offline and shows the saved items. |

## Not in any milestone yet

## Defaults taken
- Reading comes first, then starring and Mark all read, then Settings, then feed tidying, then offline: nobody gave an order; each milestone adds to the daily read in the order you'd miss it.
- Offline comes after Starred: what's saved offline is unread, then starred (A31), so stars must exist first.
- Until Milestone 3, Read article opens the article in the browser: reading it inside Feedling arrives with the Settings choice of where articles open (A20).
- Until Milestone 3, items show newest first: that is how the board shows All items before anything is set.
- One feed comes with renaming and unsubscribing in Milestone 4: its screen holds the rename, Mark all read and unsubscribe together (A17).
