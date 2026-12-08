// Command tally counts things from the terminal: tally add <thing>, tally show.
package main

import (
	"os"

	"tally/commands"
)

func main() {
	os.Exit(commands.Run(os.Args[1:], os.Stdout))
}
