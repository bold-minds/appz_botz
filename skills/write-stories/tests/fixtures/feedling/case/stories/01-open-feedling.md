# Open Feedling

Shows: You go to Feedling's page in the browser and your reader opens, just for you, with what this device keeps.
Design: screens/no-feeds.html (16. No feeds yet)

## Journey
Given you have subscribed to feeds on this device
When you go to Feedling's page in the browser
Then All items opens with every feed in one stream

## Scenarios
1. Given you have feeds on this device, When you go to Feedling's page in the browser on a computer or a phone, Then All items opens with every feed in one stream, as the old RSS reader did (A1, A2, A5)
2. Given you have no feeds yet, When you open Feedling, Then the first screen welcomes you and offers one thing to do, Browse feeds (A33)
3. Given Feedling is just for you, When you open it, Then your reader opens with nothing asked of you first (A3)
4. Given you subscribed to feeds on your computer, When you open Feedling on your phone, Then the phone shows only the feeds the phone keeps (A4)

## Changelog
