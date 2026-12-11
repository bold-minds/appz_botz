package counts

import "os"

func Open(file string) error {
	_, err := os.Stat(file)
	return err
}
