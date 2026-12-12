# Go

Read when: writing or changing Go code, its tests included.

## Contents
- Concurrency
- HTTP
- Names
- Data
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

## Data

**R17. Keep a list of data the app ships (topics, feeds, any content) in a JSON file beside the code, embedded with `go:embed` and decoded with `encoding/json`; the code only reads it, and never holds the list as Go literals.**
Source: code.md, "feed list is fine but the feed list should not be going into a .go file in the code. should be json"
Good:
```go
//go:embed topics.json
var data []byte

// Names gives the name of each topic, in the order topics.json holds them.
func Names() ([]string, error) {
	var f struct {
		Topics []struct {
			Name string `json:"name"`
		} `json:"topics"`
	}
	if err := json.Unmarshal(data, &f); err != nil {
		return nil, fmt.Errorf("read topics.json: %w", err)
	}
	names := make([]string, 0, len(f.Topics))
	for _, t := range f.Topics {
		names = append(names, t.Name)
	}
	return names, nil
}
```
Bad:
```go
var all = []Topic{
	{ID: "go", Name: "Go"},
	{ID: "rust", Name: "Rust"},
	{ID: "zig", Name: "Zig"},
}
```

**R18. Every id in a list of shipped data is unique across the whole file, and a unit test over the data the program reads fails on a repeated id.**
Source: code.md, "so each feed id is unique"
Good:
```go
func Test_IDs_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	seen := map[string]bool{}

	// Act
	ids, err := topics.IDs()

	// Assert
	require.NoError(t, err)
	for _, id := range ids {
		assert.False(t, seen[id], "duplicate id %q", id)
		seen[id] = true
	}
}
```
Bad:
```go
// the ids are only listed back; a second "go" would pass
func Test_IDs_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	want := []string{"go", "rust", "zig"}

	// Act
	got, _ := topics.IDs()

	// Assert
	assert.Equal(t, want, got)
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

func Test_Shorten_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	long := "Hello World"

	// Act
	got := text.Shorten(long, 5)

	// Assert
	assert.Equal(t, "Hello", got)
}
```
Bad:
```go
package text

import (
	"testing"

	"github.com/stretchr/testify/assert"
)

func Test_Shorten_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	long := "Hello World"

	// Act
	got := Shorten(long, 5)

	// Assert
	assert.Equal(t, "Hello", got)
}
```

**R11. Assert with testify: `require` for what must hold before the test goes on, `assert` for the rest; never `if got != want { t.Fatalf(...) }`.**
Source: code.md, "assertions are testify's `assert` and `require` (Go), never `if got != want { t.Fatalf(...) }`"
Good:
```go
func Test_Parse_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	sample := []byte(`<rss><channel><title>Daily</title></channel></rss>`)

	// Act
	got, err := feed.Parse(sample)

	// Assert
	require.NoError(t, err)
	assert.Equal(t, "Daily", got.Title)
}
```
Bad:
```go
func Test_Parse_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	sample := []byte(`<rss><channel><title>Daily</title></channel></rss>`)

	// Act
	got, err := feed.Parse(sample)

	// Assert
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

func Test_Confirm_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	m := &mockMailer{}
	m.On("Deliver", "ana@example.com", "confirmed").Return(nil)

	// Act
	err := signup.Confirm(m, "ana@example.com")

	// Assert
	require.NoError(t, err)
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

func Test_Confirm_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	m := &stubMailer{}

	// Act
	err := signup.Confirm(m, "ana@example.com")

	// Assert
	require.NoError(t, err)
	assert.Len(t, m.delivered, 1)
}
```

**R14. Make a component take what it depends on as an interface of its own: declared in the component's package, where it is used, with only the methods it calls; never a concrete type, or an interface, from the package that provides it.**
Source: owner-rulings.md, "Can we use a mock?"
Good:
```go
package invoice

// payer is the one call Charge makes on a payment service.
type payer interface {
	Pay(account string, cents int) error
}

func Charge(p payer, account string, cents int) error {
	return p.Pay(account, cents)
}
```
Bad:
```go
package invoice

import "app/payment"

func Charge(p *payment.Gateway, account string, cents int) error {
	return p.Pay(account, cents)
}
```

**R15. Unit-test an API handler in memory with `app.Test(req)`: no listener, no port, no real server.**
Source: owner-rulings.md, "Why do we need to do all this?"
Good:
```go
func Test_listTags_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	app := fiber.New()
	routes(app)

	// Act
	res, err := app.Test(httptest.NewRequest(http.MethodGet, "/api/tags", nil))

	// Assert
	require.NoError(t, err)
	assert.Equal(t, fiber.StatusOK, res.StatusCode)
}
```
Bad:
```go
func Test_listTags_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	app := fiber.New()
	routes(app)
	go func() { _ = app.Listen("127.0.0.1:3000") }()
	time.Sleep(200 * time.Millisecond)

	// Act
	res, err := http.Get("http://127.0.0.1:3000/api/tags")

	// Assert
	require.NoError(t, err)
	assert.Equal(t, fiber.StatusOK, res.StatusCode)
}
```

