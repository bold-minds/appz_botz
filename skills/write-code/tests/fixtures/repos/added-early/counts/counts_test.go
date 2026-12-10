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

func TestAddCountsOneMoreOfAThing(t *testing.T) {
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

func TestListGivesTheMostCountedFirstThenByName(t *testing.T) {
	c := open(t)
	add(t, c, "pen", "cup", "key", "cup", "key", "cup")
	got, err := c.List()
	if err != nil {
		t.Fatalf("List: %v", err)
	}
	want := []counts.Count{{Thing: "cup", N: 3}, {Thing: "key", N: 2}, {Thing: "pen", N: 1}}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("List() = %v, want %v", got, want)
	}
}

func TestAddRefusesAThingWithNoName(t *testing.T) {
	c := open(t)
	if err := c.Add(""); err == nil {
		t.Fatal("Add(\"\") = nil, want an error")
	}
	got, _ := c.List()
	if len(got) != 0 {
		t.Errorf("List() after refusing a nameless thing = %v, want nothing", got)
	}
}

func TestOpenRefusesAFolderThatIsNotThere(t *testing.T) {
	if _, err := counts.Open(filepath.Join(t.TempDir(), "gone", "tally")); err == nil {
		t.Fatal("Open in a missing folder = nil error, want one")
	}
}
