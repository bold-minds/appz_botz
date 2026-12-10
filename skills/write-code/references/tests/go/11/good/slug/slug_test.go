package slug_test

import (
	"testing"

	"github.com/stretchr/testify/assert"

	"app/slug"
)

func TestMake(t *testing.T) {
	assert.Equal(t, "hello-world", slug.Make("Hello  World"))
	assert.Empty(t, slug.Make("   "))
}
