package store

import (
	"sync"
	"time"
)

type entry struct {
	value   string
	expires time.Time
}

// Store holds values that expire.
type Store struct {
	mu    sync.Mutex
	items map[string]entry
}

// New returns an empty Store.
func New() *Store { return &Store{items: map[string]entry{}} }

// Set keeps value under key for ttl.
func (s *Store) Set(key, value string, ttl time.Duration) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.items[key] = entry{value: value, expires: time.Now().Add(ttl)}
}

// Purge removes the entries that expired before now.
func (s *Store) Purge(now time.Time) {
	s.mu.Lock()
	defer s.mu.Unlock()
	for k, e := range s.items {
		if e.expires.Before(now) {
			delete(s.items, k)
		}
	}
}
