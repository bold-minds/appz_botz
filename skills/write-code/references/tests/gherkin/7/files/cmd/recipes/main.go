// Command recipes serves a recipe box on the port PORT names, kept in memory:
// GET /api/catalog lists the recipes there are, POST /api/recipes {"recipe": <id>} saves one to the box
// and answers 201 with it, GET /api/recipes lists the box. A recipe is {"id", "name", "ingredients": <count>}.
package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os"
	"sync"
)

type recipe struct {
	ID          string `json:"id"`
	Name        string `json:"name"`
	Ingredients int    `json:"ingredients"`
}

var catalog = []recipe{
	{ID: "pancakes", Name: "Pancakes", Ingredients: 4},
	{ID: "flatbread", Name: "Flatbread", Ingredients: 3},
}

func main() {
	var mu sync.Mutex
	box := []recipe{}
	http.HandleFunc("GET /api/catalog", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, catalog)
	})
	http.HandleFunc("GET /api/recipes", func(w http.ResponseWriter, _ *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		writeJSON(w, http.StatusOK, box)
	})
	http.HandleFunc("POST /api/recipes", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			Recipe string `json:"recipe"`
		}
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
			http.Error(w, "bad body", http.StatusBadRequest)
			return
		}
		for _, c := range catalog {
			if c.ID == in.Recipe {
				mu.Lock()
				box = append(box, c)
				mu.Unlock()
				writeJSON(w, http.StatusCreated, c)
				return
			}
		}
		http.NotFound(w, r)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:"+os.Getenv("PORT"), nil))
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}
