# Go

Read when: writing or changing Go code, its tests included.

## Contents
- Concurrency
- HTTP
- Names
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

**R10. Meet a cross-cutting need of the API (CORS, panic recovery, request IDs, rate limiting, compression) with the middleware that ships with the API's router, in `app.Use`; never a hand-written check in a handler or a middleware written by hand.**
Source: code.md, "Fiber's `cors` middleware, not a hand-written origin check"
Good:
```go
import "github.com/gofiber/fiber/v3/middleware/cors"

func routes(app *fiber.App) {
	app.Use(cors.New(cors.Config{AllowOrigins: []string{"https://app.example.com"}}))
	app.Get("/api/tags", listTags)
}
```
Bad:
```go
func routes(app *fiber.App) {
	app.Use(func(c fiber.Ctx) error {
		if c.Get("Origin") == "https://app.example.com" {
			c.Set("Access-Control-Allow-Origin", "https://app.example.com")
		}
		return c.Next()
	})
	app.Get("/api/tags", listTags)
}
```

## Names

**R13. Never repeat the package's name in a name the package offers to others (`store.Store`): name the type for what it is to a caller (`store.Files`).**
Source: code.md, "How is subscriptions.Subscriptions passing the linting?"
Good:
```go
package store

// Files holds the names of the files kept.
type Files struct{ names []string }

func New() *Files { return &Files{} }
```
Bad:
```go
package store

// Store holds the names of the files kept.
type Store struct{ names []string }

func New() *Store { return &Store{} }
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

**R7. Put a package's unit tests in its external test package (`package foo_test`) and call only what the package offers to others.**
Source: testing.md, "External test package by default (`package foo_test`)."
Good:
```go
package text_test

import (
	"testing"

	"github.com/stretchr/testify/assert"

	"app/text"
)

func TestShorten(t *testing.T) {
	assert.Equal(t, "Hello", text.Shorten("Hello World", 5))
}
```
Bad:
```go
package text

import (
	"testing"

	"github.com/stretchr/testify/assert"
)

func TestShorten(t *testing.T) {
	assert.Equal(t, "Hello", Shorten("Hello World", 5))
}
```

**R11. Assert with testify: `require` for what must hold before the test goes on, `assert` for the rest; never `if got != want { t.Fatalf(...) }`.**
Source: code.md, "assertions are testify's `assert` and `require` (Go), never `if got != want { t.Fatalf(...) }`"
Good:
```go
func TestParse(t *testing.T) {
	got, err := feed.Parse(sample)
	require.NoError(t, err)
	assert.Equal(t, "Daily", got.Title)
}
```
Bad:
```go
func TestParse(t *testing.T) {
	got, err := feed.Parse(sample)
	if err != nil {
		t.Fatal(err)
	}
	if got.Title != "Daily" {
		t.Fatalf("got %q", got.Title)
	}
}
```

**R12. Fake a dependency in a unit test with testify's `mock` (`mock.Mock`, `.On(...)`, `AssertExpectations`); never a fake struct written by hand.**
Source: code.md, "a fake of a dependency is testify's `mock` (Go), never a hand-written struct"
Good:
```go
type mockMailer struct{ mock.Mock }

func (m *mockMailer) Deliver(to, body string) error {
	return m.Called(to, body).Error(0)
}

func TestConfirm(t *testing.T) {
	m := &mockMailer{}
	m.On("Deliver", "ana@example.com", "confirmed").Return(nil)
	require.NoError(t, signup.Confirm(m, "ana@example.com"))
	m.AssertExpectations(t)
}
```
Bad:
```go
type stubMailer struct{ delivered []string }

func (s *stubMailer) Deliver(to, body string) error {
	s.delivered = append(s.delivered, to+body)
	return nil
}

func TestConfirm(t *testing.T) {
	m := &stubMailer{}
	require.NoError(t, signup.Confirm(m, "ana@example.com"))
	assert.Len(t, m.delivered, 1)
}
```
