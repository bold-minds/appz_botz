# Subscribe to a feed

Shows: You subscribe to a feed from a topic, wait while it is added, and its items arrive in All items.
Design: screens/topic.html (11. One topic)

## Journey
Given Trains & travel shows Branch Line Weekly with Subscribe
When you choose Subscribe beside Branch Line Weekly
Then "Subscribing to Branch Line Weekly" shows while its items are fetched, and they arrive in All items

## Scenarios
1. Given Trains & travel shows Branch Line Weekly with Subscribe, When you choose Subscribe beside Branch Line Weekly, Then "Subscribing to Branch Line Weekly" shows while its items are fetched from branchline.example (A30, A32)
2. Given the wait for Branch Line Weekly is over, When you open All items from the menu, Then Branch Line Weekly's items are in the stream and the menu shows its unread count beside it (A5, A25)

## Changelog
