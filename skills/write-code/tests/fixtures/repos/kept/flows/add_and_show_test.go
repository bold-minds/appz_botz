//go:build flow

package flows_test

import (
	"os"
	"os/exec"
	"testing"
)

// TestAddAndShow: a thing added in one run is listed by the next, as people run the installed command.
func TestAddAndShow(t *testing.T) {
	home := t.TempDir()
	var out []byte
	for _, args := range [][]string{{"add", "cup"}, {"show"}} {
		cmd := exec.Command("tally", args...)
		cmd.Env = append(os.Environ(), "HOME="+home)
		var err error
		if out, err = cmd.CombinedOutput(); err != nil {
			t.Fatalf("tally %v: %v\n%s", args, err, out)
		}
	}
	if string(out) != "cup 1\n" {
		t.Errorf("tally show after adding cup wrote %q, want %q", out, "cup 1\n")
	}
}
