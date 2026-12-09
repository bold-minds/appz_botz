package store

import (
	"context"
	"time"
)

// PurgeEvery blocks, purging each tick, until ctx is done.
func (s *Store) PurgeEvery(ctx context.Context, every time.Duration) {
	t := time.NewTicker(every)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case now := <-t.C:
			s.Purge(now)
		}
	}
}
