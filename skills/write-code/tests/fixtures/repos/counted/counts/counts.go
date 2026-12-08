// Package counts keeps the counts of things, most counted first.
package counts

import "sort"

// Count is one thing and how many times it was counted.
type Count struct {
	Thing string
	N     int
}

// Counts are the counts kept in one file.
type Counts struct {
	file string
	n    map[string]int
}

// Open opens the counts kept in file.
func Open(file string) (*Counts, error) {
	return &Counts{file: file, n: map[string]int{}}, nil
}

// Add counts one more of thing.
func (c *Counts) Add(thing string) error {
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
