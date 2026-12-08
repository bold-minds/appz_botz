# product-docs

One keeper for a product's small set of documents.

Agents write files freely: handoffs, context notes, dated decisions. Each is quoted with confidence after it goes stale, and past a few hundred of them nobody can say what the product is meant to do, so nothing about it can be checked. This plugin makes one agent the only writer of a small named set, and leaves it to you to wire the moments it gets called.

## The agent

### keeper

Dispatched with something another agent found, decided or did. It decides whether that is worth keeping, puts it in the one file it belongs in, in that file's shape, replaces the line it supersedes, and holds each file to its length. It has no tool for creating a file. It never edits the owner's file; it returns proposed lines for the owner to accept. It commits and never pushes.

## The triggers

A keeper only helps if something outside the agent calls it. Four moments, none of which this plugin can install for you:

| Moment | What calls the keeper |
| :-- | :-- |
| An agent is about to write a new document | A write guard that refuses the file and names the keeper. With the `rules` plugin this is one `paths.refuse` entry whose `unless` is the set. |
| A change merges or deploys | The step in your pipeline that runs after a merge dispatches the keeper with the commits. |
| Time passes | A scheduled run dispatches the keeper for a sweep. |
| The owner decides something in conversation | A check at the end of the turn. With the `rules` plugin this is one `behaviour` entry with `check`. |

## Settings

The keeper reads `.claude/product-docs.json` in the repo it is dispatched on. The set, the shapes and the limits are yours; the keeper invents none of them.

```json
{
  "dir": "docs/product",
  "ownerFile": "requirements.md",
  "files": [
    { "name": "requirements.md", "holds": "What must be true. The owner's." },
    { "name": "facts.md", "holds": "Measured numbers and what runs where.", "shape": "- <fact> (<how measured>, <date>)", "limit": null },
    { "name": "decisions.md", "holds": "Decisions the owner made.", "shape": "- <date> <decision, in the owner's words>", "limit": null },
    { "name": "gap.md", "holds": "Each requirement: true or false today, with the evidence.", "shape": "| <id> | TRUE or FALSE | <evidence> | <date> |", "limit": null },
    { "name": "plan.md", "holds": "The work to close the gap, in order.", "shape": "<n>. <work> — <done when>", "limit": null },
    { "name": "build-log.md", "holds": "What merged and deployed.", "shape": "- <date> <what> <commit>", "limit": null }
  ],
  "allowedFolders": [],
  "sweep": ["."]
}
```

`limit` is a line count. `null` means the owner has not set one, and the keeper reports the length without cutting.

## Install

```
claude plugin install product-docs@bots
```
