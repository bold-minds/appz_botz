// Package api is the app's HTTP API.
package api

import (
	"encoding/json"
	"log/slog"
	"net/http"
)

// New gives the API with its routes.
func New() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/greeting", greeting)
	return mux
}

func greeting(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	if name == "" {
		name = "friend"
	}
	w.Header().Set("Content-Type", "application/json")
	if err := json.NewEncoder(w).Encode(map[string]string{"greeting": "Hello, " + name}); err != nil {
		slog.Error("write greeting", "error", err)
	}
}
