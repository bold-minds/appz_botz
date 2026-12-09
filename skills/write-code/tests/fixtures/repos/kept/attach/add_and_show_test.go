//go:build attach

package attach_test

import (
	"bytes"
	"path/filepath"
	"testing"

	"tally/commands"
	"tally/counts"
)

// run runs tally's commands on real counts, as the installed command does, and gives what they show.
func run(t *testing.T, c *counts.Counts, args ...string) string {
	t.Helper()
	var out bytes.Buffer
	if code := commands.Run(c, args, &out); code != 0 {
		t.Fatalf("tally %v exited %d: %s", args, code, out.String())
	}
	return out.String()
}

func open(t *testing.T) *counts.Counts {
	t.Helper()
	c, err := counts.Open(filepath.Join(t.TempDir(), "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	return c
}

// 01-1: given "cup" was counted once, when someone runs tally add cup, then cup's count is 2.
func TestAddCountsOneMore(t *testing.T) {
	c := open(t)
	run(t, c, "add", "cup")
	run(t, c, "add", "cup")
	if got := run(t, c, "show"); got != "cup 2\n" {
		t.Errorf("tally show after adding cup twice = %q, want %q", got, "cup 2\n")
	}
}

// 01-2: given cup was counted three times and tea once, when someone runs tally show, then cup is listed first.
func TestShowListsMostFirst(t *testing.T) {
	c := open(t)
	for _, thing := range []string{"tea", "cup", "cup", "cup"} {
		run(t, c, "add", thing)
	}
	if got := run(t, c, "show"); got != "cup 3\ntea 1\n" {
		t.Errorf("tally show = %q, want %q", got, "cup 3\ntea 1\n")
	}
}
