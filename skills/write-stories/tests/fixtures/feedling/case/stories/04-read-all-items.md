# Read All items

Shows: You scroll through every feed's headlines in one stream, and each one that scrolls out of view counts as read.
Design: screens/all-items.html (2. All items, list view)

## Journey
Given you have unread items
When you open All items and scroll through the headlines
Then each headline that scrolls out of view counts as read, and the unread counts fall

## Scenarios
1. Given you have feeds, When you open All items, Then it shows headlines only, from every feed in one stream, each with its feed and how long ago it came (A5, A7)
2. Given you are reading All items in list view, When a headline scrolls out of view, Then it counts as read and leaves the list (A11)
3. Given headlines have counted as read, When you open the menu from the logo line, Then All items' unread total and the unread count beside each feed have fallen by as many (A6, A25, A38)
4. Given a headline is longer than its line, When it shows, Then it wraps onto more lines and none of it is cut off (A34)
5. Given you are reading All items, When you look for where you are, Then the All items title sits on the left side (A39)

## Changelog
