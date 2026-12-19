# Journeys

## Writing them

- Write the journeys and the chaos tests last, for code that's already there, in `tests/e2e/` and `tests/chaos/`, in TypeScript with Playwright, and skip the steps that write the scenarios first.
- Write each journey as one person going from start to finish, focused the way `tasks.json` lists it, running the whole app under Compose, and starting from the app restarted on empty data.
- Write a chaos test that really breaks something, by stopping a service, making a file unwritable or having the mock server fail. It then checks that people see what `system.json` says they should, puts things back, and checks that the app works again.

## When one fails

- Expect them to pass at once. When one doesn't, it has found a fault: write a unit test that shows the fault, then the smallest fix. App code changes only that way.
