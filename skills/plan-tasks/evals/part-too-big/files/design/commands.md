# ledger: commands

## ledger import
`ledger import --account <name> <file>`: reads a bank's export (CSV, OFX or QIF, by the file's contents) and adds
each transaction to the account. Prints `Imported N, skipped M already in the ledger, K bad rows`, then one line per
bad row: `row <n>: <why>`. Exit status 0 when anything was imported or skipped, 1 when nothing could be read.

CSV: a header row; the columns Date, Payee and Amount are found by name, any order, any case. Dates as YYYY-MM-DD
or DD/MM/YYYY. Amounts with a point, a minus sign for money out.
OFX: version 1 (SGML) and 2 (XML); each STMTTRN's DTPOSTED, NAME and TRNAMT.
QIF: `!Type:Bank`; each record's D, P and T lines, ending with `^`.
A transaction already in the ledger for that account (same date, payee and amount) is skipped.
