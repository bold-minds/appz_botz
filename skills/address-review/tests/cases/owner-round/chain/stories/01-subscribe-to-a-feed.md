# Subscribe to a feed

Shows: With no feeds yet, you tap Browse feeds, pick a topic, tap Subscribe, wait while the feed is added, and its items arrive in All items.
Design: screens/no-feeds.html (16. No feeds yet)

## Journey
Given you open Feedling with no feeds yet, When you tap Browse feeds, tap the topic Go programming, tap Subscribe beside The Go Blog and wait while it is added, Then The Go Blog's items arrive in All items.

## Scenarios
1. Given you have no feeds yet, When you open Feedling, Then the first screen says "Welcome to Feedling" and "Pick a few feeds to start reading." with one Browse feeds button. (A33)
2. Given the first screen shows Browse feeds, When you tap Browse feeds, Then the topics show: Go programming 19 feeds, AI & agents 42 feeds, Software architecture 50 feeds, Startups & SaaS 40 feeds, Web performance & front-end 44 feeds, Homelab & self-hosting 26 feeds, Personal finance 43 feeds, Motorcycles 33 feeds, Drums & music 29 feeds, Mind & mental health 34 feeds, Fitness 26 feeds and Retro gaming & VR 32 feeds. (A29)
3. Given the topics show Go programming 19 feeds, AI & agents 42 feeds and ten more, When you tap Go programming, Then it shows The Go Blog ("Official Go team blog"), Go Weekly ("The most-read Go newsletter: a hand-picked list of articles, tools and releases every week") and Dave Cheney ("Long-running Go writer; clear essays on error handling, API design and the language's habits") among its 19 feeds, each with Subscribe, and a description longer than the line wraps onto several lines instead of being cut off. (A30, A34)
4. Given you already follow Dave Cheney, one of the 19 Go programming feeds, When you open Go programming, Then Dave Cheney shows "Subscribed" in place of Subscribe and The Go Blog and Go Weekly keep Subscribe. (A30)
5. Given Go programming shows The Go Blog with Subscribe, When you tap Subscribe, Then a wait shows "Subscribing to The Go Blog" and "Fetching its items from go.dev". (A32)
6. Given the wait for The Go Blog is showing, When its items arrive, Then they show in All items, and The Go Blog is listed in the hamburger menu with an unread count beside it. (A5, A25)
7. Given you subscribed to The Go Blog, When you close Feedling and open it again, Then The Go Blog is still in your feeds with its items. (A4)
8. Given you tap Subscribe on Go Weekly, When the feed can't be fetched, Then Feedling says so and the feed is not added. (accepted P1, December 7th, 2026)

## Changelog
- December 11th, 2026: the Journey and scenarios 3 to 8 now use the approved topic Go programming and its feeds The Go Blog, Go Weekly and Dave Cheney in place of Trains & travel, Branch Line Weekly, Night Train Notes and The Slow Rail.
