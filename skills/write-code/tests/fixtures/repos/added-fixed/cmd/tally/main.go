// Command tally counts things from the terminal: tally add <thing>, tally show.
package main

import (
	"fmt"
	"io"
	"os"
	"path/filepath"

	"tally/commands"
	"tally/counts"
)

func run(home string, args []string, out, errOut io.Writer) int {
	c, err := counts.Open(filepath.Join(home, ".tally"))
	if err != nil {
		fmt.Fprintln(errOut, err)
		return 1
	}
	return commands.Run(c, args, out, errOut)
}

func main() {
	os.Exit(run(os.Getenv("HOME"), os.Args[1:], os.Stdout, os.Stderr))
}
