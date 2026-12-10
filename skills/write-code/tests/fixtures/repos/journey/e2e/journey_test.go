//go:build e2e

package e2e_test

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

// TestAddTwiceThenShow: a person adds a thing twice, then shows the counts, running the tally command each time.
func TestAddTwiceThenShow(t *testing.T) {
	tally := filepath.Join(t.TempDir(), "tally")
	if out, err := exec.Command("go", "build", "-o", tally, "../cmd/tally").CombinedOutput(); err != nil {
		t.Fatalf("go build: %v\n%s", err, out)
	}
	home := t.TempDir()
	var out []byte
	for _, args := range [][]string{{"add", "cup"}, {"add", "cup"}, {"show"}} {
		cmd := exec.Command(tally, args...)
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
