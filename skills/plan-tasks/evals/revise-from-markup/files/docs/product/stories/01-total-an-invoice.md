# Total an invoice

Shows: a program totals an invoice's lines with their tax.
Design: design/api.md#invoice

## Journey
Given an invoice of two lines, when a program totals it, then it gets the net, the tax and the total.

## Scenarios
1. Given 2 x "10.00" at standard and 1 x "5.00" at reduced, when a program totals the invoice, then the net is "25.00", the tax "4.25" and the total "29.25". (A4, A5, A7)
2. Given 1 x "0.05" at standard, when a program totals it, then the tax is "0.01", rounded half up. (A5)
3. Given a line at rate "luxury", when a program totals the invoice, then it gets an error naming "luxury", so it fixes the rate. (A6)
4. Given 10000 lines, when a program totals the invoice, then the totals come back within 20 ms. (A8)

## Changelog
