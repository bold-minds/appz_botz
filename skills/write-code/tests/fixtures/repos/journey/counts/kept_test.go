package counts_test

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"tally/counts"
)

func TestCountsAreKeptBetweenOpens(t *testing.T) {
	file := filepath.Join(t.TempDir(), "tally")
	for range 2 {
		c, err := counts.Open(file)
		if err != nil {
			t.Fatalf("Open: %v", err)
		}
		if err = c.Add("cup"); err != nil {
			t.Fatalf("Add: %v", err)
		}
	}
	c, err := counts.Open(file)
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	got, _ := c.List()
	want := []counts.Count{{Thing: "cup", N: 2}}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("List() after two runs = %v, want %v", got, want)
	}
}

func TestOpenRefusesAFileThatIsNotCounts(t *testing.T) {
	file := filepath.Join(t.TempDir(), "tally")
	if err := os.WriteFile(file, []byte("cup\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if _, err := counts.Open(file); err == nil {
		t.Fatal("Open of a file with a line that is no count = nil, want an error")
	}
}

func TestOpenRefusesAFileItCannotRead(t *testing.T) {
	if _, err := counts.Open(t.TempDir()); err == nil {
		t.Fatal("Open of a folder = nil, want an error")
	}
}

func TestAddSaysWhenTheFileCannotBeWritten(t *testing.T) {
	c, err := counts.Open(filepath.Join(t.TempDir(), "no", "such", "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	if err = c.Add("cup"); err == nil {
		t.Fatal("Add into a folder that isn't there = nil, want an error")
	}
}
