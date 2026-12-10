# Go

Read when: writing or changing Go code, its tests included.

## Contents
- Concurrency
- HTTP
- Logging
- Tests

## Concurrency

**R3. Start no goroutine inside a library package: offer a function that runs until its `ctx` is done, and let the caller start it.**
Source: code.md, "the caller starts concurrency, a library doesn't"
Good:
```go
// SweepEvery blocks, sweeping each tick, until ctx is done.
func (s *Cache) SweepEvery(ctx context.Context, every time.Duration) {
	t := time.NewTicker(every)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case now := <-t.C:
			s.Sweep(now)
		}
	}
}
```
Bad:
```go
func NewCache() *Cache {
	s := &Cache{}
	go func() {
		for {
			time.Sleep(time.Minute)
			s.Sweep(time.Now())
		}
	}()
	return s
}
```

## HTTP

**R8. Serve each API route by a v3 handler, `func(c Ctx) error` (the interface, never `*Ctx`), returning what its reply returns (`return c.JSON(v)`); never a `net/http` handler.**
Source: owner-rulings.md, "Go HTTP: Fiber v3 (`fiber.Ctx` interface). Handlers return their errors"
Good:
```go
func listTags(c fiber.Ctx) error {
	return c.JSON(fiber.Map{"tags": []string{"go", "web"}})
}

func routes(app *fiber.App) {
	app.Get("/api/tags", listTags)
}
```
Bad:
```go
func listTags(w http.ResponseWriter, _ *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	if err := json.NewEncoder(w).Encode(map[string][]string{"tags": {"go", "web"}}); err != nil {
		slog.Error("write tags", "error", err)
	}
}

func routes(mux *http.ServeMux) {
	mux.HandleFunc("GET /api/tags", listTags)
}
```

## Logging

**R4. Log with `slog` and key-value pairs; never `log`, `fmt.Print*` or a format string.**
Source: api-design.md, "Use `slog` exclusively. Never `fmt.Print*`, `log.Print*`, `log.Fatal*`."
Good:
```go
slog.Info("listening", "addr", addr)
if err := srv.ListenAndServe(); err != nil {
	slog.Error("server stopped", "error", err)
	os.Exit(1)
}
```
Bad:
```go
log.Printf("listening on %s", addr)
log.Fatal(srv.ListenAndServe())
```

## Tests

**R7. Put a package's unit tests in its external test package (`package foo_test`) and call only its exported names.**
Source: testing.md, "External test package by default (`package foo_test`)."
Good:
```go
package text_test

import (
	"testing"

	"app/text"
)

func TestShorten(t *testing.T) {
	if got := text.Shorten("Hello World", 5); got != "Hello" {
		t.Fatalf("got %q", got)
	}
}
```
Bad:
```go
package text

import "testing"

func TestShorten(t *testing.T) {
	if got := Shorten("Hello World", 5); got != "Hello" {
		t.Fatalf("got %q", got)
	}
}
```
