// Package notify tells people things.
package notify

import "fmt"

// Sender delivers a message to an address.
type Sender interface {
	Send(to, body string) error
}

// Welcome sends the first message a new person gets.
func Welcome(s Sender, to string) error {
	if err := s.Send(to, "Welcome aboard"); err != nil {
		return fmt.Errorf("send welcome to %s: %w", to, err)
	}
	return nil
}
