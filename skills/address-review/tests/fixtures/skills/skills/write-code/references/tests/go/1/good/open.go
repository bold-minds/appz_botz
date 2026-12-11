package counts

import (
	"fmt"
	"os"
)

func Open(file string) error {
	if _, err := os.Stat(file); err != nil {
		return fmt.Errorf("opening the counts: %w", err)
	}
	return nil
}
