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
