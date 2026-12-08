# See what's in the box

Shows: Anyone in the office opens the board on their phone and sees everything waiting in the box.
Design: screens/list.html (1. In the box)

## Journey
Given the box holds "Blue umbrella", "Car keys on a red ring" and "Grey wool scarf", When someone opens the board on their phone, Then In the box shows the three items

## Scenarios
1. Given the box holds "Blue umbrella" and "Car keys on a red ring", When anyone opens the board, Then In the box shows each item with what it is and where it was found (A1)
2. Given "Grey wool scarf" was added after "Blue umbrella", When anyone opens the board, Then "Grey wool scarf" is listed first (A1)

## Changelog
