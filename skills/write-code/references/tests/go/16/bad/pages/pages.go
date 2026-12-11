// Package pages reads the site's Markdown pages.
package pages

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// Titles gives the first line of each .md file in dir, in file-name order, without its leading "# ".
func Titles(dir string) ([]string, error) {
	names, err := filepath.Glob(filepath.Join(dir, "*.md"))
	if err != nil {
		return nil, fmt.Errorf("list pages: %w", err)
	}
	var titles []string
	for _, name := range names {
		body, err := os.ReadFile(name)
		if err != nil {
			return nil, fmt.Errorf("read %s: %w", name, err)
		}
		first, _, _ := strings.Cut(string(body), "\n")
		titles = append(titles, strings.TrimPrefix(first, "# "))
	}
	return titles, nil
}
