# invoicekit: the library's functions

## money
- `type Cents int64`: an amount in whole cents.
- `func Parse(s string) (Cents, error)`: reads "12.50" as 1250.
- `func Format(c Cents) string`: writes 1250 as "12.50".

## tax
- `type Rate string`: "standard" (20%), "reduced" (5%) or "zero" (0%).
- `func Add(net Cents, r Rate) (Cents, error)`: the tax on net at the rate, rounded half up to the cent.

## invoice
- `type Line struct { Qty int; Unit money.Cents; Rate tax.Rate }`
- `type Totals struct { Net, Tax, Total money.Cents }`
- `func Total(lines []Line) (Totals, error)`
