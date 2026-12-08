# Mark an item claimed

Shows: When its owner picks an item up, someone opens it on the board and marks it claimed.
Design: screens/item.html (3. One item)

## Journey
Given an item's owner has come to pick it up
When someone opens the item on the board and marks it claimed
Then the board keeps the item as claimed

## Scenarios
1. Given an item is in the box, When someone opens it, Then it shows its photo, where it was found and how many days it has been in the box (A2, A4)
2. Given its owner picks the item up, When someone marks it claimed, Then the board keeps it as claimed (A4, A5)

## Changelog
