// Package store keeps notes in memory.
package store

// Notes holds the notes a person has written, in the order added.
type Notes struct {
	all []string
}

// New gives an empty Notes.
func New() *Notes {
	return &Notes{}
}

// Add keeps a note after the ones already kept.
func (n *Notes) Add(note string) {
	n.all = append(n.all, note)
}

// All gives every note, oldest first.
func (n *Notes) All() []string {
	return append([]string(nil), n.all...)
}
