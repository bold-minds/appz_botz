// Package digest emails people their daily digest.
package digest

import (
	"fmt"
	"strings"
)

// sender is the one call Send makes on a mail service.
type sender interface {
	Send(to, subject, body string) error
}

// Send emails to the titles, one a line.
func Send(s sender, to string, titles []string) error {
	if err := s.Send(to, "Today's pages", strings.Join(titles, "\n")); err != nil {
		return fmt.Errorf("send digest to %s: %w", to, err)
	}
	return nil
}
