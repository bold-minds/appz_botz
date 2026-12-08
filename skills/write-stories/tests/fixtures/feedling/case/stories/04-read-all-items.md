# Read All items

Shows: You scroll through every feed's headlines in one stream, and each one that scrolls out of view counts as read.
Design: screens/all-items.html (2. All items, list view)

## Journey
Given you follow Marrow Garden Journal, The Slow Rail, Kettle & Crumb and Orbit Notes, with 4 unread headlines
When you scroll "Saving bean seed for next spring" out of view in All items
Then it counts as read and leaves the list, and 3 unread headlines are left

## Scenarios
1. Given you follow Marrow Garden Journal, The Slow Rail, Kettle & Crumb and Orbit Notes, When you open All items on your phone, Then it shows headlines only, "Saving bean seed for next spring" from Marrow Garden Journal 1 hour ago first and "The night train to the coast is back" from The Slow Rail 2 hours ago next, and a headline longer than its line wraps onto a second line with none of it cut off (A5, A7, A34)
2. Given All items shows "Saving bean seed for next spring" first of 4 unread headlines, When you scroll it out of view, Then it counts as read and leaves the list, and 3 headlines are left (A11)
3. Given "Saving bean seed for next spring" has counted as read, When you open the menu from the logo line, Then it opens at the right of the logo line showing All items 3 and Marrow Garden Journal without its 1, while the title All items stays at the left of the line below (A6, A25, A38, A39)

## Changelog
