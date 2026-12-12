// Command reads keeps reading lists: `reads add <list> <book>` puts a book on a list,
// `reads count <list>` prints how many books the list holds.
// The lists are kept in lists.json in the folder READS_DIR names.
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
		fmt.Fprintln(os.Stderr, "reads:", err)
		os.Exit(1)
	}
}

func run(args []string) error {
	file := filepath.Join(os.Getenv("READS_DIR"), "lists.json")
	lists, err := load(file)
	if err != nil {
		return err
	}
	switch {
	case len(args) == 3 && args[0] == "add":
		lists[args[1]] = append(lists[args[1]], args[2])
		data, err := json.Marshal(lists)
		if err != nil {
			return fmt.Errorf("save: %w", err)
		}
		return os.WriteFile(file, data, 0o600)
	case len(args) == 2 && args[0] == "count":
		fmt.Println(len(lists[args[1]]))
		return nil
	}
	return errors.New("usage: reads add <list> <book> | reads count <list>")
}

func load(file string) (map[string][]string, error) {
	lists := map[string][]string{}
	data, err := os.ReadFile(file)
	if errors.Is(err, fs.ErrNotExist) {
		return lists, nil
	}
	if err != nil {
		return nil, fmt.Errorf("load: %w", err)
	}
	if err := json.Unmarshal(data, &lists); err != nil {
		return nil, fmt.Errorf("load: %w", err)
	}
	return lists, nil
}
