# Markup on milestone-1.design.md

1. Rounding belongs to `money`, not `tax`. Add `money.Percent(c Cents, pct int) Cents`, rounded half up to the cent; `tax.Add` only picks the rate and calls it. Move the rounding scenario's test to `money`.
2. Call the bad-input flow's test `TestBadRate`: all it gives is a bad rate.
