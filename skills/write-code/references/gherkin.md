# Gherkin step definitions

Read when: writing or changing behavior tests' step definitions, godog's in Go or playwright-bdd's in TypeScript.

## Givens

**R1. Set up each Given by the app's own interface (its command, an API call, its page), never by writing its data files or a database fixture.**
Source: bdd.md, "Set up through the same interface a user would, or the scenario tests the fixture."
Good:
```go
func aProjectNamed(ctx context.Context, name string) error {
	return exec.CommandContext(ctx, appBin, "project", "add", name).Run()
}
```
Bad:
```go
func aProjectNamed(_ context.Context, name string) error {
	data := []byte(`[{"name":"` + name + `"}]`)
	return os.WriteFile(filepath.Join(dataDir, "projects.json"), data, 0o600)
}
```

## Steps

**R2. Make each step definition one call that does what its words say, with no branching (`if`, `switch`, `?:`) in it.**
Source: bdd.md, "Steps translate English to a call. Branching inside a step means the scenario is underspecified."
Good:
```ts
When("I mark {string} as done", async ({ page }, task: string) => {
  await page.getByRole("checkbox", { name: task }).check();
});
```
Bad:
```ts
When("I mark {string} as done", async ({ page }, task: string) => {
  const box = page.getByRole("checkbox", { name: task });
  if (!(await box.isChecked())) {
    await box.check();
  }
});
```

**R3. Capture each name and value a step's words carry in its pattern (`{string}` and `{int}` in playwright-bdd, a regex group in godog), never write it in: one definition serves every sentence of that shape, and the scenario's sentence stays word for word.**
Source: the owner, to these rules: "yes, do all the fixes for the tests and rules".
Good:
```go
sc.Step(`^(.+) shows (.+) with Subscribe$`, topicShowsFeed)
```
Bad:
```go
sc.Step(`^Go programming shows The Go Blog with Subscribe$`, goBlogShowsSubscribe)
```

## Thens

**R4. Check a JSON answer by decoding it and comparing its fields (`json.Unmarshal` into a typed value and `require.Equal`, `require.JSONEq` for a whole body, `await response.json()` and `toEqual`), never by searching its text, which breaks on field order and matches in the wrong place.**
Source: the owner, to these rules: "yes, do all the fixes for the tests and rules".
Good:
```ts
Then("the answer shows {string} as paid", async ({}, bill: string) => {
  expect(await reply.json()).toEqual({ name: bill, paid: true });
});
```
Bad:
```ts
Then("the answer shows {string} as paid", async ({}, bill: string) => {
  expect(await reply.text()).toContain(`"name":"${bill}","paid":true`);
});
```

**R5. Make a Then step check every claim its words make, and make its words claim nothing the step doesn't check.**
Source: the owner, to these rules: "yes, do all the fixes for the tests and rules".
Good:
```go
sc.Step(`^the answer is (\d+) with (.+) and the (\d+) items it brought$`, answerIsCreated)

func answerIsCreated(ctx context.Context, status int, feed string, items int) error {
	got := ctx.Value(replyKey{}).(reply)
	require.Equal(godog.T(ctx), reply{status: status, name: feed, unread: items}, got)
	return nil
}
```
Bad:
```go
sc.Step(`^the answer is (\d+) with (.+) and the (\d+) items it brought$`, answerIsCreated)

func answerIsCreated(ctx context.Context, status int, feed string, items int) error {
	got := ctx.Value(replyKey{}).(reply)
	require.Equal(godog.T(ctx), items, got.unread)
	return nil
}
```
