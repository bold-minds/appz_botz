// Package counts keeps the counts of things, most counted first.
package counts

import (
	"bufio"
	"errors"
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
)

// Count is one thing and how many times it was counted.
type Count struct {
	Thing string
	N     int
}

// Counts are the counts of things, kept in one file.
type Counts struct {
	file string
	n    map[string]int
}

// Open opens the counts kept in file; a file that isn't there yet holds no counts.
func Open(file string) (*Counts, error) {
	c := &Counts{file: file, n: map[string]int{}}
	f, err := os.Open(file)
	if errors.Is(err, os.ErrNotExist) {
		return c, nil
	}
	if err != nil {
		return nil, fmt.Errorf("open the counts: %w", err)
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		thing, count, ok := strings.Cut(sc.Text(), "\t")
		n, convErr := strconv.Atoi(count)
		if !ok || convErr != nil {
			return nil, fmt.Errorf("%s: a line that isn't a thing and its count: %q", file, sc.Text())
		}
		c.n[thing] = n
	}
	if scanErr := sc.Err(); scanErr != nil {
		return nil, fmt.Errorf("read the counts: %w", scanErr)
	}
	return c, nil
}

// Add counts one more of thing, and keeps the counts in the file; a thing with no name isn't counted.
func (c *Counts) Add(thing string) error {
	if thing == "" {
		return errors.New("nothing to count: give the thing's name")
	}
	c.n[thing]++
	var b strings.Builder
	for _, one := range c.sorted() {
		fmt.Fprintf(&b, "%s\t%d\n", one.Thing, one.N)
	}
	if err := os.WriteFile(c.file, []byte(b.String()), 0o600); err != nil {
		return fmt.Errorf("keep the counts: %w", err)
	}
	return nil
}

// List gives each thing with its count, the most counted first; things counted as often, by name.
func (c *Counts) List() ([]Count, error) {
	return c.sorted(), nil
}

func (c *Counts) sorted() []Count {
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
	return out
}
