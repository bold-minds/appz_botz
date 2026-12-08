package counts_test

import (
	"path/filepath"
	"reflect"
	"testing"

	"tally/counts"
)

// open opens counts kept in a file of a new temporary folder.
func open(t *testing.T) *counts.Counts {
	t.Helper()
	c, err := counts.Open(filepath.Join(t.TempDir(), "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	return c
}

func add(t *testing.T, c *counts.Counts, things ...string) {
	t.Helper()
	for _, thing := range things {
		if err := c.Add(thing); err != nil {
			t.Fatalf("Add(%q): %v", thing, err)
		}
	}
}

// 01-1: adding a thing counts one more of it.
func TestCountsAddCountsOneMore(t *testing.T) {
	c := open(t)
	add(t, c, "cup", "cup")
	got, err := c.List()
	if err != nil {
		t.Fatalf("List: %v", err)
	}
	want := []counts.Count{{Thing: "cup", N: 2}}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("after adding cup twice, List() = %v, want %v", got, want)
	}
}

// 01-2: the counts are listed most first.
func TestCountsListsMostFirst(t *testing.T) {
	c := open(t)
	add(t, c, "pen", "cup", "key", "cup", "key", "cup")
	got, err := c.List()
	if err != nil {
		t.Fatalf("List: %v", err)
	}
	want := []counts.Count{{Thing: "cup", N: 3}, {Thing: "key", N: 2}, {Thing: "pen", N: 1}}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("List() = %v, want %v, the most counted first", got, want)
	}
}
