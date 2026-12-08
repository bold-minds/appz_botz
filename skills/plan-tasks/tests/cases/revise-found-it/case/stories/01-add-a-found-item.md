# Add a found item

Shows: Whoever finds something adds what it is, where they found it and a photo, and the board shows it.
Design: screens/report.html (2. Add a found item)

## Journey
Given someone found "Blue umbrella" in "Kitchen, by the fridge", When they add what it is, where they found it and a photo of it, Then the board shows "Blue umbrella" with its photo

## Scenarios
1. Given someone found "Blue umbrella" in "Kitchen, by the fridge", When they add what it is, where they found it and a photo, Then the board shows the item with what it is, where it was found and its photo (A1, A3)
2. Given someone found "Car keys on a red ring" and can't take a photo, When they add what it is and where they found it, Then the item is added without a photo (A3)
3. Given "Blue umbrella" was added on one phone, When anyone in the office opens the board on their phone, Then it shows that item, kept on the office's server (A1, A5)
4. Given the board can't reach the office's server as someone adds "Blue umbrella", When they choose "Add to the board", Then the item isn't added and the board says so, so they can add it again (accepted P1, December 8th, 2026)

## Changelog
- December 8th, 2026: added scenario 4 from P1, the board not reaching the office's server.
