// Package pages reads the site's Markdown pages.
package pages

import (
	"fmt"
	"io/fs"
	"strings"
)

// Titles gives the first line of each .md file in fsys, in file-name order, without its leading "# ".
func Titles(fsys fs.FS) ([]string, error) {
	names, err := fs.Glob(fsys, "*.md")
	if err != nil {
		return nil, fmt.Errorf("list pages: %w", err)
	}
	var titles []string
	for _, name := range names {
		body, err := fs.ReadFile(fsys, name)
		if err != nil {
			return nil, fmt.Errorf("read %s: %w", name, err)
		}
		first, _, _ := strings.Cut(string(body), "\n")
		titles = append(titles, strings.TrimPrefix(first, "# "))
	}
	return titles, nil
}
