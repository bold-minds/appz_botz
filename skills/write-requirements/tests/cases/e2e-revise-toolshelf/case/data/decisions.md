# Decisions: ToolShelf

## Proposals

### P1
Proposal: A borrower can cancel a request before the owner answers it.
Why: People change their minds, and an owner shouldn't answer a request nobody wants anymore.
Pick: accept
Status: open

### P2
Proposal: An owner can block a neighbor from asking to borrow their tools.
Why: An owner may not want to lend to everyone on the street.
Pick: reject
Status: open

### P3
Proposal: An owner gets a notice when a tool comes back.
Why: Owners asked to see who has their tools; a return closes that loop.
Pick: accept
Status: open

## Questions

### Q1
Question: Do neighbors see an owner's first name or full name?
Blocks: the street and tool screens can't show an owner until it is chosen
Pick: first name only
Why: easy for neighbors, and the least shared
Status: open

### Q2
Question: Which store keeps the tools, loans and requests?
Blocks: the server can't be written until it is chosen
Pick: SQLite in one file
Why: one street's data is small and one file is easy to back up
Status: open
