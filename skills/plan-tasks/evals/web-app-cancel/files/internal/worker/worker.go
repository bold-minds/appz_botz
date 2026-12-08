// Package worker prints the queue's jobs one at a time with lp.
package worker

import "example.com/printq/internal/queue"

// Run claims each waiting job in turn, prints it with `lp <file>`, and marks it done, until stop is closed.
func Run(q *queue.Queue, lp string, stop <-chan struct{}) {}
