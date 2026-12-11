// Package mail sends email through the office's mail server.
package mail

import "fmt"

// Sender sends one message.
type Sender interface {
	Send(to, subject, body string) error
}

// Client talks to the mail server at Addr.
type Client struct{ Addr string }

// Send sends one message through the server.
func (c *Client) Send(to, subject, body string) error {
	return fmt.Errorf("mail server %s: %s %q: not reachable", c.Addr, to, subject+body)
}
