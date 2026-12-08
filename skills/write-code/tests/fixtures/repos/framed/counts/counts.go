// Package counts keeps the counts of things, most counted first.
package counts

// Count is one thing and how many times it was counted.
type Count struct {
	Thing string
	N     int
}

// Counts are the counts kept in one file.
type Counts struct {
	file string
}

// Open opens the counts kept in file.
func Open(file string) (*Counts, error) {
	return &Counts{file: file}, nil
}

// Add counts one more of thing.
func (c *Counts) Add(thing string) error {
	return nil
}

// List gives each thing with its count, the most counted first.
func (c *Counts) List() ([]Count, error) {
	return nil, nil
}
