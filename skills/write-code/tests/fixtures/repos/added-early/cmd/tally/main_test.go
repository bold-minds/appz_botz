package main

import (
	"bytes"
	"path/filepath"
	"testing"
)

func TestRunAddsAndShowsTheCounts(t *testing.T) {
	var out bytes.Buffer
	if got := run(t.TempDir(), []string{"add", "cup"}, &out); got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
	if got := run(t.TempDir(), []string{"show"}, &out); got != 0 {
		t.Fatalf("run(show) = %d, want 0", got)
	}
}

func TestRunFailsWithNoHomeFolder(t *testing.T) {
	var out bytes.Buffer
	if got := run(filepath.Join(t.TempDir(), "gone"), []string{"show"}, &out); got != 1 {
		t.Fatalf("run(show) with no home folder = %d, want 1", got)
	}
}
