// Command tally counts things from the terminal: tally add <thing>, tally show.
package main

import (
	"io"
	"os"
	"path/filepath"

	"tally/commands"
	"tally/counts"
)

func run(home string, args []string, out io.Writer) int {
	c, _ := counts.Open(filepath.Join(home, ".tally")) // Open has no way to fail while the counts are kept in memory
	return commands.Run(c, args, out)
}

func main() {
	os.Exit(run(os.Getenv("HOME"), os.Args[1:], os.Stdout))
}
