// Command tally counts things from the terminal: tally add <thing>, tally show.
package main

import (
	"fmt"
	"os"
	"path/filepath"

	"tally/commands"
	"tally/counts"
)

func main() {
	home, err := os.UserHomeDir()
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	c, err := counts.Open(filepath.Join(home, ".tally"))
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	os.Exit(commands.Run(c, os.Args[1:], os.Stdout))
}
