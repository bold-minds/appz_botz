# Milestone 1: Total an invoice: design

## Diagram
```mermaid
flowchart LR
  calc["invoicecalc (flow program)"] -->|lines as text| invoice
  invoice -->|Parse, Format| money
  invoice -->|Add net, rate| tax
  classDef new fill:#dfd
  class money,tax,invoice new
```

## Parts
- adds `money`. Interface: `type Cents int64`, `Parse(s string) (Cents, error)`, `Format(c Cents) string`. Rules: reads a point and up to two decimals into cents (02-1); refuses any other text with an error naming it (02-2); writes two decimals (02-3).
- adds `tax`. Interface: `type Rate string`, `Add(net money.Cents, r Rate) (money.Cents, error)`. Rules: standard 20%, reduced 5%, zero 0%, rounded half up to the cent (01-2); any other rate is an error naming it (01-3).
- adds `invoice`. Interface: `Line`, `Totals`, `Total(lines []Line) (Totals, error)`. Rules: net is quantity times unit price; totals are the sums (01-1). It passes a rate error along unchanged.

## Arrows
- adds `invoice` → `money`. Call: `Format` on the totals. Data: cents. Errors: none cross.
- adds `invoice` → `tax`. Call: `Add(net, rate)` per line. Data: net in cents, the rate; the tax back. Errors: an unknown rate's error, returned by `Total` as it is.

## Flows
- `total-an-invoice` (`TestTotalAnInvoice`): `flows/total_test.go`; installed with `task install` (builds `cmd/invoicecalc`), run as `invoicecalc 2x10.00:standard 1x5.00:reduced`; no stand-in, nothing outside. It prints "net 25.00 tax 4.25 total 29.25".
  - perf `ten-thousand-lines` (`TestTotalTenThousandLines`, A8: 10000 lines, 20 ms): the same program totals 10000 lines within 20 ms.
- `bad-input` (`TestBadInput`): `flows/bad_test.go`; the same program given `1x5.00:luxury` prints an error naming "luxury" and exits 1.

## Scenario → test
- `01-1` flow `TestTotalAnInvoice`
- `01-2` part `TestAdd`
- `01-3` flow `TestBadInput`
- `01-4` flow `TestTotalTenThousandLines`
- `02-1` part `TestParse`
- `02-2` part `TestParse`
- `02-3` part `TestFormat`

## Tasks
- `T1` frame: the standard checks; stand-ins for `money`, `tax` and `invoice` returning zero; `cmd/invoicecalc`; `install` and the release-to-test tag task; the flows, red. Tests: `TestTotalAnInvoice`, `TestTotalTenThousandLines`, `TestBadInput`. About 220 lines. After: none.
- `T2` part `money`: Parse and Format. Tests: `TestParse`, `TestFormat`. About 120 lines. After: T1. Beside: T3, T4.
- `T3` part `tax`: the rates and Add. Tests: `TestAdd`. About 80 lines. After: T1. Beside: T2, T4.
- `T4` part `invoice`: Total. Tests: none; its flow proves it. About 60 lines. After: T1. Beside: T2, T3.

Defaults taken: the flow program's argument form `<qty>x<amount>:<rate>`, as no design gives one.
