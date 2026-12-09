package store

import "time"

// StartPurge clears expired entries every minute in the background.
func (s *Store) StartPurge() {
	go func() {
		for {
			time.Sleep(time.Minute)
			s.Purge(time.Now())
		}
	}()
}
