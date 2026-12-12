package main

import (
	"bytes"
	"path/filepath"
	"testing"
)

func Test_run_Succeeds(t *testing.T) {
	// Arrange
	var out, errOut bytes.Buffer
	// Act
	got := run(t.TempDir(), []string{"add", "cup"}, &out, &errOut)
	// Assert
	if got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
}

func Test_run_Fails(t *testing.T) {
	// Arrange
	var out, errOut bytes.Buffer
	home := filepath.Join(t.TempDir(), "gone")
	// Act
	got := run(home, []string{"show"}, &out, &errOut)
	// Assert
	if got != 1 || errOut.Len() == 0 {
		t.Fatalf("run(show) with no home folder = %d %q, want 1 and why on the error stream", got, errOut.String())
	}
}
