//go:build behavior

package features_test

import (
	"bytes"
	"context"
	"fmt"
	"path/filepath"
	"strings"

	"github.com/cucumber/godog"

	"tally/commands"
	"tally/counts"
)

// addAndShowSteps run tally's commands on real counts, as the command does, all in one run.
func addAndShowSteps(sc *godog.ScenarioContext) {
	var home string
	var c *counts.Counts
	var shown string
	homeFolder(sc, &home)
	sc.Before(func(ctx context.Context, _ *godog.Scenario) (context.Context, error) {
		var err error
		c, err = counts.Open(filepath.Join(home, ".tally"))
		return ctx, err
	})
	tally := func(args ...string) error {
		var out, errOut bytes.Buffer
		if code := commands.Run(c, args, &out, &errOut); code != 0 {
			return fmt.Errorf("tally %v exited %d: %s", args, code, errOut.String())
		}
		shown = out.String()
		return nil
	}
	counted := func(thing string, times int) error {
		for range times {
			if err := tally("add", thing); err != nil {
				return err
			}
		}
		return nil
	}
	sc.Step(`^"([^"]*)" has been counted once$`, func(thing string) error { return counted(thing, 1) })
	sc.Step(`^"([^"]*)" has been counted three times and "([^"]*)" once$`, func(a, b string) error {
		if err := counted(a, 3); err != nil {
			return err
		}
		return counted(b, 1)
	})
	sc.Step(`^someone runs tally (.+)$`, func(args string) error { return tally(strings.Fields(args)...) })
	sc.Step(`^(\w+)'s count is (\d+), one more than before$`, func(thing string, n int) error {
		if err := tally("show"); err != nil {
			return err
		}
		if want := fmt.Sprintf("%s %d\n", thing, n); shown != want {
			return fmt.Errorf("tally show = %q, want %q", shown, want)
		}
		return nil
	})
	sc.Step(`^it lists (\w+) with (\d+) first, then (\w+) with (\d+)$`, func(a string, n int, b string, m int) error {
		if want := fmt.Sprintf("%s %d\n%s %d\n", a, n, b, m); shown != want {
			return fmt.Errorf("tally show = %q, want %q", shown, want)
		}
		return nil
	})
}
