//go:build flow

package flows_test

import (
	"os"
	"os/exec"
	"strings"
	"testing"
)

// tally runs the installed tally command, as people do, with home as its home folder.
func tally(t *testing.T, home string, args ...string) string {
	t.Helper()
	cmd := exec.Command("tally", args...)
	cmd.Env = append(os.Environ(), "HOME="+home)
	out, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("tally %s: %v\n%s", strings.Join(args, " "), err, out)
	}
	return string(out)
}

// 01-3: given a thing was counted, when tally show is run next time, then it still shows.
func TestAddAndShow(t *testing.T) {
	home := t.TempDir()
	tally(t, home, "add", "cup")
	tally(t, home, "add", "cup")
	tally(t, home, "add", "pen")
	got := tally(t, home, "show")
	want := "cup 2\npen 1\n"
	if got != want {
		t.Errorf("tally show, in a later run after adding cup twice and pen once = %q, want %q", got, want)
	}
}
