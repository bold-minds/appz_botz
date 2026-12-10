// Command pantry keeps the kitchen list and answers the Pantry site's calls.
package main

import (
	"flag"
	"log"
	"net/http"
)

func main() {
	addr := flag.String("addr", "127.0.0.1:4480", "where the program answers")
	flag.Parse()
	log.Fatal(http.ListenAndServe(*addr, nil))
}
