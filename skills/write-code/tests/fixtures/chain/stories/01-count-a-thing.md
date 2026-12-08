# Count a thing

Shows: tally add counts one more of a thing, and tally show lists each thing's count, the most first, still there the next time.
Design: screens/add.html (1. Add a count)

## Journey
Given someone at a terminal who has counted "cup" once, When they run tally add cup and then tally show, Then tally show lists cup with a count of 2

## Scenarios
1. Given "cup" has been counted once, When someone runs tally add cup, Then cup's count is 2, one more than before (A1)
2. Given "cup" has been counted three times and "tea" once, When someone runs tally show, Then it lists cup with 3 first, then tea with 1 (A2)
3. Given "cup" was counted, When tally show is run next time, Then it still shows cup with its count (A3)

## Changelog
