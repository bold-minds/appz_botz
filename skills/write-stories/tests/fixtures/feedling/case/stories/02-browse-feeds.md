# Browse feeds

Shows: You browse the predefined topics and open one to see its feeds.
Design: screens/browse.html (7. Browse feeds)

## Journey
Given you have no feeds yet
When you choose Browse feeds on "Welcome to Feedling" and pick Trains & travel
Then it shows its 3 feeds, each with Preview and Subscribe

## Scenarios
1. Given you have no feeds yet, When you choose Browse feeds on "Welcome to Feedling", Then the topics show, Gardening with 4 feeds, Trains & travel with 3 feeds and Baking & cooking with 5 feeds (A29, A33)
2. Given you follow Marrow Garden Journal, When you choose Browse feeds in the menu, Then the same topics show, Gardening with 4 feeds among them (A29)
3. Given the topics show Trains & travel and you follow The Slow Rail, When you pick Trains & travel, Then it shows Branch Line Weekly and Night Train Notes, each with Preview and Subscribe, and The Slow Rail saying Subscribed (A30)

## Changelog
