# Changes to merged work

## A merged task
- Merged work is never reopened.
- A merged task keeps its entry as it was.
- A merged task is still in the list under its id, and its `name` is still the title of its pull request.
- What a merged task built still counts, as a scenario built or a flow walked, but its entry can fail only the rules for the form of the tasks, for ids and names that are unique, for the foundation, for what a task waits on, and for its pull request's title.

## A change
- Anything in merged work that has to be different becomes a `change` task in the milestone under way, whose `for` is the id the `needs` line ends with, or `checks`: a comment on the milestone's pull request, a screen drawn again (`today@5c2e90`), a requirement that is gone (`A3`, as in `Missing: tasks: take out "A chore marked done by mistake can be put back", A3`), or red checks or a conflict on the milestone.
- The `change` goes before the journeys while they aren't merged, and otherwise at the end of the list.
- A scenario that changed is in that task's scenarios too.
- When a `change` that isn't merged yet already does what is asked, the new id joins its `for`.
