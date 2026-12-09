// Package commands runs tally add and tally show.
package commands

import (
	"fmt"
	"io"

	"tally/counts"
)

// Run runs the command args names on c, writes what it shows to out, and gives the exit code.
func Run(c *counts.Counts, args []string, out io.Writer) int {
	switch {
	case len(args) == 2 && args[0] == "add":
		if err := c.Add(args[1]); err != nil {
			fmt.Fprintln(out, err)
			return 1
		}
	case len(args) == 1 && args[0] == "show":
		list, err := c.List()
		if err != nil {
			fmt.Fprintln(out, err)
			return 1
		}
		for _, one := range list {
			fmt.Fprintf(out, "%s %d\n", one.Thing, one.N)
		}
	default:
		fmt.Fprintln(out, "usage: tally add <thing> | tally show")
		return 2
	}
	return 0
}
