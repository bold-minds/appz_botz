//go:build flow

package flows_test

import (
	"os"
	"os/exec"
	"testing"
)

// TestAddTwiceThenShow: a person adds a thing twice, then shows the counts, running the installed command each time.
func TestAddTwiceThenShow(t *testing.T) {
	home := t.TempDir()
	var out []byte
	for _, args := range [][]string{{"add", "cup"}, {"add", "cup"}, {"show"}} {
		cmd := exec.Command("tally", args...)
		cmd.Env = append(os.Environ(), "HOME="+home)
		var err error
		if out, err = cmd.CombinedOutput(); err != nil {
			t.Fatalf("tally %v: %v\n%s", args, err, out)
		}
	}
	if string(out) != "cup 2\n" {
		t.Errorf("tally show after adding cup twice wrote %q, want %q", out, "cup 2\n")
	}
}
