# ledger: milestones

## The whole app
Parts:
- `cli`: the ledger command and its subcommands
- `ledger`: the transactions, in the ledger file
- `importer`: reads bank files into transactions

Arrows:
- `cli` -> `ledger`: add and list
- `cli` -> `importer`: the file to import
- `importer` -> `ledger`: the new transactions, and the ones already there

Outside edges:
- `bank file`: the export a person downloads from their bank

## Milestone 1: Add and list
After it, a person can: add transactions by hand, list them and see the balance.
Requirements: A1, A2

Flows:
- `add-and-list`: a person adds a transaction and lists it

Parts:
- adds `cli`: add, list, balance
- adds `ledger`: Open, Add, List

Arrows:
- adds `cli` -> `ledger`: add and list

Frame:
- install: `task install` puts `ledger` on the PATH
- start: none; `ledger` runs and exits
- stop: none
- update: `task install` again
- release to test: a tag `vX.Y.Z-rc.N`

## Milestone 2: Import bank files
After it, a person can: import their bank's CSV, OFX or QIF export into an account, with duplicates skipped and bad rows reported.
Requirements: C1, C2, C3, C4, C5, C6

Flows:
- `import-a-bank-file`: a person imports a bank file and sees how many were imported, skipped and bad
- `import-the-same-file-twice`: a person imports the same file again and nothing is added twice

Parts:
- adds `importer`: reads CSV, OFX and QIF, maps them to transactions, drops duplicates, reports bad rows
- changes `cli`: `ledger import`

Arrows:
- adds `cli` -> `importer`: the file to import
- adds `importer` -> `ledger`: the new transactions, and the ones already there

## Cross-cutting
| Concern | Owner | How, or why N/A |
|---|---|---|
| install | Milestone 1 | `task install` |
| start | N/A | a command that runs and exits |
| background running | N/A | nothing runs in the background |
| first run | Milestone 1 | no ledger file yet: an empty ledger |
| config | N/A | no settings |
| data upgrades | N/A | the ledger file's form does not change |
| error states | Milestone 2 | bad rows and unreadable files |
| sign-in and sign-out | N/A | local, one household |
| docs | Milestone 1 | `ledger help` and the README |
| release | Milestone 1 | a version tag |
| update | Milestone 1 | `task install` again |

## Not in any milestone yet
None.
