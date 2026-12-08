# Open Feedling

Shows: You go to Feedling's page in the browser and your reader opens with what this device keeps.
Design: screens/no-feeds.html (16. No feeds yet)

## Journey
Given you follow Marrow Garden Journal and The Slow Rail on this computer
When you go to Feedling's page in the browser
Then All items opens with "Saving bean seed for next spring" from Marrow Garden Journal and "The night train to the coast is back" from The Slow Rail

## Scenarios
1. Given you follow Marrow Garden Journal and The Slow Rail on this computer, When you go to Feedling's page in the browser, Then All items opens with "Saving bean seed for next spring" from Marrow Garden Journal and "The night train to the coast is back" from The Slow Rail (A2, A5)
2. Given you have no feeds yet, When you go to Feedling's page in the browser on your phone, Then "Welcome to Feedling" shows with one button, Browse feeds (A2, A33)
3. Given you subscribed to Marrow Garden Journal on your computer, When you go to Feedling's page in the browser on your phone, Then the phone shows "Welcome to Feedling" with Browse feeds, as it keeps only what you subscribed to on it (A4)

## Changelog
