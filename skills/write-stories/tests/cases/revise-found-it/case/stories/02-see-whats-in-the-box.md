# See what's in the box

Shows: Anyone in the office opens the board on their phone and sees everything waiting in the box.
Design: screens/list.html (1. In the box)

## Journey
Given the box holds "Blue umbrella" for 3 days, "Car keys on a red ring" for 1 day and "Grey wool scarf" from today
When someone opens the board on their phone
Then In the box shows the three items, each with how long it has waited

## Scenarios
1. Given the box holds "Blue umbrella" for 3 days and "Car keys on a red ring" for 1 day, When anyone opens the board, Then In the box shows "Blue umbrella" with 3 days and "Car keys on a red ring" with 1 day (A1, A2)
2. Given "Grey wool scarf" was added today and "Blue umbrella" 3 days ago, When anyone opens the board, Then "Grey wool scarf" is listed above "Blue umbrella" (A1)

## Changelog
