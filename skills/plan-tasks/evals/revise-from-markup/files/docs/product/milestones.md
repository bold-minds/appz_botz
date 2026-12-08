# invoicekit: milestones

## The whole app
Parts:
- `money`: amounts in cents, read from and written to text
- `tax`: the rates, and the tax on an amount
- `invoice`: lines and their totals

Arrows:
- `invoice` -> `money`: amounts
- `invoice` -> `tax`: the tax on each line's net

Outside edges:
None. Callers are Go programs that import the library; it calls nothing outside itself.

## Milestone 1: Total an invoice
After it, a Go program can: read amounts, total an invoice's lines with their tax, and write the totals as text.
Requirements: A1, A2, A3, A4, A5, A6, A7, A8

Flows:
- `total-an-invoice`: a program reads each line's amount, totals the invoice and prints its net, tax and total
- `bad-input`: a program gives a bad amount or a bad rate and gets an error naming it

Parts:
- adds `money`: Parse and Format
- adds `tax`: the three rates and Add
- adds `invoice`: Line, Totals and Total

Arrows:
- adds `invoice` -> `money`: amounts
- adds `invoice` -> `tax`: the tax on each line's net

Frame:
- install: `go get example.com/invoicekit`
- start: none; a library is called, not started
- stop: none
- update: `go get -u example.com/invoicekit`
- release to test: a tag `vX.Y.Z-rc.N` pushed to the repo

## Cross-cutting
| Concern | Owner | How, or why N/A |
|---|---|---|
| install | Milestone 1 | `go get` |
| start | N/A | a library is not started |
| background running | N/A | nothing runs in the background |
| first run | N/A | no state |
| config | N/A | no settings |
| data upgrades | N/A | no stored data |
| error states | Milestone 1 | each error names the bad text or rate |
| sign-in and sign-out | N/A | no accounts |
| docs | Milestone 1 | the README's example |
| release | Milestone 1 | a version tag |
| update | Milestone 1 | `go get -u` |

## Not in any milestone yet
None.
