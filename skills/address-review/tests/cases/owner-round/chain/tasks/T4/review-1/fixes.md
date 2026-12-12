# Fixes: M1 T4, on 9970c9ed8131e9b48b60efe3b4bd0395a2640bbf

- `staff-1`: the compose entry point stops with the copy's own error when a seed can't be copied, and no longer hides it.
- `staff-2`: take /seed out of the Dockerfile; compose adds it as a volume only the tests use.
- `staff-3`: the seed is emptied again once the program has started, so every restart is empty as compose.yaml says.
- `staff-4`: drop the After hook: startWith empties the seed itself.
- `staff-5`: type the seeded feeds as the store's feed.
- `staff-6`: stop seeding items.json, which nothing reads yet.
- `staff-7`: the behavior project runs at a phone's width in the config, not inside a step.
- `staff-8`: drop the vacuous line count for The Go Blog and the redundant cut check.
- `staff-9`: the topic screen's prop is `id`; `topic` is the found topic.
- `staff-10`: Subscribe is `type="button"` and names its feed.
- `staff-11`: a topic address Feedling doesn't have shows All items, as the Router's (a) says.
- `staff-12`: drop the class-name wrap test; the browser-driven behavior test checks wrapping.
- `staff-13`: drop `topic ?? ""` in the topic page.
- `staff-14`: the topic page's test checks the island is given the address's topic id.
