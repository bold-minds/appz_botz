# Importer spike (thrown away)

A spike of `ledger import` was written as one package to see the size of the work. With its tests it came to
about 1,100 changed lines:
- reading CSV files and mapping their columns: about 250
- reading OFX files (the SGML header, the transaction blocks, the dates and amounts): about 380
- reading QIF files: about 270
- dropping transactions already in the ledger: about 120
- the report of bad rows: about 80
