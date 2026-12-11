package topics_test

import (
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/topics"
)

func TestIDs(t *testing.T) {
	got, err := topics.IDs()
	require.NoError(t, err)
	assert.Equal(t, []string{"go", "rust", "zig"}, got)
}

func TestEveryIDIsUnique(t *testing.T) {
	ids, err := topics.IDs()
	require.NoError(t, err)
	seen := map[string]bool{}
	for _, id := range ids {
		assert.False(t, seen[id], "duplicate id %q", id)
		seen[id] = true
	}
}
