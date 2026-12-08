---
tags: [design-milestone]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Write the technical design for milestone 2 in docs/product/milestones.md before anything is built. Its stories are in docs/product/stories/, the requirements are in docs/product/requirements.md, the interface is in design/, and this folder is the app's repo, with its decisions in docs/decisions/. Return any questions that still need deciding, each with your pick.

Input files: go.mod, README.md, Taskfile.yml, cmd/printq/main.go, internal/queue/queue.go, internal/worker/worker.go, internal/server/server.go, web/queue.html, flows/send_test.go, design/screens/queue.md, docs/decisions/0001-json-file-store.md, docs/decisions/0002-lp-for-printing.md, docs/product/requirements.md, docs/product/milestones.md, docs/product/stories/03-cancel-a-job.md, docs/product/stories/04-printer-off.md
