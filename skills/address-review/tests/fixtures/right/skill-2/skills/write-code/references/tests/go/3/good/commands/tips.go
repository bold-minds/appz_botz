package commands

import (
	_ "embed"
	"encoding/json"
)

//go:embed tips.json
var tipsJSON []byte

var tips = mustTips(tipsJSON)

func mustTips(raw []byte) []string {
	var t []string
	if err := json.Unmarshal(raw, &t); err != nil {
		panic(err)
	}
	return t
}

// Tip gives the n-th starting tip, wrapping around.
func Tip(n int) string {
	return tips[n%len(tips)]
}
