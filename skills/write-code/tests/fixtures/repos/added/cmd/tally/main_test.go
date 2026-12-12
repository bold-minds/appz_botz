package main

import (
	"bytes"
	"path/filepath"
	"testing"
)

func Test_run_Succeeds(t *testing.T) {
	// Arrange
	var out bytes.Buffer
	// Act
	got := run(t.TempDir(), []string{"add", "cup"}, &out)
	// Assert
	if got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
}

func Test_run_Fails(t *testing.T) {
	// Arrange
	var out bytes.Buffer
	home := filepath.Join(t.TempDir(), "gone")
	// Act
	got := run(home, []string{"show"}, &out)
	// Assert
	if got != 1 {
		t.Fatalf("run(show) with no home folder = %d, want 1", got)
	}
}