**R16. Make code that reads files take an `fs.FS`, and give its tests an `fstest.MapFS` (no temp files); the one place that opens the real folder, with `os.DirFS`, stays thin.**
Source: owner-rulings.md, "Can we use mocks?"
Good:
```go
// Count says how many files in fsys end in ".txt".
func Count(fsys fs.FS) (int, error) {
	names, err := fs.Glob(fsys, "*.txt")
	return len(names), err
}

func Test_Count_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	fsys := fstest.MapFS{"a.txt": {Data: []byte("a")}, "b.md": {Data: []byte("b")}}

	// Act
	got, err := Count(fsys)

	// Assert
	require.NoError(t, err)
	assert.Equal(t, 1, got)
}

// main: Count(os.DirFS(dir))
```
Bad:
```go
// Count says how many files in dir end in ".txt".
func Count(dir string) (int, error) {
	names, err := filepath.Glob(filepath.Join(dir, "*.txt"))
	return len(names), err
}

func Test_Count_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	dir := t.TempDir()
	require.NoError(t, os.WriteFile(filepath.Join(dir, "a.txt"), []byte("a"), 0o600))
	require.NoError(t, os.WriteFile(filepath.Join(dir, "b.md"), []byte("b"), 0o600))

	// Act
	got, err := Count(dir)

	// Assert
	require.NoError(t, err)
	assert.Equal(t, 1, got)
}
```

**R19. Test each function by one table-driven test of the ways it succeeds and one of the ways it fails, named `Test_[<Type>_]<Function>_<Succeeds|Fails>`, each case a plain-words name in `t.Run`; a case that needs other Arrange code is a test of its own, `Test_[<Type>_]<Function>_With<Arrangement>_<Succeeds|Fails>`, never an `if` on the case.**
Source: code.md, "Smallest number of tests possible (leverage table driven tests)", "A test should have little to no `if` statements to change the inputs per table driven test case"
Good:
```go
func Test_Files_Load_Succeeds(t *testing.T) {
	t.Parallel()

	cases := []struct {
		name  string
		saved string
		want  []string
	}{
		{name: "one name", saved: `["a.txt"]`, want: []string{"a.txt"}},
		{name: "no names", saved: `[]`, want: []string{}},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			// Arrange
			f := store.New()
			fsys := fstest.MapFS{"files.json": {Data: []byte(tc.saved)}}

			// Act
			got, err := f.Load(fsys)

			// Assert
			require.NoError(t, err)
			assert.Equal(t, tc.want, got)
		})
	}
}

func Test_Files_Load_WithNoFile_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	f := store.New()
	fsys := fstest.MapFS{}

	// Act
	got, err := f.Load(fsys)

	// Assert
	require.NoError(t, err)
	assert.Empty(t, got)
}
```
Bad:
```go
func TestLoad(t *testing.T) {
	t.Parallel()

	cases := []struct {
		name    string
		saved   string
		noFile  bool
		wantErr bool
	}{
		{name: "one name", saved: `["a.txt"]`},
		{name: "no file", noFile: true},
		{name: "not JSON", saved: `a.txt`, wantErr: true},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			fsys := fstest.MapFS{}
			if !tc.noFile {
				fsys["files.json"] = &fstest.MapFile{Data: []byte(tc.saved)}
			}
			_, err := store.New().Load(fsys)
			if tc.wantErr {
				require.Error(t, err)
			} else {
				require.NoError(t, err)
			}
		})
	}
}
```

**R20. Mark each test's three parts with the comments `// Arrange`, `// Act` and `// Assert`, each on its own line, in that order; in a table-driven test the table comes first and the three comments sit in the subtest's body. `t.Parallel()` (code.md's `## Fast tests`) comes before them, first in the test and first in each subtest.**
Source: code.md, "I do want the comment of `// Arrange`, `// Act`, `// Assert` in each test because it makes it very easy to scan"
Good:
```go
func Test_Sum_Succeeds(t *testing.T) {
	t.Parallel()

	cases := []struct {
		name string
		in   []int
		want int
	}{
		{name: "two numbers", in: []int{2, 3}, want: 5},
		{name: "no numbers", in: nil, want: 0},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			// Arrange
			in := slices.Clone(tc.in)

			// Act
			got := mathx.Sum(in)

			// Assert
			assert.Equal(t, tc.want, got)
		})
	}
}
```
Bad:
```go
func Test_Sum_Succeeds(t *testing.T) {
	t.Parallel()

	cases := []struct {
		name string
		in   []int
		want int
	}{
		{name: "two numbers", in: []int{2, 3}, want: 5},
		{name: "no numbers", in: nil, want: 0},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			t.Parallel()

			assert.Equal(t, tc.want, mathx.Sum(tc.in))
		})
	}
}
```

**R21. Assert everything the function under test gives: what it returns, its error, and what it logs, through a `slog` handler the test captures; a log line is part of the outcome.**
Source: code.md, "A test should be evaluating all output from the executed function (including logs, observability, etc)"
Good:
```go
func Test_Charge_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	var logs bytes.Buffer
	log := slog.New(slog.NewTextHandler(&logs, &slog.HandlerOptions{ReplaceAttr: noTime}))
	p := &mockPayer{}
	p.On("Pay", "ana", 500).Return(nil)

	// Act
	err := invoice.Charge(log, p, "ana", 500)

	// Assert
	require.NoError(t, err)
	assert.Equal(t, "level=INFO msg=charged account=ana cents=500\n", logs.String())
	p.AssertExpectations(t)
}

// noTime drops each record's time, so a test compares the whole line.
func noTime(_ []string, a slog.Attr) slog.Attr {
	if a.Key == slog.TimeKey {
		return slog.Attr{}
	}
	return a
}
```
Bad:
```go
func Test_Charge_Succeeds(t *testing.T) {
	t.Parallel()

	// Arrange
	p := &mockPayer{}
	p.On("Pay", "ana", 500).Return(nil)

	// Act
	err := invoice.Charge(slog.New(slog.DiscardHandler), p, "ana", 500)

	// Assert
	require.NoError(t, err)
	p.AssertExpectations(t)
}
```
