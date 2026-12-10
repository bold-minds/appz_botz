//go:build behavior

// Package features_test runs the scenarios of the .feature files in this folder with godog, on the tally command
// built from the code.
package features_test

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"testing"

	"github.com/cucumber/godog"
)

// tally is where the run builds the tally command.
var tally string

func TestFeatures(t *testing.T) {
	tally = filepath.Join(t.TempDir(), "tally")
	suite := godog.TestSuite{
		ScenarioInitializer: func(sc *godog.ScenarioContext) {
			foundationSteps(sc)
			addAndShowSteps(sc)
			keptSteps(sc)
		},
		Options: &godog.Options{Format: "pretty", Paths: []string{"."}, Strict: true, NoColors: true, TestingT: t},
	}
	if suite.Run() != 0 {
		t.Fatal("a scenario fails")
	}
}

// build builds the tally command from the code.
func build() error {
	if out, err := exec.Command("go", "build", "-o", tally, "../cmd/tally").CombinedOutput(); err != nil {
		return fmt.Errorf("no tally command in the code yet: %w\n%s", err, out)
	}
	return nil
}

// run runs the built tally command with args, its home folder home, and gives what it printed.
func run(home string, args ...string) (string, error) {
	cmd := exec.Command(tally, args...)
	cmd.Env = append(os.Environ(), "HOME="+home)
	out, err := cmd.CombinedOutput()
	return string(out), err
}

// homeFolder gives each scenario an empty home folder of its own, removed after it.
func homeFolder(sc *godog.ScenarioContext, home *string) {
	sc.Before(func(ctx context.Context, _ *godog.Scenario) (context.Context, error) {
		var err error
		*home, err = os.MkdirTemp("", "tally-home-")
		return ctx, err
	})
	sc.After(func(ctx context.Context, _ *godog.Scenario, err error) (context.Context, error) {
		return ctx, os.RemoveAll(*home)
	})
}

func foundationSteps(sc *godog.ScenarioContext) {
	var home string
	var ran error
	homeFolder(sc, &home)
	sc.Step(`^tally is built from the code$`, build)
	sc.Step(`^it is run with show$`, func() {
		_, ran = run(home, "show")
	})
	sc.Step(`^it exits without an error$`, func() error {
		return ran
	})
}
