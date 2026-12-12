package counts_test

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"tally/counts"
)

func Test_Open_Succeeds(t *testing.T) {
	// Arrange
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
	// Act
	c, err := counts.Open(file)
	// Assert
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	got, _ := c.List()
	want := []counts.Count{{Thing: "cup", N: 2}}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("List() after two runs = %v, want %v", got, want)
	}
}

func Test_Open_WithNoCountsInTheFile_Fails(t *testing.T) {
	// Arrange
	file := filepath.Join(t.TempDir(), "tally")
	if err := os.WriteFile(file, []byte("cup\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	// Act
	_, err := counts.Open(file)
	// Assert
	if err == nil {
		t.Fatal("Open of a file with a line that is no count = nil, want an error")
	}
}

func Test_Open_Fails(t *testing.T) {
	// Arrange
	folder := t.TempDir()
	// Act
	_, err := counts.Open(folder)
	// Assert
	if err == nil {
		t.Fatal("Open of a folder = nil, want an error")
	}
}

func Test_Counts_Add_WithNoFolder_Fails(t *testing.T) {
	// Arrange
	c, err := counts.Open(filepath.Join(t.TempDir(), "no", "such", "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	// Act
	err = c.Add("cup")
	// Assert
	if err == nil {
		t.Fatal("Add into a folder that isn't there = nil, want an error")
	}
}
