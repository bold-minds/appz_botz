package slug

import "strings"

// Make turns a title into a lowercase, dash-joined slug.
func Make(title string) string {
	return strings.Join(strings.Fields(strings.ToLower(title)), "-")
}
