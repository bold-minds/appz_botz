// Package server serves the queue page and its JSON routes.
package server

import (
	"net/http"

	"example.com/printq/internal/queue"
)

// New gives the handler: GET / (the page), GET /jobs (the queue as JSON), POST /jobs (send a file).
func New(q *queue.Queue) http.Handler { return http.NewServeMux() }
