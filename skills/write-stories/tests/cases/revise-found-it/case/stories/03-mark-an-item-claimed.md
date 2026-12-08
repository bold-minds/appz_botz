# Mark an item claimed

Shows: When its owner picks an item up, someone opens it on the board and marks it claimed.
Design: screens/item.html (3. One item)

## Journey
Given the owner of "Blue umbrella" has come to pick it up
When someone opens "Blue umbrella" and chooses "Mark claimed"
Then the board keeps "Blue umbrella" as claimed

## Scenarios
1. Given "Blue umbrella" is in the box, When someone opens it from In the box, Then it shows its photo, "Kitchen, by the fridge" and 3 days in the box (A2, A4)
2. Given the owner of "Blue umbrella" picks it up, When someone chooses "Mark claimed", Then the board keeps it as claimed (A4, A5)

## Changelog
