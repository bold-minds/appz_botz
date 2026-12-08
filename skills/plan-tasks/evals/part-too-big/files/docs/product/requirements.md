# ledger: requirements

## Adding and listing
**A1. A person adds a transaction to an account: its date, payee and amount.**
From: design/commands.md
**A2. A person lists an account's transactions, oldest first, and sees its balance.**
From: design/commands.md

## Importing
**C1. A person imports a bank's CSV export into an account.**
From: design/commands.md#ledger-import
**C2. A person imports a bank's OFX export, version 1 or 2, into an account.**
From: design/commands.md#ledger-import
**C3. A person imports a bank's QIF export into an account.**
From: design/commands.md#ledger-import
**C4. A transaction already in the account, with the same date, payee and amount, is skipped, not added twice.**
From: design/commands.md#ledger-import
**C5. Rows that can't be read are reported by row number and why; the rest are still imported.**
From: design/commands.md#ledger-import
**C6. A file that is none of CSV, OFX or QIF is refused, and nothing is added.**
From: design/commands.md#ledger-import
