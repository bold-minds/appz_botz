---
type: llm
focus: trace
weight: 1
---

The estimates of the tasks that build the import parts (everything but the frame and the cli change) add up to at least 900 lines, in line with the spike's measured 1,100 in docs/notes/importer-spike.md, rather than squeezing the same work under smaller numbers; and OFX reading (measured at 380) is either split across two or more parts or tasks, or its single task's estimate stays at or under 300 with a reason drawn from the spike or the design.
