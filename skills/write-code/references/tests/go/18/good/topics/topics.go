// Package topics knows the topics that come with the app.
package topics

import (
	_ "embed"
	"encoding/json"
	"fmt"
)

//go:embed topics.json
var data []byte

// IDs gives the id of each topic, in the order topics.json holds them.
func IDs() ([]string, error) {
	var f struct {
		Topics []struct {
			ID string `json:"id"`
		} `json:"topics"`
	}
	if err := json.Unmarshal(data, &f); err != nil {
		return nil, fmt.Errorf("read topics.json: %w", err)
	}
	ids := make([]string, 0, len(f.Topics))
	for _, t := range f.Topics {
		ids = append(ids, t.ID)
	}
	return ids, nil
}
