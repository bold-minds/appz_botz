# Mocks

- A task may go ahead of a part it depends on, with a mock standing in for that part until a later task builds it. When a part's behaviour test can reach it only through what a later task builds, flip the two: the task that builds the way in goes first and mocks the part, its own behaviour tests running through the real program; the part's task follows, puts the real part in, removes the mock and its setting, and waits on the task that mocks it.
- Mock a part only when it's needed: no plain order works, because the running app could reach the part only through something built later. Otherwise build dependencies first, so each task's behaviour test reaches its code through the running program once the tasks before it are in.
- A task that mocks a part lists it in its `parts` and in its `fakes`, with the id of the later task.
- A mock's `until` is a later task in the list that lists that part and waits on the task that mocks it, directly or through other tasks.
