package commands_test

import (
	"bytes"
	"path/filepath"
	"testing"

	"tally/commands"
	"tally/counts"
)

func run(t *testing.T, c *counts.Counts, args ...string) (int, string, string) {
	t.Helper()
	var out, errOut bytes.Buffer
	code := commands.Run(c, args, &out, &errOut)
	return code, out.String(), errOut.String()
}

func open(t *testing.T) *counts.Counts {
	t.Helper()
	c, err := counts.Open(filepath.Join(t.TempDir(), "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	return c
}

func TestRunAddCountsTheThing(t *testing.T) {
	c := open(t)
	if code, out, _ := run(t, c, "add", "cup"); code != 0 || out != "" {
		t.Fatalf("add cup = %d %q, want 0 and nothing", code, out)
	}
	if code, out, _ := run(t, c, "show"); code != 0 || out != "cup 1\n" {
		t.Errorf("show after add cup = %d %q, want 0 and \"cup 1\\n\"", code, out)
	}
}

func TestRunShowListsEachThingWithItsCount(t *testing.T) {
	c := open(t)
	for _, thing := range []string{"tea", "cup", "cup"} {
		run(t, c, "add", thing)
	}
	if _, out, _ := run(t, c, "show"); out != "cup 2\ntea 1\n" {
		t.Errorf("show = %q, want the most counted first", out)
	}
}

func TestRunGivesTheUsageOnTheErrorStream(t *testing.T) {
	code, out, errOut := run(t, open(t), "count")
	if code != 2 || out != "" || errOut != "usage: tally add <thing> | tally show\n" {
		t.Errorf("count = %d %q %q, want 2, nothing shown and the usage on the error stream", code, out, errOut)
	}
}

func TestRunSaysWhyAThingWasNotCountedOnTheErrorStream(t *testing.T) {
	if code, out, errOut := run(t, open(t), "add", ""); code != 1 || out != "" || errOut == "" {
		t.Errorf("add with no name = %d %q %q, want 1, nothing shown and why on the error stream", code, out, errOut)
	}
}
