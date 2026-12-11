package pages_test

import (
	"testing"
	"testing/fstest"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/pages"
)

func TestTitles(t *testing.T) {
	fsys := fstest.MapFS{
		"b.md":     {Data: []byte("# Second\nbody\n")},
		"a.md":     {Data: []byte("# First\n")},
		"note.txt": {Data: []byte("# Not a page\n")},
	}
	got, err := pages.Titles(fsys)
	require.NoError(t, err)
	assert.Equal(t, []string{"First", "Second"}, got)
}
