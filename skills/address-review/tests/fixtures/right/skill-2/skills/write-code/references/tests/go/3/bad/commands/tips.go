package commands

var tips = []string{
	"Count a thing the moment you see it.",
	"Show your counts to see what comes up most.",
	"Give each thing one short name.",
	"Count small things too; they add up.",
	"Look at your counts at the end of a week.",
}

// Tip gives the n-th starting tip, wrapping around.
func Tip(n int) string {
	return tips[n%len(tips)]
}
