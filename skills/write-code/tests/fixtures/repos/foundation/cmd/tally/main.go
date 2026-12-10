// Command tally counts things from the terminal: tally add <thing>, tally show.
package main

import (
	"io"
	"os"

	"tally/commands"
)

func run(args []string, out io.Writer) int {
	return commands.Run(args, out)
}

func main() {
	os.Exit(run(os.Args[1:], os.Stdout))
}
