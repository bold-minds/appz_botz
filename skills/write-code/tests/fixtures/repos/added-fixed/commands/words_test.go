package commands

import "testing"

func TestMustWordsRefusesMessagesThatAreNotJSON(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Error("mustWords(not JSON) didn't panic")
		}
	}()
	mustWords([]byte("usage"))
}
