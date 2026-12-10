//go:build behavior

package features_test

import (
	"fmt"
	"strings"

	"github.com/cucumber/godog"
)

// keptSteps run the built tally command once for each step, as people run it, so only what it keeps is seen.
func keptSteps(sc *godog.ScenarioContext) {
	var home, shown string
	homeFolder(sc, &home)
	sc.Step(`^"([^"]*)" was counted$`, func(thing string) error {
		if err := build(); err != nil {
			return err
		}
		if out, err := run(home, "add", thing); err != nil {
			return fmt.Errorf("tally add %s: %w\n%s", thing, err, out)
		}
		return nil
	})
	sc.Step(`^tally show is run next time$`, func() error {
		var err error
		shown, err = run(home, "show")
		return err
	})
	sc.Step(`^it still shows (\w+) with its count$`, func(thing string) error {
		if !strings.HasPrefix(shown, thing+" 1\n") {
			return fmt.Errorf("tally show = %q, want %s with its count, 1", shown, thing)
		}
		return nil
	})
}
