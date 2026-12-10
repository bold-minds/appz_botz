package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func TestRunAddsAndShowsTheCounts(t *testing.T) {
	home := t.TempDir()
	var out bytes.Buffer
	if got := run(home, []string{"add", "cup"}, &out); got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
	if got := run(home, []string{"show"}, &out); got != 0 {
		t.Fatalf("run(show) = %d, want 0", got)
	}
	if out.String() != "cup 1\n" {
		t.Errorf("run(show) wrote %q, want %q", out.String(), "cup 1\n")
	}
}

func TestRunSaysWhenTheCountsCannotBeOpened(t *testing.T) {
	home := t.TempDir()
	if err := os.Mkdir(filepath.Join(home, ".tally"), 0o700); err != nil {
		t.Fatal(err)
	}
	var out bytes.Buffer
	if got := run(home, []string{"show"}, &out); got != 1 || out.Len() == 0 {
		t.Errorf("run(show) = %d, %q, want 1 and a message", got, out.String())
	}
}
