package commands_test

import (
	"bytes"
	"testing"

	"tally/commands"
)

func Test_Run_Succeeds(t *testing.T) {
	// Arrange
	var out bytes.Buffer
	// Act
	got := commands.Run(nil, &out)
	// Assert
	if got != 0 {
		t.Errorf("Run(nil) = %d, want 0", got)
	}
	if out.Len() != 0 {
		t.Errorf("Run(nil) wrote %q, want nothing", out.String())
	}
}
