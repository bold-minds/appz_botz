# Subscribe to a feed

Shows: You subscribe to a feed from a topic, wait while it is added, and its items arrive in All items.
Design: screens/topic.html (11. One topic)

## Journey
Given a topic shows its feeds
When you subscribe to one
Then Feedling shows the wait while it fetches the feed's items, and they arrive in All items

## Scenarios
1. Given a topic shows a feed you haven't subscribed to, When you subscribe to it, Then a wait shows while its items are fetched (A30, A32)
2. Given the wait is over, When you open All items, Then the new feed's items are in the stream and the feed shows its unread count beside it (A5, A25)
3. Given you already subscribed to a feed, When its topic shows, Then the feed says Subscribed instead of offering Subscribe (A30)

## Changelog
