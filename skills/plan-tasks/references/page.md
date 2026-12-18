# The tasks page

## Making it
- Make the page from `page.html` with `make-page`, as: `make-page ${CLAUDE_SKILL_DIR}/page.html <out>/tasks.json <out>/tasks.html stories=<stories> milestones=<milestones> system=<system>/system.json words=<words>`. For milestone 0, which has no stories, leave out `stories=`.
- The page is one self-contained file: inline CSS, no script, no drawing, nothing fetched.
- The page is light and dark, and one column on a phone.
- `tasks.html` was made after the last change to the files it shows. The hook checks only the ones in the same folder.

## What it shows
- The page opens with the milestone's name, and what people can do after it.
- Then the tasks in order, a simple ordered list: each one's name, how many scenarios it has, about how many lines it changes, and a link to its card.
- A card for each task, titled with its name.
- A card says what the task builds and shows each scenario by name as Given, When, Then, with its words from the stories.
- Where a scenario is based on the owner's words or on a default, the card says so.
- A card lists the parts the task touches and what it waits on, and shows `nothing` for a task that waits on nothing.
- A `change` card shows the comment it is for.
- On the cards of the last tasks, each journey as its steps in order, and each chaos test as what breaks and what people then see, from `system.json`.
- Text in backticks is shown as a quiet name chip, the rest escaped.

## Comments
- When the owner comments, the comment's `about` is the card's title or the scenario's name.
