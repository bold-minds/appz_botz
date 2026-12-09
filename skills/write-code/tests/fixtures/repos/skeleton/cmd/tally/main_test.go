package main

import (
	"bytes"
	"testing"
)

func TestRunWithNoCommandExitsZeroAndShowsNothing(t *testing.T) {
	var out bytes.Buffer
	if got := run(nil, &out); got != 0 {
		t.Errorf("run(nil) = %d, want 0", got)
	}
	if out.Len() != 0 {
		t.Errorf("run(nil) wrote %q, want nothing", out.String())
	}
}
