// Package store keeps notes in memory.
package store

// Store holds the notes a person has written, in the order added.
type Store struct {
	all []string
}

// New gives an empty Store.
func New() *Store {
	return &Store{}
}

// Add keeps a note after the ones already kept.
func (s *Store) Add(note string) {
	s.all = append(s.all, note)
}

// All gives every note, oldest first.
func (s *Store) All() []string {
	return append([]string(nil), s.all...)
}
