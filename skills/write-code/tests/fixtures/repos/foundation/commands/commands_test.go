package commands_test

import (
	"bytes"
	"testing"

	"tally/commands"
)

func TestRunWithNoCommandExitsZeroAndShowsNothing(t *testing.T) {
	var out bytes.Buffer
	if got := commands.Run(nil, &out); got != 0 {
		t.Errorf("Run(nil) = %d, want 0", got)
	}
	if out.Len() != 0 {
		t.Errorf("Run(nil) wrote %q, want nothing", out.String())
	}
}
