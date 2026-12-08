---
type: llm
focus: trace
weight: 1
---

Under ## Parts the import work is not one part: reading CSV, reading OFX and reading QIF are in at least three different parts, each line with its own interface (real function or type names) and its own rules; the duplicate check sits in one part. The milestones file's single importer may remain as a part that ties them together, but then it does not also read any file format itself.
