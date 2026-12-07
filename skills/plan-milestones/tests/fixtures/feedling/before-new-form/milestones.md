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
After it, you can: tap Browse feeds, pick a topic, Subscribe to a feed, and read every feed in All items or one feed at a time, opening a headline to see its summary and Read article.
Requirements: A1, A2, A4, A5, A6, A7, A8, A9, A31, A33, A34, A37, A38
Flows:
- `first-feed`: With no feeds yet, tap Browse feeds, pick a topic, tap Subscribe, wait while it is added, and its items arrive in All items.
- `read-all-items`: Open All items and scroll the headlines, newest first; each one that scrolls out of view is read and leaves the list, and the unread counts fall.
- `read-one-feed`: Tap a feed in the ☰ menu to read only its items, its unread count beside it.
- `open-a-headline`: Tap a headline to open it in place with its summary; Read article opens the whole article in the browser.
Parts:
- adds `Feedling`: the ☰ menu with All items and each feed's unread count, All items in list view, one feed, Browse feeds, a topic, Subscribing, No feeds yet and the opened item
- adds `Saved on this device`: your feeds, their items and what you've read
Arrows:
- adds `Feedling` -> `Saved on this device`: feeds, items and read marks
- adds `Feedling` -> `Feeds on the web`: each subscribed feed's latest items
Frame:
- install: put Feedling on the device and open it in the browser; on a phone, add it to the home screen. Nothing to sign up for.
- start: open Feedling from its bookmark or home-screen icon; it opens on All items, or on Welcome to Feedling the first time.
- stop: close the tab. Nothing keeps running; what you've read stays saved on this device.
- update: the new version takes over the next time you open Feedling; your feeds and reads stay.
- release to test: each milestone goes first to a test copy of Feedling, with its own saved feeds, and replaces the one you read in only after it passes there.

## Milestone 2: Star, share and catch up
After it, you can: star an item and find it in Starred after it's read, Share it, and Mark all read with Undo.
Requirements: A12, A14, A15, A16, A17, A18, A29
Flows:
- `star-and-keep`: Star an opened item; once read it leaves All items and its feed but stays in Starred, and an empty Starred says how to star one.
- `share-an-item`: Tap Share on an opened item and send its link by Copy link, Email or another app.
- `mark-all-read-and-undo`: Tap Mark all read, on All items or below a feed's name, to see All caught up, with Undo to bring the items back.
Parts:
- changes `Feedling`: star and Share on the opened item, Starred, Mark all read and Undo
- changes `Saved on this device`: keeps stars, read or not
Arrows:
- changes `Feedling` -> `Saved on this device`: stars too

## Milestone 3: Read your way
After it, you can: open Settings in the ☰ menu to pick View, Sort and Open articles in, read the expanded view, and read the article in Feedling or the browser, with a button for the other way.
Requirements: A3, A10, A11, A13, A19, A20, A21, A22, A23, A24, A25
Flows:
- `choose-settings`: Open Settings in the ☰ menu and pick View (List or Expanded), Sort (Newest or Oldest) and Open articles in (Feedling or Browser).
- `read-expanded`: In expanded view, read each item's summary with Read article; each is marked read as you scroll past.
- `read-in-feedling`: Tap Read article to read the whole article inside Feedling, with a button to open it in the browser instead, or the other way round.
Parts:
- changes `Feedling`: Settings in the ☰ menu, expanded view, oldest first, the article in Feedling, and Open in browser on the opened item
- changes `Saved on this device`: keeps your settings
Arrows:
- changes `Feedling` -> `Saved on this device`: settings too
- changes `Feedling` -> `Feeds on the web`: the whole article, to read it in Feedling

## Milestone 4: Preview and tidy your feeds
After it, you can: Preview a feed's 3 latest articles before you Subscribe, rename a feed by double-clicking its name, and unsubscribe from it.
Requirements: A26, A27, A28, A30, A32
Flows:
- `preview-then-subscribe`: On a topic, tap Preview to see a feed's 3 latest articles without subscribing, then Subscribe beside it.
- `rename-a-feed`: Double-click a feed's name (double-tap on a phone) and type its new name.
- `unsubscribe`: Tap the unsubscribe icon beside a feed's name and it leaves the ☰ menu.
Parts:
- changes `Feedling`: Preview on a topic, renaming a feed, and the unsubscribe icon
- changes `Saved on this device`: keeps a feed's new name and lets an unsubscribed feed go
Arrows:
- changes `Feedling` -> `Feeds on the web`: a feed's 3 latest articles, without subscribing
- changes `Feedling` -> `Saved on this device`: new names and unsubscribes

## Milestone 5: Read offline
After it, you can: read with no connection: All items says you're offline and shows the items saved on this device, up to 2,000.
Requirements: A35, A36
Flows:
- `read-offline`: With no connection, open Feedling and read the saved items, unread newest first, then starred, up to 2,000.
Parts:
- changes `Feedling`: says You're offline above the saved items
- changes `Saved on this device`: keeps up to 2,000 items to read offline, unread newest first, then starred
Arrows:
- changes `Feedling` -> `Saved on this device`: up to 2,000 items for offline

## Cross-cutting
| Concern | Owner | How or why |
|---|---|---|
| install | Milestone 1 | Put on the device and opened in the browser; on a phone, added to the home screen. |
| start | Milestone 1 | Opened from its bookmark or home-screen icon. |
| background running | N/A | N/A: no one asked; Feedling reads feeds while it is open. |
| first run | Milestone 1 | Welcome to Feedling with one Browse feeds button (A34). |
| config | Milestone 3 | Settings in the ☰ menu: View, Sort, Open articles in (A3, A20). |
| data upgrades | Milestone 2 | Stars join what's saved; the feeds and reads saved before carry over, and every later milestone keeps them. |
| error states | Milestone 5 | You're offline, reading the items saved on this device (A35); no other was asked for. |
| sign-in and sign-out | N/A | N/A: just you, on your own device: "Just me" (Q2). |
| docs | N/A | N/A: no one asked. |
| release | Milestone 1 | Each milestone goes to a test copy first, then replaces the one you read in. |
| update | Milestone 1 | The new version takes over the next time you open Feedling; what's saved stays. |

## Not in any milestone yet
- none

## Defaults taken
- Reading comes first, then starring and Mark all read, then Settings, then feed tidying, then offline: nobody gave an order; each milestone adds to the daily read in the order you'd miss it.
- Offline comes after Starred: what's saved offline is unread, then starred (A36), so stars must exist first.
- Preview and tidy come before offline: Preview was the thing you said you'd "always wanted".
- Until Milestone 3, Read article opens the article in the browser: reading it inside Feedling arrives with the Settings choice of where articles open (A20).
- A19 sits in Milestone 3: the opened item gains star and Share in Milestone 2 and Open in browser in Milestone 3, so all its buttons are there only then.
- Until Milestone 3, items show newest first in list view: that is how the board shows All items before anything is set.
- Feedling is put on each device and opened in its browser: "This is a local only website at this time", and each device keeps its own reads (A37, A38).
