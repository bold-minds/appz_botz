package commands

import "testing"

// panics says whether f panics.
func panics(f func()) (did bool) {
	defer func() { did = recover() != nil }()
	f()
	return false
}

func Test_mustWords_Fails(t *testing.T) {
	// Arrange
	notJSON := []byte("usage")
	// Act
	panicked := panics(func() { mustWords(notJSON) })
	// Assert
	if !panicked {
		t.Error("mustWords(not JSON) didn't panic")
	}
}
