# See what's in the box

Shows: Anyone in the office opens the board on their phone and sees everything waiting in the box.
Design: screens/list.html (1. In the box)

## Journey
Given things left behind have been added to the board
When someone opens the board on their phone
Then In the box shows everything waiting in the box

## Scenarios
1. Given items are waiting in the box, When anyone opens the board, Then In the box shows each item with what it is and how many days it has waited (A1, A2)
2. Given several items are waiting, When anyone opens the board, Then the newest is first (A1)

## Changelog
