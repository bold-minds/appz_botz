package slug_test

import (
	"testing"

	"app/slug"
)

func TestMake(t *testing.T) {
	if got := slug.Make("Hello  World"); got != "hello-world" {
		t.Fatalf("got %q", got)
	}
}
