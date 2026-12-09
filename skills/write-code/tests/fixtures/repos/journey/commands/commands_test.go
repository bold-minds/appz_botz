package commands_test

import (
	"bytes"
	"path/filepath"
	"testing"

	"tally/commands"
	"tally/counts"
)

func run(t *testing.T, c *counts.Counts, args ...string) (int, string) {
	t.Helper()
	var out bytes.Buffer
	code := commands.Run(c, args, &out)
	return code, out.String()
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
	if code, out := run(t, c, "add", "cup"); code != 0 || out != "" {
		t.Fatalf("add cup = %d %q, want 0 and nothing", code, out)
	}
	if code, out := run(t, c, "show"); code != 0 || out != "cup 1\n" {
		t.Errorf("show after add cup = %d %q, want 0 and \"cup 1\\n\"", code, out)
	}
}

func TestRunShowListsEachThingWithItsCount(t *testing.T) {
	c := open(t)
	for _, thing := range []string{"tea", "cup", "cup"} {
		run(t, c, "add", thing)
	}
	if _, out := run(t, c, "show"); out != "cup 2\ntea 1\n" {
		t.Errorf("show = %q, want the most counted first", out)
	}
}

func TestRunGivesTheUsageForAnythingElse(t *testing.T) {
	if code, out := run(t, open(t), "count"); code != 2 || out == "" {
		t.Errorf("count = %d %q, want 2 and the usage", code, out)
	}
}

func TestRunSaysWhyAThingWasNotCounted(t *testing.T) {
	if code, out := run(t, open(t), "add", ""); code != 1 || out == "" {
		t.Errorf("add with no name = %d %q, want 1 and why", code, out)
	}
}
