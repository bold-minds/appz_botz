# ToolShelf: system design, round 1

![System](system.svg)

## Parts
- The web app: pages on a phone first, served by the server.
- The server: keeps people, streets, tools, loans and requests; sends the late reminders by push notification once a day at 9am.
- The store: one database on the server.

## Interface
- Join: screens.html#join (approved December 5th, 2026)
- My tools: screens.html#shelf (approved December 5th, 2026)
- Add a tool: screens.html#shelf-new (approved December 5th, 2026)
- The street: screens.html#street (approved December 5th, 2026)
- One tool: screens.html#tool (approved December 5th, 2026)
- Requests: screens.html#requests (approved December 5th, 2026)

## Decisions
| Decision | Kind | Status | From |
|---|---|---|---|
| A web app, phone first | runs | approved | * |
| A street code decides whose tools you see; other streets' tools never show | hard to undo | approved | "Only people on my street should see my stuff." (Dev, Nov 4, 8:15am) |
| A loan lasts at most 5 days | limit | approved | * |
| A late reminder goes by push at 9am the day after the due date, once a day, at most 3 times | talks | approved | * |
| One person has at most one open request on the same tool | limit | approved | * |
| Neighbors see a tool's owner by first name only | hard to undo | proposed | * |

## Questions
- Do neighbors see an owner's first name or full name? Pick: first name only.
