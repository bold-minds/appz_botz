# Import a bank file

Shows: a person imports their bank's export into an account.
Design: design/commands.md#ledger-import

## Journey
Given a bank's CSV export of three transactions, when the person imports it into "current", then all three are in "current" and they are told "Imported 3".

## Scenarios
1. Given a CSV export with columns Date, Payee and Amount, when the person imports it, then each row is in the account. (C1)
2. Given a CSV export whose columns are amount, date and payee, in that order and in lower case, when the person imports it, then each row is in the account. (C1)
3. Given an OFX version 1 export, when the person imports it, then each transaction is in the account. (C2)
4. Given an OFX version 2 export, when the person imports it, then each transaction is in the account. (C2)
5. Given a QIF export, when the person imports it, then each record is in the account. (C3)
6. Given a file already imported, when the person imports it again, then nothing is added and they are told "skipped 3 already in the ledger". (C4)
7. Given a CSV export whose second row has the amount "twelve", when the person imports it, then the other rows are in the account and they are told "row 2: amount twelve is not a number". (C5)
8. Given a PDF statement, when the person imports it, then nothing is added and they are told the file is not CSV, OFX or QIF, so they download the bank's CSV, OFX or QIF export. (C6)

## Changelog
