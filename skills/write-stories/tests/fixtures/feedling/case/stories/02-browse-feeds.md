# Browse feeds

Shows: You browse the predefined topics and open one to see its feeds.
Design: screens/browse.html (7. Browse feeds)

## Journey
Given you want a new feed to read
When you open Browse feeds and pick a topic
Then the topic shows its feeds

## Scenarios
1. Given you have no feeds yet, When you choose Browse feeds on the first screen, Then the predefined topics show, each with how many feeds it has (A29, A33)
2. Given you have feeds, When you choose Browse feeds in the menu, Then the same predefined topics show (A29)
3. Given the topics show, When you pick one, Then it shows its feeds, each with a line about it and Subscribe (A30)

## Changelog
