# Decisions: Found It

## Proposals

## Questions

### Q1
Question: What should the board and its program on the office server be built with?
Blocks: Every part's code.
Pick: Go, with plain HTML, CSS and JavaScript pages
Why: One small program to copy onto the server, nothing else to install; changing later means rewriting it. Other ways: Python, which the server needs installed; Node.js, the same.
Status: answered: Go, with plain HTML, CSS and JavaScript pages
Decided: December 7th, 2026

### Q2
Question: How does the office server keep the items and photos?
Blocks: How items are saved and how an update keeps them.
Pick: One SQLite file, with the photos as files beside it
Why: One file to back up and nothing else to run. The other way: a database program on the server, one more thing to keep going.
Status: answered: One SQLite file, with the photos as files beside it
Decided: December 7th, 2026
