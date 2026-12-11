// Package commands runs tally add and tally show.
package commands

import (
	_ "embed"
	"encoding/json"
	"fmt"
	"io"

	"tally/counts"
)

//go:embed messages.json
var messagesJSON []byte

// words are what tally says to a person, kept in messages.json.
type words struct {
	Usage string `json:"usage"`
}

var messages = mustWords(messagesJSON)

func mustWords(raw []byte) words {
	var w words
	if err := json.Unmarshal(raw, &w); err != nil {
		panic(fmt.Sprintf("commands: messages.json: %v", err))
	}
	return w
}

// Run runs the command args names on c, writes what it shows to out and what went wrong to errOut, and gives the
// exit code.
func Run(c *counts.Counts, args []string, out, errOut io.Writer) int {
	switch {
	case len(args) == 2 && args[0] == "add":
		if err := c.Add(args[1]); err != nil {
			fmt.Fprintln(errOut, err)
			return 1
		}
	case len(args) == 1 && args[0] == "show":
		list, err := c.List()
		if err != nil {
			fmt.Fprintln(errOut, err)
			return 1
		}
		for _, one := range list {
			fmt.Fprintf(out, "%s %d\n", one.Thing, one.N)
		}
	default:
		fmt.Fprintln(errOut, messages.Usage)
		return 2
	}
	return 0
}
