# Go

The starter's golangci-lint already checks much of how Go is written. These rules cover what it doesn't check, and SKILL.md's steps 25 to 28 still apply to every Go test and every list the app ships.

## Concurrency

- Give every goroutine a known way to stop, and start no goroutine inside a library package. Offer a function that runs until its `ctx` is done instead, such as `SweepEvery(ctx, every)`, and let the caller start it with `go`.

## HTTP

- Serve each API route with a Fiber v3 handler, `func(c fiber.Ctx) error`, that returns what its reply returns, as in `return c.JSON(v)`. Never write a `net/http` handler, because the lint only stops the other web frameworks.
- Meet a need that every route shares, such as CORS, panic recovery, request IDs, rate limiting or compression, with the middleware that comes with Fiber, added with `app.Use`. Never write the check into a handler or write a middleware of your own for it.
- Give every call that leaves the program a time limit: an `http.Client` with a `Timeout`, or a `ctx` from `context.WithTimeout` for a request or a command.

## Names

- Never repeat the package's name in a name the package exports, as in `store.Store`, and name the type for what it is to a caller, such as `store.Files`. The lint catches the name only when it starts with the package's name and goes on, as in `store.StoreFiles`.

## Data

- Keep each list the app ships in a JSON file, as step 28 says. The lint fails a list kept in a package-level variable, but a function that returns the list as a literal gets past it and is just as wrong.

## Logging

- Log with `log/slog` and key-value pairs, as in `log.Info("charged", "account", account)`. Never log with the `log` package or with a message built by `fmt.Sprintf`. The lint already fails `fmt.Print*`, and `log.Fatal` outside `main`.

## Errors

- Decide what an error is with `errors.Is`, `errors.As` or a typed error, and never by its text.
- Handle each error once: return it, wrapped with what was being done, or log it and go on, but never both.

## Programs

- Keep a `main` package's logic in a function such as `run`, which its tests call, and have `main()` only call it, as the starter's `cmd/server/main.go` does.

## Tests

- Put a program's integration tests next to it in `cmd/<program>/`, start each of their files with `//go:build integration`, and start the program through its `run` function on a free port, as the starter's own integration tests do.
- Give each unit test a name that no other test in its folder has.
- Call `t.Parallel()` first in each test and first in each subtest, before `// Arrange`. The lint checks that the call is there, but not where it is.
- Assert with testify, using `require` for what has to hold before the test can go on and `assert` for the rest. Never check with `if got != want { t.Fatalf(...) }`.
- Make a component take each thing it depends on as an interface of its own, declared in the component's package, where it's used, with only the methods it calls. Never take a concrete type, or an interface, from the package that provides it.
- Fake that interface in a unit test with testify's `mock`, which means `mock.Mock`, `.On(...)` and `AssertExpectations`, and never with a fake written by hand.
- Capture what the function logs with a `slog` handler that writes to a buffer, and compare the whole line, so that the test asserts the logs as step 25 says. Drop the time from each record, because it changes on every run.

  Good:

  ```go
  // Package invoice charges for an invoice.
  package invoice

  import (
  	"fmt"
  	"log/slog"
  )

  // payer is the one call Charge makes on a payment service.
  type payer interface {
  	Pay(account string, cents int) error
  }

  // Charge has the payer take cents from account, and logs it.
  func Charge(log *slog.Logger, pay payer, account string, cents int) error {
  	err := pay.Pay(account, cents)
  	if err != nil {
  		return fmt.Errorf("pay: %w", err)
  	}

  	log.Info("charged", "account", account, "cents", cents)

  	return nil
  }
  ```

  ```go
  package invoice_test

  import (
  	"bytes"
  	"fmt"
  	"log/slog"
  	"testing"

  	"github.com/stretchr/testify/assert"
  	"github.com/stretchr/testify/mock"
  	"github.com/stretchr/testify/require"

  	"github.com/bold-minds/starter/internal/invoice"
  )

  type mockPayer struct{ mock.Mock }

  func (m *mockPayer) Pay(account string, cents int) error {
  	err := m.Called(account, cents).Error(0)
  	if err != nil {
  		return fmt.Errorf("pay: %w", err)
  	}

  	return nil
  }

  func Test_Charge_Succeeds(t *testing.T) {
  	t.Parallel()

  	// Arrange
  	var logs bytes.Buffer

  	log := slog.New(slog.NewTextHandler(&logs, &slog.HandlerOptions{ReplaceAttr: noTime}))
  	pay := new(mockPayer)
  	pay.On("Pay", "acct-1", 500).Return(nil)

  	// Act
  	err := invoice.Charge(log, pay, "acct-1", 500)

  	// Assert
  	require.NoError(t, err)
  	assert.Equal(t, "level=INFO msg=charged account=acct-1 cents=500\n", logs.String())
  	pay.AssertExpectations(t)
  }

  // noTime drops each record's time, so that a test can compare the whole line.
  func noTime(_ []string, attr slog.Attr) slog.Attr {
  	if attr.Key == slog.TimeKey {
  		return slog.Attr{}
  	}

  	return attr
  }
  ```

- Test an API handler in memory with Fiber's `app.Test(req)`, as the starter's `internal/server_test.go` does, with no listener, no port and no real server.
- Make code that reads files take an `fs.FS`, and give its tests an `fstest.MapFS` instead of files in a temporary folder. Keep the one place that opens the real folder with `os.DirFS` thin.
