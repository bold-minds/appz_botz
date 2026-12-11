// Package topics knows the topics that come with the app.
package topics

import (
	_ "embed"
	"encoding/json"
	"fmt"
)

//go:embed topics.json
var data []byte

type file struct {
	Topics []struct {
		ID   string `json:"id"`
		Name string `json:"name"`
	} `json:"topics"`
}

// Names gives the name of each topic, in the order topics.json holds them.
func Names() ([]string, error) {
	var f file
	if err := json.Unmarshal(data, &f); err != nil {
		return nil, fmt.Errorf("read topics.json: %w", err)
	}
	names := make([]string, 0, len(f.Topics))
	for _, t := range f.Topics {
		names = append(names, t.Name)
	}
	return names, nil
}
