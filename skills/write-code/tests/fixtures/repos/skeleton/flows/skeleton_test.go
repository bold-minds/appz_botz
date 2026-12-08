//go:build flow

package flows_test

import (
	"os"
	"os/exec"
	"testing"
)

// TestTallyOpens: the app is installed and starts, as people run it: tally show runs and exits 0.
func TestTallyOpens(t *testing.T) {
	cmd := exec.Command("tally", "show")
	cmd.Env = append(os.Environ(), "HOME="+t.TempDir())
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("tally show: %v\n%s", err, out)
	}
}
