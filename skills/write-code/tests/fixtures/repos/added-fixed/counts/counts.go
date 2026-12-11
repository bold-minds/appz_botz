// Package counts keeps the counts of things, most counted first.
package counts

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sort"
)

// Count is one thing and how many times it was counted.
type Count struct {
	Thing string
	N     int
}

// Counts are the counts of things.
type Counts struct {
	n map[string]int
}

// Open opens the counts kept in file, in a folder that must be there.
func Open(file string) (*Counts, error) {
	if _, err := os.Stat(filepath.Dir(file)); err != nil {
		return nil, fmt.Errorf("opening the counts: %w", err)
	}
	return &Counts{n: map[string]int{}}, nil
}

// Add counts one more of thing; a thing with no name isn't counted.
func (c *Counts) Add(thing string) error {
	if thing == "" {
		return errors.New("nothing to count: give the thing's name")
	}
	c.n[thing]++
	return nil
}

// List gives each thing with its count, the most counted first; things counted as often, by name.
func (c *Counts) List() ([]Count, error) {
	out := make([]Count, 0, len(c.n))
	for thing, n := range c.n {
		out = append(out, Count{Thing: thing, N: n})
	}
	sort.Slice(out, func(i, j int) bool {
		if out[i].N != out[j].N {
			return out[i].N > out[j].N
		}
		return out[i].Thing < out[j].Thing
	})
	return out, nil
}
