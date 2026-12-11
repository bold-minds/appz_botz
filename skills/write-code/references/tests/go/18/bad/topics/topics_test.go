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
