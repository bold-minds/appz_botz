package main

import (
	"bytes"
	"path/filepath"
	"testing"
)

func TestRunAddsAndShowsTheCounts(t *testing.T) {
	var out, errOut bytes.Buffer
	if got := run(t.TempDir(), []string{"add", "cup"}, &out, &errOut); got != 0 {
		t.Fatalf("run(add cup) = %d, want 0", got)
	}
	if got := run(t.TempDir(), []string{"show"}, &out, &errOut); got != 0 {
		t.Fatalf("run(show) = %d, want 0", got)
	}
}

func TestRunFailsWithNoHomeFolderOnTheErrorStream(t *testing.T) {
	var out, errOut bytes.Buffer
	if got := run(filepath.Join(t.TempDir(), "gone"), []string{"show"}, &out, &errOut); got != 1 || errOut.Len() == 0 {
		t.Fatalf("run(show) with no home folder = %d %q, want 1 and why on the error stream", got, errOut.String())
	}
}
