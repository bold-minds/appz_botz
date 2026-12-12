package commands_test

import (
	"bytes"
	"path/filepath"
	"reflect"
	"testing"

	"tally/commands"
	"tally/counts"
)

func run(t *testing.T, c *counts.Counts, args ...string) (int, string) {
	t.Helper()
	var out bytes.Buffer
	code := commands.Run(c, args, &out)
	return code, out.String()
}

func open(t *testing.T) *counts.Counts {
	t.Helper()
	c, err := counts.Open(filepath.Join(t.TempDir(), "tally"))
	if err != nil {
		t.Fatalf("Open: %v", err)
	}
	return c
}

func Test_Run_Succeeds(t *testing.T) {
	// Arrange
	c := open(t)
	// Act
	code, out := run(t, c, "add", "cup")
	// Assert
	if code != 0 || out != "" {
		t.Fatalf("add cup = %d %q, want 0 and nothing", code, out)
	}
	if got, _ := c.List(); !reflect.DeepEqual(got, []counts.Count{{Thing: "cup", N: 1}}) {
		t.Errorf("the counts after add cup = %v, want cup 1", got)
	}
}

func Test_Run_WithCounts_Succeeds(t *testing.T) {
	// Arrange
	c := open(t)
	for _, thing := range []string{"tea", "cup", "cup"} {
		if err := c.Add(thing); err != nil {
			t.Fatalf("Add(%q): %v", thing, err)
		}
	}
	// Act
	code, out := run(t, c, "show")
	// Assert
	if code != 0 || out != "cup 2\ntea 1\n" {
		t.Errorf("show = %d %q, want 0 and the most counted first", code, out)
	}
}

func Test_Run_Fails(t *testing.T) {
	cases := []struct {
		name string
		args []string
		code int
	}{
		{name: "the usage for anything else", args: []string{"count"}, code: 2},
		{name: "why a thing was not counted", args: []string{"add", ""}, code: 1},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			// Arrange
			c := open(t)
			// Act
			code, out := run(t, c, tc.args...)
			// Assert
			if code != tc.code || out == "" {
				t.Errorf("%v = %d %q, want %d and why", tc.args, code, out, tc.code)
			}
		})
	}
}
