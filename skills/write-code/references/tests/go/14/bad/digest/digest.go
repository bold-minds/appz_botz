// Package digest emails people their daily digest.
package digest

import (
	"fmt"
	"strings"

	"app/mail"
)

// Send emails to the titles, one a line.
func Send(s mail.Sender, to string, titles []string) error {
	if err := s.Send(to, "Today's pages", strings.Join(titles, "\n")); err != nil {
		return fmt.Errorf("send digest to %s: %w", to, err)
	}
	return nil
}
