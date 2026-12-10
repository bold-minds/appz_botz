// Command notes keeps short notes: `notes add <text>` saves one, `notes list` prints them, one a line.
// They are kept in notes.json in the folder NOTES_DIR names.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
)

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, "notes:", err)
		os.Exit(1)
	}
}

func run(args []string) error {
	file := filepath.Join(os.Getenv("NOTES_DIR"), "notes.json")
	notes, err := load(file)
	if err != nil {
		return err
	}
	switch {
	case len(args) == 2 && args[0] == "add":
		data, err := json.Marshal(append(notes, args[1]))
		if err != nil {
			return fmt.Errorf("save: %w", err)
		}
		return os.WriteFile(file, data, 0o600)
	case len(args) == 1 && args[0] == "list":
		for _, n := range notes {
			fmt.Println(n)
		}
		return nil
	}
	return errors.New("usage: notes add <text> | notes list")
}

func load(file string) ([]string, error) {
	data, err := os.ReadFile(file)
	if errors.Is(err, fs.ErrNotExist) {
		return nil, nil
	}
	if err != nil {
		return nil, fmt.Errorf("load: %w", err)
	}
	var notes []string
	if err := json.Unmarshal(data, &notes); err != nil {
		return nil, fmt.Errorf("load: %w", err)
	}
	return notes, nil
}
