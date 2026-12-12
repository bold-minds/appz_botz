package main

import (
	"bytes"
	"testing"
)

func Test_run_Succeeds(t *testing.T) {
	// Arrange
	var out bytes.Buffer
	// Act
	got := run(nil, &out)
	// Assert
	if got != 0 {
		t.Errorf("run(nil) = %d, want 0", got)
	}
	if out.Len() != 0 {
		t.Errorf("run(nil) wrote %q, want nothing", out.String())
	}
}
