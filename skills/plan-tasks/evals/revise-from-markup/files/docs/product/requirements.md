# invoicekit: requirements

## Amounts
**A1. An amount is read from text such as "12.50" into whole cents.**
From: design/api.md#money
**A2. Text that is not an amount, such as "12.5.0", "abc" or nothing, gives an error naming the text.**
From: design/api.md#money
**A3. An amount is written back as text with a point and two decimals: 1250 cents is "12.50".**
From: design/api.md#money

## Tax and totals
**A4. Each line's net is its quantity times its unit price.**
From: design/api.md#invoice
**A5. Tax is worked out per line at the line's rate (standard 20%, reduced 5%, zero 0%), rounded half up to the cent.**
From: design/api.md#tax
**A6. A rate other than standard, reduced or zero gives an error naming the rate.**
From: design/api.md#tax
**A7. An invoice's totals are the sums of its lines' net and tax, and the two added together.**
From: design/api.md#invoice
**A8. An invoice of 10000 lines is totalled within 20 ms.**
From: design/api.md#invoice
