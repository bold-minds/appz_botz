package topics_test

import (
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/topics"
)

func TestNames(t *testing.T) {
	got, err := topics.Names()
	require.NoError(t, err)
	assert.Equal(t, []string{"Go", "Rust", "Zig"}, got)
}
