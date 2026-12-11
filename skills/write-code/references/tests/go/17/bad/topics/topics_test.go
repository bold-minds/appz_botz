package topics_test

import (
	"testing"

	"github.com/stretchr/testify/assert"

	"app/topics"
)

func TestNames(t *testing.T) {
	assert.Equal(t, []string{"Go", "Rust", "Zig"}, topics.Names())
}
