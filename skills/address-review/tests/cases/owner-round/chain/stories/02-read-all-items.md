# Read all items

Shows: You open All items, scroll the headlines, and each one that scrolls out of view counts as read, so the unread counts fall.
Design: screens/all-items.html (2. All items, list view)

## Journey
Given you follow The Go Blog, Simon Willison's Weblog, Martin Fowler and Rider Magazine, When you open All items and scroll its headlines, Then each headline that scrolls out of view counts as read and the unread counts fall.

## Scenarios
1. Given you follow The Go Blog, Simon Willison's Weblog, Martin Fowler and Rider Magazine, When you open All items, Then every feed shows in one stream of headlines only, each with its feed name, its age and its headline, from "The new Go release is out" (The Go Blog, 1 hour ago) to "Winter riding: what to check before the first cold morning" (Rider Magazine, 4 hours ago), and a headline longer than the line wraps onto several lines instead of being cut off. (A5, A7, A34)
2. Given each of the four feeds has 1 unread item, When you tap the hamburger menu at the right of the Feedling logo line, Then the menu opens with All items at the left showing 4, and The Go Blog, Simon Willison's Weblog, Martin Fowler and Rider Magazine each showing 1 beside them. (A38, A39, A6, A25)
3. Given All items shows "The new Go release is out" first, with All items at 4 and The Go Blog at 1 in the menu, When you scroll until that headline is out of view, Then it counts as read and the menu shows All items at 3 and no unread count left beside The Go Blog. (A11, A6, A25)
4. Given "The new Go release is out" has counted as read, When you close Feedling and open it again, Then it is still read and the menu still shows All items at 3. (A4)
5. Given you subscribed to Go Weekly and it has no items yet, When you open All items, Then it shows no headlines for Go Weekly and nothing else changes. (accepted P2, December 7th, 2026)
6. Given "The new Go release is out" has counted as read, When you scroll back up to it, Then it stays read and the unread counts do not change. (accepted P4, December 8th, 2026)

## Changelog
- December 11th, 2026: the Journey and scenarios 1 to 6 now use the approved feeds The Go Blog, Simon Willison's Weblog, Martin Fowler, Rider Magazine and Go Weekly, with new headlines, in place of Marrow Garden Journal, The Slow Rail, Kettle & Crumb, Orbit Notes and Night Train Notes.
