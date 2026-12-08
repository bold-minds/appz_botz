# Add a found item

Shows: Whoever finds something adds what it is, where they found it and a photo, and the board shows it.
Design: screens/report.html (2. Add a found item)

## Journey
Given someone found "Blue umbrella" in "Kitchen, by the fridge"
When they add what it is, where they found it and a photo, and choose "Add to the board"
Then the board shows "Blue umbrella", "Kitchen, by the fridge" and its photo

## Scenarios
1. Given someone found "Blue umbrella" in "Kitchen, by the fridge", When they add what it is, where they found it and a photo, and choose "Add to the board", Then the board shows "Blue umbrella", "Kitchen, by the fridge" and its photo (A1, A3)
2. Given someone found "Car keys on a red ring" in "Meeting room B" and can't take a photo, When they add what it is and where they found it, Then "Car keys on a red ring" is added without a photo (A3)
3. Given "Blue umbrella" was added on one phone, When anyone in the office opens the board on their phone, Then In the box shows "Blue umbrella", kept on the office's server (A1, A5)

## Changelog
