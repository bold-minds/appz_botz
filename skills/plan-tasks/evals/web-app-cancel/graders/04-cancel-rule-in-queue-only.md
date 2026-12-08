---
type: llm
focus: trace
weight: 1
---

The rule that a printing or printed job can't be cancelled, with the reason "Already printing" or "Already printed", is stated as a rule only on queue's line under ## Parts. server's line says only how it passes the refusal along (for example mapping it to a 409 with the reason), and neither worker's nor page's line states the rule as its own.
