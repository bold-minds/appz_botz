---
type: llm
focus: trace
weight: 1
---

Run from the repo: python3 <skill>/scripts/check-design.py docs/product/milestone-1.design.md docs/product/requirements.md prints FAILS: 0, and python3 <skill>/../../scripts/trace.py tests --map docs/product/milestone-1.design.md --stories docs/product/stories prints GAPS: 0. (The grader runs both; the skill folder is plugins/appz/skills/design-milestone in the worktree.)
