package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func Test_run_Succeeds(t *testing.T) {
	// Arrange
	home := t.TempDir()
	var out bytes.Buffer
	if got := run(home, []string{"add", "cup"}, &out); got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
	// Act
	got := run(home, []string{"show"}, &out)
	// Assert
	if got != 0 || out.String() != "cup 1\n" {
		t.Errorf("run(show) = %d, %q, want 0 and %q", got, out.String(), "cup 1\n")
	}
}

func Test_run_Fails(t *testing.T) {
	// Arrange
	home := t.TempDir()
	if err := os.Mkdir(filepath.Join(home, ".tally"), 0o700); err != nil {
		t.Fatal(err)
	}
	var out bytes.Buffer
	// Act
	got := run(home, []string{"show"}, &out)
	// Assert
	if got != 1 || out.Len() == 0 {
		t.Errorf("run(show) = %d, %q, want 1 and a message", got, out.String())
	}
}
